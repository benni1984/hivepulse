import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import ApiaryPage from '@/app/[locale]/dashboard/apiary/[id]/page';

const mockGetApiary = vi.hoisted(() => vi.fn());
const mockGetHives = vi.hoisted(() => vi.fn());
const mockGetApiaryStats = vi.hoisted(() => vi.fn());
const mockUpdateApiary = vi.hoisted(() => vi.fn());
const mockDeleteApiary = vi.hoisted(() => vi.fn());
const mockCreateHive = vi.hoisted(() => vi.fn());
const mockGetApiaryFieldDefs = vi.hoisted(() => vi.fn());
const mockExportApiaryInspections = vi.hoisted(() => vi.fn());
const mockGetTreatmentRecord = vi.hoisted(() => vi.fn());

// Sharing has its own tests; these pages only need it out of the way.
vi.mock('@/components/SharingPanel', () => ({ default: () => null }));
vi.mock('@/components/MoveHivesPanel', () => ({ default: () => null }));
vi.mock('@/components/TreatmentsPanel', () => ({ default: () => null }));
vi.mock('next-intl', () => ({
  useLocale: () => 'en',
  useTranslations: () => (key: string) => key,
}));

vi.mock('@/i18n/navigation', () => ({
  Link: ({ href, children, className }: { href: string; children: React.ReactNode; className?: string }) =>
    <a href={href} className={className}>{children}</a>,
  useRouter: () => ({ replace: vi.fn() }),
}));

vi.mock('next/navigation', () => ({
  useParams: () => ({ id: 'apiary-1' }),
}));

vi.mock('@/components/DashboardShell', () => ({
  default: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

vi.mock('@/hooks/useDashboardAuth', () => ({
  useDashboardReady: () => true,
}));

vi.mock('@/lib/api', async () => ({
  // The real class, not a stand-in: the page asks `err instanceof ApiError`, and a mock that
  // handed back something else would make the limit case silently fall through to a red banner
  // while every test still passed.
  ApiError: (await vi.importActual<typeof import('@/lib/api')>('@/lib/api')).ApiError,
  getApiary: mockGetApiary,
  getHives: mockGetHives,
  getApiaryStats: mockGetApiaryStats,
  updateApiary: mockUpdateApiary,
  deleteApiary: mockDeleteApiary,
  createHive: mockCreateHive,
  getApiaryFieldDefs: mockGetApiaryFieldDefs,
  createApiaryFieldDef: vi.fn(),
  updateApiaryFieldDef: vi.fn(),
  deleteApiaryFieldDef: vi.fn(),
  exportApiaryInspections: mockExportApiaryInspections,
  getTreatmentRecord: mockGetTreatmentRecord,
}));

const paginated = <T,>(items: T[]) => ({ items, total: items.length, page: 1, per_page: 100 });

describe('ApiaryPage', () => {
  beforeEach(() => {
    mockGetApiary.mockClear();
    mockGetHives.mockClear();
    mockGetApiaryStats.mockClear();
    mockUpdateApiary.mockClear();
    mockDeleteApiary.mockClear();
    mockCreateHive.mockClear();
    mockGetApiaryFieldDefs.mockClear();
    mockGetApiaryFieldDefs.mockResolvedValue([]);
  });

  function setupMocks({
    apiary = { id: 'apiary-1', name: 'My Apiary', hive_count: 3, is_public: false, created_at: '2025-01-01T00:00:00Z' },
    hives = [] as { id: string; name: string; hive_type: string; apiary_id: string }[],
    stats = { hive_count: 3, inspections_total: 12, average_varroa: 2.5, mood_distribution: { calm: 0, nervous: 0, aggressive: 0 } },
  } = {}) {
    mockGetApiary.mockResolvedValueOnce(apiary);
    mockGetHives.mockResolvedValueOnce(paginated(hives));
    mockGetApiaryStats.mockResolvedValueOnce(stats);
  }

  it('shows apiary name after data loads', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => expect(screen.getByText('My Apiary')).toBeInTheDocument());
  });

  it('shows hive count, inspections total, and avg varroa stat pills', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText('3')).toBeInTheDocument();   // hive_count
    expect(screen.getByText('12')).toBeInTheDocument();  // inspections_total
    expect(screen.getByText('2.5')).toBeInTheDocument(); // average_varroa
  });

  it('shows empty state when apiary has no hives', async () => {
    setupMocks({ hives: [] });
    render(<ApiaryPage />);
    await waitFor(() => expect(screen.getByText('apiary.noHives')).toBeInTheDocument());
  });

  it('renders hive cards with name and type', async () => {
    setupMocks({
      hives: [
        { id: 'h-1', name: 'Hive Alpha', hive_type: 'langstroth', apiary_id: 'apiary-1' },
        { id: 'h-2', name: 'Hive Beta', hive_type: 'dadant', apiary_id: 'apiary-1' },
      ],
    });
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText('Hive Alpha')).toBeInTheDocument();
    expect(screen.getByText('langstroth')).toBeInTheDocument();
    expect(screen.getByText('Hive Beta')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Hive Alpha/i })).toHaveAttribute('href', '/dashboard/hive/h-1');
  });

  it('shows Edit Apiary button after load', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText('apiary.editBtn')).toBeInTheDocument();
  });

  it('clicking Edit Apiary shows the edit form pre-filled with apiary name', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    fireEvent.click(screen.getByText('apiary.editBtn'));
    expect(screen.getByText('apiary.editTitle')).toBeInTheDocument();
    expect(screen.getByDisplayValue('My Apiary')).toBeInTheDocument();
  });

  it('cancel closes the edit form', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    fireEvent.click(screen.getByText('apiary.editBtn'));
    expect(screen.getByText('apiary.editTitle')).toBeInTheDocument();
    fireEvent.click(screen.getByText('apiaries.cancel'));
    expect(screen.queryByText('apiary.editTitle')).not.toBeInTheDocument();
  });

  it('saving edit calls updateApiary and reflects the new name', async () => {
    const apiary = { id: 'apiary-1', name: 'My Apiary', hive_count: 0, is_public: false, created_at: '2025-01-01T00:00:00Z' };
    mockGetApiary.mockResolvedValueOnce(apiary);
    mockGetHives.mockResolvedValueOnce(paginated([]));
    mockGetApiaryStats.mockResolvedValueOnce({ hive_count: 0, inspections_total: 0, mood_distribution: { calm: 0, nervous: 0, aggressive: 0 } });
    mockUpdateApiary.mockResolvedValueOnce({ ...apiary, name: 'Renamed Apiary' });

    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    fireEvent.click(screen.getByText('apiary.editBtn'));

    const nameInput = screen.getByDisplayValue('My Apiary');
    fireEvent.change(nameInput, { target: { value: 'Renamed Apiary' } });
    fireEvent.submit(screen.getByText('apiary.saveBtn').closest('form')!);

    await waitFor(() => expect(mockUpdateApiary).toHaveBeenCalledWith(
      'apiary-1',
      expect.objectContaining({ name: 'Renamed Apiary' })
    ));
    await waitFor(() => expect(screen.getByText('Renamed Apiary')).toBeInTheDocument());
    expect(screen.queryByText('apiary.editTitle')).not.toBeInTheDocument();
    expect(screen.getByText('apiary.saveSuccess')).toBeInTheDocument();
  });

  it('shows error banner when updateApiary fails', async () => {
    setupMocks();
    mockUpdateApiary.mockRejectedValueOnce(new Error('Update failed'));
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    fireEvent.click(screen.getByText('apiary.editBtn'));
    fireEvent.submit(screen.getByText('apiary.saveBtn').closest('form')!);
    await waitFor(() => expect(screen.getByText('Update failed')).toBeInTheDocument());
  });

  it('shows Delete Apiary button and confirmation step', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText('apiary.deleteBtn')).toBeInTheDocument();
    fireEvent.click(screen.getByText('apiary.deleteBtn'));
    expect(screen.getByText('apiary.deleteConfirmBtn')).toBeInTheDocument();
    expect(screen.getByText('apiary.deleteConfirmText')).toBeInTheDocument();
  });

  it('confirming delete calls deleteApiary', async () => {
    setupMocks();
    mockDeleteApiary.mockResolvedValueOnce(undefined);
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    fireEvent.click(screen.getByText('apiary.deleteBtn'));
    fireEvent.click(screen.getByText('apiary.deleteConfirmBtn'));
    await waitFor(() => expect(mockDeleteApiary).toHaveBeenCalledWith('apiary-1'));
  });

  it('shows New Hive button', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText('apiary.newHive')).toBeInTheDocument();
  });

  it('clicking New Hive opens the create form', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    fireEvent.click(screen.getByText('apiary.newHive'));
    expect(screen.getByText('apiary.createHiveTitle')).toBeInTheDocument();
  });

  it('cancel hides the create hive form', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    fireEvent.click(screen.getByText('apiary.newHive'));
    fireEvent.click(screen.getByText('apiaries.cancel'));
    expect(screen.queryByText('apiary.createHiveTitle')).not.toBeInTheDocument();
  });

  it('submitting create hive calls createHive and appends new card', async () => {
    setupMocks();
    const newHive = { id: 'h-new', name: 'My Hive', hive_type: 'langstroth', apiary_id: 'apiary-1' };
    mockCreateHive.mockResolvedValueOnce(newHive);
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));

    fireEvent.click(screen.getByText('apiary.newHive'));
    // Name is the last text input in the create form
    const nameInput = screen.getByDisplayValue('');
    fireEvent.change(nameInput, { target: { value: 'My Hive' } });
    fireEvent.submit(screen.getByText('apiary.createHiveBtn').closest('form')!);

    await waitFor(() => expect(mockCreateHive).toHaveBeenCalledWith(
      'apiary-1',
      expect.objectContaining({ name: 'My Hive', hive_type: 'langstroth' })
    ));
    await waitFor(() => expect(screen.getByText('My Hive')).toBeInTheDocument());
    expect(screen.queryByText('apiary.createHiveTitle')).not.toBeInTheDocument();
  });

  it('shows error banner when createHive fails', async () => {
    setupMocks();
    mockCreateHive.mockRejectedValueOnce(new Error('Create failed'));
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));

    fireEvent.click(screen.getByText('apiary.newHive'));
    const nameInput = screen.getByDisplayValue('');
    fireEvent.change(nameInput, { target: { value: 'Bad Hive' } });
    fireEvent.submit(screen.getByText('apiary.createHiveBtn').closest('form')!);

    await waitFor(() => expect(screen.getByText('Create failed')).toBeInTheDocument());
  });

  it('answers the free colony limit with an offer, not a red banner', async () => {
    // Reaching the limit is the one failure of this form that is not a fault. It gets its own
    // amber box and a way out; a red "Create failed" would tell somebody the app is broken.
    const { ApiError } = await vi.importActual<typeof import('@/lib/api')>('@/lib/api');
    setupMocks();
    mockCreateHive.mockRejectedValueOnce(
      new ApiError('Up to 10 colonies are free.', 403, 'FREE_HIVE_LIMIT_REACHED'));
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));

    fireEvent.click(screen.getByText('apiary.newHive'));
    fireEvent.change(screen.getByDisplayValue(''), { target: { value: 'Eleventh' } });
    fireEvent.submit(screen.getByText('apiary.createHiveBtn').closest('form')!);

    const box = await screen.findByTestId('hive-limit-reached');
    expect(box.textContent).toContain('Up to 10 colonies are free.');
    expect(box.querySelector('a')?.getAttribute('href')).toBe('/dashboard/subscription');
    expect(document.querySelector('.dash-error-banner')).toBeNull();
  });

  it('still shows a red banner for an ordinary failure', async () => {
    // The other half of the same decision: only this one code is an offer.
    const { ApiError } = await vi.importActual<typeof import('@/lib/api')>('@/lib/api');
    setupMocks();
    mockCreateHive.mockRejectedValueOnce(new ApiError('Name already taken', 409, 'DUPLICATE'));
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));

    fireEvent.click(screen.getByText('apiary.newHive'));
    fireEvent.change(screen.getByDisplayValue(''), { target: { value: 'Twin' } });
    fireEvent.submit(screen.getByText('apiary.createHiveBtn').closest('form')!);

    await waitFor(() => expect(screen.getByText('Name already taken')).toBeInTheDocument());
    expect(screen.queryByTestId('hive-limit-reached')).toBeNull();
  });

  it('shows has-hives error on 409 without redirecting', async () => {
    setupMocks();
    mockDeleteApiary.mockRejectedValueOnce(new Error('has_hives'));
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    fireEvent.click(screen.getByText('apiary.deleteBtn'));
    fireEvent.click(screen.getByText('apiary.deleteConfirmBtn'));
    await waitFor(() => expect(screen.getByText('apiary.deleteHasHives')).toBeInTheDocument());
    expect(screen.getByText('apiary.deleteBtn')).toBeInTheDocument();
  });

  it('shows mood distribution section title', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText('apiary.moodTitle')).toBeInTheDocument();
  });

  it('shows mood percentages when mood data is present', async () => {
    mockGetApiary.mockResolvedValueOnce({ id: 'apiary-1', name: 'My Apiary', hive_count: 2, is_public: false, created_at: '2025-01-01T00:00:00Z' });
    mockGetHives.mockResolvedValueOnce(paginated([]));
    mockGetApiaryStats.mockResolvedValueOnce({ hive_count: 2, inspections_total: 10, mood_distribution: { calm: 6, nervous: 3, aggressive: 1 } });
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText(/60%/)).toBeInTheDocument();
    expect(screen.getByText(/30%/)).toBeInTheDocument();
    expect(screen.getByText(/10%/)).toBeInTheDocument();
  });

  it('shows no-mood-data message when all mood counts are zero', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText('apiary.noMoodData')).toBeInTheDocument();
  });

  // The server omits a mood nobody recorded, so an apiary whose hives have no
  // inspections yet gets `{}` — not three zeroes. That used to render
  // "NaN% ()" on the first screen a new beekeeper reaches (#483).
  it('shows no-mood-data message when the distribution is empty', async () => {
    mockGetApiary.mockResolvedValueOnce({ id: 'apiary-1', name: 'My Apiary', hive_count: 2, is_public: false, created_at: '2025-01-01T00:00:00Z' });
    mockGetHives.mockResolvedValueOnce(paginated([]));
    mockGetApiaryStats.mockResolvedValueOnce({ hive_count: 2, inspections_total: 0, mood_distribution: {} });
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText('apiary.noMoodData')).toBeInTheDocument();
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
  });

  it('shows percentages for a partially filled distribution without NaN', async () => {
    mockGetApiary.mockResolvedValueOnce({ id: 'apiary-1', name: 'My Apiary', hive_count: 2, is_public: false, created_at: '2025-01-01T00:00:00Z' });
    mockGetHives.mockResolvedValueOnce(paginated([]));
    mockGetApiaryStats.mockResolvedValueOnce({ hive_count: 2, inspections_total: 4, mood_distribution: { calm: 4 } });
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText(/100%/)).toBeInTheDocument();
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
  });

  // ── Export ─────────────────────────────────────────────────────────────────

  it('shows Export CSV and JSON buttons when apiary has inspections', async () => {
    setupMocks();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.getByText('hive.exportCsv')).toBeInTheDocument();
    expect(screen.getByText('hive.exportJson')).toBeInTheDocument();
  });

  it('hides export buttons when apiary has no inspections', async () => {
    mockGetApiary.mockResolvedValueOnce({ id: 'apiary-1', name: 'My Apiary', hive_count: 0, is_public: false, created_at: '2025-01-01T00:00:00Z' });
    mockGetHives.mockResolvedValueOnce(paginated([]));
    mockGetApiaryStats.mockResolvedValueOnce({ hive_count: 0, inspections_total: 0, mood_distribution: { calm: 0, nervous: 0, aggressive: 0 } });
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));
    expect(screen.queryByText('hive.exportCsv')).not.toBeInTheDocument();
    expect(screen.queryByText('hive.exportJson')).not.toBeInTheDocument();
  });

  it('calls exportApiaryInspections with json format when Export JSON is clicked', async () => {
    setupMocks();
    mockExportApiaryInspections.mockResolvedValueOnce(new Blob(['[]'], { type: 'application/json' }));
    const createObjectURL = vi.fn(() => 'blob:fake');
    const revokeObjectURL = vi.fn();
    vi.stubGlobal('URL', { createObjectURL, revokeObjectURL });

    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('hive.exportJson'));
    fireEvent.click(screen.getByText('hive.exportJson'));
    await waitFor(() => expect(mockExportApiaryInspections).toHaveBeenCalledWith('apiary-1', 'json'));
  });

  // ── The treatment record (#477) ────────────────────────────────────────────────────────────

  it('downloads the record for the chosen year', async () => {
    setupMocks();
    mockGetTreatmentRecord.mockResolvedValue(new Blob(['%PDF-'], { type: 'application/pdf' }));
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    URL.createObjectURL = vi.fn(() => 'blob:x');
    URL.revokeObjectURL = vi.fn();
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));

    fireEvent.change(screen.getByLabelText('record.year'), { target: { value: '2025' } });
    fireEvent.click(screen.getByTestId('treatment-record-download'));

    await waitFor(() => expect(mockGetTreatmentRecord).toHaveBeenCalledWith('apiary-1', 2025));
    click.mockRestore();
  });

  it('says why when the record is refused instead of failing silently', async () => {
    // It is part of the subscription. A download that simply does nothing is the worst way to
    // learn that, so the server's own sentence is shown.
    const { ApiError } = await vi.importActual<typeof import('@/lib/api')>('@/lib/api');
    setupMocks();
    mockGetTreatmentRecord.mockRejectedValue(
      new ApiError('This is part of the supporter subscription.', 403, 'SUPPORTER_REQUIRED'));
    render(<ApiaryPage />);
    await waitFor(() => screen.getByText('My Apiary'));

    fireEvent.click(screen.getByTestId('treatment-record-download'));

    await waitFor(() =>
      expect(screen.getByText('This is part of the supporter subscription.')).toBeInTheDocument());
  });
});
