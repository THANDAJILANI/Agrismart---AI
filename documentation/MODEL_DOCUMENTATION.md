# AgriSmart AI — Machine Learning Model Documentation

All five modules load serialized artifacts from `backend/ml/model_registry/` or `backend/ml/disease_detection/model/` at FastAPI startup. Models are never retrained on server startup, and predictions are never replaced with hardcoded formulas.

| Module | Algorithm | Split | Evaluation Metrics | Artifact Path |
|---|---|---|---|---|
| Plant Disease Detection | PyTorch `MobileNetV2` Transfer Learning (ImageNet weights, weighted CrossEntropyLoss) | 70/15/15 stratified (or dataset train/test) | Accuracy, Weighted F1, Uncertainty threshold (`0.55`) + OpenCV blur/leaf check | `ml/disease_detection/model/disease_mobilenetv2.pt` |
| Soil Analysis | Scikit-learn `RandomForestClassifier` + StandardScaler & Median Imputer | 70/15/15 stratified | Accuracy, Weighted F1 | `ml/model_registry/soil_analysis_model.joblib` |
| Crop Recommendation | Scikit-learn `RandomForestClassifier` (balanced) + season/location layer | 70/15/15 stratified | Accuracy, Weighted F1 | `ml/model_registry/crop_recommendation_model.joblib` |
| Yield Prediction | Scikit-learn `RandomForestRegressor` + OneHotEncoder + Ensemble tree intervals | 70/15/15 | MAE, RMSE, R² Score | `ml/model_registry/yield_prediction_model.joblib` |
| Smart Irrigation | `RandomForestClassifier` + `RandomForestRegressor` + FAO-56 ET₀/ETc agronomic calculation | 70/15/15 | Classification Accuracy/F1, Regression MAE/R² | `ml/model_registry/irrigation_model.joblib` |

## Versioning & Observability
Every training script (`train.py`) writes a timestamped version tag and test-set metrics into `ml/model_registry/<module>_metadata.json`, exposed via `GET /api/models/status`.
