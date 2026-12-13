import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import App from './App';

describe('AgriSmart AI App Routing & Auth UI', () => {
  it('redirects unauthenticated users to Farmer Login page and navigates to Register', async () => {
    localStorage.clear();
    render(<App />);
    expect(await screen.findByText(/Farmer Login/i)).toBeInTheDocument();
    expect(screen.getAllByText(/AgriSmart AI/i).length).toBeGreaterThan(0);

    const registerLink = screen.getByRole('link', { name: /Create Farmer Account/i });
    fireEvent.click(registerLink);
    expect(await screen.findByText(/Farmer Registration/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Tenali, Guntur, Andhra Pradesh/i)).toBeInTheDocument();
  });
});
