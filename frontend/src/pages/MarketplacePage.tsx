import React, { useEffect, useState } from 'react';
import { Store, Search, Award, RefreshCw, Database, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { api, extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import type { MarketPricesResponse } from '../types';
import { LoadingState } from '../components/LoadingState';
import { ErrorAlert } from '../components/ErrorAlert';

export const MarketplacePage: React.FC = () => {
  const { user } = useAuth();
  const [commodity, setCommodity] = useState('');
  const [state, setState] = useState(user?.state || '');
  const [district, setDistrict] = useState('');
  const [data, setData] = useState<MarketPricesResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');

  const buildQueryString = () => {
    const params = new URLSearchParams();
    if (commodity) params.append('commodity', commodity);
    if (state) params.append('state', state);
    if (district) params.append('district', district);
    return params.toString();
  };

  const fetchPrices = async (manualRefresh = false) => {
    if (manualRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
    setError('');
    try {
      const qs = buildQueryString();
      const res = manualRefresh
        ? await api.post<MarketPricesResponse>(`/api/market-prices/refresh${qs ? `?${qs}` : ''}`)
        : await api.get<MarketPricesResponse>(`/api/market-prices${qs ? `?${qs}` : ''}`);
      setData(res.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch AGMARKNET / data.gov.in market prices'));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchPrices(false);
  }, []);

  const handleFilter = (e: React.FormEvent) => {
    e.preventDefault();
    fetchPrices(false);
  };

  const handleManualRefresh = () => {
    fetchPrices(true);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-2xl font-bold text-slate-900">Agricultural Marketplace &amp; Mandi Prices</h2>
          <p className="text-sm text-slate-500">
            AGMARKNET / data.gov.in APMC mandi prices with verified MongoDB cache fallback and arrival date attribution
          </p>
        </div>
        <button
          type="button"
          onClick={handleManualRefresh}
          disabled={loading || refreshing}
          className="agri-btn-secondary"
        >
          <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />
          {refreshing ? 'Refreshing AGMARKNET...' : 'Refresh Live Prices'}
        </button>
      </div>

      <form onSubmit={handleFilter} className="agri-card p-4 grid sm:grid-cols-4 gap-3">
        <input
          type="text"
          value={commodity}
          onChange={(e) => setCommodity(e.target.value)}
          placeholder="Crop / Commodity (e.g. Rice, Tomato)"
          className="agri-input"
        />
        <input
          type="text"
          value={state}
          onChange={(e) => setState(e.target.value)}
          placeholder="State (e.g. Andhra Pradesh)"
          className="agri-input"
        />
        <input
          type="text"
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
          placeholder="District (e.g. Guntur)"
          className="agri-input"
        />
        <button type="submit" disabled={loading || refreshing} className="agri-btn-primary">
          <Search className="h-4 w-4" /> Filter Mandi Prices
        </button>
      </form>

      <ErrorAlert message={error} onClose={() => setError('')} />

      {loading ? (
        <LoadingState message="Fetching mandi market prices..." />
      ) : data ? (
        <div className="space-y-6">
          {data.notice && (
            <div
              className={`rounded-xl border px-4 py-3 text-xs flex items-start gap-2.5 ${
                data.data_origin === 'cached_mongodb'
                  ? 'border-amber-200 bg-amber-50 text-amber-900'
                  : 'border-red-200 bg-red-50 text-red-900'
              }`}
            >
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">
                  {data.data_origin === 'cached_mongodb'
                    ? 'Government API Unavailable — Showing Verified Cached MongoDB Prices'
                    : 'Government AGMARKNET API Unavailable'}
                </p>
                <p className="mt-0.5">{data.notice}</p>
              </div>
            </div>
          )}

          {data.best_market_suggestion && (
            <div className="agri-card p-5 bg-gradient-to-r from-emerald-50 to-white border-emerald-200 flex items-start gap-3">
              <Award className="h-6 w-6 text-agri-700 shrink-0 mt-0.5" />
              <div>
                <p className="text-xs font-bold uppercase text-agri-800">
                  Best Market Suggestion ({data.is_live ? 'Live' : 'Cached MongoDB'})
                </p>
                <h3 className="font-display text-lg font-bold text-slate-900">
                  {data.best_market_suggestion.market} ({data.best_market_suggestion.district}, {data.best_market_suggestion.state}) — ₹{data.best_market_suggestion.modal_price}/Quintal
                </h3>
                <p className="text-xs text-slate-600 mt-0.5">{data.best_market_suggestion.reason}</p>
              </div>
            </div>
          )}

          {data.price_trends.length > 0 && (
            <div className="agri-card p-5">
              <h3 className="font-display text-base font-bold text-slate-900 mb-3">Modal Price Trend (₹/Quintal)</h3>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.price_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="modal_price" stroke="#16a34a" strokeWidth={2.5} name="Modal Price (₹)" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="agri-card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <h3 className="font-display text-base font-bold text-slate-900 flex items-center gap-2">
                <Store className="h-4 w-4 text-agri-700" /> APMC Mandi Price Table ({data.records.length})
              </h3>
              <div className="flex items-center gap-2 text-xs">
                {data.is_live ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 font-semibold text-agri-800">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Live API
                  </span>
                ) : data.data_origin === 'cached_mongodb' ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 font-semibold text-amber-800">
                    <Database className="h-3.5 w-3.5" /> Cached MongoDB
                  </span>
                ) : null}
                <span className="text-slate-500">Source: {data.source}</span>
              </div>
            </div>

            {data.records.length === 0 ? (
              <p className="py-10 text-center text-sm text-slate-600">
                Government market data is temporarily unavailable. No verified cached prices are available.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-100 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-2 pr-4">Commodity</th>
                      <th className="py-2 pr-4">APMC Market</th>
                      <th className="py-2 pr-4">District / State</th>
                      <th className="py-2 pr-4">Min (₹)</th>
                      <th className="py-2 pr-4">Modal (₹)</th>
                      <th className="py-2 pr-4">Max (₹)</th>
                      <th className="py-2 pr-4">Arrival Date</th>
                      <th className="py-2">Status &amp; Source</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.records.map((r, idx) => (
                      <tr key={r.id || idx}>
                        <td className="py-2.5 pr-4 font-semibold text-slate-900">{r.commodity}</td>
                        <td className="py-2.5 pr-4 text-slate-700">{r.market}</td>
                        <td className="py-2.5 pr-4 text-slate-600">{r.district}, {r.state}</td>
                        <td className="py-2.5 pr-4 text-slate-700">₹{r.min_price}</td>
                        <td className="py-2.5 pr-4 font-bold text-agri-700">₹{r.modal_price}</td>
                        <td className="py-2.5 pr-4 text-slate-700">₹{r.max_price}</td>
                        <td className="py-2.5 pr-4 text-xs font-medium text-slate-700">{r.arrival_date}</td>
                        <td className="py-2.5 text-xs text-slate-500">
                          <span
                            className={`mr-1.5 inline-block rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                              r.is_cached ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-agri-800'
                            }`}
                          >
                            {r.is_cached ? 'Cached' : 'Live'}
                          </span>
                          {r.source}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
};
