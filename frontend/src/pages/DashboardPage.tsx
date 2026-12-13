import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Sprout,
  Wheat,
  FlaskConical,
  CloudSun,
  Award,
  TrendingUp,
  Droplets,
  Bug,
  Store,
  Thermometer,
  Wind,
  CloudRain,
  AlertTriangle,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { api, extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import type { AnalyticsResponse, WeatherResponse } from '../types';
import { LoadingState } from '../components/LoadingState';
import { ErrorAlert } from '../components/ErrorAlert';
import { FarmHeroIllustration } from '../components/AgriIllustrations';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null);
  const [weather, setWeather] = useState<WeatherResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const loadDashboard = async () => {
      setLoading(true);
      setError('');
      try {
        const locationQuery = encodeURIComponent(user?.farm_location || `${user?.district || ''}, ${user?.state || ''}`);
        const [analyticsRes, weatherRes] = await Promise.allSettled([
          api.get<AnalyticsResponse>('/api/analytics'),
          api.get<WeatherResponse>(`/api/weather?location=${locationQuery}`),
        ]);

        if (analyticsRes.status === 'fulfilled') {
          setAnalytics(analyticsRes.value.data);
        } else {
          setError(extractErrorMessage(analyticsRes.reason, 'Failed to load dashboard analytics'));
        }

        if (weatherRes.status === 'fulfilled') {
          setWeather(weatherRes.value.data);
        }
      } finally {
        setLoading(false);
      }
    };
    loadDashboard();
  }, [user]);

  if (loading) return <LoadingState message="Loading your personalized farm dashboard..." />;

  const s = analytics?.summary;

  const cards = [
    {
      title: 'Total Farms',
      value: s ? `${s.total_farms}` : '0',
      sub: 'Registered plots',
      icon: Sprout,
      to: '/farms',
      color: 'bg-emerald-50 text-agri-700',
    },
    {
      title: 'Current Crop',
      value: s?.current_crop || 'Not set',
      sub: 'Primary active crop',
      icon: Wheat,
      to: '/farms',
      color: 'bg-lime-50 text-lime-700',
    },
    {
      title: 'Soil Health Score',
      value: s?.soil_health_score !== null && s?.soil_health_score !== undefined ? `${s.soil_health_score}/100` : 'No report',
      sub: 'From latest lab soil analysis',
      icon: FlaskConical,
      to: '/soil-analysis',
      color: 'bg-teal-50 text-teal-700',
    },
    {
      title: 'Weather Conditions',
      value: weather?.current ? `${weather.current.temperature}°C · ${weather.current.condition}` : 'Unavailable',
      sub: weather?.current ? `Humidity ${weather.current.humidity}%` : (weather?.notice || 'Temporarily unavailable'),
      icon: CloudSun,
      to: '/weather',
      color: 'bg-sky-50 text-sky-700',
    },
    {
      title: 'Best Crop Recommendation',
      value: s?.best_crop_recommendation || 'Run advisor',
      sub: 'ML suitability top pick',
      icon: Award,
      to: '/crop-recommendation',
      color: 'bg-green-50 text-green-700',
    },
    {
      title: 'Expected Crop Yield',
      value: s?.expected_crop_yield !== null && s?.expected_crop_yield !== undefined ? `${s.expected_crop_yield} t/ha` : 'Not predicted',
      sub: 'ML regression forecast',
      icon: TrendingUp,
      to: '/yield-prediction',
      color: 'bg-amber-50 text-amber-700',
    },
    {
      title: 'Irrigation Recommendation',
      value: s?.irrigation_recommendation || 'No schedule',
      sub: 'FAO-56 + ML advisory',
      icon: Droplets,
      to: '/irrigation',
      color: 'bg-cyan-50 text-cyan-700',
    },
    {
      title: 'Plant Disease Alerts',
      value: `${s?.disease_alerts_count ?? 0} detected`,
      sub: 'Recent leaf scan alerts',
      icon: Bug,
      to: '/disease-history',
      color: 'bg-rose-50 text-rose-700',
    },
    {
      title: 'Agricultural Market Prices',
      value: s?.latest_market_price ? `₹${s.latest_market_price.modal_price}/${s.latest_market_price.unit}` : 'Check Mandi',
      sub: s?.latest_market_price ? `${s.latest_market_price.commodity} · ${s.latest_market_price.market}` : 'APMC mandi prices',
      icon: Store,
      to: '/marketplace',
      color: 'bg-purple-50 text-purple-700',
    },
  ];

  return (
    <div className="space-y-6">
      <ErrorAlert message={error} onClose={() => setError('')} />

      {/* Welcome Banner */}
      <div className="agri-card p-6 bg-gradient-to-r from-agri-700 via-agri-600 to-emerald-600 text-white border-none flex flex-col md:flex-row items-center justify-between gap-4">
        <div>
          <span className="inline-block rounded-full bg-white/20 px-3 py-1 text-xs font-semibold tracking-wide">
            Smart Farming Platform
          </span>
          <h2 className="mt-2 font-display text-2xl font-bold">
            AgriSmart AI Overview — {user?.farm_location || user?.district}
          </h2>
          <p className="mt-1 text-sm text-emerald-100 max-w-2xl">
            Real-time weather intelligence, trained ML diagnostics, and live farm analytics connected to your MongoDB records.
          </p>
          <div className="mt-4 flex flex-wrap gap-2.5">
            <Link to="/disease-detection" className="rounded-xl bg-white px-4 py-2 text-xs font-bold text-agri-800 hover:bg-emerald-50 transition">
              Scan Plant Leaf
            </Link>
            <Link to="/soil-analysis" className="rounded-xl bg-white/15 px-4 py-2 text-xs font-bold text-white hover:bg-white/25 transition">
              Analyze Soil Lab Report
            </Link>
            <Link to="/assistant" className="rounded-xl bg-white/15 px-4 py-2 text-xs font-bold text-white hover:bg-white/25 transition">
              Ask AI Voice Assistant
            </Link>
          </div>
        </div>
        <FarmHeroIllustration className="w-44 h-36 shrink-0" />
      </div>

      {/* 9 Dashboard Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {cards.map(({ title, value, sub, icon: Icon, to, color }) => (
          <Link key={title} to={to} className="agri-card p-5 flex items-start justify-between gap-3 group">
            <div className="min-w-0">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
              <p className="mt-1.5 font-display text-xl font-bold text-slate-900 truncate group-hover:text-agri-700 transition">
                {value}
              </p>
              <p className="mt-1 text-xs text-slate-500 truncate">{sub}</p>
            </div>
            <div className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${color}`}>
              <Icon className="h-5 w-5" />
            </div>
          </Link>
        ))}
      </div>

      {/* Weather Snapshot */}
      <div className="agri-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div>
            <h3 className="font-display text-lg font-bold text-slate-900">Weather Snapshot</h3>
            <p className="text-xs text-slate-500">
              {weather ? `${weather.location} · Provider: ${weather.provider}` : 'Weather data unavailable'}
            </p>
          </div>
          <Link to="/weather" className="text-xs font-semibold text-agri-700 hover:underline">
            7-Day Forecast & Advisory →
          </Link>
        </div>

        {weather?.current ? (
          <div className="space-y-4">
            {weather.notice && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900">
                {weather.notice}
              </div>
            )}
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              <div className="rounded-xl bg-agri-50/70 p-3.5">
                <div className="flex items-center gap-1.5 text-xs text-slate-600"><Thermometer className="h-4 w-4 text-agri-700" /> Temperature</div>
                <p className="mt-1 text-lg font-bold text-slate-900">{weather.current.temperature}°C</p>
              </div>
              <div className="rounded-xl bg-agri-50/70 p-3.5">
                <div className="flex items-center gap-1.5 text-xs text-slate-600"><Droplets className="h-4 w-4 text-sky-600" /> Humidity</div>
                <p className="mt-1 text-lg font-bold text-slate-900">{weather.current.humidity}%</p>
              </div>
              <div className="rounded-xl bg-agri-50/70 p-3.5">
                <div className="flex items-center gap-1.5 text-xs text-slate-600"><CloudRain className="h-4 w-4 text-blue-600" /> Rainfall</div>
                <p className="mt-1 text-lg font-bold text-slate-900">{weather.current.rainfall_mm} mm</p>
              </div>
              <div className="rounded-xl bg-agri-50/70 p-3.5">
                <div className="flex items-center gap-1.5 text-xs text-slate-600"><Wind className="h-4 w-4 text-teal-600" /> Wind Speed</div>
                <p className="mt-1 text-lg font-bold text-slate-900">{weather.current.wind_speed} km/h</p>
              </div>
              <div className="rounded-xl bg-agri-50/70 p-3.5 col-span-2 sm:col-span-1">
                <div className="flex items-center gap-1.5 text-xs text-slate-600"><CloudSun className="h-4 w-4 text-amber-600" /> Condition</div>
                <p className="mt-1 text-sm font-bold text-slate-900 capitalize">{weather.current.description}</p>
              </div>
            </div>

            {weather.alerts.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 space-y-1.5">
                <p className="flex items-center gap-1.5 text-xs font-bold text-amber-800">
                  <AlertTriangle className="h-4 w-4" /> Weather-Based Crop Alerts
                </p>
                {weather.alerts.map((a, idx) => (
                  <p key={idx} className="text-xs text-amber-900">• {a.message}</p>
                ))}
              </div>
            )}
          </div>
        ) : (
          <p className="text-sm text-slate-500">
            {weather?.notice || 'Weather data is temporarily unavailable. Please try again in a few minutes.'}
          </p>
        )}
      </div>

      {/* Analytics Charts Grid */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="agri-card p-5">
          <h3 className="font-display text-base font-bold text-slate-900 mb-3">Soil Health Trends</h3>
          {analytics && analytics.soil_health_trends.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={analytics.soil_health_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="score" stroke="#16a34a" fill="#bbf7d0" name="Soil Score" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">Submit a soil lab analysis to visualize soil health trends.</p>
          )}
        </div>

        <div className="agri-card p-5">
          <h3 className="font-display text-base font-bold text-slate-900 mb-3">Yield Prediction History</h3>
          {analytics && analytics.yield_prediction_history.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.yield_prediction_history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="yield_per_ha" fill="#15803d" radius={[6, 6, 0, 0]} name="Yield (t/ha)" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">Run a yield prediction to view historical yield forecasts.</p>
          )}
        </div>

        <div className="agri-card p-5">
          <h3 className="font-display text-base font-bold text-slate-900 mb-3">Crop Performance</h3>
          {analytics && analytics.crop_performance.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.crop_performance}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="expected_yield" fill="#22c55e" radius={[6, 6, 0, 0]} name="Avg Yield (t/ha)" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">No crop performance records yet.</p>
          )}
        </div>

        <div className="agri-card p-5">
          <h3 className="font-display text-base font-bold text-slate-900 mb-3">Rainfall Analysis (7-Day Forecast)</h3>
          {weather && weather.forecast_7day.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={weather.forecast_7day}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="rainfall_mm" stroke="#0284c7" strokeWidth={2.5} name="Rainfall (mm)" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">Rainfall forecast will appear once weather data loads.</p>
          )}
        </div>
      </div>

      {/* Farm Activity History */}
      <div className="agri-card p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-display text-base font-bold text-slate-900">Recent Farm Activity History</h3>
          <Link to="/logbook" className="text-xs font-semibold text-agri-700 hover:underline">
            Open Logbook →
          </Link>
        </div>
        {analytics && analytics.recent_activities.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Date</th>
                  <th className="py-2 pr-4">Type</th>
                  <th className="py-2 pr-4">Activity</th>
                  <th className="py-2 pr-4">Crop</th>
                  <th className="py-2">Expense</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {analytics.recent_activities.map((a) => (
                  <tr key={a.id}>
                    <td className="py-2.5 pr-4 text-slate-600">{a.activity_date}</td>
                    <td className="py-2.5 pr-4">
                      <span className="rounded-full bg-agri-50 px-2.5 py-0.5 text-xs font-semibold text-agri-700 capitalize">
                        {a.activity_type}
                      </span>
                    </td>
                    <td className="py-2.5 pr-4 font-medium text-slate-800">{a.title}</td>
                    <td className="py-2.5 pr-4 text-slate-600">{a.crop_name || '—'}</td>
                    <td className="py-2.5 font-semibold text-slate-800">₹{a.expense_amount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="py-6 text-center text-sm text-slate-500">No farm activities logged yet.</p>
        )}
      </div>
    </div>
  );
};
