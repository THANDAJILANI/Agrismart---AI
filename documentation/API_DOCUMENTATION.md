# AgriSmart AI — REST API Documentation

Base URL: `http://localhost:8000`

## Health & Model Registry
- `GET /api/health` — Returns service health, MongoDB ping status, and loaded ML model registry summary.
- `GET /api/models/status` (Auth) — Returns version, algorithm, dataset, and evaluation metrics for all 5 ML models.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register a farmer (`full_name`, `email`, `phone_number`, `password`, `state`, `district`, `village`, `farm_location`). Returns JWT + user profile.
- `POST /api/auth/login` — Authenticate with `email` and `password`. Returns JWT + user profile.
- `GET /api/auth/me` (Auth) — Retrieve current farmer profile.
- `PUT /api/auth/me` (Auth) — Update farmer profile and preferred language.
- `POST /api/auth/forgot-password` — Generate password reset token.
- `POST /api/auth/reset-password` — Reset password using token.

## Farm Management (`/api/farms`)
- `GET /api/farms` (Auth, paginated) — List farms owned by the authenticated farmer.
- `POST /api/farms` (Auth) — Create a new farm record.
- `PUT /api/farms/{farm_id}` (Auth) — Update an owned farm.
- `DELETE /api/farms/{farm_id}` (Auth) — Delete an owned farm.

## Machine Learning Services (`/api`)
- `POST /api/disease/predict` (Auth, multipart `image` + optional `farm_id`) — Validates image, runs PyTorch MobileNetV2 classifier, stores prediction in `disease_predictions`. Returns `is_uncertain: true` for blurry/non-leaf/low-confidence (<55%) images.
- `GET /api/disease/history` (Auth, paginated) — Retrieve saved plant disease predictions.
- `POST /api/soil/analyze` (Auth) — Predicts soil health classification, fertility level, score, deficiencies, suitable crops, and fertilizer advice. Stores in `soil_analyses`.
- `POST /api/crop/recommend` (Auth) — Returns top 5 recommended crops with suitability scores and location/season fit. Stores in `crop_recommendations`.
- `POST /api/yield/predict` (Auth) — Predicts yield/ha, total production, 80% ensemble interval, feature importance, and limitations. Stores in `yield_predictions`.
- `POST /api/irrigation/recommend` (Auth) — Combines live weather API, FAO-56 ET₀/ETc, and trained ML models. Stores in `irrigation_recommendations`.

## Weather, Marketplace, Logbook, Analytics, Assistant & Notifications
- `GET /api/weather?location=...` (Auth) — Live weather, 7-day forecast, alerts, crop advisory.
- `GET /api/market-prices?commodity=...&state=...&district=...` (Auth) — Live/cached AGMARKNET prices with source & date.
- `GET /api/activities`, `POST /api/activities`, `PUT /api/activities/{id}`, `DELETE /api/activities/{id}` (Auth) — Digital farming activity logbook CRUD.
- `GET /api/analytics` (Auth) — Aggregated metrics & time series from MongoDB collections.
- `GET /api/notifications`, `PATCH /api/notifications/{id}/read` (Auth) — Farmer alerts & read status.
- `POST /api/assistant/chat` (Auth) — Multilingual Groq farming assistant (`en`, `te`, `hi`, `ta`) grounded in farmer MongoDB context.
