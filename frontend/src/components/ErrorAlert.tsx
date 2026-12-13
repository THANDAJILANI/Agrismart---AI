import React from 'react';
import { AlertCircle, X } from 'lucide-react';

export const ErrorAlert: React.FC<{ message: string; onClose?: () => void }> = ({ message, onClose }) => {
  if (!message) return null;
  return (
    <div className="flex items-start justify-between gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 animate-fade-in">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" />
        <span>{message}</span>
      </div>
      {onClose && (
        <button type="button" onClick={onClose} className="rounded-lg p-0.5 hover:bg-red-100">
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
};
