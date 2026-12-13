import React, { useState } from 'react';
import { Droplets, Clock } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import type { IrrigationRecommendationResponse } from '../types';
import { ErrorAlert } from '../components/ErrorAlert';

export const IrrigationPage: React.FC = () => {
  const { user } = useAuth();
  const [form, setForm] = useState({
    soil_moisture: '28',
    soil_type: 'Loamy',
    crop_type: 'Rice',
    growth_stage: 'Vegetative',
    temperature: '30',
    humidity: '62',
    rainfall_forecast: '2',
    weather_conditions: 'Partly Cloudy',
    farm_area: '1.5',
    location: user?.farm_location || '',
    use_live_weather: true,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<IrrigationRecommendationResponse | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const { data } = await api.post<IrrigationRecommendationResponse>('/api/irrigation/recommend', {
        soil_moisture: Number(form.soil_moisture),
        soil_type: form.soil_type,
        crop_type: form.crop_type,
        growth_stage: form.growth_stage,
        temperature: Number(form.temperature),
        humidity: Number(form.humidity),
        rainfall_forecast: Number(form.rainfall_forecast),
        weather_conditions: form.weather_conditions,
        farm_area: Number(form.farm_area),
        location: form.location,
        use_live_weather: form.use_live_weather,
      });
      setResult(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to get irrigation recommendation'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl font-bold text-slate-900">Smart Irrigation Advisory</h2>
        <p className="text-sm text-slate-500">
          ML irrigation scheduler paired with FAO-56 crop evapotranspiration (ET₀ &amp; ETc) &amp; live weather forecast
        </p>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={handleSubmit} className="agri-card p-6 lg:col-span-5 space-y-4">
          <div className="grid sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Soil Moisture (%)</label>
              <input type="number" step="0.1" required value={form.soil_moisture} onChange={(e) => setForm({ ...form, soil_moisture: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Soil Type</label>
              <select value={form.soil_type} onChange={(e) => setForm({ ...form, soil_type: e.target.value })} className="agri-input">
                <option value="Loamy">Loamy</option>
                <option value="Clay">Clay</option>
                <option value="Sandy">Sandy</option>
                <option value="Black">Black</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Crop Type</label>
              <input type="text" required value={form.crop_type} onChange={(e) => setForm({ ...form, crop_type: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Crop Growth Stage</label>
              <select value={form.growth_stage} onChange={(e) => setForm({ ...form, growth_stage: e.target.value })} className="agri-input">
                <option value="Initial">Initial</option>
                <option value="Vegetative">Vegetative</option>
                <option value="Mid-Season">Mid-Season (Flowering)</option>
                <option value="Late-Season">Late-Season (Maturity)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Temperature (°C)</label>
              <input type="number" step="0.1" required value={form.temperature} onChange={(e) => setForm({ ...form, temperature: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Humidity (%)</label>
              <input type="number" step="0.1" required value={form.humidity} onChange={(e) => setForm({ ...form, humidity: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Rainfall Forecast (mm)</label>
              <input type="number" step="0.1" required value={form.rainfall_forecast} onChange={(e) => setForm({ ...form, rainfall_forecast: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Farm Area (hectares)</label>
              <input type="number" step="0.01" required value={form.farm_area} onChange={(e) => setForm({ ...form, farm_area: e.target.value })} className="agri-input" />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs font-semibold text-slate-700">
            <input
              type="checkbox"
              checked={form.use_live_weather}
              onChange={(e) => setForm({ ...form, use_live_weather: e.target.checked })}
              className="rounded border-slate-300 text-agri-600"
            />
            Automatically sync temperature, humidity &amp; rainfall from live Weather API
          </label>

          <button type="submit" disabled={loading} className="agri-btn-primary w-full py-3">
            <Droplets className="h-4 w-4" />
            {loading ? 'Calculating Irrigation Schedule...' : 'Get Irrigation Advisory'}
          </button>
        </form>

        <div className="agri-card p-6 lg:col-span-7">
          {!result ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12 text-slate-500">
              <Droplets className="h-12 w-12 text-cyan-600 mb-3 opacity-80" />
              <p className="text-sm font-semibold text-slate-700">Submit field moisture &amp; crop stage for ML + FAO-56 irrigation scheduling</p>
            </div>
          ) : (
            <div className="space-y-4 animate-fade-in">
              <div className={`rounded-2xl p-4 border ${result.irrigation_required ? 'bg-cyan-50 border-cyan-200' : 'bg-emerald-50 border-emerald-200'}`}>
                <p className="text-xs font-bold uppercase tracking-wide text-slate-600">Irrigation Decision</p>
                <h3 className="font-display text-2xl font-bold text-slate-900 mt-1">
                  {result.irrigation_required ? 'Irrigation Required Today' : 'No Irrigation Needed Right Now'}
                </h3>
                <p className="text-xs text-slate-600 mt-1">
                  Confidence: {(result.confidence * 100).toFixed(1)}% · Model {result.model_version}
                </p>
              </div>

              <div className="grid sm:grid-cols-3 gap-3">
                <div className="rounded-xl bg-slate-50 p-3.5">
                  <p className="text-xs text-slate-500">Recommended Quantity</p>
                  <p className="text-lg font-bold text-slate-900">{result.recommended_quantity_mm} mm</p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3.5">
                  <p className="text-xs text-slate-500">Estimated Water</p>
                  <p className="text-lg font-bold text-slate-900">{result.estimated_water_liters.toLocaleString()} L</p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3.5">
                  <p className="text-xs text-slate-500">Best Time</p>
                  <p className="text-sm font-bold text-slate-900 flex items-center gap-1 mt-0.5">
                    <Clock className="h-3.5 w-3.5 text-agri-700" /> {result.recommended_time}
                  </p>
                </div>
              </div>

              <div className="grid sm:grid-cols-3 gap-3 text-xs">
                <div className="rounded-xl border border-slate-100 p-3">
                  <p className="text-slate-500">Next Irrigation Schedule</p>
                  <p className="font-semibold text-slate-800 mt-1">{result.next_irrigation_schedule}</p>
                </div>
                <div className="rounded-xl border border-slate-100 p-3">
                  <p className="text-slate-500">FAO-56 Reference ET₀</p>
                  <p className="font-semibold text-slate-800 mt-1">{result.fao56_et0_mm_day} mm/day</p>
                </div>
                <div className="rounded-xl border border-slate-100 p-3">
                  <p className="text-slate-500">FAO-56 Crop ETc</p>
                  <p className="font-semibold text-slate-800 mt-1">{result.fao56_etc_mm_day} mm/day</p>
                </div>
              </div>

              <div className="rounded-xl bg-emerald-50/60 border border-emerald-100 p-4">
                <h4 className="text-xs font-bold uppercase text-agri-900 mb-2">Water Conservation Recommendations</h4>
                <ul className="list-disc pl-4 space-y-1 text-xs text-slate-700">
                  {result.water_conservation_recommendations.map((c, i) => <li key={i}>{c}</li>)}
                </ul>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
