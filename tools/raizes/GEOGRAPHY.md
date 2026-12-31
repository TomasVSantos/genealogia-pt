Municipal outlines derived from [geoBoundaries gbOpen PRT ADM2](https://www.geoboundaries.org/api/current/gbOpen/PRT/ADM2/),
PRT-ADM2-2272694, 2020, CC0 1.0.
[Source GeoJSON](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/PRT/ADM2/geoBoundaries-PRT-ADM2.geojson).

Each row stores shapeName, a Shapely representative point and polygon exterior rings without
the repeated closing point. Project each coordinate to round((longitude + 32) * 750),
round((43 - latitude) * 1000). Points label municipalities, never individual addresses.

World overview from [Natural Earth 1:110m Admin 0 Countries](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-countries/),
public domain. Rows contain NAME_PT, NAME_EN, LABEL_X/Y and exterior paths simplified with
Shapely at 0.55 degrees. Project to round((180 + longitude) * 4), round((90 - latitude) * 4).
That scale leaves out small countries such as Cape Verde. Rows with an empty path add the inhabited
countries and territories found only in [Natural Earth 1:50m Admin 0 Countries](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/).
They get a pin and no outline.
These are present-day reference outlines, not historical borders.
