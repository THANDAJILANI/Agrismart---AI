import React, { useEffect, useState } from 'react';
import { Search, History } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import type { DiseasePrediction } from '../types';
import { LoadingState } from '../components/LoadingState';
import { ErrorAlert } from '../components/ErrorAlert';

export const DiseaseHistoryPage: React.FC = () => {
  const [items, setItems] = useState<DiseasePrediction[]>([]);
  const [search, setSearch] = useState('');
  const [cropFilter, setCropFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const { data } = await api.get<{ items: DiseasePrediction[] }>('/api/disease/history?limit=50');
        setItems(data.items || []);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const crops = Array.from(new Set(items.map((i) => i.affected_crop).filter(Boolean)));
  const filtered = items.filter((item) => {
    const matchesSearch =
      !search ||
      item.disease_name.toLowerCase().includes(search.toLowerCase()) ||
      item.affected_crop.toLowerCase().includes(search.toLowerCase());
    const matchesCrop = !cropFilter || item.affected_crop === cropFilter;
    return matchesSearch && matchesCrop;
  });

  if (loading) return <LoadingState message="Loading disease detection history..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-2xl font-bold text-slate-900">Disease History</h2>
          <p className="text-sm text-slate-500">All past plant leaf scans and treatment recommendations stored in MongoDB</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search crop or disease..."
              className="agri-input pl-9 w-56"
            />
          </div>
          <select value={cropFilter} onChange={(e) => setCropFilter(e.target.value)} className="agri-input w-44">
            <option value="">All Crops</option>
            {crops.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      {filtered.length === 0 ? (
        <div className="agri-card p-10 text-center">
          <History className="h-10 w-10 text-agri-600 mx-auto mb-2" />
          <p className="text-sm font-medium text-slate-700">No disease prediction records found.</p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {filtered.map((item) => (
            <div key={item.id} className="agri-card p-5 flex gap-4">
              {item.image_url ? (
                <img
                  src={item.image_url}
                  alt={item.disease_name}
                  className="h-24 w-24 rounded-xl object-cover border border-emerald-100 shrink-0"
                />
              ) : (
                <div className="h-24 w-24 rounded-xl bg-agri-50 flex items-center justify-center text-xs text-slate-400 shrink-0">
                  No Image
                </div>
              )}
              <div className="min-w-0 flex-1">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-semibold uppercase tracking-wide text-agri-700">
                      {item.affected_crop}
                    </span>
                    <h3 className="font-display text-base font-bold text-slate-900 truncate">
                      {item.is_uncertain ? 'Uncertain Diagnosis' : item.disease_name}
                    </h3>
                  </div>
                  <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-bold text-agri-800 shrink-0">
                    {(item.confidence_score * 100).toFixed(1)}%
                  </span>
                </div>
                <p className="text-xs text-slate-400 mt-0.5">
                  {new Date(item.created_at).toLocaleString()}
                </p>
                {item.treatment_recommendations?.length > 0 && (
                  <p className="text-xs text-slate-600 mt-2 line-clamp-2">
                    <span className="font-semibold text-slate-800">Treatment: </span>
                    {item.treatment_recommendations[0]}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
