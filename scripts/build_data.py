"""Build dashboard/public/data/programs.json from the resource spreadsheet.

Usage (from the repo root):
    python scripts/build_data.py MaternalHealthResourceMap_Data.xlsx [--retry-failed] [--offline]

- Reads sheet "data" (one row per program) and validates Tab / Category / Subcategory against the
  "data validation categories" sheet.
- Reuses lat/lng of locations already in programs.json (so hand-placed pins survive), then
  scripts/geocode_cache.json, then geocodes new addresses (US Census geocoder, OpenStreetMap fallback).
- Applies scripts/overrides.json last (manual fixes the spreadsheet doesn't carry).
- Prints a review report. Locations that can't be placed get "needsReview": true and lat/lng null;
  the dashboard lists their programs as Houston-wide until coordinates are filled in.
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dashboard" / "public" / "data" / "programs.json"
CACHE = Path(__file__).resolve().parent / "geocode_cache.json"
OVERRIDES = Path(__file__).resolve().parent / "overrides.json"
USER_AGENT = "maternal-health-map-data-build/1.0"

SCOPE = {"Map": "site", "Houston-wide": "regional", "Online & Phone": "everywhere"}
TAB = {
    "Community & Education": "community",
    "Legal Services": "legal",
    "Mental Health": "mental-health",
    "Physical Health": "physical-health",
    "Transportation": "transportation",
}
FLAGS = {
    "Free Resources": "free",
    "Urgent Resources": "urgent",
    "Religious Affiliated": "religious",
    "Pregnant-only": "pregnantOnly",
    "Veterans-only": "veteransOnly",
}
# 9-county Houston metro, generous margin. Geocodes outside this box are rejected.
BBOX = (-96.8, 28.7, -94.2, 30.9)

# Service-area levels: the widest region a program names decides its ZIP-search area.
AREA_LEVEL = {"city-houston": 1, "harris": 2, "greater-houston": 3, "texas": 4, "us": 5}
IGNORED_PARTS = {"physical locations", "physical location", "virtual services", "various regions", "8 states", "tx"}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", "and")).strip("-")


def clean(v):
    if v is None:
        return None
    s = re.sub(r"\s+", " ", str(v)).strip()
    return s or None


def to_bool(v, where):
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("true", "yes", "1"):
        return True
    if s in ("false", "no", "0", "", "none"):
        return False
    sys.exit(f"ERROR {where}: expected TRUE/FALSE, got {v!r}")


# ---- addresses -----------------------------------------------------------------------------
ABBR = {
    "street": "st", "drive": "dr", "boulevard": "blvd", "avenue": "ave", "road": "rd", "freeway": "fwy",
    "parkway": "pkwy", "lane": "ln", "place": "pl", "court": "ct", "highway": "hwy", "square": "sq",
    "south": "s", "north": "n", "west": "w", "east": "e", "texas": "tx",
}
SUITE = re.compile(r"\s*(?:,\s*)?(?:suite|ste|unit|apt|fl|floor|bldg|#)\.?\s*#?[\w-]+$", re.I)


def street_part(address):
    """First comma segment without suite/unit, e.g. '1000 Main St T100' -> '1000 Main St'."""
    street = address.split(",")[0].strip()
    street = SUITE.sub("", street)
    street = re.sub(r"\s+[A-Za-z]\d+[A-Za-z]?$", "", street)  # trailing unit like 'T100'
    return street.strip()


def addr_key(address):
    zips = re.findall(r"\b(\d{5})\b", address)
    words = re.sub(r"[^a-z0-9 ]", " ", street_part(address).lower()).split()
    return " ".join(ABBR.get(w, w) for w in words) + "|" + (zips[-1] if zips else "")


def geocode_query(address):
    """Address without suite/unit, which geocoders handle better."""
    parts = [p.strip() for p in address.split(",")]
    rest = [p for p in parts[1:] if not re.match(r"(?i)^(suite|ste|unit|#|fl|floor)\b", p)]
    return ", ".join([street_part(address)] + rest)


def in_bbox(lat, lng):
    return BBOX[0] <= lng <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]


def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def geocode(address):
    q = geocode_query(address)
    try:
        url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?" + urllib.parse.urlencode(
            {"address": q, "benchmark": "Public_AR_Current", "format": "json"})
        matches = http_json(url)["result"]["addressMatches"]
        for m in matches:
            lat, lng = m["coordinates"]["y"], m["coordinates"]["x"]
            if in_bbox(lat, lng):
                return {"lat": round(lat, 6), "lng": round(lng, 6), "source": "census", "matched": m["matchedAddress"]}
    except Exception as e:  # noqa: BLE001 - fall through to OSM
        print(f"  census geocoder error for {q!r}: {e}")
    time.sleep(1.1)  # Nominatim usage policy: max 1 request per second
    try:
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
            {"q": q, "format": "json", "limit": 3, "countrycodes": "us"})
        for m in http_json(url):
            lat, lng = float(m["lat"]), float(m["lon"])
            if in_bbox(lat, lng):
                return {"lat": round(lat, 6), "lng": round(lng, 6), "source": "osm", "matched": m["display_name"][:120]}
    except Exception as e:  # noqa: BLE001
        print(f"  osm geocoder error for {q!r}: {e}")
    return None


# ---- service area --------------------------------------------------------------------------
def part_level(part):
    p = part.strip().lower()
    if not p or p in IGNORED_PARTS:
        return None
    if p.startswith(("national", "nationwide")):
        return "us"
    if "gulf coast" in p:
        return "greater-houston"
    if p == "texas" or p.startswith("texas "):
        return "texas"
    if p.startswith("city of houston") or p in ("houston", "greater east end"):
        return "city-houston"
    if p.startswith("harris county"):
        return "harris"
    return "greater-houston"  # Greater Houston, other counties and nearby cities


def area_for(service_area):
    # "Houston (Harris County, Fort Bend County)" -> Houston | Harris County | Fort Bend County
    text = service_area.replace("(", ",").replace(")", ",")
    parts = [p for p in re.split(r",|;|\band\b", text)]
    best, prev = None, None
    for part in parts:
        lvl = part_level(part)
        # "Greater Houston, Texas" / "Houston, TX": a bare state after a Houston place is not "statewide"
        if lvl == "texas" and part.strip().lower() == "texas" and prev and "houston" in prev.lower():
            lvl = None
        if part.strip():
            prev = part
        if lvl and (best is None or AREA_LEVEL[lvl] > AREA_LEVEL[best]):
            best = lvl
    return best or "greater-houston"


# ---- main ----------------------------------------------------------------------------------
def read_rows(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb["data"]
    rows = list(ws.iter_rows(values_only=True))
    header = [clean(h) for h in rows[0]]
    out = []
    for i, r in enumerate(rows[1:], start=2):
        rec = {h: r[j] for j, h in enumerate(header) if h}
        if not clean(rec.get("Program Name")):
            continue
        rec["_row"] = i
        out.append(rec)
    valid = {"Tab": set(), "Category": set(), "Subcategory": set()}
    vs = wb["data validation categories"]
    vrows = list(vs.iter_rows(values_only=True))
    vh = [clean(h) for h in vrows[0]]
    for r in vrows[1:]:
        for j, h in enumerate(vh):
            if h in valid and clean(r[j]):
                valid[h].add(clean(r[j]))
    return out, valid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("--retry-failed", action="store_true", help="geocode again addresses that failed before")
    ap.add_argument("--offline", action="store_true", help="never call a geocoder")
    args = ap.parse_args()

    rows, valid = read_rows(args.xlsx)
    prev = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {"locations": [], "programs": []}
    cache = json.loads(CACHE.read_text(encoding="utf8")) if CACHE.exists() else {}
    overrides = json.loads(OVERRIDES.read_text(encoding="utf8")) if OVERRIDES.exists() else {}
    prog_over = {k: v for k, v in overrides.get("programs", {}).items() if not k.startswith("_")}
    loc_over = {addr_key(k): v for k, v in overrides.get("locations", {}).items() if not k.startswith("_")}

    prev_locs = {addr_key(l["address"]): l for l in prev["locations"]}
    next_loc = max([int(l["id"][3:]) for l in prev["locations"]] + [0]) + 1
    report = {"errors": [], "geocoded": [], "failed": [], "map_no_address": [], "areas": []}

    programs = []
    for r in rows:
        where = f"row {r['_row']} ({clean(r['Program Name'])})"
        for col in ("Tab", "Category", "Subcategory"):
            if clean(r.get(col)) not in valid[col]:
                report["errors"].append(f"{where}: {col} {clean(r.get(col))!r} is not in the validation list")
        tab_name, cat_name = clean(r["Category"]), clean(r["Subcategory"])
        if tab_name not in TAB or clean(r["Tab"]) not in SCOPE:
            report["errors"].append(f"{where}: unknown Tab/Category {clean(r['Tab'])!r}/{tab_name!r}")
            continue
        name = clean(r["Program Name"])
        service_area = clean(r.get("Service Area")) or ""
        zips = sorted(set(re.findall(r"\b\d{5}\b", str(r.get("Service Area Zip Codes") or ""))))
        p = {
            "id": slug(name),
            "name": name,
            "tab": TAB[tab_name],
            "category": slug(cat_name),
            "scope": SCOPE[clean(r["Tab"])],
            "address": clean(r.get("Local Address")),
            "mailingAddress": clean(r.get("Mailing Address")),
            "area": area_for(service_area),
            "zips": zips,
            "zipsComplete": False,
            "serviceArea": service_area,
            "url": clean(r.get("URL")),
            "phone": clean(r.get("Phone")),
            "email": clean(r.get("Email")),
            "multipleLocations": False,
            "locationId": None,
        }
        for col, key in FLAGS.items():
            p[key] = to_bool(r.get(col), f"{where} {col}")
        o = prog_over.pop(p["id"], {})
        p.update({k: v for k, v in o.items() if not k.startswith("_")})
        if service_area and service_area.lower() not in ("national", "texas", "greater houston", "harris county", "city of houston"):
            report["areas"].append(f"{name}: {service_area!r} -> {p['area']}")
        programs.append(p)
    for pid in prog_over:
        report["errors"].append(f"overrides.json: no program with id {pid!r}")

    # Locations
    locations, by_key = [], {}
    for p in programs:
        if p["scope"] != "site":
            continue
        if not p["address"]:
            report["map_no_address"].append(p["name"])
            p["scope"] = "regional"
            continue
        key = addr_key(p["address"])
        if key in by_key:
            p["locationId"] = by_key[key]["id"]
            continue
        old = prev_locs.get(key)
        loc = {"id": old["id"] if old else f"loc{next_loc}", "address": p["address"]}
        if not old:
            next_loc += 1
        src = loc_over.get(key)
        if src and src.get("lat") is not None:
            loc.update(lat=src["lat"], lng=src["lng"], geocodeNote=src.get("note", "manual (overrides.json)"))
        elif old and old.get("lat") is not None:
            loc.update(lat=old["lat"], lng=old["lng"])
            for k in ("geocodeNote", "needsReview"):
                if k in old:
                    loc[k] = old[k]
        else:
            hit = cache.get(key)
            if (key not in cache or (hit is None and args.retry_failed)) and not args.offline:
                print(f"geocoding {p['address']!r} ...")
                hit = geocode(p["address"])
                cache[key] = hit
                time.sleep(1.1)
            if hit:
                loc.update(lat=hit["lat"], lng=hit["lng"], geocodeNote=f"{hit['source']}: {hit['matched']}")
                report["geocoded"].append(f"{p['address']}  ->  {hit['source']}: {hit['matched']}")
                if not re.match(r"\d", hit["matched"]):  # matched the street, not the building
                    loc["needsReview"] = True
            else:
                loc.update(lat=None, lng=None, needsReview=True)
                report["failed"].append(p["address"])
        if src and src.get("confirmed"):
            loc.pop("needsReview", None)
        by_key[key] = loc
        locations.append(loc)
        p["locationId"] = loc["id"]

    if report["errors"]:
        print("\nERRORS (nothing written):")
        for e in report["errors"]:
            print("  -", e)
        sys.exit(1)

    out = {"source": Path(args.xlsx).name, "locations": locations, "programs": programs}
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    CACHE.write_text(json.dumps(dict(sorted(cache.items())), indent=2, ensure_ascii=False) + "\n", encoding="utf8")

    # ---- report ----
    from collections import Counter
    prev_ids = {p["id"] for p in prev["programs"]}
    ids = {p["id"] for p in programs}
    print(f"\nWrote {OUT.relative_to(ROOT)}: {len(programs)} programs, {len(locations)} locations")
    print("  scope:", dict(Counter(p["scope"] for p in programs)))
    print("  tab:  ", dict(Counter(p["tab"] for p in programs)))
    print("  area: ", dict(Counter(p["area"] for p in programs)))
    print("  removed vs previous:", sorted(prev_ids - ids) or "none")
    print("  added vs previous:  ", sorted(ids - prev_ids) or "none")
    sections = [
        ("New pins from the geocoder (check these)", report["geocoded"]),
        ("Could NOT geocode (needsReview, not on the map)", report["failed"]),
        ("Tab=Map without Local Address (listed as Houston-wide)", report["map_no_address"]),
        ("Still flagged needsReview", [l["address"] for l in locations if l.get("needsReview")]),
        ("Non-standard Service Area -> ZIP-search area", report["areas"]),
    ]
    for title, items in sections:
        print(f"\n{title}: {len(items)}")
        for it in items:
            print("  -", it)


if __name__ == "__main__":
    main()
