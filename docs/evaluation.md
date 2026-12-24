# Evaluation

Every figure is in [`src/misr/data/solar.json`](../src/misr/data/solar.json), the bundle the server answers from, and summarised in [`findings.json`](findings.json). `python scripts/build.py` rebuilds it from NASA POWER in a few minutes.

## Method

**Where.** Each governorate is represented by its population-weighted centre, from Meta and CIESIN's High Resolution Settlement Layer summed to one-kilometre cells inside Natural Earth's boundaries: 101,649,323 people. The estimate is for where people live, not the empty desert that makes up most of the map.

**Weather.** NASA POWER's hourly all-sky sunlight (total, direct and diffuse), air temperature at 2 m and wind at 10 m, 2020 to 2024, 8,760 or 8,784 hours a year at each point. POWER labels each hour by its start; the sun's position is taken at the middle of the hour, which fits the sunlight best.

**System.** One kilowatt-peak of panels, the way PVWatts models it: sunlight on the tilted panel from the isotropic sky with 25% ground reflection, glass losses by the ASHRAE modifier, cell temperature by Faiman's model, a temperature coefficient of −0.37% per degree, 14% system losses and a 96% inverter. Every step is checked against pvlib in [`tests/test_model.py`](../tests/test_model.py) to within rounding, and the sun's position against NREL's SPA to 0.03°.

**Settings.** Flat, and five facings (east to west) at tilts of 5° to 40° in steps of five, for every governorate and year: 41 settings, 5,535 simulated years.

## Results

| Governorate | | People | Sunlight, kWh/m² | **kWh per kWp** | 2020–2024 | Heat loss | In July |
|---|---|---|---|---|---|---|---|
| Al Wadi at Jadid | الوادي الجديد | 463,650 | 2370 | **1857** | 1810–1882 | 6.1% | 8.9% |
| Janub Sina' | جنوب سيناء | 159,417 | 2284 | **1856** | 1805–1883 | 5.4% | 8.1% |
| Asyut | أسيوط | 4,923,307 | 2317 | **1843** | 1793–1865 | 6.3% | 9.0% |
| Al Bahr al Ahmar | البحر الأحمر | 392,940 | 2311 | **1838** | 1792–1882 | 5.9% | 8.3% |
| Aswan | أسوان | 1,447,130 | 2374 | **1822** | 1781–1852 | 7.9% | 10.1% |
| Luxor | الأقصر | 592,336 | 2338 | **1815** | 1764–1842 | 7.0% | 9.2% |
| Suhaj | سوهاج | 5,151,257 | 2323 | **1814** | 1755–1841 | 6.8% | 9.1% |
| Qina | قنا | 5,676,771 | 2338 | **1808** | 1758–1836 | 7.3% | 9.5% |
| Al Minya | المنيا | 5,828,902 | 2242 | **1778** | 1726–1802 | 6.1% | 9.0% |
| Bani Suwayf | بني سويف | 3,285,677 | 2209 | **1771** | 1720–1803 | 6.0% | 9.0% |
| Al Jizah | الجيزة | 10,475,102 | 2209 | **1770** | 1718–1803 | 6.1% | 9.6% |
| Al Fayyum | الفيوم | 3,666,160 | 2196 | **1749** | 1690–1781 | 5.9% | 9.2% |
| As Suways | السويس | 639,105 | 2166 | **1745** | 1704–1769 | 5.8% | 9.1% |
| Al Isma`iliyah | الإسماعيلية | 1,428,665 | 2166 | **1742** | 1701–1764 | 6.0% | 9.5% |
| Al Buhayrah | البحيرة | 6,834,792 | 2140 | **1731** | 1683–1752 | 5.9% | 8.8% |
| Al Qahirah | القاهرة | 9,509,353 | 2099 | **1690** | 1642–1715 | 6.0% | 9.5% |
| Al Gharbiyah | الغربية | 5,354,325 | 2099 | **1685** | 1636–1710 | 6.3% | 9.5% |
| Al Minufiyah | المنوفية | 4,201,259 | 2099 | **1680** | 1632–1704 | 6.6% | 10.1% |
| Al Qalyubiyah | القليوبية | 5,248,336 | 2099 | **1680** | 1632–1704 | 6.6% | 10.1% |
| Ash Sharqiyah | الشرقية | 7,192,658 | 2099 | **1678** | 1630–1701 | 6.7% | 10.5% |
| Al Iskandariyah | الإسكندرية | 5,397,967 | 2006 | **1632** | 1600–1652 | 5.1% | 7.4% |
| Shamal Sina' | شمال سيناء | 480,485 | 1993 | **1619** | 1593–1658 | 5.0% | 7.6% |
| Kafr ash Shaykh | كفر الشيخ | 3,808,125 | 1986 | **1618** | 1588–1642 | 5.8% | 8.7% |
| Dumyat | دمياط | 1,484,069 | 1968 | **1610** | 1577–1631 | 4.2% | 6.6% |
| Bur Sa`id | بورسعيد | 430,176 | 1968 | **1592** | 1552–1619 | 5.3% | 8.3% |
| Matruh | مطروح | 605,813 | 1936 | **1588** | 1581–1600 | 4.1% | 6.6% |
| Ad Daqahliyah | الدقهلية | 6,971,546 | 1968 | **1577** | 1544–1597 | 6.2% | 9.3% |

Weighted by where people live, a rooftop kilowatt-peak in Egypt makes **1718 kWh a year**, from 1577 in Ad Daqahliyah to 1857 in the New Valley.

**The sunniest place is not the best place for panels.** Aswan gets the most sunlight of any governorate, but heat takes 7.9% of its output, the most anywhere, and it ranks 5th for electricity. The New Valley and South Sinai, with a little less sun and cooler cells, make the most. Across the country heat costs 6.2% of a year's output, and up to 10.5% in July.

**Facing matters more than tilt.** A south-facing panel at 25° is best in every governorate. Laying it flat costs 6.5%, turning it south-east 3.0%, east 11.2% and west 12.0%.

**Years are steady.** The best and worst of five years differ by a median of 4.2% of the average, so one year's estimate is a fair guide to the next.

18.5% of Egyptians live in governorates where a kilowatt-peak makes 1,800 kWh or more, and 18.9% where it makes less than 1,650, along the Mediterranean and in the north-east Delta, where POWER records the least sunlight.

## Limits

- POWER's grid is half a degree, about 50 km. Neighbouring Delta governorates such as Al Qalyubiyah and Al Minufiyah fall in the same cell and get the same weather.
- Natural Earth's boundaries are simplified and partly dated: its Luxor is the city alone, so most of today's Luxor governorate is counted in Qina.
- Dust on panels, shade, wiring faults and degradation over the years are not modelled. Real rooftops usually make less, and dust alone can cost several percent where panels are rarely cleaned.
- The estimate is for one point per governorate, not every roof in it.
- POWER is a reanalysis built from satellites and models, not a ground station; it is not checked here against measured sunlight.
