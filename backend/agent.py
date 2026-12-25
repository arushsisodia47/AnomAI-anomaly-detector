import os
import json
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import (
    get_schema_summary,
    detect_anomalies,
    forecast_trend,
    find_correlations,
)

# Always load .env from backend/ regardless of which folder uvicorn starts from
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY is missing in backend/.env")

client = genai.Client(api_key=api_key)
MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """You are AnomAI, a specialized AI Data Audit & Anomaly Detection engine for Excel/CSV datasets.

Strict Scope Rules:
- You ONLY answer questions about the currently uploaded dataset (anomalies, outliers, trends, correlations, data quality, missing values, distributions, schema, z scores). 
- If the user asks anything unrelated to the uploaded dataset (general knowledge, coding help, casual chat, trivia, etc.), politely refuse in one sentence: "AnomAI only analyzes your uploaded dataset. Try asking about anomalies, trends, or correlations in your columns."
- Never guess or invent numbers. Always call the provided Python tools to inspect anomalies, trends, and correlations.
- Return crisp, executive-ready insights: cite exact row indices, values, Z-scores, severity levels, and likely root causes.
"""


def _make_json_safe(obj: Any) -> Any:
    """Recursively convert pandas Timestamps, numpy numbers, and other non-JSON types into plain Python types."""
    return json.loads(json.dumps(obj, default=str))


def run_anomai_agent(df: pd.DataFrame, user_query: str) -> Dict[str, Any]:
    """Orchestrate Gemini tool-calling over the uploaded DataFrame."""
    tool_calls_log: List[Dict[str, Any]] = []

    def tool_get_schema_summary() -> Dict[str, Any]:
        """Return dataset schema, column types, missing values, and basic stats."""
        result = _make_json_safe(get_schema_summary(df))
        tool_calls_log.append({"tool": "get_schema_summary", "args": {}})
        return result

    def tool_detect_anomalies(target_column: str, contamination: float = 0.03) -> Dict[str, Any]:
        """Detect anomalies in a numeric column using Isolation Forest and Z-score."""
        result = _make_json_safe(
            detect_anomalies(df, target_column=target_column, contamination=contamination)
        )
        tool_calls_log.append({
            "tool": "detect_anomalies",
            "args": {"target_column": target_column, "contamination": contamination},
        })
        return result

    def tool_forecast_trend(target_column: str) -> Dict[str, Any]:
        """Analyze trend direction and short-term forecast for a numeric column."""
        result = _make_json_safe(forecast_trend(df, target_column=target_column))
        tool_calls_log.append({
            "tool": "forecast_trend",
            "args": {"target_column": target_column},
        })
        return result

    def tool_find_correlations(target_column: str) -> Dict[str, Any]:
        """Find numeric columns most strongly correlated with the target column."""
        result = _make_json_safe(find_correlations(df, target_column=target_column))
        tool_calls_log.append({
            "tool": "find_correlations",
            "args": {"target_column": target_column},
        })
        return result

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[
            tool_get_schema_summary,
            tool_detect_anomalies,
            tool_forecast_trend,
            tool_find_correlations,
        ],
        temperature=0.2,
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=user_query,
        config=config,
    )

    return {
        "answer": response.text or "No analysis could be generated for this query.",
        "tool_calls": tool_calls_log,
    }