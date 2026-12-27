import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';

vi.mock('next-intl', () => ({
  useTranslations: () => (key: string) => key,
  useLocale: () => 'de',
}));
vi.mock('@/components/DashboardShell', () => ({
  default: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));
vi.mock('@/hooks/useDashboardAuth', () => ({ useDashboardReady: () => true }));
vi.mock('@/lib/useDocumentTitle', () => ({ useDocumentTitle: () => {} }));

const adminGetNews = vi.fn();
const adminSaveNews = vi.fn();
const adminDeleteNews = vi.fn();
vi.mock('@/lib/api', () => ({
  adminGetNews: () => adminGetNews(),
  adminSaveNews: (...args: unknown[]) => adminSaveNews(...args),
  adminDeleteNews: (id: string) => adminDeleteNews(id),
}));

import AdminNewsPage from '@/app/[locale]/dashboard/admin/news/page';

const LANGUAGES = ['English', 'Deutsch', 'Français', 'Español', 'Polski'];

function type(title: string, body: string) {
  fireEvent.change(screen.getByLabelText('headline'), { target: { value: title } });
  fireEvent.change(screen.getByLabelText('body'), { target: { value: body } });
}

function openTab(language: string) {
  fireEvent.click(screen.getByRole('tab', { name: new RegExp(language) }));
}

describe('AdminNewsPage', () => {
  beforeEach(() => {
    adminGetNews.mockReset().mockResolvedValue([]);
    adminSaveNews.mockReset().mockImplementation(async input => ({ ...input, id: 'n1', updated_at: '' }));
    adminDeleteNews.mockReset().mockResolvedValue(undefined);
  });

  it('does not publish while a language is missing', () => {
    render(<AdminNewsPage />);
    openTab('Deutsch');
    type('Titel', 'Text');
    fireEvent.click(screen.getByRole('button', { name: 'publish' }));
    expect(adminSaveNews).not.toHaveBeenCalled();
    expect(screen.getByRole('status').textContent).toBe('incomplete');
  });

  it('publishes an entry written in all five languages', async () => {
    render(<AdminNewsPage />);
    for (const language of LANGUAGES) {
      openTab(language);
      type(`Title ${language}`, `Body ${language}`);
    }
    fireEvent.click(screen.getByRole('button', { name: 'publish' }));
    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('publishedOk'));
    const [input, id] = adminSaveNews.mock.calls[0];
    expect(id).toBeUndefined();
    expect(input.published).toBe(true);
    expect(input.text.pl).toEqual({ title: 'Title Polski', body: 'Body Polski' });
  });

  it('marks an entry important only when the box is ticked', async () => {
    render(<AdminNewsPage />);
    openTab('Deutsch');
    type('Titel', '');
    fireEvent.click(screen.getByRole('button', { name: 'saveDraft' }));
    await waitFor(() => expect(adminSaveNews).toHaveBeenCalledTimes(1));
    expect(adminSaveNews.mock.calls[0][0].important).toBe(false);

    fireEvent.click(screen.getByRole('checkbox', { name: /important/ }));
    fireEvent.click(screen.getByRole('button', { name: /saveDraft|unpublish/ }));
    await waitFor(() => expect(adminSaveNews).toHaveBeenCalledTimes(2));
    expect(adminSaveNews.mock.calls[1][0].important).toBe(true);
  });

  it('saves a half written draft', async () => {
    render(<AdminNewsPage />);
    openTab('Deutsch');
    type('Titel', '');
    fireEvent.click(screen.getByRole('button', { name: 'saveDraft' }));
    await waitFor(() => expect(adminSaveNews).toHaveBeenCalled());
    expect(adminSaveNews.mock.calls[0][0].published).toBe(false);
  });

  it('loads an existing entry into the editor and updates it', async () => {
    const text = Object.fromEntries(['en', 'de', 'fr', 'es', 'pl'].map(l => [l, { title: `T ${l}`, body: `B ${l}` }]));
    adminGetNews.mockResolvedValue([{ id: 'n7', date: '2026-12-10', tag: 'fix', text, published: true, updated_at: '' }]);
    render(<AdminNewsPage />);
    fireEvent.click(await screen.findByRole('button', { name: 'edit' }));
    openTab('Deutsch');
    expect((screen.getByLabelText('headline') as HTMLInputElement).value).toBe('T de');
    fireEvent.click(screen.getByRole('button', { name: 'saveChanges' }));
    await waitFor(() => expect(adminSaveNews).toHaveBeenCalled());
    expect(adminSaveNews.mock.calls[0][1]).toBe('n7');
  });
});
