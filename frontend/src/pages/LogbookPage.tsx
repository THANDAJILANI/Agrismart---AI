import React, { useEffect, useState } from 'react';
import { Plus, Trash2, Download, FileText, Search } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import type { Farm, FarmActivity } from '../types';
import { LoadingState } from '../components/LoadingState';
import { ErrorAlert } from '../components/ErrorAlert';
import { exportToCSV, exportToPDF } from '../utils/export';

const activityTypes = [
  'sowing',
  'fertilizer',
  'pesticide',
  'irrigation',
  'inspection',
  'harvesting',
  'expense',
  'other',
];

export const LogbookPage: React.FC = () => {
  const [activities, setActivities] = useState<FarmActivity[]>([]);
  const [farms, setFarms] = useState<Farm[]>([]);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [monthFilter, setMonthFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    farm_id: '',
    activity_type: 'sowing',
    title: '',
    description: '',
    activity_date: new Date().toISOString().slice(0, 10),
    crop_name: '',
    expense_amount: '0',
    notes: '',
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [actRes, farmRes] = await Promise.all([
        api.get<{ items: FarmActivity[] }>('/api/activities?limit=100'),
        api.get<{ items: Farm[] }>('/api/farms'),
      ]);
      setActivities(actRes.data.items || []);
      setFarms(farmRes.data.items || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.post('/api/activities', {
        ...form,
        farm_id: form.farm_id || null,
        expense_amount: Number(form.expense_amount || 0),
      });
      setShowForm(false);
      setForm({
        farm_id: '',
        activity_type: 'sowing',
        title: '',
        description: '',
        activity_date: new Date().toISOString().slice(0, 10),
        crop_name: '',
        expense_amount: '0',
        notes: '',
      });
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Delete this activity entry?')) return;
    try {
      await api.delete(`/api/activities/${id}`);
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const filtered = activities.filter((a) => {
    const matchSearch =
      !search ||
      a.title.toLowerCase().includes(search.toLowerCase()) ||
      (a.crop_name || '').toLowerCase().includes(search.toLowerCase());
    const matchType = !typeFilter || a.activity_type === typeFilter;
    const matchMonth = !monthFilter || a.activity_date.startsWith(monthFilter);
    return matchSearch && matchType && matchMonth;
  });

  const totalExpense = filtered.reduce((acc, a) => acc + (a.expense_amount || 0), 0);

  const handleCSV = () => {
    exportToCSV(
      'agrismart-farm-logbook.csv',
      ['Date', 'Type', 'Title', 'Crop', 'Description', 'Expense (INR)'],
      filtered.map((a) => [a.activity_date, a.activity_type, a.title, a.crop_name || '', a.description, a.expense_amount])
    );
  };

  const handlePDF = () => {
    exportToPDF(
      'agrismart-farm-logbook.pdf',
      'Digital Farming Activity Logbook',
      `Total Expenses: INR ${totalExpense}`,
      ['Date', 'Type', 'Title', 'Crop', 'Expense (INR)'],
      filtered.map((a) => [a.activity_date, a.activity_type, a.title, a.crop_name || '-', a.expense_amount])
    );
  };

  if (loading) return <LoadingState message="Loading farming activity logbook..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-2xl font-bold text-slate-900">Digital Farm Logbook</h2>
          <p className="text-sm text-slate-500">Record sowing, fertilizer, pesticide, irrigation, harvest &amp; expenses</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={handleCSV} className="agri-btn-secondary">
            <Download className="h-4 w-4" /> CSV
          </button>
          <button type="button" onClick={handlePDF} className="agri-btn-secondary">
            <FileText className="h-4 w-4" /> PDF
          </button>
          <button type="button" onClick={() => setShowForm((s) => !s)} className="agri-btn-primary">
            <Plus className="h-4 w-4" /> {showForm ? 'Close' : 'Log Activity'}
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      {showForm && (
        <form onSubmit={handleSubmit} className="agri-card p-6 space-y-4 animate-slide-up">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Activity Type</label>
              <select
                value={form.activity_type}
                onChange={(e) => setForm({ ...form, activity_type: e.target.value })}
                className="agri-input capitalize"
              >
                {activityTypes.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Title</label>
              <input type="text" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Urea Top Dressing" className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Date</label>
              <input type="date" required value={form.activity_date} onChange={(e) => setForm({ ...form, activity_date: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Expense (₹)</label>
              <input type="number" step="0.01" min="0" value={form.expense_amount} onChange={(e) => setForm({ ...form, expense_amount: e.target.value })} className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Farm (Optional)</label>
              <select value={form.farm_id} onChange={(e) => setForm({ ...form, farm_id: e.target.value })} className="agri-input">
                <option value="">Select farm...</option>
                {farms.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Crop Name</label>
              <input type="text" value={form.crop_name} onChange={(e) => setForm({ ...form, crop_name: e.target.value })} placeholder="Paddy" className="agri-input" />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Description</label>
              <input type="text" required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Applied 45 kg/acre urea after light rain" className="agri-input" />
            </div>
          </div>
          <button type="submit" className="agri-btn-primary">Save Activity</button>
        </form>
      )}

      <div className="agri-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search logbook..." className="agri-input pl-9 w-52" />
          </div>
          <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="agri-input w-40 capitalize">
            <option value="">All Types</option>
            {activityTypes.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <input type="month" value={monthFilter} onChange={(e) => setMonthFilter(e.target.value)} className="agri-input w-44" />
        </div>
        <div className="text-sm font-semibold text-agri-800">
          Filtered Total Expense: <span className="font-display text-base">₹{totalExpense.toLocaleString()}</span>
        </div>
      </div>

      <div className="agri-card p-5 overflow-x-auto">
        {filtered.length === 0 ? (
          <p className="py-8 text-center text-sm text-slate-500">No farm activities match your criteria.</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">Date</th>
                <th className="py-2 pr-4">Type</th>
                <th className="py-2 pr-4">Title &amp; Details</th>
                <th className="py-2 pr-4">Crop</th>
                <th className="py-2 pr-4">Expense</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((a) => (
                <tr key={a.id}>
                  <td className="py-3 pr-4 text-slate-600 whitespace-nowrap">{a.activity_date}</td>
                  <td className="py-3 pr-4">
                    <span className="rounded-full bg-agri-50 px-2.5 py-0.5 text-xs font-semibold text-agri-700 capitalize">
                      {a.activity_type}
                    </span>
                  </td>
                  <td className="py-3 pr-4">
                    <p className="font-semibold text-slate-800">{a.title}</p>
                    <p className="text-xs text-slate-500">{a.description}</p>
                  </td>
                  <td className="py-3 pr-4 text-slate-600">{a.crop_name || '—'}</td>
                  <td className="py-3 pr-4 font-semibold text-slate-900">₹{a.expense_amount}</td>
                  <td className="py-3">
                    <button type="button" onClick={() => handleDelete(a.id)} className="text-red-600 hover:text-red-800 p-1">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};
