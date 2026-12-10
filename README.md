## The Relationship Between Weather Conditions and Flight Disruptions at Chicago O'Hare Airport

## Contributors: 
- Matthew Gong
- Saanvi Sharma
- Alex Von Holten
- Inseo Song

## Summary

Flight disruptions are costly for travelers, airlines, and airports, and weather is among their most visible causes. This project investigates how particular weather conditions relate to departure delays and cancellations at Chicago O'Hare International Airport (ORD) during January 2026. We chose O'Hare because it is one of the busiest airports in the United States, and is a very relatable and personable location to us students at the University of Illinois.

Our motivation for this particular topic comes from the practicality and value of this research. Practically, travelers and planners benefit from knowing which conditions, such as low visibility, precipitation, strong wind, or heavy scheduled traffic, are most strongly associated with delays and cancellations. This leads to more accurate predictions when it comes to flight disruptions, which allows people to adjust schedules accordingly when certain conditions are presented.

Our research question is: how do weather conditions relate to departure delays and cancellations at O'Hare, and what weather factors have the strongest impact or correlation with disruptions? Our original proposal also aimed to compare reliability across several airports, however we have decided to limit our analysis to only Chicago O'Hare Airport, particularly during January 2026, for scope and data cohesiveness reasons.

We integrated three datasets. The first is the Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance data, which contains flight-level records of scheduled and actual departure times, delay minutes, and cancellations with a reason code. It is our main dataset, and it also lets us measure traffic as the number of scheduled departures per hour. The second is OpenFlights airport data, which provides coordinates and time zones and links BTS airport codes to a weather station. The third is NOAA's Local Climatological Data, which provides hourly temperature, precipitation, wind speed, and visibility observations at the O'Hare weather station (USW00094846). We joined each flight to the most recent weather observation before its scheduled departure, and we joined traffic by date and hour. The raw BTS file holds 544,003 flights from 341 origin airports, of which 25,131 depart from ORD. 

We found that poor weather conditions at O'Hare International Airport did not necessarily mean that flights would be cancelled or delayed, but it did increase the chances of both of those things happening. The weather feature with one of the strongest overall effect on flight timeliness at O'Hare was precipitation; precipitation was present in 40% of significantly delayed or canceled flight departures compared to 20% in flights with no significant delays. This indicates that precipitation significantly increased the chances of delays and cancellations.

## Data Profile

For our project we used 3 datasets to study how the weather relates to flight delays and cancellations at Chicago O’Hare International Airport in January 2026.

**Bureau of Transportation Statistics (BTS).** After filtering flights scheduled to depart from O’Hare in January 2026, we had 25,131 records and 17 columns. Each of the rows represents a scheduled flight and includes details like the airline, destination, scheduled and actual departure times, delay in minutes, and cancellation status. We used these records to calculate the cancellation rates and count scheduled departures by hour as a measure for the airport traffic.BTS makes the data publicly available and we did not find a separate license on the source page. The original file is stored on Box because of its size. [BTS source](https://transtats.bts.gov/ontime/) · [Raw flight file instructions](data/raw/T_ONTIME_REPORTING.md) · [Cleaned flight data](data/clean/flights_ord_jan2026_clean.csv)

**OpenFlights.** The cleaned airport file has one row and six columns for O’Hare. It includes the airport name, IATA code (`ORD`), ICAO code (`KORD`), latitude, longitude, and time zone (`America/Chicago`). We matched `ORD` to the origin code in the flight data to add airport information. We credit OpenFlights and follow the Open Database License for the database and the Database Contents License for its contents. [OpenFlights source](https://openflights.org/data.php) · [Raw airport data](data/raw/airports.dat) · [Cleaned airport data](data/clean/airports_ord_clean.csv)

**NOAA Local Climatological Data, Version 2.** The cleaned file has 1,311 weather reports and nine columns for O’Hare station `USW00094846`. Each row is one weather report, and some hours have more than one report. We used observation times to match weather to scheduled departures, then compared flight outcomes with temperature in degrees Celsius, precipitation in millimeters, wind speed in meters per second, and visibility in kilometers. The NOAA data is publicly available under NCEI’s Open Data Policy. [NOAA documentation](https://www.ncei.noaa.gov/oa/local-climatological-data/v2/doc/lcdv2_DOCUMENTATION.pdf) · [Raw weather data](data/raw/noaa_lcd_ord_2026.csv) · [Cleaned weather data](data/clean/weather_ord_jan2026_clean.csv)

We used flight records, airport information, and station readings for this project. Our analysis covers one airport during one winter month, so the results mainly apply to O’Hare in January 2026. Column definitions,units, data types, and missing-value counts are available in the [data dictionary](metadata/data_dictionary.csv). More information on data use is in the [Licenses section](#licenses).

## Data Quality

We assessed all three raw datasets against four criteria (accuracy, completeness, timeliness, consistency) with [`scripts/02_assess_quality.py`](scripts/02_assess_quality.py). Every check and its result is saved in [`results/quality_assessment_pre_integration.csv`](results/quality_assessment_pre_integration.csv) (64 checks). The numbers below come from that file.

### Pre-integration assessment

**Flights (BTS On-Time Performance, 544,003 rows, all US airports).**
- *Completeness:* `DEP_DELAY` is missing in 25,229 rows (4.6%), and `DEP_TIME` in 25,164. Every one of these belongs to a cancelled flight: no non-cancelled flight lacks a delay value. `CANCELLATION_CODE` is blank in 95.3% of rows, which is expected because only cancelled flights carry a code.
- *Accuracy:* All `CRS_DEP_TIME` values are valid HHMM times, all origin and destination codes are three uppercase letters, and `DEP_DEL15` agrees with `DEP_DELAY >= 15` in every row. Delays range from -59 to 3,339 minutes, and 674 rows exceed 12 hours. These look like real but extreme events, so we flagged them instead of treating them as errors.
- *Consistency:* There are no duplicate rows and no duplicate flights. Two problems exist. `FL_DATE` is stored as text such as `1/1/2026 12:00:00 AM` in all 544,003 rows, which is not ISO format. Also, 406 cancelled flights still have a `DEP_DELAY` value and 471 still have a `DEP_TIME`.
- *Timeliness:* Dates run from 2026-01-01 to 2026-01-31 with no day missing, which matches the project period.

**Airports (OpenFlights, 7,698 rows).**
- *Completeness:* 1,626 airports (21.1%) have no IATA code and 1,021 (13.3%) have no timezone. The O'Hare (ORD) record is complete.
- *Accuracy:* All coordinates are in valid ranges. ORD sits at 41.9786, -87.9048, which matches the real location. One IATA code (`DU9`) is not three letters.
- *Consistency:* There are no duplicate airport IDs or IATA codes, and ORD appears exactly once, which the join requires.
- *Timeliness:* The file has no date field. It is a static snapshot, and we did not verify when OpenFlights last updated it. Airport locations change rarely, so the risk is low for this project.

**Weather (NOAA LCD, station USW00094846, 11,977 rows, 125 columns).**
- *Completeness:* The file covers one station. Of 1,343 January rows, 32 have none of our four fields (temperature, precipitation, wind speed, visibility). They are daily and monthly summary rows. `HourlyPrecipitation` is blank in 68.1% of January rows. We did not verify whether blank means no precipitation, so we keep it as missing.
- *Accuracy:* `HourlyPrecipitation` holds text because 336 values are `T` (trace amount). Other fields are numeric and plausible: January temperatures range from -23.9 to 15.6, and the values appear to be metric (degrees C), though we did not check this against the NOAA documentation.
- *Consistency:* Report types are mixed (FM-15 736, FM-16 334, FM-12 241, SOD 31, SOM 1), and 62 January rows share a timestamp because a daily summary row sits next to an hourly row. There are no exact duplicates.
- *Timeliness:* The file spans January to November 2026, so 10,634 rows fall outside our period. Within January, 738 of 744 hours (99.2%) have at least one reading.

### Is integration feasible?

Yes. The join key between flights and airports is `ORIGIN = iata`, and ORD exists exactly once in the airports file. Flight and weather dates overlap fully (2026-01-01 to 2026-01-31). Under the integration rule (each flight gets the most recent hourly airport report, types FM-15 and FM-16, before its scheduled departure, with a 90-minute tolerance), 99.3% of the 25,131 ORD flights find a weather reading, and 24,056 of them also have a delay value. This assumes that BTS scheduled times and NOAA times are both local time at O'Hare. We have not independently verified that assumption.

### Post-integration assessment

After the merge, [`scripts/05_data_quality_post_assessment.py`](scripts/05_data_quality_post_assessment.py) repeats the checks on [`data/integrated/ord_jan2026_integrated.csv`](data/integrated/ord_jan2026_integrated.csv). It was written by Alex Von Holten, adapted from script 02, and its 41 checks are saved to [`data/integrated/results/integrated_quality_assessment.csv`](data/integrated/results/integrated_quality_assessment.csv).

- *Completeness:* The merged file has 25,131 rows and 42 columns. 166 flights (0.7%) have no weather observation, so all weather columns are missing for them and 24,965 flights (99.3%) are matched. The 909 missing `DEP_DELAY` values are all cancelled flights, because no non-cancelled flight lacks a delay. 893 flights have no `DEP_TIME`.
- *Accuracy:* `CRS_DEP_TIME` is a valid time in every row, `DEP_DEL15` agrees with `DEP_DELAY >= 15` in every row, and all airport codes are valid three-letter codes. Delays range from -28 to 1,610 minutes, and 36 flights are more than 12 hours late, which we kept as genuine events. The O'Hare coordinates match the known location.
- *Consistency:* There are no fully duplicated rows or duplicate flights, and `FL_DATE` is in ISO format in every row. There are no spaces or lowercase letters in `ORIGIN` or `DEST`. The 30 cancelled flights with a delay value and the 46 with a departure time were carried over from cleaning, so analysis should filter on `CANCELLED`.
- *Timeliness:* All dates fall between 2026-01-01 and 2026-01-31, and every day in that range has flights.
- *Assumptions in the merge:* A blank precipitation field is set to 0.0 mm. We assume a blank means none was reported but did not verify this. Times are assumed to be local in both sources.

## Data Cleaning

Cleaning is done by [`scripts/03_clean.py`](scripts/03_clean.py), which reads `data/raw/` and writes the cleaned files to [`data/clean/`](data/clean/). Each step and its row counts are logged in [`results/cleaning_log.csv`](results/cleaning_log.csv). The first version of these steps was prototyped in the notebook `clean_datasets.ipynb`. We turned them into a script and checked that, run on the raw files, it produces outputs identical to the notebook's cleaned files. Decisions are also explained in [`DATA_CLEANING_NOTES.md`](DATA_CLEANING_NOTES.md).

### Operations and the issue each one fixes

| Dataset | Operation | Issue found in the assessment | Rows before, after |
|---|---|---|---|
| Flights | Parse `FL_DATE` to a date and strip and uppercase `ORIGIN` | `FL_DATE` is non-ISO text in all 544,003 rows | 544,003, 544,003 |
| Flights | Keep only ORD departures from 2026-01-01 to 2026-01-31 | File contains every US airport, but the project studies O'Hare | 544,003, 25,131 |
| Flights | Drop exact duplicate rows | Safeguard, no duplicates were found | 25,131, 25,131 |
| Airports | Add column names and read `\N` as missing | The file has no header row and uses `\N` for missing values | 7,698, 7,698 |
| Airports | Keep the ORD record only (with an assertion that exactly one exists) | 1,626 airports lack an IATA code, and the join needs a single row | 7,698, 1 |
| Weather | Keep January 2026 | File covers January to November | 11,977, 1,343 |
| Weather | Keep rows with at least one of the four weather fields | 32 summary rows (SOD, SOM) have no hourly reading and share timestamps with hourly rows | 1,343, 1,311 |
| Weather | Keep 9 of 125 columns, drop duplicates, sort by time, add `iata = ORD` | Most columns are unused, and `iata` is the join key to airports | 1,311, 1,311 |

### What we deliberately did not change

- **Cancelled flights with a delay or departure time** (30 and 46 rows in the O'Hare data). We keep them as recorded and analysis should filter on `CANCELLED == 0`. Changing the values would hide how the source reports them.
- **Extreme delays beyond 12 hours** (36 O'Hare rows, maximum 1,610 minutes). They look like genuine events, so we did not remove them.
- **`T` (trace) in `HourlyPrecipitation`.** We keep the text value and convert it to a number in the analysis step, where we can state the assumption we use for traces.
- **Missing precipitation and mixed report types.** We report them but do not fill or recode them during cleaning, because we cannot tell whether a blank means zero. The integration step ([`scripts/04_integrate.py`](scripts/04_integrate.py)) later makes these choices explicitly: it keeps only the hourly report types FM-15 and FM-16 and treats a blank precipitation field as 0.0 mm.

### Result

The cleaned data contains 25,131 flights, 1 airport, and 1,311 weather observations in `data/clean/`. All cleaning steps can be reproduced by running `python scripts/03_clean.py` after `scripts/01_acquire.py` has placed the raw files in `data/raw/`.

## Findings

To reiterate from the summary what our research question is: how do weather conditions relate to departure delays and cancellations at O'Hare, and what weather factors have the strongest impact or correlation with disruptions? Our original proposal also aimed to compare reliability across several airports, however we have decided to limit our analysis to only Chicago O'Hare Airport, particularly during January 2026, for scope and data cohesiveness reasons.

3,881 flights departing O'Hare Airport in January 2026 experienced delays greater than 60 minutes or were cancelled. Of those flights, the following weather conditions were true:

| Weather Type | Number of Flights Experiencing Conditions and Delays | Percentage of Total Delayed Flights|
|---|---|---|
|Low Visibility|696|17.93|
|Precipitation|1574|40.56|
|Strong Wind|396|10.20|
|Poor Weather|1760|45.35|

Among the 21,296 flights that were not cancelled or delayed by 60+ minutes, the following weather conditions were true:

| Weather Type | Number of Flights Experiencing Conditions | Percentage of Total On Time Flights|
|---|---|---|
|Low Visibility|1449|6.80|
|Precipitation|4111|19.30|
|Strong Wind|1437|6.75|
|Poor Weather|5177|24.31|

Flights scheduled in what was classified as "poor weather" experienced significant delays or cancellations 1760 out of 6937 times for a rate of 25.37%. Just 2,106 out of 18,044 flights in clear conditions were cancelled or significantly delayed, a rate of just 11.67%. You were about 2.2 times more likely to experience significant delays or cancellations at O'Hare in January 2026 when the weather was poor. This is further illustrated by the visualization below.

![output.png](output.png)

This visualization shows that, although some flights may have avoided delays or cancellations, the likelihood of delays occurring was much greater. The 75th percentile of delays in poor weather is about 20 points higher than that bound is in good weather. 

One of the biggest increase in likelihood of a potential cancellation or significant delay occurred when there was precipitation. These flight delays and cancellations occurred at a rate 20 percentage points higher among cancellations and significant delays than it did in flights with no delays (40.56% vs. 19.30%). Precipitation was therefore one of the biggest specific culprit of delays. 

Unfortunately, we would need a much larger sample size to analyze this in full. Only one months' worth of precipitation and wind data is hardly enough to definitively answer the research questions we asked. However, it is clear that one of the biggest weather factor impacting delays was precipitation. 

## Future Work

Some lessons that we learned when working on this project include the following:

Integration and cleaning with external datasets is particularly challenging - Each dataset produced their own cleaning challenges, however, integrated multiple datasets together created even more complexities. Obviously, external datasets are not organized based off of a particular format, but this can be manageable on their own relatively easily. However, integrating these datasets together, each dataset with their own inconsistencies and formatting rules, exposes new problems and considerations together. What might work for formatting on one dataset, will need to be adjusted to combine with another. The decisions that we made about the interpretation, integration, and cleaning process of the datasets affected our analysis and results greatly, for example the Precipitation complexities. If we were to change a small decision, it could still lead to a big impact on the results.

Plan early - This is more of a general lesson that could be applied to projects and tasks in general, but one thing we learned was to be more forward facing in our planning and actions. Our first milestones were mostly written plans, so a lot of the technical work got pushed into the last few days. This made things a little difficult and complex, especially when creating all the scripts for our project, as individuals would have to wait on previous scripts to be completed before moving onto the next step. Planning ahead about this could have reduced confusion and saved us a lot of time.

Some areas of potential future work include the following:

Comparing more airports - Our original project scope had us considering more airports, however, we realized this would be too much to handle with our current project. Thus, this may be an area to explore in the future, performing analysis on other airport locations and combining their findings with the one that we did in this project.

Cover a wider range of time - January 2026 was the scope of our time for the datasets and analysis that we performed. However, it is clear that January 2026 is not a complete comprehensive timeline, and the scope can definitely be expanded to a much wider range of data analysis, to provided clearer and more accurate conclusions. It would be a good idea to perform data analysis, for example, of the year round traffic of an airport, that encapsulates more months and considers yearly impact. This is a possible area of improvement in the future.

## Challenges

One challenge was getting the three datasets into formats we could use together. The OpenFlights file did not have column headers, so we added them using the source’s descriptions. We also standardized flight dates and airport codes and filtered the data to O’Hare during January 2026. These steps made the files easier to work with before combining them. Cleaning notebook

We also had to decide how to handle missing departure delays. There were 909 blank delay values in the cleaned flight data, and all of them belonged to canceled flights. We kept those flights and left their delays blank so they would still count toward the cancellation rate. Filling the blanks with zero would make them appear to have no departure delay and affect our calculations. All non-canceled flights in this subset had a recorded delay. Cleaning decisions

Missing precipitation readings were another issue. Of the 1,311 weather observations, 883 had a blank precipitation value. Temperature, wind speed, and visibility had no missing values. NOAA uses blanks for missing or unreported precipitation and T for trace amounts. We kept these values during the initial cleaning so we would preserve that information. We will need to explain how they are handled in the analysis. NOAA documentation

We also ran into problems sharing the original flight file because it was about 57 MB. Following the project instructions, we uploaded it to Box and added the link and download instructions to the README in data/raw. Our teammates initially could not access the link, so we changed the sharing settings. They then confirmed that it worked. The smaller airport and weather files were uploaded directly to GitHub. Raw data instructions

Another challenge is matching flights to the correct weather observations. Flight departure times are stored as HHMM values, while weather reports have full timestamps and can occur several times within an hour. During integration, we need to check that the times line up and use a consistent rule for matching them. We also need to check how many flights have no weather match and make sure the merge does not accidentally create extra flight records.

## Reproducing

The whole pipeline runs with one command. It was tested end to end from a fresh copy of the repository and takes about 10 seconds.

### Steps

1. **Get the code.** Download or clone this repository and open a terminal in its top folder.
2. **Install the packages** (Python 3.9 or newer):
   ```
   python3 -m pip install -r requirements.txt
   ```
3. **Flight file (automatic).** The original BTS file is 57 MB, so it is stored on [Box](https://uofi.box.com/s/6ey4qu0rwg3zm39cbl1smtaun92lmtct) instead of GitHub. `scripts/01_acquire.py` downloads it to `data/raw/T_ONTIME_REPORTING.csv` and checks its SHA-256 checksum (it should start with `2563f92ba13c`), so no manual step is needed. If the download fails, for example because of network or Box access settings, the script prints a message and stops. In that case download the file from the Box link above, save it as `data/raw/T_ONTIME_REPORTING.csv`, and run again.
4. **Run everything:**
   ```
   python3 run_all.py
   ```
   `run_all.py` runs every script in `scripts/` in numeric order and stops at the first one that fails, so a missing file shows up immediately. Finished steps print a line such as `finished in 1.5s`.

The airport file `airports.dat` is downloaded from OpenFlights by `01_acquire.py` if it is missing. The NOAA weather file is committed to the repository because the station data was downloaded by hand from NOAA NCEI.

### What each script does

| Script | Purpose | Main output |
|---|---|---|
| `00_organize_storage.py` | Creates the folders and records a file inventory | `results/storage_inventory.csv` |
| `01_acquire.py` | Downloads or checks the raw files and verifies SHA-256 checksums | `data/checksums.json` |
| `02_assess_quality.py` | Quality assessment of the raw data | `results/quality_assessment_pre_integration.csv` |
| `03_clean.py` | Cleans the three datasets | `data/clean/`, `results/cleaning_log.csv` |
| `04_integrate.py` | Joins flights, airport and weather | `data/integrated/ord_jan2026_integrated.csv` |
| `05_data_quality_post_assessment.py` | Quality assessment of the merged data | `results/integrated_quality_post_assessment.csv` |
| `06_generate_metadata.py` | Data dictionary and DCAT-style metadata | `metadata/` |
| `07_analysis.py` | Weather and delay comparison, figure | `output.png`, `results/findings_tables.csv` |

### Licenses

- **Code:** MIT License, see [`LICENSE`](LICENSE).
- **BTS On-Time Performance:** published by the U.S. Bureau of Transportation Statistics for public use. We did not find a separate license on the source page.
- **NOAA Local Climatological Data:** U.S. government data that is in the public domain under the NCEI Open Data Policy.
- **OpenFlights airports:** the database is available under the Open Database License (ODbL), and its contents under the Database Contents License. The airport columns in our cleaned and merged files come from this database, so we credit OpenFlights and keep them under the same terms.

## References

- U.S. Bureau of Transportation Statistics. *Airline On-Time Performance Data (Reporting Carrier On-Time Performance), January 2026.* https://transtats.bts.gov/ontime/
- OpenFlights. *Airport database (`airports.dat`).* https://openflights.org/data.php, license: Open Database License, https://opendatacommons.org/licenses/odbl/1-0/
- NOAA National Centers for Environmental Information. *Local Climatological Data (LCD), station USW00094846, Chicago O'Hare International Airport.* https://www.ncei.noaa.gov/products/land-based-station/local-climatological-data
- NOAA NCEI. *Open Data Policy* (NCEI-PD-10-2-02, December 14, 2022). https://www.ncei.noaa.gov/sites/default/files/2023-12/NCEI%20PD-10-2-02%20-%20Open%20Data%20Policy%20Signed.pdf
