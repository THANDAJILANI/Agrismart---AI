import React from 'react';
import { Loader2 } from 'lucide-react';

export const LoadingState: React.FC<{ message?: string }> = ({ message = 'Loading...' }) => (
  <div className="flex flex-col items-center justify-center gap-3 py-14 text-slate-600 animate-fade-in">
    <Loader2 className="h-8 w-8 animate-spin text-agri-600" />
    <p className="text-sm font-medium">{message}</p>
  </div>
);
