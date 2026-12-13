import React, { useEffect, useState } from 'react';
import { FlaskConical, CheckCircle2, Info } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import type { Farm, SoilAnalysisResponse } from '../types';
import { ErrorAlert } from '../components/ErrorAlert';

export const SoilAnalysisPage: React.FC = () => {
  const { user } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [form, setForm] = useState({
    farm_id: '',
    nitrogen: '',
    phosphorus: '',
    potassium: '',
    ph: '',
    moisture: '',
    temperature: '',
    electrical_conductivity: '',
    organic_carbon: '',
    soil_type: 'Loamy',
    location: user?.farm_location || '',
  });
  const [sources, setSources] = useState<Record<string, 'measured' | 'estimated'>>({
    nitrogen: 'measured',
    phosphorus: 'measured',
    potassium: 'measured',
    ph: 'measured',
    moisture: 'measured',
    temperature: 'measured',
    electrical_conductivity: 'measured',
    organic_carbon: 'measured',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<SoilAnalysisResponse | null>(null);

  useEffect(() => {
    api.get<{ items: Farm[] }>('/api/farms').then((res) => setFarms(res.data.items || [])).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const payload = {
        farm_id: form.farm_id || null,
        nitrogen: Number(form.nitrogen),
        phosphorus: Number(form.phosphorus),
        potassium: Number(form.potassium),
        ph: Number(form.ph),
        moisture: Number(form.moisture),
        temperature: Number(form.temperature),
        electrical_conductivity: Number(form.electrical_conductivity),
        organic_carbon: Number(form.organic_carbon),
        soil_type: form.soil_type,
        location: form.location,
        measurement_sources: sources,
      };
      const { data } = await api.post<SoilAnalysisResponse>('/api/soil/analyze', payload);
      setResult(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Soil analysis failed'));
    } finally {
      setLoading(false);
    }
  };

  const numField = (key: keyof typeof form, label: string, unit: string, step = '0.1') => (
    <div>
      <div className="flex items-center justify-between mb-1">
        <label className="text-xs font-semibold text-slate-700">
          {label} ({unit})
        </label>
        <select
          value={sources[key] || 'measured'}
          onChange={(e) => setSources((s) => ({ ...s, [key]: e.target.value as 'measured' | 'estimated' }))}
          className="text-[10px] font-semibold rounded-md border border-slate-200 px-1.5 py-0.5 text-slate-600"
        >
          <option value="measured">Lab Measured</option>
          <option value="estimated">Estimated</option>
        </select>
      </div>
      <input
        type="number"
        step={step}
        required
        value={form[key]}
        onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value }))}
        placeholder={`Enter ${label.toLowerCase()}`}
        className="agri-input"
      />
    </div>
  );

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl font-bold text-slate-900">Soil Analysis &amp; Soil Health Prediction</h2>
        <p className="text-sm text-slate-500">
          Enter your laboratory Soil Health Card values — AgriSmart AI never fabricates NPK readings and distinguishes measured vs. estimated inputs.
        </p>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={handleSubmit} className="agri-card p-6 lg:col-span-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Farm (Optional)</label>
              <select
                value={form.farm_id}
                onChange={(e) => setForm({ ...form, farm_id: e.target.value })}
                className="agri-input"
              >
                <option value="">Select farm...</option>
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>{f.farm_name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Soil Type</label>
              <select
                value={form.soil_type}
                onChange={(e) => setForm({ ...form, soil_type: e.target.value })}
                className="agri-input"
              >
                <option value="Loamy">Loamy</option>
                <option value="Clay">Clay</option>
                <option value="Sandy">Sandy</option>
                <option value="Black">Black</option>
                <option value="Red">Red</option>
                <option value="Alluvial">Alluvial</option>
              </select>
            </div>

            {numField('nitrogen', 'Nitrogen (N)', 'kg/ha')}
            {numField('phosphorus', 'Phosphorus (P)', 'kg/ha')}
            {numField('potassium', 'Potassium (K)', 'kg/ha')}
            {numField('ph', 'Soil pH', '0-14', '0.01')}
            {numField('moisture', 'Soil Moisture', '%')}
            {numField('temperature', 'Soil Temperature', '°C')}
            {numField('electrical_conductivity', 'Electrical Conductivity (EC)', 'dS/m', '0.01')}
            {numField('organic_carbon', 'Organic Carbon (OC)', '%', '0.01')}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Location</label>
            <input
              type="text"
              required
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              placeholder="District, State"
              className="agri-input"
            />
          </div>

          <button type="submit" disabled={loading} className="agri-btn-primary w-full py-3">
            <FlaskConical className="h-4 w-4" />
            {loading ? 'Running Soil Health ML Model...' : 'Analyze Soil Health'}
          </button>
        </form>

        <div className="agri-card p-6 lg:col-span-6">
          {!result ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12 text-slate-500">
              <FlaskConical className="h-12 w-12 text-agri-500 mb-3 opacity-80" />
              <p className="text-sm font-semibold text-slate-700">Submit laboratory soil metrics to view ML soil health diagnostics</p>
            </div>
          ) : (
            <div className="space-y-4 animate-fade-in">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-100">
                <div>
                  <span className="text-xs font-semibold text-agri-700 uppercase">Soil Classification</span>
                  <h3 className="font-display text-2xl font-bold text-slate-900">{result.soil_health_class}</h3>
                  <p className="text-xs text-slate-500">Fertility Level: <span className="font-semibold text-slate-800">{result.fertility_level}</span></p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-slate-500">Soil Health Score</p>
                  <p className="font-display text-3xl font-bold text-agri-700">{result.soil_health_score}/100</p>
                  <p className="text-[11px] text-slate-400">Confidence: {(result.confidence * 100).toFixed(1)}%</p>
                </div>
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 text-xs text-slate-600 flex items-start gap-2">
                <Info className="h-4 w-4 text-agri-700 shrink-0 mt-0.5" />
                <div>
                  <p><span className="font-semibold text-slate-800">Data Source:</span> {result.data_source}</p>
                  <p className="mt-0.5"><span className="font-semibold text-slate-800">Model:</span> {result.model_version}</p>
                  <p className="mt-0.5">
                    <span className="font-semibold text-slate-800">Input Tagging:</span>{' '}
                    {Object.entries(result.measurement_sources).map(([k, v]) => `${k}: ${v}`).join(' · ')}
                  </p>
                </div>
              </div>

              <div>
                <h4 className="text-xs font-bold uppercase text-slate-700 mb-1.5">Nutrient Deficiency Identification</h4>
                <div className="flex flex-wrap gap-1.5">
                  {result.nutrient_deficiencies.map((d, i) => (
                    <span key={i} className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-900">
                      {d}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="text-xs font-bold uppercase text-slate-700 mb-1.5">Suitable Crops</h4>
                <div className="flex flex-wrap gap-1.5">
                  {result.suitable_crops.map((c, i) => (
                    <span key={i} className="rounded-full bg-agri-100 px-3 py-1 text-xs font-semibold text-agri-800">
                      {c}
                    </span>
                  ))}
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-3">
                <div className="rounded-xl bg-emerald-50/70 border border-emerald-100 p-3.5">
                  <h4 className="text-xs font-bold text-agri-900 mb-1.5 flex items-center gap-1">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Fertilizer Recommendations
                  </h4>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-slate-700">
                    {result.fertilizer_recommendations.map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
                <div className="rounded-xl bg-sky-50/70 border border-sky-100 p-3.5">
                  <h4 className="text-xs font-bold text-sky-900 mb-1.5">Soil Improvement</h4>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-slate-700">
                    {result.improvement_recommendations.map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
