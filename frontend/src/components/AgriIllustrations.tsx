import React from 'react';

export const FarmHeroIllustration: React.FC<{ className?: string }> = ({ className = 'w-32 h-32' }) => (
  <svg viewBox="0 0 200 160" fill="none" xmlns="http://www.w3.org/2000/svg" className={className}>
    <circle cx="155" cy="36" r="20" fill="#FDE047" fillOpacity="0.85" />
    <path d="M10 128 C48 102, 100 105, 190 124 L190 155 L10 155 Z" fill="#16A34A" fillOpacity="0.22" />
    <path d="M10 135 C65 118, 130 118, 190 136 L190 155 L10 155 Z" fill="#15803D" fillOpacity="0.35" />
    <rect x="42" y="88" width="44" height="36" rx="4" fill="#FFFFFF" stroke="#15803D" strokeWidth="2.5" />
    <path d="M35 90 L64 66 L93 90 Z" fill="#16A34A" />
    <rect x="58" y="102" width="12" height="22" rx="2" fill="#BBF7D0" />
    <path d="M124 126 V88" stroke="#15803D" strokeWidth="3.5" strokeLinecap="round" />
    <path d="M124 104 C112 98, 106 88, 114 82 C121 78, 124 92, 124 104 Z" fill="#22C55E" />
    <path d="M124 96 C136 90, 144 79, 136 73 C129 69, 124 84, 124 96 Z" fill="#16A34A" />
    <circle cx="124" cy="70" r="8" fill="#4ADE80" />
    <path d="M158 128 V98" stroke="#15803D" strokeWidth="3" strokeLinecap="round" />
    <path d="M158 112 C148 106, 145 96, 152 93 C158 91, 158 102, 158 112 Z" fill="#4ADE80" />
    <path d="M158 104 C169 98, 173 89, 166 86 C160 83, 158 95, 158 104 Z" fill="#22C55E" />
  </svg>
);

export const LeafScannerIllustration: React.FC<{ className?: string }> = ({ className = 'w-20 h-20' }) => (
  <svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" className={className}>
    <rect x="12" y="12" width="96" height="96" rx="20" fill="#ECFDF5" stroke="#86EFAC" strokeWidth="2" />
    <path
      d="M34 86 C34 54, 58 32, 88 32 C88 64, 68 86, 34 86 Z"
      fill="#22C55E"
      fillOpacity="0.85"
      stroke="#15803D"
      strokeWidth="2.5"
    />
    <path d="M34 86 L74 46" stroke="#DCFCE7" strokeWidth="2.5" strokeLinecap="round" />
    <path d="M52 68 L52 54 M62 58 L75 58" stroke="#DCFCE7" strokeWidth="2" strokeLinecap="round" />
    <rect x="24" y="56" width="72" height="3" rx="1.5" fill="#15803D" fillOpacity="0.45" />
  </svg>
);
