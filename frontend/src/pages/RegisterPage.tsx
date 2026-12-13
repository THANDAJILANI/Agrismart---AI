import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Leaf, ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../services/api';
import { ErrorAlert } from '../components/ErrorAlert';

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone_number: '',
    password: '',
    state: '',
    district: '',
    village: '',
    farm_location: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const update = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((prev) => ({ ...prev, [key]: e.target.value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await register(form);
      navigate('/dashboard');
    } catch (err) {
      setError(extractErrorMessage(err, 'Registration failed'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-agri-50 via-white to-emerald-100/50 flex items-center justify-center p-4 py-10">
      <div className="w-full max-w-2xl rounded-3xl bg-white shadow-xl border border-emerald-100 p-6 sm:p-10 animate-slide-up">
        <div className="flex items-center gap-3 mb-6">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-agri-600 text-white">
            <Leaf className="h-5 w-5" />
          </div>
          <div>
            <h1 className="font-display text-xl font-bold text-slate-900">AgriSmart AI — Farmer Registration</h1>
            <p className="text-xs text-agri-700">Smart Farming Platform</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <ErrorAlert message={error} onClose={() => setError('')} />

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
              <input type="text" required value={form.full_name} onChange={update('full_name')} placeholder="Ramesh Kumar" className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
              <input type="email" required value={form.email} onChange={update('email')} placeholder="ramesh@example.com" className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phone Number</label>
              <input type="tel" required value={form.phone_number} onChange={update('phone_number')} placeholder="+91 9876543210" className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
              <input type="password" required minLength={6} value={form.password} onChange={update('password')} placeholder="Min 6 characters" className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">State</label>
              <input type="text" required value={form.state} onChange={update('state')} placeholder="Andhra Pradesh" className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">District</label>
              <input type="text" required value={form.district} onChange={update('district')} placeholder="Guntur" className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Village</label>
              <input type="text" required value={form.village} onChange={update('village')} placeholder="Tenali" className="agri-input" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Farm Location</label>
              <input type="text" required value={form.farm_location} onChange={update('farm_location')} placeholder="Tenali, Guntur, Andhra Pradesh" className="agri-input" />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="agri-btn-primary w-full py-3 mt-2">
            {submitting ? 'Creating Account...' : 'Register & Go to Dashboard'}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-agri-700 hover:underline">
            Sign in here
          </Link>
        </p>
      </div>
    </div>
  );
};
