import io
import uuid
from typing import Dict
import numpy as np
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from tools import get_schema_summary, detect_anomalies
from agent import run_anomai_agent
from db import init_db, save_session, load_session

app = FastAPI(title="AnomAI API", version="1.0.0")

# Create the Postgres table on startup (if DATABASE_URL is set)
init_db()

# Allow React/Vite dev server to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory cache for uploaded datasets (keyed by session_id)
DATASETS: Dict[str, pd.DataFrame] = {}


def get_session_df(session_id: str):
    """Check RAM first; if Render restarted, reload from Neon PostgreSQL."""
    if session_id in DATASETS:
        return DATASETS[session_id]

    df, _filename = load_session(session_id)
    if df is not None:
        DATASETS[session_id] = df
        return df

    return None


class AnalyzeRequest(BaseModel):
    session_id: str
    query: str


@app.get("/")
def health_check():
    return {"status": "online", "service": "AnomAI Backend"}


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Accepts .xlsx, .xls, or .csv, parses into Pandas, saves to Neon DB, and returns schema + quick anomaly radar."""
    filename = (file.filename or "").lower()
    if not (filename.endswith(".xlsx") or filename.endswith(".xls") or filename.endswith(".csv")):
        raise HTTPException(status_code=400, detail="Only .xlsx, .xls, or .csv files are supported.")

    try:
        contents = await file.read()
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    if df.empty:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    session_id = str(uuid.uuid4())
    DATASETS[session_id] = df
    save_session(session_id, file.filename, df)

    schema = get_schema_summary(df)

    # Pre-scan numeric columns so the Anomaly Matrix UI lights up immediately
    column_health = []
    for col in df.select_dtypes(include="number").columns:
        scan = detect_anomalies(df, col)
        top_z = scan["top_anomalies"][0]["z_score"] if scan.get("top_anomalies") else 0
        column_health.append({
            "column": col,
            "anomalies_found": scan.get("total_anomalies_found", 0),
            "anomaly_rate_pct": scan.get("anomaly_rate_pct", 0),
            "max_z_score": top_z,
            "status": "CRITICAL" if top_z >= 4.0 else "HIGH" if top_z >= 2.8 else "HEALTHY",
        })

    return {
        "session_id": session_id,
        "filename": file.filename,
        "schema": schema,
        "column_health": column_health,
    }


@app.post("/analyze")
def analyze_dataset(req: AnalyzeRequest):
    """Runs the Gemini tool-calling agent against the uploaded dataset."""
    df = get_session_df(req.session_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Session not found. Please upload a file first.")

    try:
        result = run_anomai_agent(df, req.query)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")


@app.get("/series/{session_id}/{column}")
def get_column_series(session_id: str, column: str):
    df = get_session_df(session_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Session not found")

    if column not in df.columns:
        raise HTTPException(status_code=404, detail="Column not found")

    series = pd.to_numeric(df[column], errors="coerce").dropna()
    if series.empty:
        return {"points": []}

    mean = series.mean()
    std = series.std() or 1.0
    z_scores = (series - mean) / std

    # Keep max 200 evenly spaced points so the browser stays fast
    if len(series) > 200:
        idx = np.linspace(0, len(series) - 1, 200, dtype=int)
        # Always include top outliers so spikes don't get skipped
        outlier_idx = np.where(np.abs(z_scores.values) > 3)[0][:25]
        selected = np.unique(np.concatenate([idx, outlier_idx]))
    else:
        selected = np.arange(len(series))

    points = []
    for i in selected:
        val = float(series.iloc[i])
        z = float(z_scores.iloc[i])
        points.append({
            "row": int(series.index[i]),
            "value": round(val, 2),
            "z_score": round(z, 2),
            "is_anomaly": abs(z) > 3,
        })

    return {"column": column, "points": points}