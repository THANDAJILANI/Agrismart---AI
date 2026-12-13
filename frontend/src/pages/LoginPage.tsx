import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Leaf, Lock, Mail, ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../services/api';
import { ErrorAlert } from '../components/ErrorAlert';
import { FarmHeroIllustration } from '../components/AgriIllustrations';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err) {
      setError(extractErrorMessage(err, 'Invalid email or password'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-agri-50 via-white to-emerald-100/50 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid md:grid-cols-2 rounded-3xl bg-white shadow-xl border border-emerald-100 overflow-hidden animate-slide-up">
        <div className="hidden md:flex flex-col justify-between bg-gradient-to-br from-agri-700 to-agri-900 p-8 text-white">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/15">
                <Leaf className="h-5 w-5 text-emerald-200" />
              </div>
              <div>
                <h2 className="font-display text-xl font-bold">AgriSmart AI</h2>
                <p className="text-xs text-emerald-200">Smart Farming Platform</p>
              </div>
            </div>
            <h3 className="mt-8 font-display text-2xl font-bold leading-snug">
              AI-Powered Precision Agriculture for Modern Farmers
            </h3>
            <p className="mt-3 text-sm text-emerald-100/90">
              Detect plant diseases, analyze lab soil tests, forecast crop yields, optimize irrigation,
              and track real mandi prices — all in one platform.
            </p>
          </div>
          <div className="flex justify-center pt-6">
            <FarmHeroIllustration className="w-56 h-44" />
          </div>
        </div>

        <div className="p-6 sm:p-10 flex flex-col justify-center">
          <div className="md:hidden flex items-center gap-2 mb-6">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-agri-600 text-white">
              <Leaf className="h-5 w-5" />
            </div>
            <div>
              <h1 className="font-display text-lg font-bold text-slate-900">AgriSmart AI</h1>
              <p className="text-[11px] text-agri-700">Smart Farming Platform</p>
            </div>
          </div>

          <h2 className="font-display text-2xl font-bold text-slate-900">Farmer Login</h2>
          <p className="mt-1 text-sm text-slate-500">Sign in to access your farm dashboard</p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <ErrorAlert message={error} onClose={() => setError('')} />

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Email Address</label>
              <div className="relative">
                <Mail className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="farmer@example.com"
                  className="agri-input pl-10"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="block text-xs font-semibold text-slate-700">Password</label>
                <Link to="/forgot-password" className="text-xs font-semibold text-agri-700 hover:underline">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <Lock className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="agri-input pl-10"
                />
              </div>
            </div>

            <button type="submit" disabled={submitting} className="agri-btn-primary w-full py-3">
              {submitting ? 'Signing in...' : 'Sign In'}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-600">
            New to AgriSmart AI?{' '}
            <Link to="/register" className="font-semibold text-agri-700 hover:underline">
              Create Farmer Account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
