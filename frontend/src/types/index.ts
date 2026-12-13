export interface User {
  id: string;
  full_name: string;
  email: string;
  phone_number: string;
  role: string;
  state: string;
  district: string;
  village: string;
  farm_location: string;
  preferred_language?: string;
  created_at?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Farm {
  id: string;
  user_id: string;
  farm_name: string;
  farm_location: string;
  area_hectares: number;
  soil_type: string;
  current_crop: string;
  sowing_date?: string;
  harvest_date?: string;
  irrigation_method: string;
  latitude?: number;
  longitude?: number;
  created_at: string;
  updated_at?: string;
}

export interface DiseasePrediction {
  id: string;
  farm_id?: string;
  image_url?: string;
  is_uncertain: boolean;
  disease_name: string;
  confidence_score: number;
  affected_crop: string;
  symptoms: string[];
  possible_causes: string[];
  preventive_measures: string[];
  treatment_recommendations: string[];
  model_version: string;
  message?: string;
  created_at: string;
}

export interface SoilAnalysisResponse {
  id: string;
  farm_id?: string;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  ph: number;
  moisture: number;
  temperature: number;
  electrical_conductivity: number;
  organic_carbon: number;
  soil_type: string;
  location: string;
  measurement_sources: Record<string, 'measured' | 'estimated'>;
  soil_health_class: string;
  fertility_level: string;
  soil_health_score: number;
  nutrient_deficiencies: string[];
  suitable_crops: string[];
  fertilizer_recommendations: string[];
  improvement_recommendations: string[];
  confidence: number;
  model_version: string;
  data_source: string;
  created_at: string;
}

export interface CropRecommendationItem {
  crop_name: string;
  suitability_score: number;
  expected_growing_conditions: string;
  recommended_sowing_season: string;
  water_requirements: string;
  fertilizer_requirements: string;
  region_season_fit: string;
}

export interface CropRecommendationResponse {
  id: string;
  location: string;
  season: string;
  recommendations: CropRecommendationItem[];
  model_version: string;
  validated_scope_note: string;
  created_at: string;
}

export interface YieldPredictionResponse {
  id: string;
  crop_type: string;
  state: string;
  district: string;
  season: string;
  cultivated_area: number;
  expected_yield_per_hectare: number;
  total_expected_production: number;
  confidence_interval: {
    lower_per_hectare: number;
    upper_per_hectare: number;
    confidence_level: string;
  };
  important_factors: Array<{ factor: string; impact: string }>;
  productivity_suggestions: string[];
  limitations: string[];
  model_version: string;
  created_at: string;
}

export interface IrrigationRecommendationResponse {
  id: string;
  irrigation_required: boolean;
  recommended_quantity_mm: number;
  recommended_time: string;
  estimated_water_liters: number;
  next_irrigation_schedule: string;
  fao56_et0_mm_day: number;
  fao56_etc_mm_day: number;
  water_conservation_recommendations: string[];
  confidence: number;
  model_version: string;
  weather_used?: Record<string, unknown>;
  created_at: string;
}

export interface WeatherForecastDay {
  date: string;
  temp_min: number;
  temp_max: number;
  humidity: number;
  rainfall_mm: number;
  wind_speed: number;
  condition: string;
  description: string;
}

export interface WeatherResponse {
  available?: boolean;
  location: string;
  provider: string;
  fetched_at: string;
  is_cached?: boolean;
  is_stale?: boolean;
  notice?: string | null;
  current: {
    temperature: number;
    humidity: number;
    rainfall_mm: number;
    wind_speed: number;
    condition: string;
    description: string;
  } | null;
  forecast_7day: WeatherForecastDay[];
  alerts: Array<{ type: string; severity: string; message: string }>;
  crop_advisory: string[];
}

export interface MarketPriceRecord {
  id?: string;
  commodity: string;
  state: string;
  district: string;
  market: string;
  min_price: number;
  max_price: number;
  modal_price: number;
  unit: string;
  arrival_date: string;
  source: string;
  is_cached?: boolean;
}

export interface MarketPricesResponse {
  records: MarketPriceRecord[];
  source: string;
  data_origin?: 'live' | 'cached_mongodb' | 'unavailable';
  api_status?: string;
  http_status?: number | null;
  is_live?: boolean;
  fetched_at: string;
  best_market_suggestion?: {
    market: string;
    district: string;
    state: string;
    commodity: string;
    modal_price: number;
    reason: string;
  } | null;
  price_trends: Array<{ date: string; commodity: string; modal_price: number }>;
  notice?: string;
}

export interface FarmActivity {
  id: string;
  farm_id?: string;
  activity_type: string;
  title: string;
  description: string;
  activity_date: string;
  crop_name?: string;
  expense_amount: number;
  quantity?: number;
  unit?: string;
  notes?: string;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  category: string;
  title: string;
  message: string;
  severity: 'info' | 'warning' | 'critical';
  is_read: boolean;
  created_at: string;
}

export interface AnalyticsResponse {
  summary: {
    total_farms: number;
    current_crop: string;
    soil_health_score: number | null;
    best_crop_recommendation: string;
    expected_crop_yield: number | null;
    irrigation_recommendation: string;
    disease_alerts_count: number;
    latest_market_price: MarketPriceRecord | null;
  };
  crop_performance: Array<{ crop: string; expected_yield: number; area: number }>;
  soil_health_trends: Array<{ date: string; score: number; ph: number; nitrogen: number }>;
  yield_prediction_history: Array<{ date: string; crop: string; yield_per_ha: number; total_production: number }>;
  disease_statistics: Array<{ disease: string; count: number }>;
  irrigation_usage: Array<{ date: string; quantity_mm: number; liters: number }>;
  monthly_expenses: Array<{ month: string; expenses: number; activities: number }>;
  rainfall_analysis: Array<{ date: string; rainfall_mm: number; temp_max: number }>;
  recent_activities: FarmActivity[];
}
