# [PROOF OF CONCEPT] Houston Maternal Health Resource Map

React + MapLibre map of the Community Resource Directory, built to embed in
maternal-health-resources-hou.com.

## Run locally

```bash
npm install
npm run dev
```

## Data

### Updating the data from the spreadsheet

`public/data/programs.json` is **generated** from `MaternalHealthResourceMap_Data.xlsx` (repo root). Don't edit it by
hand. Change the spreadsheet (or `scripts/overrides.json`) and rebuild. From the repo root:

```bash
pip install -r scripts/requirements.txt   # once (openpyxl)
python scripts/build_data.py MaternalHealthResourceMap_Data.xlsx
```

The script validates Tab / Category / Subcategory against the sheet "data validation categories", reuses the
coordinates already in `programs.json`, geocodes only new addresses (US Census geocoder, OpenStreetMap fallback,
cached in `scripts/geocode_cache.json`), and prints a report. **Read the report**: it lists new pins to check, addresses
that could not be placed, and how free-text Service Areas were mapped. Options: `--offline` (no geocoding calls),
`--retry-failed` (geocode failed addresses again).

`scripts/overrides.json` holds fixes the spreadsheet doesn't carry: corrected addresses, hand-placed pins
(`lat`/`lng` keyed by address), `confirmed: true` to clear a review flag, `multipleLocations`, and `zipsComplete`.

### Spreadsheet → map
- **Tab**: `Map` → pin on the map (`scope: site`), `Houston-wide` → `regional` list, `Online & Phone` → `everywhere` list.
  A Map row without a Local Address, or whose address can't be geocoded, is listed as Houston-wide.
- **Category** → filter chips / pin colors. **Subcategory** → label on each card.
- **Service Area** → `area` (`city-houston | harris | greater-houston | texas | us`), the widest region named; used for ZIP search.
- **Service Area Zip Codes** → `zips`; with `zipsComplete: true` (set in overrides) the program serves only those ZIPs.
- **Urgent Resources, Pregnant-only, Veterans-only, Religious Affiliated, Free Resources = FALSE** → the "Show only"
  filters and the pills on each card (Urgent help, Pregnant people only, Veterans only, Faith-based, Fees may apply).
- **Mailing Address** is shown only when there's no Local Address. It's never pinned.
- Locations with `needsReview: true` were matched only approximately or not at all. Confirm them and add a pin or
  `confirmed: true` in `scripts/overrides.json`.
- `public/data/zips.geojson` — 2020 Census ZCTAs for the 9-county Houston metro, with county and centroid.

## Deploy to S3

```bash
npm run build
aws s3 sync dist/ s3://YOUR-BUCKET/map/ --delete
```

Serve the bucket through CloudFront (HTTPS is required for embedding in an HTTPS site).
After editing `programs.json`, clear the CDN cache so visitors see the update:

```bash
aws cloudfront create-invalidation --distribution-id YOUR-DIST-ID --paths "/map/*"
```

## Embed

**Canva website (current host):** Canva does not accept pasted HTML. Its Embed element only renders
URLs its embed service (Iframely) recognizes, so try pasting the CloudFront URL into Canva's Embed app;
if it shows a link card instead of the live map, add a button ("Open the resource map" /
"Abrir el mapa de recursos") that links to the URL instead.

**Any HTML site (WordPress, Squarespace code block, etc.):**

```html
<iframe src="https://YOUR-CLOUDFRONT-DOMAIN/map/index.html?lang=en"
        title="Maternal health resource map"
        style="width:100%;height:720px;border:0" loading="lazy"></iframe>
```

Use `?lang=es` for the Spanish page.
