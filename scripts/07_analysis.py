import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


WEATHER_COLUMNS = [
    "low_visibility",
    "precip_any",
    "strong_wind",
    "poor_weather",
]


def build_findings(df):
    delay = pd.to_numeric(df["DEP_DELAY"], errors="coerce")
    cancelled = pd.to_numeric(df["CANCELLED"], errors="coerce").eq(1)
    weather = df[WEATHER_COLUMNS].astype("boolean")

    cohorts = {
        "delay_ge_60_or_cancelled": delay.ge(60) | cancelled,
        "delay_le_60_non_cancelled": delay.le(60) & ~cancelled,
    }

    rows = []
    clear_counts = {}

    def add_row(analysis, group, measure, count, denominator, **values):
        rows.append({
            "analysis": analysis,
            "group": group,
            "measure": measure,
            "count": count,
            "denominator": denominator,
            "proportion": count / denominator if denominator else None,
            "mean_delay_minutes": values.get("mean_delay_minutes"),
            "median_delay_minutes": values.get("median_delay_minutes"),
        })

    for group_name, cohort in cohorts.items():
        for column in WEATHER_COLUMNS:
            denominator = int(cohort.sum())
            count = int(
                (cohort & weather[column].eq(True).fillna(False)).sum()
            )
            add_row(
                "weather_prevalence",
                group_name,
                column,
                count,
                denominator,
            )

        clear = (
            cohort
            & weather.notna().all(axis=1)
            & weather.eq(False).all(axis=1)
        )
        clear_counts[group_name] = int(clear.sum())
        add_row(
            "weather_prevalence",
            group_name,
            "clear_weather",
            int(clear.sum()),
            int(cohort.sum()),
        )

    all_clear = weather.notna().all(axis=1) & weather.eq(False).all(axis=1)
    add_row(
        "weather_prevalence",
        "all_flights",
        "clear_weather",
        int(all_clear.sum()),
        len(df),
    )

    delayed_poor_weather = int(
        (cohorts["delay_ge_60_or_cancelled"]
         & weather["poor_weather"].eq(True).fillna(False)).sum()
    )
    other_poor_weather = int(
        (cohorts["delay_le_60_non_cancelled"]
         & weather["poor_weather"].eq(True).fillna(False)).sum()
    )
    add_row(
        "weather_prevalence",
        "combined_groups",
        "delayed_or_cancelled_share_of_poor_weather",
        delayed_poor_weather,
        delayed_poor_weather + other_poor_weather,
    )

    add_row(
        "weather_prevalence",
        "clear_weather",
        "delayed_or_cancelled_share",
        clear_counts["delay_ge_60_or_cancelled"],
        int(all_clear.sum()),
    )

    delay_data = pd.DataFrame({
        "DEP_DELAY": delay,
        "poor_weather": weather["poor_weather"],
    }).dropna()
    for weather_value, group_name in [(False, "clear"), (True, "poor_weather")]:
        group_delays = delay_data.loc[
            delay_data["poor_weather"].eq(weather_value), "DEP_DELAY"
        ]
        add_row(
            "departure_delay",
            group_name,
            "delay_summary",
            int(group_delays.count()),
            None,
            mean_delay_minutes=group_delays.mean(),
            median_delay_minutes=group_delays.median(),
        )

    return pd.DataFrame(rows), delay, weather


def save_figure(delay, weather, output_path):
    plot_data = pd.DataFrame({
        "DEP_DELAY": delay,
        "poor_weather": weather["poor_weather"].map({False: "No", True: "Yes"}),
    }).dropna()

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.boxplot(
        x="poor_weather",
        y="DEP_DELAY",
        data=plot_data,
        order=["No", "Yes"],
        showfliers=False,
        ax=ax,
    )
    ax.set_title("Departure Delays Grouped By Weather Conditions")
    ax.set_xlabel("Poor Weather")
    ax.set_ylabel("Departure Delay (minutes)")
    ax.set_ylim(-30, 120)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Analyze ORD flight delays by weather conditions."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=root / "data" / "integrated" / "ord_jan2026_integrated.csv",
        help="Input integrated flights CSV.",
    )
    parser.add_argument(
        "--figure",
        type=Path,
        default=root / "output.png",
        help="Path for the saved delay boxplot.",
    )
    parser.add_argument(
        "--table",
        type=Path,
        default=root / "results" / "findings_tables.csv",
        help="Path for the computed findings table.",
    )
    args = parser.parse_args()

    required = {"DEP_DELAY", "CANCELLED", *WEATHER_COLUMNS}
    df = pd.read_csv(args.input, low_memory=False)
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError(f"Input CSV is missing required columns: {missing}")

    findings, delay, weather = build_findings(df)
    args.figure.parent.mkdir(parents=True, exist_ok=True)
    args.table.parent.mkdir(parents=True, exist_ok=True)
    save_figure(delay, weather, args.figure)
    findings.to_csv(args.table, index=False)
    print(f"Figure saved to: {args.figure.resolve()}")
    print(f"Findings table saved to: {args.table.resolve()}")


if __name__ == "__main__":
    main()
