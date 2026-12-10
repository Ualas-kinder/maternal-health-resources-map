# Data Update Review: September directory → new map data sheet

**Compared:** 2026-12-10
**Old:** `Community_Resource_Directory_September_Update.xlsx` (sheet "All Programs 9.2", 113 rows). This is what `dashboard/public/data/programs.json` was built from.
**New:** `MaternalHealthResourceMap_Data.xlsx` (sheet "data", 112 rows, plus a "data validation categories" sheet)

## Status: applied to the dashboard (branch `data/new-spreadsheet`)

`dashboard/public/data/programs.json` is now generated from the new spreadsheet by `scripts/build_data.py`.
**Decisions:** follow the new sheet as-is (addresses, single phone numbers, placements), except HCPH → **1111** Fannin St
(typo). The five flags became "Show only" filters plus pills on each card.

Result: 112 programs, 68 on the map / 4 Houston-wide / 40 online & phone, 21 new pins geocoded.

**Still open for the data team:**
| Item | What the map shows now |
|---|---|
| Brighter Bites: 1512 Pennsylvania Ave, 77023 doesn't geocode (also not found in October) | Listed as Houston-wide, no pin (`needsReview`) |
| Target Hunger: 2814 Emile St matched only the street (and the October review verified 1260 Shotwell St) | Pin on Emile St, approximate (`needsReview`) |
| UH Health Family Care Center: 4349 MLK Jr Blvd matched only the street | Pin on MLK Blvd, approximate (`needsReview`) |
| Urban Harvest: Tab = Map, no Local Address | Listed as Houston-wide |
| Mi Familia en Acción: "13831 US 290 Frontage Rd" isn't known to geocoders | Pinned as 13831 Northwest Fwy (same road) via `scripts/overrides.json` |
| Dropped hotline numbers (HAWC, DV text line, MHA crisis line) | Not shown (sheet followed) |
| Avenue 360 / Waller Pregnancy Center lost their ZIP lists | Show for any ZIP in their service area |
| HCPH: spreadsheet still says 111 Fannin St | Fixed by override; please correct the sheet too |

Confirm or fix these in the spreadsheet (or `scripts/overrides.json`), then re-run the script.

## Summary

| | Count |
|---|---|
| Programs in both files | 112 |
| Removed in the new file | 1 (**Findhelp.org**) |
| Added in the new file | 0 |
| Programs whose public address changed | 28 (on the map) |
| Programs that are now "online/phone" and lost their placeholder address text | ~45 |
| Programs whose map/list placement (Tab) differs from the dashboard | 8 |
| Programs whose service area no longer matches the dashboard's ZIP-search area | 33 |
| New yes/no flag columns | 5 |

The biggest change is the **structure** of the spreadsheet. Programs were not added; each column now holds one clean value instead of free-text notes.

---

## 1. Structural changes (columns)

| Old column | New column | What changed |
|---|---|---|
| Website Tab | **Category** | Renamed values: "Community and Educational Resources" → "Community & Education", "Legal Services and Policies" → "Legal Services". The others are unchanged. |
| Category / Section | **Subcategory** | Wording only: "and" → "&" (e.g. "Nutrition and Food Access" → "Nutritional & Food Access"). Two renamed with commas: "Benefits, Insurance, Financial Assistance" and "Counseling, Support Groups, Community Programs". The values are now limited to a fixed list on the "data validation categories" sheet (23 subcategories). |
| *(new)* | **Tab**: `Map` / `Houston-wide` / `Online & Phone` | This is the dashboard's own split (`scope`: site / regional / everywhere). It was inferred when the dashboard was built and is now set explicitly by the team. |
| (unnamed URL column) | **URL** | Header added. No URL changed. |
| Addresses | **Local Address** + **Mailing Address** | Placeholder text ("Online Resource", "National Hotline…", "(Multiple Clinic Locations)") is removed. Only real street addresses remain. P.O. boxes moved to Mailing Address (Shades of Blue, AADA). |
| Zip Codes Served | **Service Area Zip Codes** | Now **only** explicit ZIP lists (13 programs). Descriptions like "All Harris County ZIP Codes" were removed. |
| Service Area (as described) + Counties Served | **Service Area** | Merged into one standardized value, mostly from: National, Texas, Greater Houston, Harris County, City of Houston. A few combine two values (e.g. "Greater Houston, Beaumont"). "Counties Served" is gone. |
| Phone | Phone | Now **one number only** (see §4). |
| Email | Email | Unchanged. |
| *(new)* | **Religious Affiliated**, **Free Resources**, **Urgent Resources**, **Veterans-only**, **Pregnant-only** | New TRUE/FALSE flags (see §6). The dashboard does not use any of these yet. |

---

## 2. Removed program

- **Findhelp.org** (old tab "Find Help by Zip Code", category "Zip Code Lookup Tool"). It is still in `programs.json` with no URL.

## 3. Address changes for programs on the map (Tab = Map)

Compared with the pin the dashboard shows **today**:

| Program | Dashboard pin now | New spreadsheet address |
|---|---|---|
| DTC Family First | 6600 Harwin Dr, 77036 | 17000 El Camino Real #201b, 77058 |
| Mi Familia en Acción | 3727 Greenbriar Dr, 77098 | 13831 US 290 Frontage Rd, Ste 325, 77040 |
| The Women's Resource Center | 730 N Post Oak Rd, 77024 | 13100 Northwest Fwy, Ste 130, 77040 |
| Black Heart Association: H.I.P.S. | 11811 North Fwy, 77060 | 4900 Providence St, 77020 |
| HCPH: Black Maternal Health, Healthy Start, Maternal & Child Health, Maternal Mental Health (4 programs) | 2223 West Loop South, 77027 | **111 Fannin St**, 77002 ⚠️ |
| Gabriel Project | 6800 Buffalo Speedway, 77025 | 2403 Holcombe Blvd, 77021 |
| Medicaid & CHIP Assistance (Civic Heart) | 3300 Lyons Ave, 77020 | 410 Pierce St, Ste 300 ⚠️ *no ZIP* |
| FIEL Houston | 6610 Harwin Dr, 77036 | 4635 Southwest Fwy #220, 77027 |
| Interfaith Ministries Refugee Services | 3300 Main St | 3303 Main St |
| KIND | 1900 St James Pl, 77056 | 1000 Main St T100, 77002 |
| Houston Volunteer Lawyers | 1111 Bagby St | 1000 Louisiana St, Ste 3600 |
| Office of Human Trafficking | 900 Bagby St | 901 Bagby St |
| Houston Area Women's Center | 1010 Waugh Dr, 77019 | 3077 El Camino St, 77054 |
| NAMI Greater Houston | 3630 W Dallas St, 77019 | 9401 Southwest Fwy, Ste 1234, 77074 |
| Ibn Sina (both programs) | 11202 S Wilcrest Dr | 11226 S Wilcrest Dr |
| Fuller Life Family Therapy | 10101 Fondren Rd, 77096 | 10333 Harwin Dr, Ste 375D, 77036 |
| The Hackett Center | 2800 Post Oak Blvd, 77056 | 6901 Bertner Ave, 77030 |
| Waller Pregnancy Center | 1201 13th St, Hempstead 77445 | 3108 Washington St, Waller 77484 |
| Kids' Meals | 3300 E T C Jester Blvd, 77018 | 8790 Hammerly Blvd, 77080 |
| UH Health Family Care Center | 4849 Calhoun Rd | 4349 Martin Luther King Jr Blvd, Ste 1001E |
| Harris County RIDES | 1001 Preston St, 77002 | 8410 Lantern Point Dr, 77054 |
| Meadows Institute / Brain Builders | 2800 Post Oak Blvd, Ste 4100 | Same building, Ste 310 (no pin move) |
| AADA | P.O. Box (not on map) | 6220 Westpark Dr Unit 104, 77057 (Tab is Houston-wide, so the address shows on the card without a pin) |

Each new address needs to be **re-geocoded** (new lat/lng) before the pin moves.

### Conflicts with `LOCATION_REVIEW.md` (October corrections)

| Program | Review result | New spreadsheet | Action |
|---|---|---|---|
| Bo's Place | 10050 Buffalo Speedway | ✅ adopted | — |
| JFAI | 2220 Broadway St | ✅ adopted | — |
| An-Nisa Hope Center | 7100 Regency Square Blvd #290 | ✅ adopted | Can clear `needsReview` if the team confirmed it |
| **Target Hunger** | Verified **1260 Shotwell St, 77020** | Still **2814 Emile St, 77026** | ❓ Spreadsheet not updated, or the team disagrees? |
| **Brighter Bites** | 1512 Pennsylvania Ave not found; moved off the map | Tab = **Map**, 1512 Pennsylvania Ave | ❓ Confirm the address exists, or keep it list-only |
| **HCPH (4 programs)** | Main office found at **1111** Fannin St | **111** Fannin St | ✅ Decided 2026-12-10: typo — use **1111 Fannin St, Houston, TX 77002** (fix in spreadsheet too) |

### Other data issues found

- **Urban Harvest** is Tab = Map but has **no Local Address** (old: 2752 Buffalo Speedway). It can't be pinned as-is.
- **Healing Hearts**, **Dawn's Arrival**, **The ALLICE Collective**, **Here for You Doulas**, **StandUp For Kids**: address text removed. That's fine because they aren't on the map.
- **Medicaid & CHIP (Civic Heart)**: the new address has no ZIP code.

## 4. Phone numbers simplified (14 programs)

Each now keeps only the first number. Secondary numbers and notes were dropped:

| Program | Dropped |
|---|---|
| Houston Area Women's Center | DV hotline 713-528-2121, sexual assault hotline 713-528-7273 |
| National Domestic Violence Hotline | "text START to 88788" |
| Mental Health America (Greater Houston) | 24-hr crisis line 800-273-TALK |
| DTC Family First | 832-873-7204 |
| HILSC | "(833-HOU-IMMI)" vanity spelling |
| Ibn Sina Mental Health | 281-977-7462 (general medical) |
| Ibn Sina Avicenna Clinicas | 281-977-7470 (behavioral health) |
| Cenikor | "(24/7 Helpline)" label |
| upLIFT (Texas Children's) | 832-824-9322 |
| HHD Nurse Family Partnership | 832-393-4112 (Northside/Acres Homes) |
| Nonemergency Medical Transportation | "(877-MED-TRIP)" |
| Rodie Transportation | 832-393-5500 |

⚠️ **Worth a second look:** the HAWC hotlines and the domestic violence text line are urgent-help contacts. Was dropping them intended?

## 5. Placement changes (new Tab vs. what the dashboard shows now)

| Program | Dashboard now | New Tab |
|---|---|---|
| Dawn's Arrival Pregnancy Support | Houston-wide | Online & Phone |
| StandUp For Kids | Houston-wide | Online & Phone |
| The ALLICE Collective | Houston-wide | Online & Phone |
| Here for You Doulas | Houston-wide | Online & Phone |
| Ryde Houston | Houston-wide | Online & Phone |
| HILSC | Online & Phone | Houston-wide |
| Shades of Blue | Online & Phone | Houston-wide |
| Brighter Bites | Houston-wide | **Map** (see conflict above) |

Ryde Houston now says "Online & Phone" while its Service Area says "City of Houston". It's an on-demand shuttle, so Houston-wide may fit better.

## 6. New flag columns

| Flag | TRUE count | Programs |
|---|---|---|
| Free Resources | 107 / 112 | **Not free:** Harris County RIDES, Harris Health Same Day Clinics, UH Health Family Care Center, Medicare Care Compare, Here for You Doulas |
| Urgent Resources | 43 | Hotlines, crisis lines, food banks, DV services, same-day clinics, etc. |
| Religious Affiliated | 10 | Fuller Life, Waller Pregnancy Center, NAM (2), MAM, St. Austin Center (2), Catholic Charities, Interfaith Ministries, Gabriel Project |
| Pregnant-only | 4 | Gabriel Project, HHD Nurse Family Partnership, Shades of Blue, ADA Gestational Diabetes |
| Veterans-only | 1 | NAM: Veterans Assistance Program |

These suggest **new dashboard filters or badges** (e.g. "Free", "Urgent help", "For pregnant people", "Veterans only", "Faith-based").

## 7. Service area / ZIP search changes

The dashboard's ZIP search uses each program's `area` (`us`, `texas`, `greater-houston`, `harris`, `city-houston`) and its `zips` list. The new standardized Service Area disagrees with the current `area` for **33 programs**. Examples:

- Wider than before: AVDA, KIND, Tahirih, Black Heart Assoc. → **National**; Houston Food Bank (both), Santa Maria Hostel, Catholic Charities sessions, Texas Children's Health Plan → **Texas**; Lone Star Legal Aid → Texas + SW Arkansas; Mi Familia en Acción → National (8 States); Lantern → National
- Narrower than before: Family Scholar House (us → Greater Houston), Shades of Blue (us → City of Houston), Request for GA-46 Cards (us → Texas), StandUp For Kids → Harris County, Target Hunger / Council on Recovery / Ryde → City of Houston
- Harris → Greater Houston: HAWC, NAMI, Project Access, L.I.F.E., Kids' Meals, South Texas College of Law clinic, Legacy (+ Beaumont)
- Rodie Transportation: city-houston → Harris County

**Explicit ZIP lists:** 13 programs keep a ZIP list. Two programs that the dashboard currently limits to a ZIP list **lost it**:
- **Avenue 360** (was 77002, 77004, 77009, 77020, 77021, 77036, 77091 → now "Greater Houston")
- **Waller Pregnancy Center** (was 77484, 77447, 77488, 77355, 77429 → now a list of places)

Several ZIP lists that were described as partial ("including…") now look complete (Healthy Start, Kids' Meals, Northwest Assistance Ministries). Decide whether those programs should serve **only** the listed ZIPs.

## 8. What the dashboard update would involve

**Data (`programs.json`)**
1. Write a small conversion script from the new sheet, replacing the one-time manual conversion so future updates are repeatable. Map Tab → `scope`, Category → `tab`, Subcategory → `category`, Service Area → `area`.
2. Re-geocode the ~28 new addresses and carry over the October manual pins where the sheet agrees.
3. Remove Findhelp.org.

**Dashboard code**
1. Rename the category labels to the new wording (`i18n.js`, EN + ES).
2. Add filters/badges for the 5 new flags (with Spanish translations).
3. Show the mailing address where there's no local address (optional).
4. Possibly show the Service Area text as-is on cards instead of the generic area label.

**Questions for the data team before updating**
1. Target Hunger: 2814 Emile St or 1260 Shotwell St?
2. Brighter Bites: is 1512 Pennsylvania Ave a real public site?
3. ~~HCPH: 111 or 1111 Fannin St?~~ Resolved: 1111 Fannin St.
4. Urban Harvest: what address (it's set to Map)?
5. Were the dropped hotline numbers (HAWC, DV text line, MHA crisis line) intentional?
6. Avenue 360 / Waller Pregnancy Center: should they still be limited to specific ZIPs?
