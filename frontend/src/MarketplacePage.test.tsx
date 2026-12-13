import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import { MarketplacePage } from './pages/MarketplacePage';
import { api } from './services/api';

vi.mock('./context/AuthContext', () => ({
  useAuth: () => ({
    user: { state: 'Andhra Pradesh', district: 'Guntur' },
  }),
}));

describe('MarketplacePage AGMARKNET fallback & manual refresh', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('displays clear unavailability notice, cached MongoDB records with original arrival date, and triggers manual refresh', async () => {
    const getSpy = vi.spyOn(api, 'get').mockResolvedValueOnce({
      data: {
        records: [
          {
            id: '1',
            commodity: 'Rice',
            state: 'Andhra Pradesh',
            district: 'Guntur',
            market: 'Tenali APMC',
            min_price: 2100,
            max_price: 2250,
            modal_price: 2200,
            unit: 'Quintal',
            arrival_date: '01/12/2026',
            source: 'AGMARKNET (data.gov.in)',
            is_cached: true,
          },
        ],
        source: 'Verified MongoDB Cache (Historical AGMARKNET)',
        data_origin: 'cached_mongodb',
        api_status: 'upstream_unavailable',
        http_status: 502,
        is_live: false,
        fetched_at: '2026-12-13T08:00:00Z',
        best_market_suggestion: null,
        price_trends: [],
        notice:
          'Government AGMARKNET API (api.data.gov.in) is currently unavailable (HTTP 502 Bad Gateway after 3 attempt(s)). Showing 1 verified cached MongoDB record(s) with their original arrival dates.',
      },
    } as any);

    const postSpy = vi.spyOn(api, 'post').mockResolvedValueOnce({
      data: {
        records: [],
        source: 'AGMARKNET / data.gov.in',
        data_origin: 'unavailable',
        api_status: 'upstream_unavailable',
        http_status: 502,
        is_live: false,
        fetched_at: '2026-12-13T08:01:00Z',
        best_market_suggestion: null,
        price_trends: [],
        notice: 'Government AGMARKNET API (api.data.gov.in) is currently unavailable (HTTP 502).',
      },
    } as any);

    render(<MarketplacePage />);

    expect(await screen.findByText(/Government API Unavailable — Showing Verified Cached MongoDB Prices/i)).toBeInTheDocument();
    expect(screen.getByText('01/12/2026')).toBeInTheDocument();
    expect(screen.getByText('Cached MongoDB')).toBeInTheDocument();
    expect(getSpy).toHaveBeenCalledTimes(1);

    const refreshBtn = screen.getByRole('button', { name: /Refresh Live Prices/i });
    fireEvent.click(refreshBtn);

    expect(
      await screen.findByText(/Government market data is temporarily unavailable\. No verified cached prices are available\./i)
    ).toBeInTheDocument();
    expect(postSpy).toHaveBeenCalledWith(expect.stringContaining('/api/market-prices/refresh'));
  });
});
