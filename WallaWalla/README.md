# TerraOps / Regional field atlas
Walla Walla County, Washington · Washington State Department of Agriculture, 2025 Crop Distribution

## Start
Open WallaWalla.html directly in a desktop browser. No server or API keys are needed. Try Wine grapes → Irrigation tab → Drip. Select a field to inspect the source and survey date. Reset restores all 8,785 records. The colors help locate groups. Use the filters and details to distinguish similar colors. Export CSV downloads the filtered attributes.

For a local check in PyCharm, place this WallaWalla folder directly alongside app.py inside the TerraOps project. From that project root, with the existing virtual environment active:

    python WallaWalla/check_fields.py

This only reads the new Parquet file. It does not connect the map to the main app or change existing tests, portfolio, ledger or investor documents. The original TerraOps demo and its mismatch fixture are still synthetic. This atlas is a separate regional reference. Keep it isolated from fund metrics even if adding it to the navigation later.

## Reproduce
Open 01_WSDA_Walla_Walla.ipynb in Google Colab on CPU, run all cells, and choose 2025WSDACropDistribution-gdb.zip (the original state archive) at the upload prompt. The Colab upload/download steps are optional for viewing the attached results. The notebook checks the input hash, validates a one-to-one ID join, repairs invalid geometry and writes the seven files inside wsda_walla_walla. Existing outputs are included. To rebuild the map after regeneration, place wsda_walla_walla next to build_map.py and run python build_map.py in a separate Python environment with geopandas, shapely and pyarrow installed. The bundled fonts are licensed under the adjacent SIL OFLs.

## Read the numbers
- Each of the two WSDA layers has 222,520 rows statewide. The two sets of rows describe the same inventory. They must not be added together. The county join was checked across all 12 overlapping attributes.
- There are 8,785 matching records in the County attribute filter, not 8,785 farms. Survey dates range from 2002 to 2025. Only 3,026 records have last survey year 2025. The inventory includes developed, conservation and fallow categories. Acreage sums source ExactAcres rather than dissolved county area.
- Full-resolution repaired geometry is in fields.geoparquet (EPSG:2856). There were 111 invalid source geometries. The display GeoJSON (WGS84) is simplified and has three additional post-reprojection repairs. The canvas uses projected outlines simplified at 8 m and rounded to metres. Do not measure area from either display format.
- 385 records have the Grape, Wine classification. Of these, 378 are Drip, 2 are Drip/Sprinkler, 4 are Sprinkler, and 1 is Micro-Sprinkler. The map filters use exact labels. Irrigation labels describe methods, not metered use. Missing cover-crop data does not mean no cover crop.
- No ownership, organic certification, fund allocation or financial performance is assigned to these fields. This is an independent analysis and has no affiliation with Farmland LP or WSDA.

## Source
Washington State Department of Agriculture, Agricultural Land Use, WSDACrop_2025 and WSDACrop. Original archive provided by the user. Source page: https://agr.wa.gov/departments/land-and-water/natural-resources/agricultural-land-use
Keep attribution and review source redistribution terms before any public posting. Source hash and checks are in wsda_walla_walla/provenance.json.

Public release note: the full-resolution fields.geoparquet is not included in this smaller package. The bundled display GeoJSON, inventory Parquet and HTML are sufficient for all runtime features and checks. Re-run the notebook from the original WSDA archive to recreate the full-resolution data. Source data are not covered by a project code license.
