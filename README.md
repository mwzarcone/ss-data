# Pennsylvania Social Security by county

An interactive map and data story of Social Security (OASDI) beneficiaries in Pennsylvania's 67 counties, December 2015–2025, with a ZIP-code drill-down for every county (2015–2024).

**Live site:** https://mwzarcone.github.io/ss-data/

## What's on the page

- **Choropleth map** of all 67 counties. Tick benefit types (Retirement, Survivors, Disability, Aged 65 or older), switch between beneficiaries, monthly benefits and average benefit, and view % change since 2015, change since 2015, % change from the prior year, or the total. Press Play to animate year by year.
- **Guided tour** of six chapters: the overview, where retirees grew, the 2024–25 surge, disability's retreat, the benefit gap between counties, and growth in real (COLA-adjusted) dollars.
- **ZIP-code drill-down:** click a county to zoom into its ZIP codes, with the same controls, ranking, detail panel and timeline.
- **Statewide charts:** each benefit type indexed to 2015, and the net change each year by type.
- **Women 65+:** women's average benefit as a share of men's, for every county.
- **Sortable table** of every county, or of every ZIP code in the county you're zoomed into.

## Project layout

```
docs/                          The site (GitHub Pages serves this folder)
  index.html                   Page, styles and script (D3 and TopoJSON from cdnjs)
  data/oasdi-pa-counties.json  County data, built from data-files/OASDI-Beneficiaries
  data/pa-counties.topo.json   County boundaries
  data/zips/<FIPS>.json        One file per county: ZIP boundaries and ZIP data
data-files/
  OASDI-Beneficiaries/         SSA "OASDI Beneficiaries by State and County" workbooks (Tables 4 and 5)
  OASDI-ZIP/                   SSA "OASDI Beneficiaries by State and ZIP Code" workbooks
scripts/                       Python build scripts (below)
```

## Adding a new year

1. Save SSA's new Pennsylvania workbooks as
   `data-files/OASDI-Beneficiaries/OASDI Beneficiaries by State and County, YYYY, Pennsylvania.xlsx` and
   `data-files/OASDI-ZIP/OASDI Beneficiaries by State and ZIP, YYYY, Pennsylvania.xlsx`.
2. Add that year's COLA to the `COLA` table near the top of the script in `docs/index.html`
   (from https://www.ssa.gov/oact/cola/colaseries.html).
3. Rebuild the data (needs Python with `openpyxl`, and Node for the ZIP shapes):

```
pip install openpyxl
python scripts/build_oasdi_data.py data-files/OASDI-Beneficiaries docs/data/oasdi-pa-counties.json
python scripts/build_oasdi_zip_data.py data-files/OASDI-ZIP census/zips.json
python scripts/build_zip_geo.py census/cb_2020_us_zcta520_500k.shp census/tab20_zcta520_county20_natl.txt census/zips.json docs/data/zips
```

The Census files for the last step are listed at the top of `scripts/build_zip_geo.py`; download them into a
`census/` folder (it is git-ignored). The county boundary file only needs rebuilding if boundaries change
(`scripts/build_pa_topojson.py`, from `us-atlas` `counties-10m.json`).

The headline figures, tour text and charts are calculated from the data, so they update with it.

## Previewing locally

The page loads its data with `fetch`, so open it through a web server rather than from disk:

```
python -m http.server 8765 --directory docs
```

then visit http://localhost:8765.

## Sources and notes

- Social Security Administration, [OASDI Beneficiaries by State and County](https://www.ssa.gov/policy/docs/statcomps/oasdi_sc/) and [by State and ZIP Code](https://www.ssa.gov/policy/docs/statcomps/oasdi_zip/), December of each year.
- SSA [cost-of-living adjustments](https://www.ssa.gov/oact/cola/colaseries.html) for the real-dollars view.
- U.S. Census Bureau county boundaries (via [us-atlas](https://github.com/topojson/us-atlas)), 2020 ZIP Code Tabulation Areas, and the 2020 ZCTA-to-county relationship file.
- SSA rounds county and ZIP counts to the nearest 5. ZIP tables count primary beneficiaries by type and publish dollars only for all beneficiaries, retired workers and widow(er)s. ZIP areas don't follow county lines, so ZIP totals won't match county totals exactly. The page's notes section explains each of these.
