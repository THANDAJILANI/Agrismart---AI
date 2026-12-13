# AgriSmart AI — Deployment Guide (Vercel + Railway + MongoDB Atlas)

## 1. MongoDB Atlas Setup
1. Create a free M0 or dedicated cluster on MongoDB Atlas.
2. Create a database user with Read/Write access to `agrismart_ai`.
3. Configure Network Access (allow Railway egress / `0.0.0.0/0` with strong credentials and TLS).
4. Copy the SRV connection string into `MONGODB_URI`.

## 2. Backend Deployment on Railway
1. Connect your repository and set the root directory to `AgriSmartAI/backend`.
2. Ensure `railway.json` is detected; start command:
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Set Environment Variables in Railway:
   - `MONGODB_URI=<your-atlas-uri>`
   - `MONGODB_DB_NAME=agrismart_ai`
   - `JWT_SECRET=<strong-random-64-char-secret>`
   - `GROQ_API_KEY=<your-groq-key>`
   - `WEATHER_API_KEY=<your-openweather-key>`
   - `DATA_GOV_API_KEY=<your-data-gov-in-key>`
   - `FRONTEND_URL=https://<your-vercel-domain>.vercel.app`
   - `ENVIRONMENT=production`
4. Verify health endpoint: `GET https://<your-railway-domain>/api/health`.

## 3. Frontend Deployment on Vercel
1. Import the project on Vercel with root directory `AgriSmartAI/frontend`.
2. Framework preset: **Vite** (`npm run build`, output `dist`).
3. Set Environment Variable in Vercel:
   - `VITE_API_URL=https://<your-railway-domain>`
4. `vercel.json` handles SPA client-side route rewrites.
