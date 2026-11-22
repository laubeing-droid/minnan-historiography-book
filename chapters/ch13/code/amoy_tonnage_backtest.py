"""Rolling one-year forecasts on the published Amoy Customs annual totals."""
import csv
import json
from pathlib import Path
from statistics import mean

DATA = Path(__file__).resolve().parents[2] / "ch12/data/amoy_customs_tonnage_1899_1933.csv"
METHODS = ("last_value", "drift", "diff_ar1_conditional_ols")


def forecast(train):
    changes = [new - old for old, new in zip(train, train[1:])]
    x, y = changes[:-1], changes[1:]
    mx, my = mean(x), mean(y)
    variance = sum((value - mx) ** 2 for value in x)
    if not variance:
        raise ValueError("previous differences are constant; AR(1) not fitted")
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / variance
    return (train[-1], train[-1] + mean(changes),
            train[-1] + my + slope * (changes[-1] - mx))


def run(records):
    years, totals = zip(*records)
    if years != tuple(range(1899, 1934)) or min(totals) <= 0:
        raise ValueError("expected complete annual published totals, 1899–1933")
    rows = []
    for start in range(25, len(records)):
        predicted = forecast(totals[:start])
        actual = totals[start]
        rows.append({
            "origin_year": years[start - 1],
            "target_year": years[start],
            "training_observations": start,
            "reported_tons": actual,
            "forecast_tons": dict(zip(METHODS, map(lambda n: round(n, 6), predicted))),
            "absolute_error_tons": dict(zip(METHODS, (abs(x - actual) for x in predicted))),
        })
    windows = {"1924–1931": rows[:8], "1924–1933": rows}
    summary = {
        name: {
            "n": len(batch),
            "mae_tons": {m: round(mean(row["absolute_error_tons"][m] for row in batch), 2)
                         for m in METHODS},
        }
        for name, batch in windows.items()
    }
    for row in rows:
        row["absolute_error_tons"] = {m: round(n, 6) for m, n in row["absolute_error_tons"].items()}
    return {
        "analysis": "retrospective_ordered_one_step_expanding_origin",
        "source": "1935 Fujian foreign trade statistics, Table I 24, printed p.60",
        "input": "reported_tons; no imputation or scaling; no parameter selection",
        "units": "vessel tons",
        "main_window": "1924–1931",
        "sensitivity_window": "1924–1933",
        "summary": summary,
        "forecasts": rows,
    }


def main():
    with DATA.open(encoding="utf-8", newline="") as file:
        records = [(int(row["year"]), int(row["reported_tons"])) for row in csv.DictReader(file)]
    print(json.dumps(run(records), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
