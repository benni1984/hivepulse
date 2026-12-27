import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import SiteFrame from '@/components/SiteFrame';

const mockGetMe = vi.hoisted(() => vi.fn());
const mockPath = vi.hoisted(() => ({ value: '/hornets' }));

vi.mock('next-intl', () => ({
  useLocale: () => 'en',
  useTranslations: () => (key: string) => key,
}));
vi.mock('next/navigation', () => ({ usePathname: () => `/en${mockPath.value === '/' ? '' : mockPath.value}` }));
vi.mock('@/i18n/navigation', () => ({
  usePathname: () => mockPath.value,
  useRouter: () => ({ replace: vi.fn() }),
  Link: ({ href, children, className }: { href: string; children: React.ReactNode; className?: string }) =>
    <a href={href} className={className}>{children}</a>,
}));
vi.mock('@/components/Footer', () => ({ default: () => <footer>footer</footer> }));
vi.mock('@/lib/api', () => {
  class UnauthorizedError extends Error {}
  return {
    UnauthorizedError,
    getMe: mockGetMe,
    clearTokens: vi.fn(),
    getInvoicingStatus: vi.fn().mockResolvedValue(false),
    logout: vi.fn().mockResolvedValue(undefined),
  };
});

const user = { id: '1', email: 'u@example.com', name: 'Regular User', locale: 'en', created_at: '2024-01-01', is_admin: false, is_supporter: false };

describe('SiteFrame', () => {
  beforeEach(() => {
    localStorage.clear();
    mockGetMe.mockReset();
    mockPath.value = '/hornets';
  });

  it('shows the menu beside a public page once signed in', async () => {
    localStorage.setItem('access_token', 't');
    mockGetMe.mockResolvedValue(user);
    render(<SiteFrame><p>page</p></SiteFrame>);
    expect(await screen.findByText('Regular User')).toBeInTheDocument();
    expect(screen.getByText('page')).toBeInTheDocument();
    // the public pages are in the menu, and the one we are on is lit
    expect(screen.getByText('hornets').closest('a')).toHaveClass('active');
    expect(screen.getByText('map').closest('a')).not.toHaveClass('active');
  });

  it('draws no menu and does not ask the server when signed out', () => {
    render(<SiteFrame><p>page</p></SiteFrame>);
    expect(screen.getByText('page')).toBeInTheDocument();
    expect(screen.queryByText('nav.logout')).not.toBeInTheDocument();
    expect(mockGetMe).not.toHaveBeenCalled();
  });

  it('leaves the landing page and the dashboard to themselves', async () => {
    localStorage.setItem('access_token', 't');
    mockGetMe.mockResolvedValue(user);
    mockPath.value = '/';
    const { rerender } = render(<SiteFrame><p>home</p></SiteFrame>);
    mockPath.value = '/dashboard/stats';
    rerender(<SiteFrame><p>home</p></SiteFrame>);
    await waitFor(() => expect(screen.getByText('home')).toBeInTheDocument());
    expect(mockGetMe).not.toHaveBeenCalled();
    expect(screen.queryByText('Regular User')).not.toBeInTheDocument();
  });

  it('shows the page without a menu when the account cannot be loaded', async () => {
    localStorage.setItem('access_token', 't');
    mockGetMe.mockRejectedValue(new Error('502'));
    render(<SiteFrame><p>page</p></SiteFrame>);
    await waitFor(() => expect(mockGetMe).toHaveBeenCalled());
    expect(screen.getByText('page')).toBeInTheDocument();
    expect(screen.queryByText('nav.logout')).not.toBeInTheDocument();
  });
});
