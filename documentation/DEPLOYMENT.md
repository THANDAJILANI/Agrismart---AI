# AgriSmart AI — Deployment Guide (Vercel + Render / Railway + MongoDB Atlas)

## 1. MongoDB Atlas Setup
1. Create a free M0 or dedicated cluster on MongoDB Atlas.
2. Create a database user with Read/Write access to `agrismart_ai`.
3. Configure Network Access (`0.0.0.0/0` or platform egress IPs with strong credentials and TLS).
4. Copy the SRV connection string into `MONGODB_URI`.

## 2. Backend Deployment on Render (512 MB RAM Tier)
Render's free/starter tier has a **512 MB RAM limit**. Installing standard PyPI `torch` pulls CUDA/cuDNN/NCCL/Triton shared libraries and exceeds 512 MB RSS during startup and inference.

To stay well within 512 MB RAM:
- Production [requirements.txt](file:///c:/Users/hp/OneDrive/karma%20enterprises/AgriSmartAI/backend/requirements.txt) excludes `torch`, `torchvision`, `transformers`, `kagglehub`, `xgboost`, and `pytest`, and uses **ONNX Runtime CPU inference** (`onnxruntime`) with the exported [disease_mobilenetv2.onnx](file:///c:/Users/hp/OneDrive/karma%20enterprises/AgriSmartAI/backend/ml/disease_detection/model/disease_mobilenetv2.onnx) model.
- Training-only packages live in `requirements-train.txt`, and CPU-only PyTorch wheels (`--extra-index-url https://download.pytorch.org/whl/cpu`) are documented in `requirements-pytorch-cpu.txt` if PyTorch CPU runtime is ever needed.
- Always run a single worker (`WEB_CONCURRENCY=1` / `--workers 1`) so models are loaded only once.

### Render Configuration
- **Root Directory**: `AgriSmartAI/backend`
- **Build Command**:
  ```bash
  pip install --no-cache-dir -r requirements.txt
  ```
- **Start Command**:
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1
  ```
- **Environment Variables**:
  - `WEB_CONCURRENCY=1`
  - `OMP_NUM_THREADS=1`
  - `MKL_NUM_THREADS=1`
  - `OPENBLAS_NUM_THREADS=1`
  - `MONGODB_URI=<your-atlas-uri>`
  - `MONGODB_DB_NAME=agrismart_ai`
  - `JWT_SECRET=<strong-random-64-char-secret>`
  - `GROQ_API_KEY=<your-groq-key>`
  - `WEATHER_API_KEY=<your-openweather-key>`
  - `DATA_GOV_API_KEY=<your-data-gov-in-key>`
  - `FRONTEND_URL=https://<your-vercel-domain>.vercel.app`
  - `ENVIRONMENT=production`
- **Health Check Path**: `/api/health`

## 3. Frontend Deployment on Vercel
1. Import the project on Vercel with root directory `AgriSmartAI/frontend`.
2. Framework preset: **Vite** (`npm run build`, output `dist`).
3. Set Environment Variable: `VITE_API_URL=https://<your-render-or-railway-domain>`.
4. `vercel.json` handles SPA client-side route rewrites.
