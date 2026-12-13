import React, { useEffect, useState } from 'react';
import { Download, FileText } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { api, extractErrorMessage } from '../services/api';
import type { AnalyticsResponse } from '../types';
import { LoadingState } from '../components/LoadingState';
import { ErrorAlert } from '../components/ErrorAlert';
import { exportToCSV, exportToPDF } from '../utils/export';

const COLORS = ['#16a34a', '#22c55e', '#0284c7', '#f59e0b', '#ef4444', '#8b5cf6'];

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<AnalyticsResponse>('/api/analytics')
      .then((res) => setData(res.data))
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState message="Building analytics from your MongoDB farm records..." />;

  const handleExportCSV = () => {
    if (!data) return;
    exportToCSV(
      'agrismart-analytics-report.csv',
      ['Category', 'Label', 'Value'],
      [
        ...data.crop_performance.map((c) => ['Crop Performance', c.crop, c.expected_yield]),
        ...data.soil_health_trends.map((s) => ['Soil Health Score', s.date, s.score]),
        ...data.monthly_expenses.map((m) => ['Monthly Expenses', m.month, m.expenses]),
      ]
    );
  };

  const handleExportPDF = () => {
    if (!data) return;
    exportToPDF(
      'agrismart-analytics-report.pdf',
      'Farm Analytics & Performance Report',
      `Farms: ${data.summary.total_farms} | Disease Alerts: ${data.summary.disease_alerts_count}`,
      ['Metric Category', 'Item / Date', 'Value'],
      [
        ...data.crop_performance.map((c) => ['Crop Performance (t/ha)', c.crop, c.expected_yield]),
        ...data.soil_health_trends.map((s) => ['Soil Health Score', s.date, s.score]),
        ...data.monthly_expenses.map((m) => ['Monthly Expense (INR)', m.month, m.expenses]),
      ]
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-2xl font-bold text-slate-900">Analytics &amp; Reports</h2>
          <p className="text-sm text-slate-500">Live charts computed strictly from your persisted MongoDB records</p>
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={handleExportCSV} className="agri-btn-secondary">
            <Download className="h-4 w-4" /> Export CSV
          </button>
          <button type="button" onClick={handleExportPDF} className="agri-btn-primary">
            <FileText className="h-4 w-4" /> Export PDF
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      {data && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="agri-card p-5">
            <h3 className="font-display text-base font-bold text-slate-900 mb-3">Crop Yield Comparison &amp; Performance</h3>
            {data.crop_performance.length > 0 ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.crop_performance}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="expected_yield" fill="#16a34a" name="Expected Yield (t/ha)" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="area" fill="#0ea5e9" name="Cultivated Area (ha)" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">No yield records yet.</p>
            )}
          </div>

          <div className="agri-card p-5">
            <h3 className="font-display text-base font-bold text-slate-900 mb-3">Soil Health Trends</h3>
            {data.soil_health_trends.length > 0 ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.soil_health_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="score" stroke="#16a34a" strokeWidth={2.5} name="Health Score" />
                    <Line type="monotone" dataKey="nitrogen" stroke="#f59e0b" strokeWidth={2} name="Nitrogen" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">No soil analyses yet.</p>
            )}
          </div>

          <div className="agri-card p-5">
            <h3 className="font-display text-base font-bold text-slate-900 mb-3">Disease Detection Statistics</h3>
            {data.disease_statistics.length > 0 ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={data.disease_statistics} dataKey="count" nameKey="disease" cx="50%" cy="50%" outerRadius={85} label>
                      {data.disease_statistics.map((_, idx) => (
                        <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">No plant disease scans yet.</p>
            )}
          </div>

          <div className="agri-card p-5">
            <h3 className="font-display text-base font-bold text-slate-900 mb-3">Irrigation Usage (mm)</h3>
            {data.irrigation_usage.length > 0 ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.irrigation_usage}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="quantity_mm" fill="#0284c7" name="Water (mm)" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">No irrigation advisories yet.</p>
            )}
          </div>

          <div className="agri-card p-5 lg:col-span-2">
            <h3 className="font-display text-base font-bold text-slate-900 mb-3">Monthly Farm Expenses (₹) &amp; Production History</h3>
            {data.monthly_expenses.length > 0 ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.monthly_expenses}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="expenses" fill="#15803d" name="Expenses (₹)" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="activities" fill="#4ade80" name="Activities Logged" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">Log farming expenses to track monthly trends.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
