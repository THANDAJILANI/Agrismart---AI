import React, { useEffect, useState } from 'react';
import { Plus, Pencil, Trash2, Sprout, MapPin } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import type { Farm } from '../types';
import { LoadingState } from '../components/LoadingState';
import { ErrorAlert } from '../components/ErrorAlert';

const emptyForm = {
  farm_name: '',
  farm_location: '',
  area_hectares: 1,
  soil_type: 'Loamy',
  current_crop: '',
  sowing_date: '',
  harvest_date: '',
  irrigation_method: 'Drip',
};

export const FarmsPage: React.FC = () => {
  const { user } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState({ ...emptyForm, farm_location: user?.farm_location || '' });
  const [saving, setSaving] = useState(false);

  const loadFarms = async () => {
    setLoading(true);
    try {
      const { data } = await api.get<{ items: Farm[] }>('/api/farms');
      setFarms(data.items || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFarms();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      const payload = {
        ...form,
        area_hectares: Number(form.area_hectares),
        sowing_date: form.sowing_date || null,
        harvest_date: form.harvest_date || null,
      };
      if (editingId) {
        await api.put(`/api/farms/${editingId}`, payload);
      } else {
        await api.post('/api/farms', payload);
      }
      setShowForm(false);
      setEditingId(null);
      setForm({ ...emptyForm, farm_location: user?.farm_location || '' });
      await loadFarms();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleEdit = (farm: Farm) => {
    setEditingId(farm.id);
    setForm({
      farm_name: farm.farm_name,
      farm_location: farm.farm_location,
      area_hectares: farm.area_hectares,
      soil_type: farm.soil_type,
      current_crop: farm.current_crop,
      sowing_date: farm.sowing_date || '',
      harvest_date: farm.harvest_date || '',
      irrigation_method: farm.irrigation_method,
    });
    setShowForm(true);
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Delete this farm record?')) return;
    try {
      await api.delete(`/api/farms/${id}`);
      await loadFarms();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading your registered farms..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-2xl font-bold text-slate-900">Farm Management</h2>
          <p className="text-sm text-slate-500">Manage multiple plots, crops, sowing schedules, and irrigation systems</p>
        </div>
        <button
          type="button"
          onClick={() => {
            setEditingId(null);
            setForm({ ...emptyForm, farm_location: user?.farm_location || '' });
            setShowForm((s) => !s);
          }}
          className="agri-btn-primary"
        >
          <Plus className="h-4 w-4" />
          {showForm ? 'Close Form' : 'Add New Farm'}
        </button>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      {showForm && (
        <form onSubmit={handleSubmit} className="agri-card p-6 space-y-4 animate-slide-up">
          <h3 className="font-display text-lg font-bold text-slate-900">
            {editingId ? 'Edit Farm Details' : 'Register New Farm'}
          </h3>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Farm Name</label>
              <input
                type="text"
                required
                value={form.farm_name}
                onChange={(e) => setForm({ ...form, farm_name: e.target.value })}
                placeholder="North Plot A"
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Farm Location</label>
              <input
                type="text"
                required
                value={form.farm_location}
                onChange={(e) => setForm({ ...form, farm_location: e.target.value })}
                placeholder="Tenali, Guntur"
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Farm Area (Hectares)</label>
              <input
                type="number"
                step="0.01"
                min="0.05"
                required
                value={form.area_hectares}
                onChange={(e) => setForm({ ...form, area_hectares: Number(e.target.value) })}
                className="agri-input"
              />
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
                <option value="Black">Black Cotton</option>
                <option value="Red">Red Soil</option>
                <option value="Alluvial">Alluvial</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Current Crop</label>
              <input
                type="text"
                required
                value={form.current_crop}
                onChange={(e) => setForm({ ...form, current_crop: e.target.value })}
                placeholder="Rice / Paddy"
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Irrigation Method</label>
              <select
                value={form.irrigation_method}
                onChange={(e) => setForm({ ...form, irrigation_method: e.target.value })}
                className="agri-input"
              >
                <option value="Drip">Drip Irrigation</option>
                <option value="Sprinkler">Sprinkler</option>
                <option value="Canal">Canal / Flood</option>
                <option value="Rainfed">Rainfed</option>
                <option value="Borewell">Borewell</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Sowing Date</label>
              <input
                type="date"
                value={form.sowing_date}
                onChange={(e) => setForm({ ...form, sowing_date: e.target.value })}
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Expected Harvest Date</label>
              <input
                type="date"
                value={form.harvest_date}
                onChange={(e) => setForm({ ...form, harvest_date: e.target.value })}
                className="agri-input"
              />
            </div>
          </div>
          <div className="flex gap-3">
            <button type="submit" disabled={saving} className="agri-btn-primary">
              {saving ? 'Saving...' : editingId ? 'Update Farm' : 'Save Farm'}
            </button>
            <button
              type="button"
              onClick={() => {
                setShowForm(false);
                setEditingId(null);
              }}
              className="agri-btn-secondary"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {farms.length === 0 ? (
        <div className="agri-card p-10 text-center">
          <Sprout className="h-10 w-10 text-agri-600 mx-auto mb-2" />
          <h3 className="font-display text-lg font-bold text-slate-900">No farms added yet</h3>
          <p className="text-sm text-slate-500 mt-1">Click &quot;Add New Farm&quot; to store your farm details in MongoDB.</p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {farms.map((farm) => (
            <div key={farm.id} className="agri-card p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-display text-lg font-bold text-slate-900">{farm.farm_name}</h3>
                    <p className="flex items-center gap-1 text-xs text-slate-500 mt-0.5">
                      <MapPin className="h-3.5 w-3.5 text-agri-600" />
                      {farm.farm_location}
                    </p>
                  </div>
                  <span className="rounded-full bg-agri-100 px-2.5 py-0.5 text-xs font-semibold text-agri-800">
                    {farm.area_hectares} ha
                  </span>
                </div>
                <dl className="mt-4 grid grid-cols-2 gap-y-2 text-xs">
                  <div>
                    <dt className="text-slate-400">Crop</dt>
                    <dd className="font-semibold text-slate-800">{farm.current_crop}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">Soil</dt>
                    <dd className="font-semibold text-slate-800">{farm.soil_type}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">Irrigation</dt>
                    <dd className="font-semibold text-slate-800">{farm.irrigation_method}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">Sowing Date</dt>
                    <dd className="font-semibold text-slate-800">{farm.sowing_date || '—'}</dd>
                  </div>
                </dl>
              </div>
              <div className="flex items-center gap-2 pt-3 border-t border-slate-100">
                <button type="button" onClick={() => handleEdit(farm)} className="agri-btn-secondary flex-1 py-1.5 text-xs">
                  <Pencil className="h-3.5 w-3.5" /> Edit
                </button>
                <button
                  type="button"
                  onClick={() => handleDelete(farm.id)}
                  className="inline-flex items-center justify-center gap-1 rounded-xl border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100"
                >
                  <Trash2 className="h-3.5 w-3.5" /> Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
