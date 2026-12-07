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

We integrate three datasets, none from Kaggle. The first is the Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance data, which contains flight-level records of scheduled and actual departure times, delay minutes, and cancellations with a reason code. It is our main dataset, and it also lets us measure traffic as the number of scheduled departures per hour. The second is OpenFlights airport data, which provides coordinates and time zones and links BTS airport codes to a weather station. The third is NOAA's Local Climatological Data, which provides hourly temperature, precipitation, wind speed, and visibility observations at the O'Hare weather station (USW00094846). We join each flight to the most recent weather observation before its scheduled departure, and we join traffic by date and hour. The raw BTS file holds 544,003 flights from 341 origin airports, of which 25,131 depart from ORD. 

[ADD FINDINGS HERE AFTER]

## Data Profile

Our project uses three datasets to study how weather relates to flight delays and cancellations at Chicago O’Hare International Airport during January 2026. These datasets give us information about flights, the airport, and local weather conditions.

The first dataset is from the Bureau of Transportation Statistics (BTS). After filtering to flights departing from O’Hare in January 2026, we had 25,131 records and 17 columns. Each row represents a scheduled flight and includes information such as the airline, destination, scheduled and actual departure times, delay in minutes, and whether the flight was canceled. We kept canceled flights so we could calculate cancellation rates. We can also count scheduled departures to measure how busy the airport was at different times. BTS data source

The second dataset is from OpenFlights. Our cleaned version has one row and six columns containing O’Hare’s airport codes, name, coordinates, and time zone. O’Hare’s codes are ORD and KORD, and its time zone is America/Chicago. This information helps connect the flight data to the airport’s location and weather station. OpenFlights data source

The third dataset is NOAA’s Local Climatological Data, Version 2, from O’Hare weather station USW00094846. After filtering to January 2026, we kept 1,311 weather observations and nine columns. These include the observation date and time, station information, temperature, precipitation, wind speed, and visibility. Temperature is measured in Celsius, precipitation in millimeters, wind speed in meters per second, and visibility in kilometers. Some hours have multiple weather reports, so each row represents an observation. NOAA documentation

We connect the datasets using airport codes and timestamps. The flight data uses ORD, which matches the airport code in OpenFlights. The NOAA station provides weather observations for O’Hare that can be matched to scheduled departure times. Since our project covers one airport during one winter month, our results will mainly describe that location and period.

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

Yes. The join key between flights and airports is `ORIGIN = iata`, and ORD exists exactly once in the airports file. Flight and weather dates overlap fully (2026-01-01 to 2026-01-31). Following the integration rule (each flight gets the most recent weather reading before its scheduled departure), 98.9% of the 25,131 ORD flights have a reading within the previous 60 minutes and 100% have one within the previous 3 hours. 23,934 flights have both a delay value and a reading within 60 minutes (24,222 within 3 hours), which is the usable analysis sample. This assumes that BTS scheduled times and NOAA times are both local time at O'Hare. We have not independently verified that assumption.

### Post-integration assessment

This assessment was completed using a modified version of script 02 optimized to run on the integrated dataset, called [`scripts/05_data_quality_post_assessment.py`](scripts/05_data_quality_post_assessment.py). Results are saved in [`results/integrated_quality_post_assessment.csv`](results/integrated_quality_post_assessment.csv).

- *Completeness:* The final dataset contains 25,131 rows, matching the information from the data cleaning section. 30 flights contain values for both `DEP_DELAY` and `CANCELLED`. This is also consistent with observations in the data cleaning section. There are 166 flights which do not contain corresponding weather information.
- *Accuracy:* All flight carrier codes (i.e. AA, UA) are valid; there are no outliers or typos. All values for `CRS_DEP_TIME` remain two to four digit numbers constituting valid HHMM times. 
- *Consistency:* 30 flights contain values for both `DEP_DELAY` and `CANCELLED`. All rows in `FL_DATE` are valid ISO dates. All values for `CRS_DEP_TIME` are valid HHMM times.
- *Timeliness:* All `FL_DATE` values are in the month of January 2026. 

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
- **Missing precipitation and mixed report types.** We report them but do not fill or recode them, because we cannot tell whether a blank means zero.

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

Flights scheduled in what was classified as "poor weather" experienced significant delays or cancellations 1760 out of 6937 times for a rate of 25.37%. Just 2,106 out of 18,044 flights in clear conditions were cancelled or significantly delayed, a rate of just 11.67%. You were about 2.2 times more likely to experience significant delays or cancellations at O'Hare in January 2026 when the weather was poor.

The biggest increase in likelihood of a potential cancellation or significant delay occurred when there was precipitation. These flight delays and cancellations occurred at a rate 20 percentage points higher among cancellations and significant delays than it did in flights with no delays (40.56% vs. 19.30%). Rain was therefore the biggest specific culprit of delays. 

Another big difference-maker in delays and cancellations, however, was the airline operating the flight. Airlines with domestic flights departing O'Hare in January 2026 are listed below.

|Airline|Average Delay|Number of Flights|Airline Type
|---|---|---|---|
|AA|23.767464|3362|National
|AS|19.748691|194|National
|B6|5.779661|62|National
|DL|17.954044|562|National
|F9|26.082474|295|National
|MQ|17.448875|4017|Regional
|NK|31.808962|463|National
|OH|50.061093|350|Regional
|OO|35.666667|5262|Regional
|UA|18.720815|7205|National
|WN|14.240157|257|National
|YX|12.297261|3102|Regional

Regional airlines like PSA Airlines (OH) and SkyWest Airlines (OO) struggled the most to keep flights on time. Spirit Airlines (NK) had the worst average delays among national airlines, with Frontier (F9) right behind them. The best rate among national airlines was Delta Airlines (DL). Regional airliner PSA Airlines passengers could expect delays almost three times greater than the delays Delta Airlines passengers could expect during January 2026 at O'Hare.

Unfortunately, we would need a much larger sample size to analyze this in full. Only one months' worth of precipitation and wind data is hardly enough to definitively answer the research questions we asked. However, it is clear that the biggest weather factor impacting delays was precipitation. 

## Future Work

Some lessons that we learned when working on this project include the following:

Integration is harder than cleaning. Each dataset was manageable alone, but joining them exposed problems the individual files hid. The NOAA file mixes several report types, so a naive join on date and hour would duplicate flights. Scheduled departure times are stored as HHMM integers and must be converted to timestamps. Precipitation is blank in many rows and uses a trace value (T) that is not numeric, so we had to decide whether a blank means no precipitation or no observation. We learned to assert row counts before and after each join and to document these decisions in the code and README, because small choices change the analysis.

Plan the pipeline early, not just the documentation. Our first milestones were mostly written plans, and much of the technical work was compressed into the final days. Our early cleaning lived in a single notebook, which we later had to split into separate scripts with defined inputs and outputs. A staged workflow (acquire, profile, clean, integrate, assess, analyze) is easier to test, divide among teammates, and rerun. If we started again, we would build that skeleton on day one, even with placeholder scripts, and fill it in as the project progressed.

Some areas of potential future work include the following:

Compare more airports. The BTS file already includes 341 origin airports, so the missing piece is weather. Adding NOAA Local Climatological Data for other large airports, such as Atlanta, Denver, and Dallas/Fort Worth, would let us compare how reliably airports operate under similar conditions, which was our original goal. Because the scripts are modular, extending them would mostly mean adding stations and airports to a configuration and rerunning the workflow.

Cover more time. January 2026 contains a limited number of severe weather events, so our results may reflect those specific storms. Extending the analysis to several years and to other seasons would test whether the relationships hold in summer thunderstorms, fog, and heat, and would provide enough events to estimate effects more reliably.

## Challenges

One challenge was getting the three datasets into formats we could use together. The OpenFlights file did not have column headers, so we added them using the source’s descriptions. We also standardized flight dates and airport codes and filtered the data to O’Hare during January 2026. These steps made the files easier to work with before combining them. Cleaning notebook

We also had to decide how to handle missing departure delays. There were 909 blank delay values in the cleaned flight data, and all of them belonged to canceled flights. We kept those flights and left their delays blank so they would still count toward the cancellation rate. Filling the blanks with zero would make them appear to have no departure delay and affect our calculations. All non-canceled flights in this subset had a recorded delay. Cleaning decisions

Missing precipitation readings were another issue. Of the 1,311 weather observations, 883 had a blank precipitation value. Temperature, wind speed, and visibility had no missing values. NOAA uses blanks for missing or unreported precipitation and T for trace amounts. We kept these values during the initial cleaning so we would preserve that information. We will need to explain how they are handled in the analysis. NOAA documentation

We also ran into problems sharing the original flight file because it was about 57 MB. Following the project instructions, we uploaded it to Box and added the link and download instructions to the README in data/raw. Our teammates initially could not access the link, so we changed the sharing settings. They then confirmed that it worked. The smaller airport and weather files were uploaded directly to GitHub. Raw data instructions

Another challenge is matching flights to the correct weather observations. Flight departure times are stored as HHMM values, while weather reports have full timestamps and can occur several times within an hour. During integration, we need to check that the times line up and use a consistent rule for matching them. We also need to check how many flights have no weather match and make sure the merge does not accidentally create extra flight records.

## Reproducing

## References
