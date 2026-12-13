import React, { useState, useRef } from 'react';
import { Mic, MicOff, Send, Volume2, Bot, User as UserIcon } from 'lucide-react';
import { api, extractErrorMessage } from '../services/api';
import { ErrorAlert } from '../components/ErrorAlert';

interface ChatMessage {
  role: 'user' | 'assistant';
  text: string;
  language: string;
}

const LANG_OPTIONS = [
  { code: 'en', label: 'English', speechCode: 'en-IN' },
  { code: 'te', label: 'Telugu (తెలుగు)', speechCode: 'te-IN' },
  { code: 'hi', label: 'Hindi (हिन्दी)', speechCode: 'hi-IN' },
  { code: 'ta', label: 'Tamil (தமிழ்)', speechCode: 'ta-IN' },
];

export const AssistantPage: React.FC = () => {
  const [language, setLanguage] = useState('en');
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const recognitionRef = useRef<any>(null);

  const speakText = (text: string, langCode: string) => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const langObj = LANG_OPTIONS.find((l) => l.code === langCode);
    utterance.lang = langObj?.speechCode || 'en-IN';
    window.speechSynthesis.speak(utterance);
  };

  const toggleVoiceInput = () => {
    setError('');
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError('Speech-to-Text is not supported in this browser. Please type your question or use Chrome/Edge.');
      return;
    }

    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    const recognition = new SpeechRecognition();
    const langObj = LANG_OPTIONS.find((l) => l.code === language);
    recognition.lang = langObj?.speechCode || 'en-IN';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
    };
    recognition.onerror = () => {
      setListening(false);
      setError('Could not capture audio. Check microphone permissions.');
    };
    recognition.onend = () => setListening(false);

    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  };

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const question = input.trim();
    setInput('');
    setError('');
    setMessages((prev) => [...prev, { role: 'user', text: question, language }]);
    setLoading(true);
    try {
      const { data } = await api.post<{ reply: string; language: string }>('/api/assistant/chat', {
        message: question,
        language,
      });
      setMessages((prev) => [...prev, { role: 'assistant', text: data.reply, language: data.language }]);
      speakText(data.reply, data.language);
    } catch (err) {
      setError(extractErrorMessage(err, 'Assistant failed to respond'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-2xl font-bold text-slate-900">AI Farmer Voice Assistant</h2>
          <p className="text-sm text-slate-500">
            Multilingual Groq-powered farming assistant grounded in your actual MongoDB farm, soil &amp; disease records
          </p>
        </div>
        <select
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          className="agri-input w-48 font-semibold"
        >
          {LANG_OPTIONS.map((l) => (
            <option key={l.code} value={l.code}>{l.label}</option>
          ))}
        </select>
      </div>

      <ErrorAlert message={error} onClose={() => setError('')} />

      <div className="agri-card p-5 flex flex-col h-[520px]">
        <div className="flex-1 overflow-y-auto space-y-4 pr-2">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center text-slate-500 space-y-2">
              <Bot className="h-12 w-12 text-agri-600" />
              <p className="text-sm font-semibold text-slate-800">
                Ask about your crops, soil health, plant diseases, irrigation, or weather!
              </p>
              <p className="text-xs max-w-md">
                Supports English, Telugu (తెలుగు), Hindi (हिन्दी), and Tamil (தமிழ்) via voice or text.
              </p>
            </div>
          )}

          {messages.map((m, i) => (
            <div key={i} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {m.role === 'assistant' && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-agri-600 text-white">
                  <Bot className="h-4 w-4" />
                </div>
              )}
              <div
                className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap ${
                  m.role === 'user'
                    ? 'bg-agri-600 text-white'
                    : 'bg-agri-50 border border-emerald-100 text-slate-800'
                }`}
              >
                <p>{m.text}</p>
                {m.role === 'assistant' && (
                  <button
                    type="button"
                    onClick={() => speakText(m.text, m.language)}
                    className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-agri-700 hover:underline"
                  >
                    <Volume2 className="h-3.5 w-3.5" /> Read Aloud
                  </button>
                )}
              </div>
              {m.role === 'user' && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700">
                  <UserIcon className="h-4 w-4" />
                </div>
              )}
            </div>
          ))}
          {loading && <p className="text-xs text-agri-700 font-medium">Thinking...</p>}
        </div>

        <form onSubmit={sendMessage} className="mt-4 pt-3 border-t border-slate-100 flex gap-2">
          <button
            type="button"
            onClick={toggleVoiceInput}
            className={`rounded-xl px-3.5 py-2.5 border transition ${
              listening
                ? 'bg-red-50 border-red-300 text-red-600 animate-pulse'
                : 'bg-agri-50 border-emerald-200 text-agri-700 hover:bg-emerald-100'
            }`}
            title={listening ? 'Stop listening' : 'Speak question'}
          >
            {listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
          </button>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask in English, Telugu, Hindi, or Tamil..."
            className="agri-input flex-1"
          />
          <button type="submit" disabled={loading || !input.trim()} className="agri-btn-primary">
            <Send className="h-4 w-4" /> Send
          </button>
        </form>
      </div>
    </div>
  );
};
