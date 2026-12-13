from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------
class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone_number: str = Field(min_length=7, max_length=20)
    password: str = Field(min_length=6, max_length=128)
    state: str = Field(min_length=2, max_length=80)
    district: str = Field(min_length=2, max_length=80)
    village: str = Field(min_length=2, max_length=80)
    farm_location: str = Field(min_length=2, max_length=200)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone_number: Optional[str] = Field(default=None, min_length=7, max_length=20)
    state: Optional[str] = Field(default=None, min_length=2, max_length=80)
    district: Optional[str] = Field(default=None, min_length=2, max_length=80)
    village: Optional[str] = Field(default=None, min_length=2, max_length=80)
    farm_location: Optional[str] = Field(default=None, min_length=2, max_length=200)
    preferred_language: Optional[Literal["en", "te", "hi", "ta"]] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_token: str = Field(min_length=6)
    new_password: str = Field(min_length=6, max_length=128)


# ---------- Farms ----------
class FarmCreate(BaseModel):
    farm_name: str = Field(min_length=2, max_length=120)
    farm_location: str = Field(min_length=2, max_length=200)
    area_hectares: float = Field(gt=0, le=50000)
    soil_type: str = Field(min_length=2, max_length=60)
    current_crop: str = Field(min_length=2, max_length=80)
    sowing_date: Optional[str] = None
    harvest_date: Optional[str] = None
    irrigation_method: str = Field(min_length=2, max_length=60)
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class FarmUpdate(BaseModel):
    farm_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    farm_location: Optional[str] = Field(default=None, min_length=2, max_length=200)
    area_hectares: Optional[float] = Field(default=None, gt=0, le=50000)
    soil_type: Optional[str] = None
    current_crop: Optional[str] = None
    sowing_date: Optional[str] = None
    harvest_date: Optional[str] = None
    irrigation_method: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


# ---------- ML Inputs ----------
class SoilAnalysisRequest(BaseModel):
    farm_id: Optional[str] = None
    nitrogen: float = Field(ge=0, le=1000)
    phosphorus: float = Field(ge=0, le=1000)
    potassium: float = Field(ge=0, le=2000)
    ph: float = Field(ge=2.0, le=11.0)
    moisture: float = Field(ge=0, le=100)
    temperature: float = Field(ge=-10, le=65)
    electrical_conductivity: float = Field(ge=0, le=30)
    organic_carbon: float = Field(ge=0, le=15)
    soil_type: str = Field(min_length=2, max_length=60)
    location: str = Field(min_length=2, max_length=200)
    measurement_sources: Dict[str, Literal["measured", "estimated"]] = Field(default_factory=dict)


class CropRecommendRequest(BaseModel):
    farm_id: Optional[str] = None
    nitrogen: float = Field(ge=0, le=1000)
    phosphorus: float = Field(ge=0, le=1000)
    potassium: float = Field(ge=0, le=2000)
    temperature: float = Field(ge=-10, le=60)
    humidity: float = Field(ge=0, le=100)
    ph: float = Field(ge=2.0, le=11.0)
    rainfall: float = Field(ge=0, le=5000)
    location: str = Field(min_length=2, max_length=200)
    season: str = Field(min_length=2, max_length=40)


class YieldPredictRequest(BaseModel):
    farm_id: Optional[str] = None
    crop_type: str = Field(min_length=2, max_length=80)
    state: str = Field(min_length=2, max_length=80)
    district: str = Field(min_length=2, max_length=80)
    season: str = Field(min_length=2, max_length=40)
    cultivated_area: float = Field(gt=0, le=50000)
    soil_parameters: Dict[str, float] = Field(default_factory=dict)
    rainfall: float = Field(ge=0, le=6000)
    temperature: float = Field(ge=-10, le=60)
    irrigation_available: bool = True
    historical_yield: Optional[float] = Field(default=None, ge=0, le=200)


class IrrigationRecommendRequest(BaseModel):
    farm_id: Optional[str] = None
    soil_moisture: float = Field(ge=0, le=100)
    soil_type: str = Field(min_length=2, max_length=60)
    crop_type: str = Field(min_length=2, max_length=80)
    growth_stage: str = Field(min_length=2, max_length=60)
    temperature: float = Field(ge=-10, le=60)
    humidity: float = Field(ge=0, le=100)
    rainfall_forecast: float = Field(ge=0, le=1000)
    weather_conditions: str = Field(default="Clear", max_length=120)
    farm_area: float = Field(gt=0, le=50000)
    location: Optional[str] = None
    use_live_weather: bool = True


# ---------- Activities & Assistant ----------
class ActivityCreate(BaseModel):
    farm_id: Optional[str] = None
    activity_type: Literal[
        "sowing", "fertilizer", "pesticide", "irrigation", "inspection", "harvesting", "expense", "other"
    ]
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=1000)
    activity_date: str = Field(min_length=8, max_length=30)
    crop_name: Optional[str] = None
    expense_amount: float = Field(default=0.0, ge=0)
    quantity: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    notes: Optional[str] = None


class ActivityUpdate(BaseModel):
    activity_type: Optional[
        Literal["sowing", "fertilizer", "pesticide", "irrigation", "inspection", "harvesting", "expense", "other"]
    ] = None
    title: Optional[str] = None
    description: Optional[str] = None
    activity_date: Optional[str] = None
    crop_name: Optional[str] = None
    expense_amount: Optional[float] = Field(default=None, ge=0)
    quantity: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    notes: Optional[str] = None


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    language: Literal["en", "te", "hi", "ta"] = "en"
