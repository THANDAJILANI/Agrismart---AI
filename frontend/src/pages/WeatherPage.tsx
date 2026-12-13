import React, { useEffect, useState } from 'react';
import { CloudSun, Thermometer, Droplets, Wind, CloudRain, AlertTriangle, Search } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { api, extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import type { WeatherResponse } from '../types';
import { LoadingState } from '../components/LoadingState';
import { ErrorAlert } from '../components/ErrorAlert';

export const WeatherPage: React.FC = () => {
  const { user } = useAuth();
  const [location, setLocation] = useState(user?.farm_location || `${user?.district || 'Guntur'}, ${user?.state || 'Andhra Pradesh'}`);
  const [weather, setWeather] = useState<WeatherResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchWeather = async (loc: string) => {
    setLoading(true);
    setError('');
    try {
      const { data } = await api.get<WeatherResponse>(`/api/weather?location=${encodeURIComponent(loc)}`);
      setWeather(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch live weather'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchWeather(location);
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (location.trim()) fetchWeather(location.trim());
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-2xl font-bold text-slate-900">Weather-Based Farm Advisory</h2>
          <p className="text-sm text-slate-500">Live conditions, 7-day forecast, severe weather warnings &amp; crop advisories</p>
        </div>
        <form onSubmit={handleSearch} className="flex gap-2">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="City, District or State"
              className="agri-input pl-9 w-64"
            />
          </div>
          <button type="submit" className="agri-btn-primary">Update</button>
        </form>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      {loading ? (
        <LoadingState message="Fetching live weather forecast..." />
      ) : weather && weather.current ? (
        <div className="space-y-6">
          {weather.notice && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
              {weather.notice}
            </div>
          )}
          <div className="agri-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <h3 className="font-display text-xl font-bold text-slate-900">{weather.location}</h3>
                <p className="text-xs text-slate-500">
                  Source: {weather.provider} · Updated {new Date(weather.fetched_at).toLocaleString()}
                </p>
              </div>
              <span className="rounded-full bg-agri-100 px-3 py-1 text-xs font-semibold text-agri-800 capitalize">
                {weather.current.description}
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              <div className="rounded-xl bg-agri-50/70 p-4">
                <p className="text-xs text-slate-600 flex items-center gap-1"><Thermometer className="h-4 w-4 text-agri-700" /> Temp</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{weather.current.temperature}°C</p>
              </div>
              <div className="rounded-xl bg-agri-50/70 p-4">
                <p className="text-xs text-slate-600 flex items-center gap-1"><Droplets className="h-4 w-4 text-sky-600" /> Humidity</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{weather.current.humidity}%</p>
              </div>
              <div className="rounded-xl bg-agri-50/70 p-4">
                <p className="text-xs text-slate-600 flex items-center gap-1"><CloudRain className="h-4 w-4 text-blue-600" /> Rainfall</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{weather.current.rainfall_mm} mm</p>
              </div>
              <div className="rounded-xl bg-agri-50/70 p-4">
                <p className="text-xs text-slate-600 flex items-center gap-1"><Wind className="h-4 w-4 text-teal-600" /> Wind</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{weather.current.wind_speed} km/h</p>
              </div>
              <div className="rounded-xl bg-agri-50/70 p-4">
                <p className="text-xs text-slate-600 flex items-center gap-1"><CloudSun className="h-4 w-4 text-amber-600" /> Sky</p>
                <p className="mt-1 text-base font-bold text-slate-900">{weather.current.condition}</p>
              </div>
            </div>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="agri-card p-5">
              <h3 className="font-display text-base font-bold text-slate-900 mb-3">7-Day Rainfall &amp; Temperature Forecast</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={weather.forecast_7day}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Area type="monotone" dataKey="temp_max" stroke="#16a34a" fill="#bbf7d0" name="Max Temp (°C)" />
                    <Area type="monotone" dataKey="rainfall_mm" stroke="#0284c7" fill="#bae6fd" name="Rainfall (mm)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="agri-card p-5 space-y-4">
              <div>
                <h3 className="font-display text-base font-bold text-slate-900 mb-2">Weather Alerts</h3>
                {weather.alerts.length === 0 ? (
                  <p className="text-xs text-slate-500">No severe weather alerts for your area.</p>
                ) : (
                  <div className="space-y-2">
                    {weather.alerts.map((a, idx) => (
                      <div key={idx} className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 flex items-start gap-2">
                        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-600" />
                        <span><strong className="uppercase">{a.type}:</strong> {a.message}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <h3 className="font-display text-base font-bold text-slate-900 mb-2">Crop-Specific Weather Advisory</h3>
                <ul className="list-disc pl-4 space-y-1.5 text-xs text-slate-700">
                  {weather.crop_advisory.map((adv, idx) => <li key={idx}>{adv}</li>)}
                </ul>
              </div>
            </div>
          </div>

          <div className="agri-card p-5">
            <h3 className="font-display text-base font-bold text-slate-900 mb-3">7-Day Daily Breakdown</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
              {weather.forecast_7day.map((day) => (
                <div key={day.date} className="rounded-xl border border-emerald-100 bg-agri-50/40 p-3 text-center">
                  <p className="text-xs font-bold text-slate-700">{day.date}</p>
                  <p className="mt-1 text-sm font-bold text-agri-700">{day.temp_max}° / {day.temp_min}°C</p>
                  <p className="mt-1 text-[11px] text-slate-600 capitalize">{day.description}</p>
                  <p className="mt-1 text-[11px] font-semibold text-sky-700">{day.rainfall_mm} mm rain</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : weather ? (
        <div className="agri-card p-8 text-center space-y-2">
          <CloudSun className="h-10 w-10 text-amber-500 mx-auto" />
          <h3 className="font-display text-lg font-bold text-slate-900">Weather Data Temporarily Unavailable</h3>
          <p className="text-sm text-slate-600 max-w-md mx-auto">
            {weather.notice || 'Weather service is temporarily unavailable. Please try again in a few minutes.'}
          </p>
        </div>
      ) : null}
    </div>
  );
};
