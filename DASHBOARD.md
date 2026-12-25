# Alberta Production | Dashboard handoff

## Offline preview on macOS

Download and double-click the ZIP in Finder. Open alberta → dashboard → Alberta-Production.html in Safari or Chrome. If Finder displays text, Control-click the HTML file and choose Open With → Google Chrome. The single HTML file also works separately. Data is embedded. No server, sign-in or Terminal command is needed.

On Executive overview, select a chart point to change month. Scroll the operator list to see ARC highlighted. Operations starts with operator 0G30. The monthly selector changes the cards and rate review. The bridge is always the two full years ending October 2026 and always ARC. Data quality shows disclosure and exception counts for the selected product. CSV downloads provide the current operator list, filtered rate review or full product-level quality history, respectively. An empty review disables export.

Overview.png, Operations.png and Quality.png are Chromium captures of this HTML preview. They are not Power BI screenshots. This is a private snapshot with public-source data. No hosting or access permissions were configured.

## Power BI Desktop on Windows

The separate editable project uses PBIP, PBIR and a TMSL model. Use an existing Windows computer with current Power BI Desktop, for example a campus machine if available. That avoids buying a virtual machine for this step. A Mac alone can run the HTML preview. No Power BI service upload is required.

1. On Windows, download the ZIP. Right-click it → Extract All. Choose a short local folder such as C:\Energy. Keep both sibling folders inside PowerBI together.
2. Open Microsoft Store, search for Power BI Desktop by Microsoft, and select Install or Update if needed. Open Desktop. If project features are listed under File → Options and settings → Options → Preview features, enable Power BI Project (.pbip) and enhanced report format (PBIR), then restart.
3. In File Explorer, open the extracted PowerBI folder. Double-click Alberta.pbip. Alternatively open Alberta.Report → definition.pbir with Desktop. Keep the report and semantic model in their original relative locations.
4. Select Home → Refresh. Wait for the embedded Power Query imports to load. The project carries its input data and does not require a DuckDB driver or a path to the CSVs. The first open can show empty visuals before refresh.
5. On Executive overview select GAS and 2026-10. Check 12,276,687.1 thousand m³, 134,789 active identifiers, 4.19% growth and ARC in sixth place. Cards may abbreviate values. Select OIL for 13,612,157.9 m³ and 42,955 active identifiers.
6. For GAS and 2026-10 check Operational performance for 194 decrease flags and 383 increase flags across all operators. On Data quality confirm 134,816 records, 448 masked hours and 57,343 blanks. Switch the month and confirm the selected-month cards change while full-history lines and the annual ARC comparison retain their time windows.
7. Check all three pages for errors, sort order, labels and clipping. Save a local copy with File → Save As and choose Power BI Desktop (.pbix) if available. Do not publish. Keep the original project folder. Capture Windows screenshots only after these checks.

## Implementation and test limits

The HTML and Power BI versions share seven SQL extracts and differ in layout and interactions. The native report uses independent period and product selectors with DAX defaults of October 2026 and GAS. Select a single item per slicer. Full-period trends and the annual bridge ignore month selection. Native operations cards cover the selected product across the dataset. The table shows flagged observations with operator codes. The HTML version additionally offers a monthly operator selector and CSV exports. Neither report loads all well records into the review table. Full detail is available in the well_performance SQL view.

The project contains 30 visual definitions and 27 measures. All 39 project and report JSON files with Microsoft schema references passed structural checks. The model.bim file is separate. Compressed Power Query inputs were decoded and compared with the seven SQL extracts. Power BI Desktop has not executed the model, measures or visuals. Native refresh, display, filter behavior and PBIX export require the Windows check above.

## Rebuild from the repository

After regenerating the SQL extracts, run the following from the alberta folder. Back up any edits to PowerBI before rebuilding. Rebuilding replaces generated files. For a new reporting window, revise the hard-coded period and comparison text as well as the SQL cutoff.

```sh
python dashboard/build.py
python dashboard/powerbi.py
python dashboard/verify_snapshot.py
```

Optional browser checks and screenshot capture require Playwright and Chromium.

```sh
python -m pip install playwright
python -m playwright install chromium
python dashboard/test.py
```

References include [Microsoft Desktop requirements](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop), [Power BI projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview), [semantic model files](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset).

## Static preview

The docs folder is ready for a static server. Its index.html opens directly in a browser and links to the adjacent two-page PDF. It exposes the same review rows and CSV downloads as the local HTML. To regenerate after building the offline dashboard, run `python dashboard/prepare_site.py`. Refresh the dated executive PDF before using a new data window. This script never publishes anything.
