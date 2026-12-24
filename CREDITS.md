# Credits

## Data

- **Weather**: [NASA POWER](https://power.larc.nasa.gov/), the Prediction Of Worldwide Energy Resources project at NASA Langley Research Center, hourly API, community RE, 2020–2024. "These data were obtained from the NASA Langley Research Center POWER Project funded through the NASA Earth Science Directorate Applied Science Program." The SHA-256 of every answer used is recorded in `src/misr/data/solar.json`.
- **People**: [High Resolution Settlement Layer](https://dataforgood.facebook.com/dfg/tools/high-resolution-population-density-maps) v1.5, Meta Data for Good and the Center for International Earth Science Information Network, Columbia University, CC BY 4.0. Only governorate totals and centres are kept here.
- **Boundaries**: [Natural Earth](https://www.naturalearthdata.com/) 1:10m admin-1 states and provinces, public domain, commit `ca96624`.

## Model

The equations follow NOAA's solar position calculator, Liu and Jordan's isotropic sky, the ASHRAE incidence-angle modifier, Faiman's (2008) module temperature model and NREL's PVWatts v5. Each is checked against [pvlib](https://pvlib-python.readthedocs.io/) (BSD-3-Clause), used only in tests.

## Photograph

`docs/site/photos/aten-lintel.webp`: "Lintel displaying the Aten (RC 960) Rosicrucian Egyptian Museum" by The wub, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Lintel_displaying_the_Aten_(RC_960)_Rosicrucian_Egyptian_Museum.jpg), converted to WebP.

## Typefaces

Rakkas (Zeynep Akay), Libre Franklin (Impallari Type) and Space Mono (Colophon Foundry), SIL Open Font License 1.1; licences in `docs/site/fonts/`.
