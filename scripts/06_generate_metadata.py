"""Generate documentation for the three cleaned datasets.

Run after cleaning:
    python scripts/generate_metadata.py

Requires pandas.
Outputs:
    metadata/data_dictionary.csv
    metadata/datasets.jsonld
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUTPUT = ROOT / "metadata"

# Each cleaned dataset and its original source.
DATASETS = {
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

# Column definitions and units for the cleaned source files.
FIELDS = {
    "FL_DATE": ("Scheduled flight date.", "calendar date"),
    "OP_UNIQUE_CARRIER": ("BTS carrier code.", "code"),
    "OP_CARRIER_FL_NUM": ("Carrier flight number.", "identifier"),
    "ORIGIN_AIRPORT_ID": ("BTS origin airport ID.", "identifier"),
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


def main():
    # Check inputs before generating any documentation.
    for filename in DATASETS:
        if not (CLEAN / filename).is_file():
            raise SystemExit(f"Missing data/clean/{filename}. Run cleaning first.")

    dictionary_rows = []
    metadata = []

    for filename, info in DATASETS.items():
        path = CLEAN / filename
        data = pd.read_csv(path, low_memory=False)

        unknown_columns = set(data.columns) - set(FIELDS)
        if unknown_columns:
            raise SystemExit(
                f"Add definitions for these columns in {filename}: "
                f"{sorted(unknown_columns)}"
            )

        variables = []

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

        metadata.append({
            "@type": "Dataset",
            "name": info["name"],
            "description": info["description"],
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

    OUTPUT.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(dictionary_rows).to_csv(
        OUTPUT / "data_dictionary.csv",
        index=False,
    )

    catalog = {
        "@context": "https://schema.org",
        "@type": "DataCatalog",
        "name": "O'Hare flight and weather source datasets",
        "dataset": metadata,
    }

    (OUTPUT / "datasets.jsonld").write_text(
        json.dumps(catalog, indent=2) + "\n",
        encoding="utf-8",
    )

    print("Saved metadata/data_dictionary.csv")
    print("Saved metadata/datasets.jsonld")


if __name__ == "__main__":
    main()
