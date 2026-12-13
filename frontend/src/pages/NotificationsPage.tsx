import React, { useEffect, useState } from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import type { NotificationItem } from '../types';
import { LoadingState } from '../components/LoadingState';
import { ErrorAlert } from '../components/ErrorAlert';

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get<{ items: NotificationItem[] }>('/api/notifications?limit=50');
      setItems(data.items || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: string) => {
    try {
      await api.patch(`/api/notifications/${id}/read`);
      setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading notifications..." />;

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <div>
        <h2 className="font-display text-2xl font-bold text-slate-900">Notifications &amp; Alerts</h2>
        <p className="text-sm text-slate-500">Disease alerts, irrigation schedules, weather warnings, and soil deficiencies</p>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      {items.length === 0 ? (
        <div className="agri-card p-10 text-center">
          <Bell className="h-10 w-10 text-agri-600 mx-auto mb-2" />
          <p className="text-sm text-slate-600">You have no notifications yet.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.id}
              className={`agri-card p-4 flex items-start justify-between gap-4 ${
                n.is_read ? 'opacity-75' : 'border-l-4 border-l-agri-600'
              }`}
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-agri-100 px-2.5 py-0.5 text-[11px] font-bold uppercase text-agri-800">
                    {n.category}
                  </span>
                  <span className="text-xs text-slate-400">{new Date(n.created_at).toLocaleString()}</span>
                </div>
                <h3 className="mt-1.5 font-semibold text-slate-900">{n.title}</h3>
                <p className="text-sm text-slate-600 mt-0.5">{n.message}</p>
              </div>
              {!n.is_read && (
                <button type="button" onClick={() => markRead(n.id)} className="agri-btn-secondary py-1.5 px-3 text-xs shrink-0">
                  <CheckCheck className="h-3.5 w-3.5" /> Mark Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
