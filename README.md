# [PROOF OF CONCEPT] Houston Maternal Health Resources

Map-centric dashboard of maternal health resources in Houston / Harris County, built for
[maternal-health-resources-hou.com](https://maternal-health-resources-hou.com/) (Kinder Institute for Urban Research, Rice University).

- [`dashboard/`](dashboard/) — React + MapLibre app (see its README to run, deploy to S3 and embed)
- [`LOCATION_REVIEW.md`](LOCATION_REVIEW.md) — addresses checked by hand and still awaiting researcher review
- `MaternalHealthResourceMap_Data.xlsx` — source spreadsheet; `python scripts/build_data.py MaternalHealthResourceMap_Data.xlsx` regenerates the map data (see the dashboard README)
- [`scripts/`](scripts/) — data conversion script, geocode cache and manual overrides
- [`DATA_UPDATE_REVIEW.md`](DATA_UPDATE_REVIEW.md) — what changed between the September directory and the current spreadsheet
