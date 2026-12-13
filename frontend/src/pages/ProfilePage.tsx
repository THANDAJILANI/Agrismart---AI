import React, { useState } from 'react';
import { UserCircle, Save, CheckCircle2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, extractErrorMessage } from '../services/api';
import type { User } from '../types';
import { ErrorAlert } from '../components/ErrorAlert';

export const ProfilePage: React.FC = () => {
  const { user, updateUserLocal } = useAuth();
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    phone_number: user?.phone_number || '',
    state: user?.state || '',
    district: user?.district || '',
    village: user?.village || '',
    farm_location: user?.farm_location || '',
    preferred_language: user?.preferred_language || 'en',
  });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaved(false);
    setSaving(true);
    try {
      const { data } = await api.put<User>('/api/auth/me', form);
      updateUserLocal(data);
      setSaved(true);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="agri-card p-6">
        <div className="flex items-center gap-4 pb-5 border-b border-slate-100">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-agri-100 text-agri-700">
            <UserCircle className="h-8 w-8" />
          </div>
          <div>
            <h2 className="font-display text-xl font-bold text-slate-900">{user?.full_name}</h2>
            <p className="text-sm text-slate-500">
              {user?.email} · <span className="font-semibold text-agri-700">Farmer</span>
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <ErrorAlert message={error} onClose={() => setError('')} />
          {saved && (
            <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-agri-800">
              <CheckCircle2 className="h-4 w-4 text-agri-600" />
              Profile updated and saved to MongoDB.
            </div>
          )}

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phone Number</label>
              <input
                type="tel"
                required
                value={form.phone_number}
                onChange={(e) => setForm({ ...form, phone_number: e.target.value })}
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">State</label>
              <input
                type="text"
                required
                value={form.state}
                onChange={(e) => setForm({ ...form, state: e.target.value })}
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">District</label>
              <input
                type="text"
                required
                value={form.district}
                onChange={(e) => setForm({ ...form, district: e.target.value })}
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Village</label>
              <input
                type="text"
                required
                value={form.village}
                onChange={(e) => setForm({ ...form, village: e.target.value })}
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
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Assistant Language</label>
              <select
                value={form.preferred_language}
                onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
                className="agri-input"
              >
                <option value="en">English</option>
                <option value="te">Telugu (తెలుగు)</option>
                <option value="hi">Hindi (हिन्दी)</option>
                <option value="ta">Tamil (தமிழ்)</option>
              </select>
            </div>
          </div>

          <div className="pt-2">
            <button type="submit" disabled={saving} className="agri-btn-primary">
              <Save className="h-4 w-4" />
              {saving ? 'Saving...' : 'Save Profile Changes'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
