import React, { useState } from 'react';
import { TrendingUp, AlertCircle } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import type { YieldPredictionResponse } from '../types';
import { ErrorAlert } from '../components/ErrorAlert';

export const YieldPredictionPage: React.FC = () => {
  const { user } = useAuth();
  const [form, setForm] = useState({
    crop_type: 'Rice',
    state: user?.state || '',
    district: user?.district || '',
    season: 'Kharif',
    cultivated_area: '2.5',
    soil_ph: '6.5',
    soil_nitrogen: '80',
    rainfall: '950',
    temperature: '27',
    irrigation_available: true,
    historical_yield: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<YieldPredictionResponse | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const { data } = await api.post<YieldPredictionResponse>('/api/yield/predict', {
        crop_type: form.crop_type,
        state: form.state,
        district: form.district,
        season: form.season,
        cultivated_area: Number(form.cultivated_area),
        soil_parameters: {
          ph: Number(form.soil_ph),
          nitrogen: Number(form.soil_nitrogen),
        },
        rainfall: Number(form.rainfall),
        temperature: Number(form.temperature),
        irrigation_available: form.irrigation_available,
        historical_yield: form.historical_yield ? Number(form.historical_yield) : null,
      });
      setResult(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Yield prediction failed'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl font-bold text-slate-900">Crop Yield Prediction</h2>
        <p className="text-sm text-slate-500">
          ML regression model trained on agricultural crop production data (evaluated with MAE, RMSE, R²)
        </p>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={handleSubmit} className="agri-card p-6 lg:col-span-5 space-y-4">
          <div className="grid sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Crop Type</label>
              <input type="text" required value={form.crop_type} onChange={(e) => setForm({ ...form, crop_type: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Season</label>
              <select value={form.season} onChange={(e) => setForm({ ...form, season: e.target.value })} className="agri-input">
                <option value="Kharif">Kharif</option>
                <option value="Rabi">Rabi</option>
                <option value="Whole Year">Whole Year</option>
                <option value="Summer">Summer</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">State</label>
              <input type="text" required value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">District</label>
              <input type="text" required value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Cultivated Area (ha)</label>
              <input type="number" step="0.01" required value={form.cultivated_area} onChange={(e) => setForm({ ...form, cultivated_area: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Annual/Seasonal Rainfall (mm)</label>
              <input type="number" step="0.1" required value={form.rainfall} onChange={(e) => setForm({ ...form, rainfall: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Mean Temperature (°C)</label>
              <input type="number" step="0.1" required value={form.temperature} onChange={(e) => setForm({ ...form, temperature: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Soil pH</label>
              <input type="number" step="0.01" required value={form.soil_ph} onChange={(e) => setForm({ ...form, soil_ph: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Soil Nitrogen (kg/ha)</label>
              <input type="number" step="0.1" required value={form.soil_nitrogen} onChange={(e) => setForm({ ...form, soil_nitrogen: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Historical Yield (t/ha, optional)</label>
              <input type="number" step="0.01" value={form.historical_yield} onChange={(e) => setForm({ ...form, historical_yield: e.target.value })} className="agri-input" placeholder="Leave blank if unavailable" />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs font-semibold text-slate-700">
            <input
              type="checkbox"
              checked={form.irrigation_available}
              onChange={(e) => setForm({ ...form, irrigation_available: e.target.checked })}
              className="rounded border-slate-300 text-agri-600 focus:ring-agri-500"
            />
            Irrigation Available
          </label>

          <button type="submit" disabled={loading} className="agri-btn-primary w-full py-3">
            <TrendingUp className="h-4 w-4" />
            {loading ? 'Predicting Crop Yield...' : 'Predict Crop Yield'}
          </button>
        </form>

        <div className="agri-card p-6 lg:col-span-7">
          {!result ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12 text-slate-500">
              <TrendingUp className="h-12 w-12 text-agri-500 mb-3 opacity-80" />
              <p className="text-sm font-semibold text-slate-700">Submit crop &amp; field details to estimate yield and total production</p>
            </div>
          ) : (
            <div className="space-y-5 animate-fade-in">
              <div className="grid sm:grid-cols-2 gap-4">
                <div className="rounded-2xl bg-agri-50 border border-emerald-200 p-4">
                  <p className="text-xs font-semibold text-agri-800">Expected Yield per Hectare</p>
                  <p className="mt-1 font-display text-3xl font-bold text-agri-900">
                    {result.expected_yield_per_hectare} <span className="text-base font-normal">t/ha</span>
                  </p>
                  <p className="mt-1 text-xs text-agri-700">
                    {result.confidence_interval.confidence_level} Interval: {result.confidence_interval.lower_per_hectare} – {result.confidence_interval.upper_per_hectare} t/ha
                  </p>
                </div>
                <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-4">
                  <p className="text-xs font-semibold text-agri-800">Total Expected Production</p>
                  <p className="mt-1 font-display text-3xl font-bold text-agri-900">
                    {result.total_expected_production} <span className="text-base font-normal">tonnes</span>
                  </p>
                  <p className="mt-1 text-xs text-agri-700">Across {result.cultivated_area} hectares · Model {result.model_version}</p>
                </div>
              </div>

              <div>
                <h4 className="text-xs font-bold uppercase text-slate-700 mb-2">Important Factors Affecting Yield</h4>
                <div className="grid sm:grid-cols-2 gap-2">
                  {result.important_factors.map((f, i) => (
                    <div key={i} className="rounded-xl bg-slate-50 border border-slate-100 px-3 py-2 text-xs flex justify-between">
                      <span className="font-semibold text-slate-800">{f.factor}</span>
                      <span className="text-agri-700 font-semibold">{f.impact}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="text-xs font-bold uppercase text-slate-700 mb-2">Suggestions for Improving Productivity</h4>
                <ul className="list-disc pl-5 space-y-1 text-xs text-slate-700">
                  {result.productivity_suggestions.map((s, i) => <li key={i}>{s}</li>)}
                </ul>
              </div>

              {result.limitations.length > 0 && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900 space-y-1">
                  <p className="font-bold flex items-center gap-1.5">
                    <AlertCircle className="h-4 w-4" /> Model Scope &amp; Data Limitations
                  </p>
                  {result.limitations.map((l, i) => <p key={i}>• {l}</p>)}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
