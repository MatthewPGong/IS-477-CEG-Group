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

## Data Quality

## Data Cleaning

## Findings

## Future Work

Some lessons that we learned when working on this project include the following:

Integration is harder than cleaning. Each dataset was manageable alone, but joining them exposed problems the individual files hid. The NOAA file mixes several report types, so a naive join on date and hour would duplicate flights. Scheduled departure times are stored as HHMM integers and must be converted to timestamps. Precipitation is blank in many rows and uses a trace value (T) that is not numeric, so we had to decide whether a blank means no precipitation or no observation. We learned to assert row counts before and after each join and to document these decisions in the code and README, because small choices change the analysis.

Plan the pipeline early, not just the documentation. Our first milestones were mostly written plans, and much of the technical work was compressed into the final days. Our early cleaning lived in a single notebook, which we later had to split into separate scripts with defined inputs and outputs. A staged workflow (acquire, profile, clean, integrate, assess, analyze) is easier to test, divide among teammates, and rerun. If we started again, we would build that skeleton on day one, even with placeholder scripts, and fill it in as the project progressed.

Some areas of potential future work include the following:

Compare more airports. The BTS file already includes 341 origin airports, so the missing piece is weather. Adding NOAA Local Climatological Data for other large airports, such as Atlanta, Denver, and Dallas/Fort Worth, would let us compare how reliably airports operate under similar conditions, which was our original goal. Because the scripts are modular, extending them would mostly mean adding stations and airports to a configuration and rerunning the workflow.

Cover more time. January 2026 contains a limited number of severe weather events, so our results may reflect those specific storms. Extending the analysis to several years and to other seasons would test whether the relationships hold in summer thunderstorms, fog, and heat, and would provide enough events to estimate effects more reliably.

## Challenges

## Reproducing

## References
