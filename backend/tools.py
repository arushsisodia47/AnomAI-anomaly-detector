import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from typing import Dict, Any, List


def get_schema_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """Returns a compact summary of the dataset for the AI agent."""
    columns = []
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        col_info = {
            "name": col,
            "dtype": str(df[col].dtype),
            "missing_values": null_count,
            "missing_pct": round((null_count / len(df)) * 100, 2) if len(df) > 0 else 0,
            "unique_values": int(df[col].nunique(dropna=True)),
        }
        if pd.api.types.is_numeric_dtype(df[col]):
            series = df[col].dropna()
            if not series.empty:
                col_info.update({
                    "min": round(float(series.min()), 4),
                    "max": round(float(series.max()), 4),
                    "mean": round(float(series.mean()), 4),
                    "median": round(float(series.median()), 4),
                })
        columns.append(col_info)

    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": columns,
        "sample_rows": df.head(5).fillna("NULL").to_dict(orient="records"),
    }


def detect_anomalies(
    df: pd.DataFrame,
    target_column: str,
    contamination: float = 0.03,
) -> Dict[str, Any]:
    """
    Runs hybrid anomaly detection (Z-score + IQR + Isolation Forest)
    on a single numeric column and returns the top offending rows.
    """
    if target_column not in df.columns:
        return {"error": f"Column '{target_column}' not found."}
    if not pd.api.types.is_numeric_dtype(df[target_column]):
        return {"error": f"Column '{target_column}' is not numeric."}

    series = df[target_column].dropna()
    if len(series) < 5:
        return {"error": f"Not enough data points in '{target_column}'."}

    mean = float(series.mean())
    std = float(series.std()) if series.std() != 0 else 1.0
    q1 = float(series.quantile(0.25))
    q3 = float(series.quantile(0.75))
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    # Isolation Forest
    iso = IsolationForest(contamination=min(max(contamination, 0.005), 0.2), random_state=42)
    preds = iso.fit_predict(series.values.reshape(-1, 1))
    iso_anomalies = set(series.index[preds == -1].tolist())

    flagged: List[Dict[str, Any]] = []
    for idx, val in series.items():
        z_score = abs((float(val) - mean) / std)
        is_iqr = val < lower_bound or val > upper_bound
        is_iso = idx in iso_anomalies

        if is_iso or z_score >= 3.0 or is_iqr:
            severity = "CRITICAL" if z_score >= 4.0 else "HIGH" if z_score >= 2.8 else "MODERATE"
            flagged.append({
                "row_index": int(idx),
                "column": target_column,
                "value": round(float(val), 4),
                "expected_mean": round(mean, 4),
                "z_score": round(z_score, 2),
                "severity": severity,
                "detected_by": [
                    name for name, hit in [
                        ("IsolationForest", is_iso),
                        ("Z-Score", z_score >= 3.0),
                        ("IQR", is_iqr),
                    ] if hit
                ],
            })

    flagged.sort(key=lambda x: x["z_score"], reverse=True)

    return {
        "column": target_column,
        "total_rows_checked": int(len(series)),
        "total_anomalies_found": len(flagged),
        "anomaly_rate_pct": round((len(flagged) / len(series)) * 100, 2),
        "expected_range_iqr": [round(lower_bound, 2), round(upper_bound, 2)],
        "top_anomalies": flagged[:15],
    }


def forecast_trend(
    df: pd.DataFrame,
    target_column: str,
    periods_ahead: int = 5,
) -> Dict[str, Any]:
    """
    Computes a simple linear trend projection + moving average baseline
    for rise/fall forecasting.
    """
    if target_column not in df.columns:
        return {"error": f"Column '{target_column}' not found."}
    if not pd.api.types.is_numeric_dtype(df[target_column]):
        return {"error": f"Column '{target_column}' is not numeric."}

    y = df[target_column].dropna().values.astype(float)
    if len(y) < 5:
        return {"error": "Need at least 5 numeric rows to forecast."}

    x = np.arange(len(y))
    slope, intercept = np.polyfit(x, y, 1)

    future_x = np.arange(len(y), len(y) + periods_ahead)
    forecast = [round(float(slope * fx + intercept), 4) for fx in future_x]

    direction = "UPWARD" if slope > 0 else "DOWNWARD" if slope < 0 else "FLAT"
    pct_change = ((forecast[-1] - y[-1]) / abs(y[-1]) * 100) if y[-1] != 0 else 0.0

    window = min(5, len(y))
    moving_avg = round(float(np.mean(y[-window:])), 4)

    return {
        "column": target_column,
        "trend_direction": direction,
        "slope_per_row": round(float(slope), 4),
        "last_observed_value": round(float(y[-1]), 4),
        "recent_moving_avg": moving_avg,
        "forecast_next_periods": forecast,
        "projected_change_pct": round(float(pct_change), 2),
    }


def find_correlations(df: pd.DataFrame, target_column: str) -> Dict[str, Any]:
    """Finds top numeric columns correlated with the target column."""
    if target_column not in df.columns:
        return {"error": f"Column '{target_column}' not found."}

    numeric_df = df.select_dtypes(include=[np.number])
    if target_column not in numeric_df.columns or numeric_df.shape[1] < 2:
        return {"error": "Need at least 2 numeric columns to compute correlations."}

    corr = numeric_df.corr()[target_column].drop(target_column).dropna()
    sorted_corr = corr.reindex(corr.abs().sort_values(ascending=False).index)

    return {
        "target_column": target_column,
        "correlations": [
            {"column": str(col), "pearson_r": round(float(val), 4)}
            for col, val in sorted_corr.head(10).items()
        ],
    }