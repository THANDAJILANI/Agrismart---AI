# AgriSmart AI — Smart Farming Platform

AgriSmart AI is a full-stack precision agriculture platform built with **React + TypeScript + Tailwind CSS**, **FastAPI + PyMongo (MongoDB Atlas)**, and **real trained Machine Learning & Deep Learning models**.

## Key Features
- **Farmer Authentication & RBAC**: JWT authentication, bcrypt password hashing, registration with Indian administrative farm locations, password recovery, and user profile management.
- **Personalized Farmer Dashboard**: Live weather snapshot, 9 real-time farm summary cards, and Recharts analytics sourced from MongoDB.
- **5 Independent Trained ML Models**:
  1. **Plant Disease Detection** (`MobileNetV2` PyTorch transfer learning on PlantDoc/PlantVillage) with image quality checks and uncertainty handling.
  2. **Soil Analysis & Health Prediction** (Random Forest trained on real Soil Fertility data) accepting laboratory NPK/pH/EC/OC values with measured vs. estimated tagging.
  3. **Crop Recommendation** (Random Forest Classifier on the Kaggle Crop Recommendation dataset) returning top 5 crops with season & location awareness.
  4. **Crop Yield Prediction** (Random Forest Regressor on Indian Crop Yield / DES data) evaluated with MAE, RMSE, and R², including ensemble prediction intervals.
  5. **Smart Irrigation Advisory** (Random Forest Classifier & Regressor + FAO-56 Penman-Monteith ET₀/ETc) synced with live weather forecasts.
- **Weather-Based Farm Advisory**: Live OpenWeatherMap / Open-Meteo integration with 7-day forecast, severe weather alerts, and crop advisories.
- **Agricultural Marketplace**: Verified AGMARKNET (`data.gov.in`) APMC mandi prices with source & date attribution.
- **Digital Farm Logbook & Analytics**: Full CRUD activity logbook, Recharts analytics, CSV and PDF report exports.
- **Multilingual AI Farmer Voice Assistant**: English, Telugu, Hindi, and Tamil voice & text assistant powered by Groq and grounded in the farmer's MongoDB records.

## Quick Start

### 1. Backend Setup
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Fill in MONGODB_URI, JWT_SECRET, GROQ_API_KEY, WEATHER_API_KEY, DATA_GOV_API_KEY
```

### 2. Download Datasets & Train ML Models
```bash
python -m ml.datasets.download_datasets
python -m ml.crop_recommendation.train
python -m ml.soil_analysis.train
python -m ml.yield_prediction.train
python -m ml.irrigation.train
python -m ml.disease_detection.train
```

### 3. Start Backend Server
```bash
uvicorn app.main:app --reload --port 8000
```

### 4. Frontend Setup
```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```
