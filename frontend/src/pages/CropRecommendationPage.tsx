import React, { useState } from 'react';
import { Wheat, Award } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import type { CropRecommendationResponse } from '../types';
import { ErrorAlert } from '../components/ErrorAlert';

export const CropRecommendationPage: React.FC = () => {
  const { user } = useAuth();
  const [form, setForm] = useState({
    nitrogen: '',
    phosphorus: '',
    potassium: '',
    temperature: '',
    humidity: '',
    ph: '',
    rainfall: '',
    location: user?.state || '',
    season: 'Kharif',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<CropRecommendationResponse | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const { data } = await api.post<CropRecommendationResponse>('/api/crop/recommend', {
        nitrogen: Number(form.nitrogen),
        phosphorus: Number(form.phosphorus),
        potassium: Number(form.potassium),
        temperature: Number(form.temperature),
        humidity: Number(form.humidity),
        ph: Number(form.ph),
        rainfall: Number(form.rainfall),
        location: form.location,
        season: form.season,
      });
      setResult(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate crop recommendations'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl font-bold text-slate-900">ML Crop Recommendation System</h2>
        <p className="text-sm text-slate-500">
          Top 5 crops ranked by trained classifier probabilities with location &amp; season suitability
        </p>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={handleSubmit} className="agri-card p-6 lg:col-span-5 space-y-4">
          <div className="grid sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Nitrogen (N)</label>
              <input type="number" step="0.1" required value={form.nitrogen} onChange={(e) => setForm({ ...form, nitrogen: e.target.value })} className="agri-input" placeholder="e.g. 90" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phosphorus (P)</label>
              <input type="number" step="0.1" required value={form.phosphorus} onChange={(e) => setForm({ ...form, phosphorus: e.target.value })} className="agri-input" placeholder="e.g. 42" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Potassium (K)</label>
              <input type="number" step="0.1" required value={form.potassium} onChange={(e) => setForm({ ...form, potassium: e.target.value })} className="agri-input" placeholder="e.g. 43" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Soil pH</label>
              <input type="number" step="0.01" required value={form.ph} onChange={(e) => setForm({ ...form, ph: e.target.value })} className="agri-input" placeholder="e.g. 6.5" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Temperature (°C)</label>
              <input type="number" step="0.1" required value={form.temperature} onChange={(e) => setForm({ ...form, temperature: e.target.value })} className="agri-input" placeholder="e.g. 26" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Humidity (%)</label>
              <input type="number" step="0.1" required value={form.humidity} onChange={(e) => setForm({ ...form, humidity: e.target.value })} className="agri-input" placeholder="e.g. 80" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Rainfall (mm)</label>
              <input type="number" step="0.1" required value={form.rainfall} onChange={(e) => setForm({ ...form, rainfall: e.target.value })} className="agri-input" placeholder="e.g. 200" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Season</label>
              <select value={form.season} onChange={(e) => setForm({ ...form, season: e.target.value })} className="agri-input">
                <option value="Kharif">Kharif</option>
                <option value="Rabi">Rabi</option>
                <option value="Zaid">Zaid</option>
                <option value="Whole Year">Whole Year</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Location (State / Region)</label>
            <input type="text" required value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} className="agri-input" placeholder="Andhra Pradesh" />
          </div>
          <button type="submit" disabled={loading} className="agri-btn-primary w-full py-3">
            <Wheat className="h-4 w-4" />
            {loading ? 'Predicting Top 5 Crops...' : 'Recommend Best Crops'}
          </button>
        </form>

        <div className="agri-card p-6 lg:col-span-7">
          {!result ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12 text-slate-500">
              <Award className="h-12 w-12 text-agri-500 mb-3 opacity-80" />
              <p className="text-sm font-semibold text-slate-700">Enter soil &amp; climate metrics to receive top 5 crop recommendations</p>
            </div>
          ) : (
            <div className="space-y-4 animate-fade-in">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                <div>
                  <h3 className="font-display text-lg font-bold text-slate-900">Top 5 Recommended Crops</h3>
                  <p className="text-xs text-slate-500">{result.validated_scope_note}</p>
                </div>
                <span className="text-xs font-semibold text-agri-700">Model {result.model_version}</span>
              </div>

              <div className="space-y-3">
                {result.recommendations.map((rec, idx) => (
                  <div key={rec.crop_name} className="rounded-2xl border border-emerald-100 bg-agri-50/40 p-4">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <span className="flex h-7 w-7 items-center justify-center rounded-full bg-agri-600 text-xs font-bold text-white">
                          #{idx + 1}
                        </span>
                        <h4 className="font-display text-lg font-bold text-slate-900 capitalize">{rec.crop_name}</h4>
                      </div>
                      <span className="rounded-full bg-white border border-emerald-200 px-3 py-1 text-xs font-bold text-agri-700">
                        {(rec.suitability_score * 100).toFixed(1)}% Suitability
                      </span>
                    </div>
                    <div className="mt-3 grid sm:grid-cols-2 gap-2 text-xs text-slate-700">
                      <p><span className="font-semibold text-slate-900">Growing Conditions:</span> {rec.expected_growing_conditions}</p>
                      <p><span className="font-semibold text-slate-900">Sowing Season:</span> {rec.recommended_sowing_season} ({rec.region_season_fit})</p>
                      <p><span className="font-semibold text-slate-900">Water Needs:</span> {rec.water_requirements}</p>
                      <p><span className="font-semibold text-slate-900">Fertilizer Needs:</span> {rec.fertilizer_requirements}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
