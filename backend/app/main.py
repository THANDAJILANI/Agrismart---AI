import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.config import get_settings
from app.database import close_mongo_connection, connect_to_mongo, mongo_manager
from app.routes import activities, auth, farms, ml_routes, services_routes
from ml.crop_recommendation.predict import load_crop_model
from ml.disease_detection.predict import load_disease_model
from ml.irrigation.predict import load_irrigation_model
from ml.soil_analysis.predict import load_soil_model
from ml.utils.registry import get_registry_status
from ml.yield_prediction.predict import load_yield_model

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("agrismart")


@asynccontextmanager
async def lifespan(app: FastAPI):
    connect_to_mongo()
    # Load pre-trained ML models once at startup (never retrain on startup)
    load_disease_model()
    load_soil_model()
    load_crop_model()
    load_yield_model()
    load_irrigation_model()
    logger.info("ML Model Registry Status: %s", get_registry_status())
    yield
    close_mongo_connection()


settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=["120/minute"])

app = FastAPI(
    title="AgriSmart AI — Smart Farming Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

origins = [o.strip() for o in settings.FRONTEND_URL.split(",") if o.strip()]
if "http://localhost:5173" not in origins:
    origins.append("http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


@app.get("/api/health")
def health_check():
    db_ok = False
    if mongo_manager.client is not None:
        try:
            mongo_manager.client.admin.command("ping")
            db_ok = True
        except Exception:
            db_ok = False
    return {
        "status": "ok",
        "service": "AgriSmart AI Backend",
        "database_connected": db_ok,
        "models": get_registry_status(),
    }


app.include_router(auth.router)
app.include_router(farms.router)
app.include_router(ml_routes.router)
app.include_router(activities.router)
app.include_router(services_routes.router)
