"""Write a data dictionary and JSON-LD metadata (schema.org + DCAT terms) for the cleaned and integrated datasets."""

import json
from pathlib import Path

import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
CLEAN= ROOT/"data" /"clean"
OUTPUT=ROOT/"metadata"
DATASETS= {
    "flights_ord_jan2026_clean.csv": {
        "name": "BTS O'Hare departures, January 2026",
        "description": "Scheduled departures from ORD, including canceled flights.",
        "source": "https://transtats.bts.gov/ontime/",
    },
    "airports_ord_clean.csv": {
        "name": "OpenFlights O'Hare airport information",
        "description": "Airport identifiers, coordinates, and time zone for ORD.",
        "source": "https://openflights.org/data.php",
    },
    "weather_ord_jan2026_clean.csv": {
        "name": "NOAA O'Hare weather, January 2026",
        "description": "LCDv2 observations from station USW00094846.",
        "source": (
            "https://www.ncei.noaa.gov/products/"
            "land-based-station/local-climatological-data"
        ),
    },
}
FIELDS = {
    "FL_DATE": ("Scheduled flight date.", "calendar date"),
    "OP_UNIQUE_CARRIER":("BTS carrier code.", "code"),
    "OP_CARRIER_FL_NUM":("Carrier flight number.", "identifier"),
    "ORIGIN_AIRPORT_ID":("BTS origin airport ID.", "identifier"),
    "ORIGIN_AIRPORT_SEQ_ID": (
        "BTS origin airport ID for a version of its attributes.",
        "identifier",
    ),
    "ORIGIN_CITY_MARKET_ID": ("BTS origin city-market ID.", "identifier"),
    "ORIGIN": ("Origin airport IATA code.", "code"),
    "DEST_AIRPORT_ID": ("BTS destination airport ID.", "identifier"),
    "DEST_AIRPORT_SEQ_ID": (
        "BTS destination airport ID for a version of its attributes.",
        "identifier",
    ),
    "DEST_CITY_MARKET_ID": ("BTS destination city-market ID.", "identifier"),
    "DEST": ("Destination airport IATA code.", "code"),
    "CRS_DEP_TIME": (
        "Scheduled local departure time, such as 700 for 07:00.",
        "HHMM",
    ),
    "DEP_TIME": ("Actual local departure time.", "HHMM"),
    "DEP_DELAY": (
        "Actual minus scheduled departure time; negative means early.",
        "minutes",
    ),
    "DEP_DEL15": (
        "1 means departure delay of at least 15 minutes; 0 means below 15.",
        "binary code",
    ),
    "CANCELLED": ("1 means canceled; 0 means not canceled.", "binary code"),
    "CANCELLATION_CODE": ("BTS reason for cancellation.", "code"),
    "iata": ("Three-letter airport IATA code.", "code"),
    "icao": ("Four-letter airport ICAO code.", "code"),
    "name": ("Airport name.", "text"),
    "latitude": ("Airport latitude; positive means north.", "decimal degrees"),
    "longitude": ("Airport longitude; negative means west.", "decimal degrees"),
    "timezone": ("IANA time zone, such as America/Chicago.", "time zone"),
    "STATION": ("NOAA weather station identifier.", "identifier"),
    "DATE": (
        "Original weather observation timestamp; verify time basis during integration.",
        "date and time",
    ),
    "REPORT_TYPE": ("NOAA weather report-type code.", "code"),
    "SOURCE": ("NOAA observation source code.", "code"),
    "HourlyDryBulbTemperature": ("Dry-bulb air temperature.", "degrees Celsius"),
    "HourlyPrecipitation": (
        "Hourly precipitation; T means trace and blank means missing or unreported.",
        "millimeters or trace code",
    ),
    "HourlyWindSpeed": ("Wind speed.", "meters per second"),
    "HourlyVisibility": ("Horizontal visibility.", "kilometers"),
}


REPO = "https://github.com/MatthewPGong/IS-477-CEG-Group"
CONTACT = {
    "@type": "vcard:Kind",
    "vcard:fn": "IS 477 CEG Group (Matthew Gong, Alex Von Holten, Saanvi Sharma, Inseo Song)",
    "vcard:hasURL": REPO,
}
EXTRA = {
    "flights_ord_jan2026_clean.csv": {
        "keywords": ["flight delays", "O'Hare", "BTS on-time performance", "cancellations"],
        "license": "U.S. federal government data (BTS); no separate license stated by the source",
    },
    "airports_ord_clean.csv": {
        "keywords": ["airports", "OpenFlights", "IATA code", "time zone"],
        "license": "https://opendatacommons.org/licenses/odbl/1-0/",
    },
    "weather_ord_jan2026_clean.csv": {
        "keywords": ["weather", "NOAA", "local climatological data", "visibility", "precipitation"],
        "license": "Public domain (NOAA NCEI Open Data Policy)",
    },
}
INTEGRATED = ROOT / "data" / "integrated" / "ord_jan2026_integrated.csv"


def main():
    for filename in DATASETS:
        if not (CLEAN/filename).is_file():
            raise SystemExit(f"Missing data/clean/{filename}. Run cleaning first.")

    dictionary_rows=[]
    metadata=[]

    for filename, info in DATASETS.items():
        path= CLEAN/ filename
        data= pd.read_csv(path, low_memory=False)

        unknown_columns=set(data.columns) - set(FIELDS)
        if unknown_columns:
            raise SystemExit(
                f"Add definitions for these columns in {filename}: "
                f"{sorted(unknown_columns)}"
            )

        variables=[]

        for column in data.columns:
            description, unit = FIELDS[column]

            dictionary_rows.append({
                "dataset": filename,
                "column": column,
                "description": description,
                "unit_or_format": unit,
                "inferred_pandas_dtype": str(data[column].dtype),
                "missing_count": int(data[column].isna().sum()),
            })
            variables.append({
                "@type": "PropertyValue",
                "name": column,
                "description": description,
                "unitText": unit,
            })

        extra = EXTRA[filename]
        metadata.append({
            "@type": ["Dataset", "dcat:Dataset"],
            "name":info["name"],
            "dct:title": info["name"],
            "description": info["description"],
            "dct:description": info["description"],
            "identifier": REPO + "/blob/main/data/clean/" + filename,
            "dct:identifier": REPO + "/blob/main/data/clean/" + filename,
            "keywords": extra["keywords"],
            "dcat:keyword": extra["keywords"],
            "license": extra["license"],
            "dct:license": extra["license"],
            "dcat:contactPoint": CONTACT,
            "isBasedOn": info["source"],
            "spatialCoverage": {
                "@type": "Place",
                "name": "Chicago O'Hare International Airport",
            },
            "variableMeasured": variables,
            "distribution": {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": "../data/clean/" + filename,
            },
            "additionalProperty": [
                {
                    "@type": "PropertyValue",
                    "name": "row_count",
                    "value": len(data),
                },
                {
                    "@type": "PropertyValue",
                    "name": "column_count",
                    "value": len(data.columns),
                },
            ],
        })

    if INTEGRATED.is_file():
        merged = pd.read_csv(INTEGRATED, low_memory=False)
        title = "ORD flights integrated with airport and weather data, January 2026"
        desc = ("Cleaned ORD departures joined to the OpenFlights airport record "
                "(ORIGIN = iata) and the most recent hourly NOAA report before scheduled "
                "departure (90 minute tolerance). Built by scripts/04_integrate.py.")
        ident = REPO + "/blob/main/data/integrated/" + INTEGRATED.name
        kw = ["data integration", "flight delays", "weather", "O'Hare"]
        lic = "Derived from the three datasets above; see the Licenses section of the README"
        merged_vars = []
        for column in merged.columns:
            description, unit = FIELDS.get(
                column, ("Merged or derived column, see scripts/04_integrate.py.", "see script")
            )
            merged_vars.append({
                "@type": "PropertyValue",
                "name": column,
                "description": description,
                "unitText": unit,
            })
        metadata.append({
            "@type": ["Dataset", "dcat:Dataset"],
            "name": title,
            "dct:title": title,
            "description": desc,
            "dct:description": desc,
            "identifier": ident,
            "dct:identifier": ident,
            "keywords": kw,
            "dcat:keyword": kw,
            "license": lic,
            "dct:license": lic,
            "dcat:contactPoint": CONTACT,
            "isBasedOn": [info["source"] for info in DATASETS.values()],
            "variableMeasured": merged_vars,
            "distribution": {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": "../data/integrated/" + INTEGRATED.name,
            },
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "row_count", "value": len(merged)},
                {"@type": "PropertyValue", "name": "column_count", "value": len(merged.columns)},
            ],
        })
        for column in merged.columns:
            description, unit = FIELDS.get(
                column, ("Merged or derived column, see scripts/04_integrate.py.", "see script")
            )
            dictionary_rows.append({
                "dataset": INTEGRATED.name,
                "column": column,
                "description": description,
                "unit_or_format": unit,
                "inferred_pandas_dtype": str(merged[column].dtype),
                "missing_count": int(merged[column].isna().sum()),
            })

    OUTPUT.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(dictionary_rows).to_csv(
        OUTPUT / "data_dictionary.csv",
        index=False,
    )

    catalog = {
        "@context": [
            "https://schema.org",
            {
                "dcat": "http://www.w3.org/ns/dcat#",
                "dct": "http://purl.org/dc/terms/",
                "vcard": "http://www.w3.org/2006/vcard/ns#",
            },
        ],
        "@type": ["DataCatalog", "dcat:Catalog"],
        "name": "O'Hare flight and weather datasets",
        "dataset": metadata,
    }

    (OUTPUT/"datasets.jsonld").write_text(
        json.dumps(catalog, indent=2) + "\n",
        encoding="utf-8",
    )

    print("Saved metadata/data_dictionary.csv")
    print("Saved metadata/datasets.jsonld")


if __name__ == "__main__":
    main()
