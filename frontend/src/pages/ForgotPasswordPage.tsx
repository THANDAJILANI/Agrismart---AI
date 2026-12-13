import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound, CheckCircle2 } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import { ErrorAlert } from '../components/ErrorAlert';

export const ForgotPasswordPage: React.FC = () => {
  const [step, setStep] = useState<'request' | 'reset' | 'done'>('request');
  const [email, setEmail] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [infoMessage, setInfoMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const { data } = await api.post<{ message: string; reset_token?: string }>(
        '/api/auth/forgot-password',
        { email }
      );
      setInfoMessage(data.message);
      if (data.reset_token) {
        setResetToken(data.reset_token);
      }
      setStep('reset');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await api.post('/api/auth/reset-password', {
        email,
        reset_token: resetToken,
        new_password: newPassword,
      });
      setStep('done');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-agri-50 via-white to-emerald-100/50 flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-3xl bg-white shadow-xl border border-emerald-100 p-8 animate-slide-up">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-agri-100 text-agri-700 mb-4">
          <KeyRound className="h-5 w-5" />
        </div>
        <h2 className="font-display text-2xl font-bold text-slate-900">Reset Password</h2>
        <p className="mt-1 text-sm text-slate-500">Recover access to your AgriSmart AI account</p>

        <div className="mt-5">
          <ErrorAlert message={error} onClose={() => setError('')} />
        </div>

        {step === 'request' && (
          <form onSubmit={handleRequest} className="mt-4 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Registered Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="farmer@example.com"
                className="agri-input"
              />
            </div>
            <button type="submit" disabled={loading} className="agri-btn-primary w-full">
              {loading ? 'Generating Reset Token...' : 'Request Password Reset'}
            </button>
          </form>
        )}

        {step === 'reset' && (
          <form onSubmit={handleReset} className="mt-4 space-y-4">
            {infoMessage && (
              <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs text-agri-800">
                {infoMessage}
              </div>
            )}
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Reset Token</label>
              <input
                type="text"
                required
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
                className="agri-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="agri-input"
              />
            </div>
            <button type="submit" disabled={loading} className="agri-btn-primary w-full">
              {loading ? 'Updating Password...' : 'Set New Password'}
            </button>
          </form>
        )}

        {step === 'done' && (
          <div className="mt-6 text-center space-y-4">
            <CheckCircle2 className="h-12 w-12 text-agri-600 mx-auto" />
            <p className="text-sm font-medium text-slate-700">
              Your password has been updated successfully.
            </p>
            <Link to="/login" className="agri-btn-primary w-full">
              Return to Login
            </Link>
          </div>
        )}

        <p className="mt-6 text-center text-sm text-slate-600">
          <Link to="/login" className="font-semibold text-agri-700 hover:underline">
            Back to Sign In
          </Link>
        </p>
      </div>
    </div>
  );
};
