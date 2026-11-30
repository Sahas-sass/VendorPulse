# VendorPulse (ModelX 2.0)
> **Predictive Early-Warning Intelligence Platform for Hyper-Local Informal Vendor Liquidity Shielding**

[![ModelX 2.0](https://img.shields.io/badge/ModelX%202.0-Finals-00C853.svg)](https://github.com/Sahas-sass/VendorPulse)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com)
[![Expo](https://img.shields.io/badge/Expo%20SDK-58-000020.svg)](https://expo.dev)

> **📲 Android app:** [Download the VendorPulse APK](https://expo.dev/artifacts/eas/EM7on4SLQKKQxUpeeWmdFrtw5fhnNYC3uPflGASCR2k.apk) · uses the hosted API at `vendorpulse-api-4siq.onrender.com`

---

## 📌 Overview

**VendorPulse** is an automated, multi-modal early-warning system designed specifically for **Micro-Finance NGO Field Outreach Coordinators** operating in high-density urban commercial zones (focused on Colombo 01–15, Sri Lanka, e.g., Pettah, Maradana, Fort).

In informal street markets, vendors operate strictly on daily cash-flow: **today’s profits fund tomorrow’s inventory**. When acute, localized disruptions strike—such as sudden flash flooding, unannounced municipal road closures, or spontaneous bus transit strikes—pedestrian foot traffic collapses. Lacking institutional buffers, informal hawkers are forced to borrow from predatory local money-lenders charging ruinous interest rates (10% to 20% weekly), destroying months of economic progress in a single weekend.

### The Paradigm Shift
Traditional micro-finance institutions and relief agencies act **retroactively**—providing assistance only after vendors default or enter debt traps. **VendorPulse shifts coordinators from reactive recovery to proactive shielding**, delivering 24-to-72-hour cash-flow collapse predictions that allow zero-interest bridge micro-loans to be authorized and dispatched *before* the disruption hits.

---

## 📱 What's in the box

| Part | Folder | What it is |
| :--- | :--- | :--- |
| **Mobile app** | `mobile/` | Expo (React Native) app for field coordinators: sign in, threat map, 3-day zone forecasts with explanations, bridge-capital authorization, dispatch tracking, risk alerts. Installable Android APK, or run in **Expo Go**. |
| **API** | `backend/` | FastAPI service: authentication, predictions, scenarios, dispatch workflow, benchmarks. SQLite by default, Supabase optional. |
| **Data pipeline** | `data_pipeline/` | Weather (OpenWeatherMap → Open-Meteo fallback), Sri Lankan news RSS + rule-based NLP, corridor estimates, scenario simulator. |
| **ML engine** | `ml_engine/` | Multi-horizon quantile network (trained in PyTorch, served in NumPy), naïve and ARIMA baselines, evaluation. |
| **Docs** | `docs/` | Technical report and project summary PDF (`docs/VendorPulse_Project_Summary.pdf`). |

---

## 🏛️ System Architecture

```mermaid
flowchart LR
    subgraph Ingest [1. Ingestion]
        W[Weather<br/>OpenWeatherMap / Open-Meteo]
        N[News RSS<br/>Ada Derana, NewsFirst]
        S[Scenario Simulator<br/>scripted demo inputs]
    end
    subgraph Understand [2. Understanding]
        NLP[Gazetteer + keyword NLP<br/>zone, category, bus routes, severity]
        TR[Corridor estimate<br/>congestion and speed drop]
        NORM[Normalizer<br/>features per zone x next 3 days]
    end
    subgraph Predict [3. Prediction]
        ML[Quantile network<br/>P collapse, P50/P90 drop]
        XAI[Occlusion explanations<br/>+pts per signal]
        CAP[Bridge sizing<br/>per-vendor amount]
    end
    subgraph Act [4. Action]
        API[FastAPI + auth]
        DB[(SQLite / Supabase<br/>users, dispatches, prediction log)]
        APP[Expo mobile app]
    end
    W --> NORM
    N --> NLP --> NORM
    NLP --> TR --> NORM
    S --> NORM
    NORM --> ML --> XAI --> API
    ML --> CAP --> API
    API <--> DB
    API --> APP
```

---

## 🚀 Key Features

* **Two modes, always labelled.** *Live* uses real weather forecasts and news; *Scenario* replaces the inputs with a scripted situation (flash flood + strike, moderate rain, rain + strike, normal week). The model and workflow are identical, and the UI marks every scenario screen.
* **Multi-horizon forecasts.** For each zone: probability of cash-flow collapse (≥50% foot-traffic drop) on each of the next 3 trading days, plus P50/P90 expected drop.
* **Explainable.** Every prediction lists its drivers (e.g. "78 mm rain forecast for Wednesday · +99 pts", "Bus Route 138 suspended · +7 pts") and the news headlines behind them.
* **Compounding risk.** Moderate rain alone keeps Pettah near 0%; the same rain plus a bus strike pushes it to ~68%. Neither signal alone collapses trade.
* **Bridge-capital workflow.** Recommended amount per vendor (2 days of expected lost turnover), one-tap authorization, then *Authorized → Dispatched → Completed / Cancelled*, with the coordinator's identity on every record.
* **Accounts & security.** Email/password sign-up, PBKDF2-hashed passwords, revocable 30-day session tokens stored hashed on the server and in the phone's secure keystore; dispatch endpoints require sign-in.
* **Works in the field.** Last predictions cached on the phone for offline viewing, pull-to-refresh, background refresh every 10 min, local alerts when a zone newly turns CRITICAL (tap to open the zone).

---

## 📂 Repository Structure

```text
VendorPulse-ModelX/
├── mobile/                       # Expo app (SDK 58, Expo Router)
│   ├── src/app/(auth)/           # Sign in, create account
│   ├── src/app/(tabs)/           # Threats, Dispatches, Settings
│   ├── src/app/zone/[id].tsx     # Zone detail + authorize bridge capital
│   ├── src/lib/                  # API client, auth (SecureStore), app state, notifications
│   └── src/components/           # OpenStreetMap risk map, launch splash, forms, UI kit
├── backend/
│   ├── app/api/auth.py           # /api/auth/*  register, login, me, logout
│   ├── app/api/endpoints.py      # predictions, scenarios, dispatches, evaluation
│   ├── app/core/database.py      # SQLite / Supabase storage
│   ├── migrations/               # Supabase SQL (001 schema, 002 workflow, 003 auth)
│   └── tests/test_api.py         # pytest suite
├── data_pipeline/
│   ├── weather/weather_service.py
│   ├── nlp/                      # entity extractor + RSS scraper
│   ├── traffic/traffic_monitor.py
│   ├── scenarios.py              # scenario simulator
│   └── normalizer.py             # per-zone, per-horizon features
├── ml_engine/
│   ├── models/                   # training (PyTorch), NumPy inference, exported weights
│   ├── inference.py              # runtime predictor + explanations + bridge sizing
│   ├── baselines/                # naïve, ARIMA
│   └── evaluation/               # benchmark suite + results
└── docs/                         # technical report, 2-page summary
```

---

## 🛠️ Quickstart

### Prerequisites
Python 3.11+, Node.js 18+, and the **Expo Go** app on your phone ([Android](https://play.google.com/store/apps/details?id=host.exp.exponent) / [iOS](https://apps.apple.com/app/expo-go/id982107779)).

### 1. Backend
```bash
git clone https://github.com/Sahas-sass/VendorPulse.git
cd VendorPulse
python -m venv venv
venv\Scripts\activate                 # Linux/macOS: source venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env                  # optional: add OPENWEATHER_API_KEY

# Listen on all interfaces so your phone can reach it
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
API docs: `http://localhost:8000/docs`. Data is stored in `backend/vendorpulse.db` (SQLite).

### 2. Mobile app (Expo Go)
```bash
cd mobile
npm install
cp .env.example .env
# edit .env:  EXPO_PUBLIC_API_BASE=http://<your-computer-LAN-IP>:8000/api   (find it with ipconfig / ifconfig)
npx expo start
```
Scan the QR code with Expo Go (Android) or the Camera app (iOS). The phone and computer must be on the same Wi-Fi; on Windows, allow Python and Node through the firewall for *Private* networks. Create an account on first launch.

### 3. Tests & benchmarks
```bash
pytest backend/tests                  # API, auth and scenario behaviour
cd mobile && npx tsc --noEmit && npx expo lint

# Retrain / re-benchmark (needs PyTorch etc.)
pip install -r ml_engine/requirements-train.txt
python -m ml_engine.models.risk_forecaster        # train
python -m ml_engine.models.export_weights         # export to NumPy + parity check
python -m ml_engine.evaluation.evaluate_models    # benchmarks vs naïve & ARIMA
```

---

## 🔌 API

| Method | Path | Sign-in | Purpose |
| :--- | :--- | :---: | :--- |
| POST | `/api/auth/register`, `/api/auth/login` | – | Create account / sign in → bearer token |
| GET / POST | `/api/auth/me`, `/api/auth/logout` | ✓ | Current user / revoke token |
| GET | `/api/predictions?scenario=<id>` | – | All zones (live if no scenario), most urgent first |
| GET | `/api/predictions/{zone_id}` | – | One zone |
| GET | `/api/scenarios` | – | Available scenarios |
| POST | `/api/pipeline/refresh` | – | Clear caches and re-ingest now |
| POST | `/api/dispatch/authorize` | ✓ | Authorize bridge capital for a zone |
| GET / PATCH | `/api/dispatches`, `/api/dispatches/{id}` | ✓ | Audit log / advance status |
| GET | `/api/evaluation` | – | Benchmarks vs baselines |

---

## 📊 Model & Evaluation

Held-out last 120 days of the dataset (never used for training or checkpoint selection):

| Model | Accuracy | Precision | Recall | F1 | FPR |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **VendorPulse quantile network** | 99.8% | 97.6% | 100% | **0.988** | 0.2% |
| Naïve persistence (T+1 = T0) | 88.0% | 12.2% | 12.2% | 0.122 | 6.4% |
| ARIMA(2,1,1) | 93.2% | 0.0% | 0.0% | 0.000 | 0.0% |

> **Honesty note.** The training data (`ml_engine/data/colombo_historical_disruptions.csv`) is a *calibrated synthetic* Colombo dataset: rainfall seasons and events are modelled on 2024 Colombo, but foot-traffic labels are simulated. The very high scores reflect that the labels are a near-deterministic function of the features. Live inputs (weather, news) are real; corridor congestion is estimated from rain and news because no free real-time traffic feed exists for Colombo.

---

## 🗄️ Storage options

* **SQLite (default):** `VENDORPULSE_DB_BACKEND=sqlite` in `.env`. Zero setup; file at `backend/vendorpulse.db`.
* **Supabase:** remove that line, set `SUPABASE_URL` and the **secret** `SUPABASE_KEY` (`sb_secret_…`), and run the migrations in the SQL editor (`001_initial_schema.sql`, then `supabase_setup.sql`).

---

## ☁️ Deploy the API (Render + Supabase)

Render's free disk is wiped on every deploy and restart, so the hosted API stores data in Supabase.

1. **Supabase → SQL Editor:** run `backend/migrations/001_initial_schema.sql` (new projects only), then `backend/migrations/supabase_setup.sql`. Copy the **secret key** from *Project Settings → API Keys*.
2. **Render → New → Blueprint:** connect this GitHub repo and pick the branch. Render reads `render.yaml` and asks for `SUPABASE_URL`, `SUPABASE_KEY` (secret key) and optionally `OPENWEATHER_API_KEY`.
3. Wait for the deploy, then open `https://<service>.onrender.com/api/health`. It should report `"database": "supabase"`.
4. Point the app at it: in `mobile/.env` set `EXPO_PUBLIC_API_BASE=https://<service>.onrender.com/api` and restart Expo.

Free services sleep after 15 minutes without traffic; the first request then takes up to a minute (the app says so while it waits). For demos, ping `/api/health` every 10 minutes with a free monitor such as UptimeRobot.

---

## 📲 Install the Android app (APK)

1. On the Android phone, open the [APK download link](https://expo.dev/artifacts/eas/EM7on4SLQKKQxUpeeWmdFrtw5fhnNYC3uPflGASCR2k.apk) (or scan it as a QR code).
2. Open the downloaded `.apk`. When Android asks, allow *Install unknown apps* for your browser or file manager.
3. Launch **VendorPulse**, create an account, and allow notifications for risk alerts.

The APK talks to the hosted Render API, so no computer or Wi-Fi setup is needed. The first request after a quiet period can take up to a minute while the free server wakes up.

**Rebuilding it** (from `mobile/`, needs a free Expo account):
```bash
npm install -g eas-cli
eas login
eas build -p android --profile preview      # installable APK
eas build -p android --profile production   # Play Store app bundle (.aab)
```
`eas.json` sets `EXPO_PUBLIC_API_BASE` for each profile, because `.env` is not uploaded to the build servers. Expo generates and keeps the signing key.

---

## 👥 Team Details

* **Author:** Sahas Abeygunarathne ([sahas.samuditha@gmail.com](mailto:sahas.samuditha@gmail.com))
* **Institution:** University of Moratuwa
* **Team:** Nexio
* **Host Organization:** IEEE Computational Intelligence Society Student Chapter, IIT
