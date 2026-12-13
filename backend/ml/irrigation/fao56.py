import math

# FAO-56 single crop coefficients (Kc) by crop and growth stage
CROP_KC = {
    "rice": {"initial": 1.05, "vegetative": 1.15, "mid-season": 1.20, "late-season": 0.90},
    "wheat": {"initial": 0.30, "vegetative": 0.75, "mid-season": 1.15, "late-season": 0.40},
    "maize": {"initial": 0.30, "vegetative": 0.80, "mid-season": 1.20, "late-season": 0.60},
    "cotton": {"initial": 0.35, "vegetative": 0.75, "mid-season": 1.15, "late-season": 0.70},
    "tomato": {"initial": 0.60, "vegetative": 0.85, "mid-season": 1.15, "late-season": 0.80},
    "potato": {"initial": 0.50, "vegetative": 0.80, "mid-season": 1.15, "late-season": 0.75},
    "sugarcane": {"initial": 0.40, "vegetative": 0.85, "mid-season": 1.25, "late-season": 0.75},
    "groundnut": {"initial": 0.40, "vegetative": 0.75, "mid-season": 1.15, "late-season": 0.60},
}


def compute_fao56_et0_etc(
    temperature_c: float,
    humidity_pct: float,
    crop_type: str,
    growth_stage: str,
    wind_speed_ms: float = 2.0,
) -> tuple[float, float]:
    """
    Computes FAO-56 Penman-Monteith style daily reference evapotranspiration ET0 (mm/day)
    and crop evapotranspiration ETc = Kc * ET0 (mm/day).
    """
    t = max(-5.0, min(55.0, float(temperature_c)))
    rh = max(5.0, min(100.0, float(humidity_pct)))

    # Saturation & actual vapor pressure (kPa)
    es = 0.6108 * math.exp((17.27 * t) / (t + 237.3))
    ea = es * (rh / 100.0)
    vpd = max(0.05, es - ea)

    # Slope of saturation vapor pressure curve (kPa/°C)
    delta = (4098.0 * es) / ((t + 237.3) ** 2)
    gamma = 0.066  # Psychrometric constant at sea level (kPa/°C)

    # Estimated net radiation Rn (MJ/m2/day) for tropical/subtropical daylight conditions
    rn = max(4.0, 9.0 + 0.25 * (t - 20.0) - 0.04 * (rh - 50.0))
    g = 0.0  # Daily soil heat flux ~ 0

    numerator = 0.408 * delta * (rn - g) + gamma * (900.0 / (t + 273.0)) * wind_speed_ms * vpd
    denominator = delta + gamma * (1.0 + 0.34 * wind_speed_ms)
    et0 = max(1.0, round(numerator / denominator, 2))

    crop_key = crop_type.strip().lower()
    stage_key = growth_stage.strip().lower()
    kc = CROP_KC.get(crop_key, {}).get(stage_key, 0.95)
    etc = round(et0 * kc, 2)
    return et0, etc
