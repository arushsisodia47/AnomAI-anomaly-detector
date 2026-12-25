# AnomAI — AI-Powered Data Audit & Anomaly Detection Tool

**AnomAI** is a full-stack spreadsheet auditing and anomaly detection tool that combines **deterministic Python/Pandas math** with a **domain-locked Gemini AI analyst**. Upload any `.xlsx`, `.xls`, or `.csv` file to automatically flag statistical outliers, visualize anomaly timelines, and ask natural-language questions backed by real Python tool executions.

---

## Live Demo

- **Frontend (Vercel):** [https://anom-ai-anomaly-detector.vercel.app/](https://anom-ai-anomaly-detector.vercel.app/)
- **Backend API (Render):** [https://anomai-anomaly-detector.onrender.com](https://anomai-anomaly-detector.onrender.com)

> **Note on Cold Starts (Render Free Tier):** The backend is hosted on Render's free tier, which spins down after ~15 minutes of inactivity. **The very first upload or request after a break may take ~40–50 seconds** while the server wakes up—after that, responses are fast.

---

## Try It With Sample Datasets

Don't have a spreadsheet handy? Click any button below to download a sample dataset and upload it directly to **AnomAI**—**or feel free to upload any custom `.xlsx`, `.xls`, or `.csv` MsExcel file of your choice!**

| Dataset | What it tests | Download |
| :--- | :--- | :---: |
| **Sales Trend 2026** | Festive spikes, discount glitches, carrier overcharges, and returns surges | [![Download](https://img.shields.io/badge/Download-XLSX-0F766E?style=for-the-badge&logo=microsoftexcel&logoColor=white)](https://github.com/arushsisodia47/AnomAI-anomaly-detector/raw/main/sample_data/anomai_sales_trend_2026.xlsx) |
| **UPI / Transactions** | High-value transfers, late-night spikes, and duplicate charges | [![Download](https://img.shields.io/badge/Download-XLSX-0F766E?style=for-the-badge&logo=microsoftexcel&logoColor=white)](https://github.com/arushsisodia47/AnomAI-anomaly-detector/raw/main/sample_data/transactions.xlsx) |
| **Server Metrics** | CPU/memory spikes, latency jumps, and downtime drops | [![Download](https://img.shields.io/badge/Download-XLSX-0F766E?style=for-the-badge&logo=microsoftexcel&logoColor=white)](https://github.com/arushsisodia47/AnomAI-anomaly-detector/raw/main/sample_data/server_metrics.xlsx) |

---

## Key Features

- **Deterministic Anomaly Detection (No Hallucinated Math):** Uses **Pandas**, **Z-scores**, and **Isolation Forest** locally in Python to compute exact outlier counts, anomaly rates, correlations, and trends.
- **Domain-Locked Gemini AI Agent:** Orchestrates Python backend tools (`detect_anomalies`, `forecast_trend`, `find_correlations`) via the **Gemini API** and explains findings strictly from the computed results.
- **Interactive Anomaly Schema Matrix:** Visualizes every column's health (`HEALTHY` vs `CRITICAL`) with max sigma scores—click any node to investigate it automatically.
- **Outlier Timeline Chart:** Interactive **Recharts** line chart highlighting detected anomalies (`$|Z\text{-score}| > 3$`) directly on the time/row series.
- **Multi-File Sidebar & Session Persistence:** Upload multiple sheets and switch between them smoothly. Browser `localStorage` keeps your uploaded sheet summaries and AI investigations intact across page refreshes *(re-upload required if the backend server restarts)*.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React, Vite, Recharts, Lucide React, `react-markdown`, Axios |
| **Backend** | FastAPI, Python 3.12, Uvicorn |
| **Data & ML Engine** | Pandas, NumPy, Scikit-learn (Isolation Forest), OpenPyXL |
| **AI Orchestration** | Google Gemini API (Function Calling / Tool Use) |
| **Deployment** | Vercel (Frontend), Render (Backend) |

---

## Project Structure

```text
AnomAI-anomaly-detector/
├── backend/
│   ├── main.py             # FastAPI endpoints (/upload, /analyze, /series)
│   ├── agent.py            # Gemini AI orchestration & tool-calling loop
│   ├── tools.py            # Pandas/Z-score/Isolation Forest math engine
│   └── requirements.txt    # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── App.jsx         # Main React dashboard, sidebar & charts
│   │   └── ...
│   └── package.json        # Node dependencies
├── sample_data/
│   ├── anomai_sales_trend_2026.xlsx
│   ├── transactions.xlsx
│   └── server_metrics.xlsx
├── .gitignore
└── README.md
```

---

## Run Locally

### 1. Clone the repository
```bash
git clone https://github.com/arushsisodia47/AnomAI-anomaly-detector.git
cd AnomAI-anomaly-detector
```

### 2. Backend Setup (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```
Create a `.env` file inside `backend/`:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
Start the backend server:
```bash
uvicorn main:app --reload --port 8000
```

### 3. Frontend Setup (React + Vite)
Open a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173/` in your browser.

---

## Known Limitations (V1)

- **Cold starts:** Free-tier Render backend takes ~40–50 seconds to wake up after inactivity.
- **In-memory sessions:** Uploaded DataFrames live in backend RAM (`SESSIONS`). If the Render instance restarts, clear the sidebar and re-upload your file to run new queries.
- **API demand spikes:** Occasionally, the Gemini API may return a temporary `503 UNAVAILABLE` error during peak load; retrying after 10–15 seconds usually resolves it.
