import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import AdminHornetPhotosPage from '@/app/[locale]/dashboard/admin/hornets/page';

const list = vi.hoisted(() => vi.fn());
const setStatus = vi.hoisted(() => vi.fn());
const hide = vi.hoisted(() => vi.fn());
const auth = vi.hoisted(() => vi.fn());

vi.mock('@/hooks/useDashboardAuth', () => ({
  useDashboardAuth: auth,
  useDashboardReady: () => { const s = auth(); return !s.loading && s.user !== null; },
}));
vi.mock('next-intl', () => ({ useLocale: () => 'en',
  useTranslations: () => (key: string) => key }));
vi.mock('@/i18n/navigation', () => ({
  useRouter: () => ({ replace: vi.fn() }),
  Link: ({ href, children, className }: { href: string; children: React.ReactNode; className?: string }) =>
    <a href={href} className={className}>{children}</a>,
}));
vi.mock('@/lib/api', () => ({
  getInvoicingStatus: vi.fn().mockResolvedValue(false),
  adminGetReportedSightings: list,
  adminSetSightingStatus: setStatus,
  adminHideSighting: hide,
  logout: vi.fn(),
}));

const admin = { id: 'a1', email: 'admin@example.com', name: 'Admin', locale: 'en', created_at: '2024-01-01', is_admin: true, is_supporter: false };
const sighting = {
  id: 's1', photo_url: 'https://blob.example.com/a.jpg', description: 'On the ivy', reporter_name: 'Sam',
  latitude: null, longitude: null, status: 'pending', yes_votes: 0, no_votes: 0,
  created_at: '2024-05-01T10:00:00Z', report_count: 3, hidden: true,
};
const pageOf = (items: unknown[]) => ({ items, total: items.length, page: 1, per_page: 20, pages: 1 });

describe('AdminHornetPhotosPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.mockReturnValue({ user: admin, loading: false });
    list.mockResolvedValue(pageOf([sighting]));
    setStatus.mockResolvedValue(undefined);
    hide.mockResolvedValue(undefined);
  });

  it('shows a reported photo with its report count and hidden state', async () => {
    render(<AdminHornetPhotosPage />);
    await waitFor(() => expect(screen.getByText('On the ivy')).toBeInTheDocument());
    expect(screen.getByRole('img', { name: 'photo' })).toHaveAttribute('src', sighting.photo_url);
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText('stateHidden')).toBeInTheDocument();
    expect(screen.queryByText('hide')).not.toBeInTheDocument();
  });

  it('asks for the hidden ones on the second tab', async () => {
    render(<AdminHornetPhotosPage />);
    await waitFor(() => screen.getByText('On the ivy'));
    fireEvent.click(screen.getByRole('button', { name: 'hidden' }));
    await waitFor(() => expect(list).toHaveBeenLastCalledWith({ hidden: true, page: 1 }));
  });

  it.each([['confirm', 'confirmed'], ['reject', 'rejected']])('%s sends the decision and reloads', async (button, status) => {
    render(<AdminHornetPhotosPage />);
    await waitFor(() => screen.getByText(button));
    fireEvent.click(screen.getByText(button));
    await waitFor(() => expect(setStatus).toHaveBeenCalledWith('s1', status));
    await waitFor(() => expect(list).toHaveBeenCalledTimes(2));
  });

  it('hides a photo that is still public', async () => {
    list.mockResolvedValue(pageOf([{ ...sighting, hidden: false, report_count: 1 }]));
    render(<AdminHornetPhotosPage />);
    await waitFor(() => screen.getByText('hide'));
    fireEvent.click(screen.getByText('hide'));
    await waitFor(() => expect(hide).toHaveBeenCalledWith('s1'));
  });

  it('says so when a decision fails', async () => {
    setStatus.mockRejectedValue(new Error('no'));
    render(<AdminHornetPhotosPage />);
    await waitFor(() => screen.getByText('confirm'));
    fireEvent.click(screen.getByText('confirm'));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('decideFailed'));
  });

  it('says so when nothing was reported', async () => {
    list.mockResolvedValue(pageOf([]));
    render(<AdminHornetPhotosPage />);
    await waitFor(() => expect(screen.getByText('empty')).toBeInTheDocument());
  });
});
