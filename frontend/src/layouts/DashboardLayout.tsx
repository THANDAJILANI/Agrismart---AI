import React, { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Sprout,
  Bug,
  History,
  FlaskConical,
  Wheat,
  TrendingUp,
  Droplets,
  CloudSun,
  Store,
  BookOpen,
  BarChart3,
  Mic,
  Bell,
  UserCircle,
  LogOut,
  Menu,
  X,
  Leaf,
  CheckCheck,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import type { NotificationItem } from '../types';

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/farms', label: 'My Farms', icon: Sprout },
  { to: '/disease-detection', label: 'Disease Detection', icon: Bug },
  { to: '/disease-history', label: 'Disease History', icon: History },
  { to: '/soil-analysis', label: 'Soil Analysis', icon: FlaskConical },
  { to: '/crop-recommendation', label: 'Crop Advisor', icon: Wheat },
  { to: '/yield-prediction', label: 'Yield Prediction', icon: TrendingUp },
  { to: '/irrigation', label: 'Smart Irrigation', icon: Droplets },
  { to: '/weather', label: 'Weather Advisory', icon: CloudSun },
  { to: '/marketplace', label: 'Mandi Prices', icon: Store },
  { to: '/logbook', label: 'Farm Logbook', icon: BookOpen },
  { to: '/analytics', label: 'Analytics & Reports', icon: BarChart3 },
  { to: '/assistant', label: 'AI Voice Assistant', icon: Mic },
  { to: '/notifications', label: 'Notifications', icon: Bell },
];

export const DashboardLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  const fetchNotifications = async () => {
    try {
      const { data } = await api.get<{ items: NotificationItem[] }>('/api/notifications?limit=8');
      setNotifications(data.items || []);
    } catch {
      // silent background fetch
    }
  };

  useEffect(() => {
    fetchNotifications();
  }, []);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const markRead = async (id: string) => {
    try {
      await api.patch(`/api/notifications/${id}/read`);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch {
      // ignore
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-agri-50/70 via-white to-emerald-50/40 flex">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 backdrop-blur-xs lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-68 transform bg-white border-r border-emerald-100 shadow-lg lg:shadow-none transition-transform duration-200 lg:static lg:translate-x-0 flex flex-col ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-emerald-100">
          <Link to="/dashboard" className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-agri-600 to-agri-700 text-white shadow-sm">
              <Leaf className="h-5 w-5" />
            </div>
            <div>
              <span className="block font-display text-lg font-bold text-slate-900 leading-tight">
                AgriSmart AI
              </span>
              <span className="block text-[11px] font-medium text-agri-700">
                Smart Farming Platform
              </span>
            </div>
          </Link>
          <button
            type="button"
            className="lg:hidden rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-agri-600 text-white shadow-sm'
                    : 'text-slate-600 hover:bg-agri-50 hover:text-agri-800'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-emerald-100 p-3 space-y-1.5">
          <NavLink
            to="/profile"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                isActive ? 'bg-agri-600 text-white' : 'text-slate-700 hover:bg-agri-50'
              }`
            }
          >
            <UserCircle className="h-4 w-4 shrink-0" />
            <div className="min-w-0">
              <p className="truncate font-semibold">{user?.full_name || 'Farmer'}</p>
              <p className="text-[11px] opacity-80">Farmer</p>
            </div>
          </NavLink>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3.5 py-2 text-sm font-medium text-red-600 hover:bg-red-50 transition"
          >
            <LogOut className="h-4 w-4" />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-emerald-100 bg-white/90 backdrop-blur-md px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded-xl border border-emerald-100 p-2 text-slate-600 hover:bg-agri-50"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <p className="text-xs font-medium text-agri-700">
                {user?.village ? `${user.village}, ${user.district}, ${user.state}` : 'Smart Farming Platform'}
              </p>
              <h1 className="font-display text-base sm:text-lg font-bold text-slate-900">
                Welcome, {user?.full_name || 'Farmer'}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-3 relative">
            <button
              type="button"
              onClick={() => {
                setNotifOpen((o) => !o);
                fetchNotifications();
              }}
              className="relative rounded-xl border border-emerald-100 bg-white p-2 text-slate-600 hover:bg-agri-50 transition"
              aria-label="Notifications"
            >
              <Bell className="h-5 w-5" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-red-500 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-12 w-80 sm:w-96 rounded-2xl border border-emerald-100 bg-white shadow-xl p-3 z-50 animate-fade-in">
                <div className="flex items-center justify-between pb-2 border-b border-slate-100">
                  <span className="text-sm font-bold text-slate-800">Notifications</span>
                  <Link
                    to="/notifications"
                    onClick={() => setNotifOpen(false)}
                    className="text-xs font-semibold text-agri-700 hover:underline"
                  >
                    View all
                  </Link>
                </div>
                <div className="max-h-72 overflow-y-auto divide-y divide-slate-100 mt-1">
                  {notifications.length === 0 ? (
                    <p className="py-6 text-center text-xs text-slate-500">No notifications yet.</p>
                  ) : (
                    notifications.map((n) => (
                      <div
                        key={n.id}
                        className={`py-2.5 px-2 rounded-lg flex items-start justify-between gap-2 ${
                          n.is_read ? 'opacity-70' : 'bg-agri-50/50'
                        }`}
                      >
                        <div>
                          <p className="text-xs font-semibold text-slate-800">{n.title}</p>
                          <p className="text-xs text-slate-600 mt-0.5">{n.message}</p>
                        </div>
                        {!n.is_read && (
                          <button
                            type="button"
                            onClick={() => markRead(n.id)}
                            className="shrink-0 rounded-md p-1 text-agri-700 hover:bg-agri-100"
                            title="Mark as read"
                          >
                            <CheckCheck className="h-3.5 w-3.5" />
                          </button>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}

            <Link
              to="/profile"
              className="hidden sm:flex items-center gap-2 rounded-xl border border-emerald-100 bg-agri-50/60 px-3 py-1.5 hover:bg-agri-100/70 transition"
            >
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-agri-600 text-xs font-bold text-white">
                {user?.full_name?.[0]?.toUpperCase() || 'F'}
              </div>
              <div className="text-left">
                <p className="text-xs font-semibold text-slate-800 leading-none">
                  {user?.full_name || 'Farmer'}
                </p>
                <p className="text-[10px] font-medium text-agri-700 mt-0.5">Farmer</p>
              </div>
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto animate-fade-in">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
