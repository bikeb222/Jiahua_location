# Jiahua Location

A Windows desktop utility for updating product front locations in the OMS database.

The app is designed for warehouse/front-location workflows where users scan one or more products, then scan or select a target location such as `A-06`. The application updates the product's front location field and keeps the previous location visible so the last update batch can be restored once if a mistake is made.

## Features

- Scan products by item number, primary UPC, or alternate UPC.
- Barcode lookup supports common scanner formats, including leading zeroes and check digits.
- Supports scanner suffixes using either `Enter` or `Tab`.
- Scan multiple products, then scan one location barcode to update all listed products.
- Manual location selection using two dropdowns: letter prefix first, then the full location.
- Updates the front location field, not the warehouse field.
- Shows each product's current location and previous location.
- Highlights updated current-location cells in light beige.
- One-time restore for the most recent update batch.
- Refresh button clears all scanned records for a new workflow.
- Fixed-size UI using about two thirds of the screen, with controls scaled to the display resolution.
- Can be packaged as a single 32-bit Windows `.exe`.

## Main Files

- `change_location.py` - Main PyQt5 desktop application.
- `location_barcode_map.json` - Location barcode mapping used by the app.
- `ChangeLocation.spec` - PyInstaller build specification.
- `dist/ChangeLocation.exe` - Local build output, ignored by git.

## Database Requirements

The app connects through an ODBC DSN:

```text
DSN=test
```

The database must be reachable from the Windows machine running the app. Product lookup checks item number and barcode fields, including alternate UPC records. Location updates are applied to the product's front/current location field.

## Scanner Workflow

1. Click the `Scan / Item #` field.
2. Scan one or more products.
3. Each successful scan adds or updates a row in the table.
4. Scan a location barcode, or choose a location from the dropdowns and click `Update Location`.
5. All listed products are updated to the selected location.
6. If the update was wrong, click `Restore` once to restore that last batch to each product's previous location.
7. Click `Refresh` to clear the table and start again.

## Manual Workflow

1. Select the location letter, for example `A`.
2. Select the full location, for example `A-06`.
3. Scan or keep the products listed in the table.
4. Click `Update Location`.

## Barcode Lookup Behavior

When a barcode or item number is scanned, the app normalizes the input and tries multiple variants:

- Original value.
- Value with spaces removed.
- Numeric value without leading zeroes.
- Numeric value without the final check digit.
- Numeric value without both leading zeroes and final check digit.
- Additional common UPC variants when the value starts with `0` or is longer than 12 digits.

These candidates are matched against:

- Product item number.
- Product primary UPC.
- Alternate UPC records.

## Development Setup

Install dependencies in a 32-bit Python environment:

```powershell
py -3.13-32 -m pip install PyQt5 pyodbc pyinstaller
```

Run the app from source:

```powershell
py -3.13-32 change_location.py
```

## Build

Build a single 32-bit Windows executable:

```powershell
py -3.13-32 -m PyInstaller --noconfirm --clean --onefile --windowed --name ChangeLocation --add-data "location_barcode_map.json;." change_location.py
```

The executable will be created at:

```text
dist/ChangeLocation.exe
```

## Notes

- Keep `location_barcode_map.json` beside the source file when running from Python.
- The PyInstaller command bundles `location_barcode_map.json` into the `.exe`.
- Make sure the target computer has the correct 32-bit ODBC driver and DSN configured.
