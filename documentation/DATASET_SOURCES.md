# Dataset Sources, Licenses & Download Instructions

Run `python -m ml.datasets.download_datasets` from `backend/` to fetch datasets from original public sources.

## 1. Plant Disease Detection
- **PlantDoc Dataset**: https://github.com/pratikkayal/PlantDoc-Dataset (CC BY 4.0) — Real field/in-situ agricultural leaf images across 27 classes (`train/` and `test/`).
- **PlantVillage Dataset**: https://www.kaggle.com/datasets/emmarex/plantdisease (CC0 Public Domain) — 38 crop-disease leaf classes.

## 2. Soil Analysis & Fertility
- **Soil Fertility Dataset / ICAR Soil Health Card resources**:
  - Kaggle Soil Fertility Dataset (`rahuljaisy/soil-fertility-dataset`)
  - SoilGrids / ISRIC Global Soil Information: https://soilgrids.org/ and https://www.isric.org/
  - Note: Farmer inputs in the UI strictly require lab values (`N, P, K, pH, EC, OC, Moisture, Temperature`) and explicitly tag each parameter as `measured` vs. `estimated`.

## 3. Crop Recommendation
- **Crop Recommendation Dataset**: https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
  - 2,200 rows across 22 validated crops (`N, P, K, temperature, humidity, ph, rainfall`).

## 4. Crop Yield Prediction
- **Indian Agricultural Crop Yield / APY Statistics**:
  - Open Government Data Platform India: https://www.data.gov.in/
  - Directorate of Economics and Statistics (DES): https://desagri.gov.in/
  - Kaggle Indian Crop Yield Dataset (`akshatgupta7/crop-yield-in-indian-states-dataset`)

## 5. Smart Irrigation & Weather/Market APIs
- **Smart Irrigation Scheduling Dataset**: `harshilpatel355/smart-irrigation-system` + FAO-56 Crop Evapotranspiration guidelines (FAO Irrigation & Drainage Paper No. 56).
- **Weather API**: OpenWeatherMap API & Open-Meteo Forecast API.
- **Mandi Prices**: AGMARKNET via Government of India Open Data API (`data.gov.in`, Resource ID `9ef84268-d588-465a-a308-a864a43d0070`).
