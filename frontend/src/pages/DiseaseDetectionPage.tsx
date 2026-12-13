import React, { useEffect, useState } from 'react';
import { Upload, ShieldAlert, CheckCircle2, AlertTriangle, Bug } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import type { DiseasePrediction, Farm } from '../types';
import { ErrorAlert } from '../components/ErrorAlert';
import { LeafScannerIllustration } from '../components/AgriIllustrations';

export const DiseaseDetectionPage: React.FC = () => {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [farmId, setFarmId] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<DiseasePrediction | null>(null);

  useEffect(() => {
    api.get<{ items: Farm[] }>('/api/farms').then((res) => setFarms(res.data.items || [])).catch(() => {});
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError('');
    setResult(null);
    const selected = e.target.files?.[0];
    if (!selected) return;
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(selected.type)) {
      setError('Please upload a valid JPEG, PNG, or WebP leaf image.');
      return;
    }
    if (selected.size > 8 * 1024 * 1024) {
      setError('Image size must be under 8 MB.');
      return;
    }
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
  };

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a plant leaf image first.');
      return;
    }
    setError('');
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('image', file);
      if (farmId) formData.append('farm_id', farmId);

      const { data } = await api.post<DiseasePrediction>('/api/disease/predict', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to analyze leaf image'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-2xl font-bold text-slate-900">Plant Disease Detection</h2>
          <p className="text-sm text-slate-500">
            Deep learning leaf image classification trained on PlantVillage &amp; PlantDoc datasets
          </p>
        </div>
        <LeafScannerIllustration className="hidden sm:block w-16 h-16" />
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      <div className="grid lg:grid-cols-5 gap-6">
        <form onSubmit={handlePredict} className="agri-card p-6 lg:col-span-2 space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Associated Farm (Optional)</label>
            <select value={farmId} onChange={(e) => setFarmId(e.target.value)} className="agri-input">
              <option value="">Select a farm...</option>
              {farms.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.farm_name} ({f.current_crop})
                </option>
              ))}
            </select>
          </div>

          <label className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-emerald-200 bg-agri-50/40 p-6 text-center cursor-pointer hover:border-agri-500 transition">
            {previewUrl ? (
              <img src={previewUrl} alt="Leaf preview" className="max-h-56 rounded-xl object-contain" />
            ) : (
              <>
                <Upload className="h-10 w-10 text-agri-600 mb-2" />
                <p className="text-sm font-semibold text-slate-800">Upload Plant Leaf Image</p>
                <p className="text-xs text-slate-500 mt-1">JPEG, PNG, WebP up to 8 MB · Clear close-up leaf photo</p>
              </>
            )}
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleFileChange} className="hidden" />
          </label>

          <button type="submit" disabled={loading || !file} className="agri-btn-primary w-full py-3">
            <Bug className="h-4 w-4" />
            {loading ? 'Analyzing with Deep Learning Model...' : 'Detect Plant Disease'}
          </button>
        </form>

        <div className="agri-card p-6 lg:col-span-3">
          {!result ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12 text-slate-500">
              <LeafScannerIllustration className="w-24 h-24 mb-3 opacity-80" />
              <p className="text-sm font-medium text-slate-700">Upload a leaf image to run disease diagnostics</p>
              <p className="text-xs max-w-md mt-1">
                If the image is blurry, non-leaf, or below confidence threshold, AgriSmart AI reports an uncertain result instead of guessing.
              </p>
            </div>
          ) : result.is_uncertain ? (
            <div className="space-y-4">
              <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4">
                <AlertTriangle className="h-6 w-6 text-amber-600 shrink-0 mt-0.5" />
                <div>
                  <h3 className="font-display text-lg font-bold text-amber-900">Uncertain Diagnosis</h3>
                  <p className="text-sm text-amber-800 mt-1">
                    {result.message || 'The uploaded image is unclear or confidence is too low for a reliable diagnosis.'}
                  </p>
                  <p className="text-xs font-semibold text-amber-700 mt-2">
                    Top confidence: {(result.confidence_score * 100).toFixed(1)}% · Model: {result.model_version}
                  </p>
                </div>
              </div>
              <div className="rounded-xl bg-slate-50 p-4 text-xs text-slate-600 space-y-1">
                <p className="font-semibold text-slate-800">Tips for a reliable scan:</p>
                <p>• Capture a single diseased leaf against a plain background in natural daylight.</p>
                <p>• Ensure lesions or spots are in sharp focus.</p>
              </div>
            </div>
          ) : (
            <div className="space-y-5 animate-fade-in">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
                <div>
                  <span className="inline-flex items-center gap-1 rounded-full bg-agri-100 px-3 py-0.5 text-xs font-semibold text-agri-800">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Crop: {result.affected_crop}
                  </span>
                  <h3 className="mt-2 font-display text-2xl font-bold text-slate-900">{result.disease_name}</h3>
                </div>
                <div className="text-right">
                  <p className="text-xs text-slate-500">Confidence Score</p>
                  <p className="font-display text-2xl font-bold text-agri-700">
                    {(result.confidence_score * 100).toFixed(1)}%
                  </p>
                  <p className="text-[11px] text-slate-400">Model {result.model_version}</p>
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-4 text-sm">
                <div className="rounded-xl bg-rose-50/60 border border-rose-100 p-4">
                  <h4 className="font-semibold text-rose-900 mb-2 flex items-center gap-1.5">
                    <ShieldAlert className="h-4 w-4" /> Symptoms
                  </h4>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-slate-700">
                    {result.symptoms.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>

                <div className="rounded-xl bg-amber-50/60 border border-amber-100 p-4">
                  <h4 className="font-semibold text-amber-900 mb-2">Possible Causes</h4>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-slate-700">
                    {result.possible_causes.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>

                <div className="rounded-xl bg-emerald-50/60 border border-emerald-100 p-4">
                  <h4 className="font-semibold text-agri-900 mb-2">Preventive Measures</h4>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-slate-700">
                    {result.preventive_measures.map((p, i) => <li key={i}>{p}</li>)}
                  </ul>
                </div>

                <div className="rounded-xl bg-sky-50/60 border border-sky-100 p-4">
                  <h4 className="font-semibold text-sky-900 mb-2">Treatment Recommendations</h4>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-slate-700">
                    {result.treatment_recommendations.map((t, i) => <li key={i}>{t}</li>)}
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
