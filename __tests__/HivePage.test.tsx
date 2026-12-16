import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import HivePage from '@/app/[locale]/dashboard/hive/[id]/page';
import type { MoodDistribution } from '@/lib/mood';

const mockGetHive = vi.hoisted(() => vi.fn());
const mockGetHiveStats = vi.hoisted(() => vi.fn());
const mockGetInspections = vi.hoisted(() => vi.fn());
const mockUpdateHive = vi.hoisted(() => vi.fn());
const mockDeleteHive = vi.hoisted(() => vi.fn());
const mockCreateInspection = vi.hoisted(() => vi.fn());
const mockUpdateInspection = vi.hoisted(() => vi.fn());
const mockDeleteInspection = vi.hoisted(() => vi.fn());
const mockGetUserFieldDefs = vi.hoisted(() => vi.fn());
const mockGetApiaryFieldDefs = vi.hoisted(() => vi.fn());
const mockExportHiveInspections = vi.hoisted(() => vi.fn());

// Sharing has its own tests; these pages only need it out of the way.
vi.mock('@/components/SharingPanel', () => ({ default: () => null }));
vi.mock('@/components/HiveMovesSection', () => ({ default: () => null }));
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
  useParams: () => ({ id: 'hive-1' }),
}));

vi.mock('next/dynamic', () => ({
  default: (_importFn: unknown, _opts?: unknown) =>
    function MockVarroaChart() { return <canvas data-testid="varroa-chart" />; },
}));

vi.mock('@/components/DashboardShell', () => ({
  default: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

vi.mock('@/hooks/useDashboardAuth', () => ({
  useDashboardReady: () => true,
}));

vi.mock('@/lib/api', () => ({
  getApiary: vi.fn().mockResolvedValue({ id: 'apiary-1', name: 'Home Orchard' }),
  getHive: mockGetHive,
  getHiveStats: mockGetHiveStats,
  getInspections: mockGetInspections,
  updateHive: mockUpdateHive,
  deleteHive: mockDeleteHive,
  createInspection: mockCreateInspection,
  updateInspection: mockUpdateInspection,
  deleteInspection: mockDeleteInspection,
  getUserFieldDefs: mockGetUserFieldDefs,
  getApiaryFieldDefs: mockGetApiaryFieldDefs,
  exportHiveInspections: mockExportHiveInspections,
}));

const paginated = <T,>(items: T[], total?: number, pages?: number) => ({
  items, total: total ?? items.length, page: 1, per_page: 10, pages: pages ?? 1,
});

describe('HivePage', () => {
  beforeEach(() => {
    mockGetHive.mockClear();
    mockGetHiveStats.mockClear();
    mockGetInspections.mockClear();
    mockUpdateHive.mockClear();
    mockDeleteHive.mockClear();
    mockCreateInspection.mockClear();
    mockUpdateInspection.mockClear();
    mockDeleteInspection.mockClear();
    mockGetUserFieldDefs.mockClear();
    mockGetApiaryFieldDefs.mockClear();
    mockGetUserFieldDefs.mockResolvedValue([]);
    mockGetApiaryFieldDefs.mockResolvedValue([]);
  });

  function setupMocks({
    hive = { id: 'hive-1', name: 'Hive Alpha', hive_type: 'langstroth', apiary_id: 'apiary-1' },
    stats = { inspection_count: 0, varroa_trend: [] as { date: string; value: number }[], mood_distribution: { calm: 0, nervous: 0, aggressive: 0 } as MoodDistribution },
    inspections = [] as { id: string; date: string; varroa_level?: number; mood?: string;
      queen_seen?: boolean; brood_frames?: number; honey_frames?: number; weight_kg?: number;
      treatment_applied?: string; notes?: string; custom_fields?: Record<string, unknown> }[],
  } = {}) {
    mockGetHive.mockResolvedValueOnce(hive);
    mockGetHiveStats.mockResolvedValueOnce(stats);
    mockGetInspections.mockResolvedValueOnce(paginated(inspections));
  }

  it('shows hive name and type after loading', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => expect(screen.getByText('Hive Alpha')).toBeInTheDocument());
    expect(screen.getByText('langstroth')).toBeInTheDocument();
  });

  it('shows empty inspection state when hive has no inspections', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => expect(screen.getByText('hive.noInspections')).toBeInTheDocument());
  });

  it('renders inspection table rows when inspections exist', async () => {
    setupMocks({
      inspections: [
        { id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 },
        { id: 'i-2', date: '2024-07-01', varroa_level: 0, mood: 'nervous', queen_seen: false, brood_frames: 4 },
      ],
    });
    render(<HivePage />);
    await waitFor(() => expect(screen.getByText('hive.varroaLevel2')).toBeInTheDocument());
    expect(screen.getByText('hive.moodCalm')).toBeInTheDocument();
    expect(screen.getByText('hive.yes')).toBeInTheDocument();
    expect(screen.getByText('hive.no')).toBeInTheDocument();
  });

  it('shows varroa chart when trend data is present', async () => {
    setupMocks({
      stats: { inspection_count: 1, varroa_trend: [{ date: '2024-06-01', value: 5 }], mood_distribution: { calm: 0, nervous: 0, aggressive: 0 } },
    });
    render(<HivePage />);
    await waitFor(() => expect(screen.getByTestId('varroa-chart')).toBeInTheDocument());
  });

  it('shows no-trend message when varroa_trend is empty', async () => {
    setupMocks({ stats: { inspection_count: 0, varroa_trend: [], mood_distribution: { calm: 0, nervous: 0, aggressive: 0 } } });
    render(<HivePage />);
    await waitFor(() => expect(screen.getByText('hive.noTrend')).toBeInTheDocument());
  });

  it('back link points to parent apiary', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    // The link is named after the apiary, which loads after the hive (#719).
    expect(await screen.findByRole('link', { name: /Home Orchard/i })).toHaveAttribute('href', '/dashboard/apiary/apiary-1');
  });

  it('shows the mood in the inspections table translated, not as the API value (#728)', async () => {
    setupMocks({ inspections: [{ id: 'i-1', date: '2024-06-01', mood: 'calm' }] });
    render(<HivePage />);
    expect(await screen.findByRole('cell', { name: 'hive.moodCalm' })).toBeInTheDocument();
    expect(screen.queryByRole('cell', { name: 'calm' })).not.toBeInTheDocument();
  });

  it('shows Edit Hive button after load', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText('hive.editBtn')).toBeInTheDocument();
  });

  it('clicking Edit Hive shows the form pre-filled with hive name', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.editBtn'));
    expect(screen.getByText('hive.editTitle')).toBeInTheDocument();
    expect(screen.getByDisplayValue('Hive Alpha')).toBeInTheDocument();
    expect(screen.getByDisplayValue('langstroth')).toBeInTheDocument();
  });

  it('cancel closes the edit form', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.editBtn'));
    expect(screen.getByText('hive.editTitle')).toBeInTheDocument();
    fireEvent.click(screen.getByText('apiaries.cancel'));
    expect(screen.queryByText('hive.editTitle')).not.toBeInTheDocument();
  });

  it('saving edit calls updateHive and reflects new name', async () => {
    setupMocks();
    mockUpdateHive.mockResolvedValueOnce({
      id: 'hive-1', name: 'Renamed Hive', hive_type: 'dadant', apiary_id: 'apiary-1',
    });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));

    fireEvent.click(screen.getByText('hive.editBtn'));
    const nameInput = screen.getByDisplayValue('Hive Alpha');
    fireEvent.change(nameInput, { target: { value: 'Renamed Hive' } });
    fireEvent.submit(screen.getByText('hive.saveBtn').closest('form')!);

    await waitFor(() => expect(mockUpdateHive).toHaveBeenCalledWith(
      'hive-1',
      expect.objectContaining({ name: 'Renamed Hive' })
    ));
    await waitFor(() => expect(screen.getByText('Renamed Hive')).toBeInTheDocument());
    expect(screen.queryByText('hive.editTitle')).not.toBeInTheDocument();
    expect(screen.getByText('hive.saveSuccess')).toBeInTheDocument();
  });

  it('shows error banner when updateHive fails', async () => {
    setupMocks();
    mockUpdateHive.mockRejectedValueOnce(new Error('Update failed'));
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.editBtn'));
    fireEvent.submit(screen.getByText('hive.saveBtn').closest('form')!);
    await waitFor(() => expect(screen.getByText('Update failed')).toBeInTheDocument());
  });

  it('shows Delete Hive button and confirmation step', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText('hive.deleteBtn')).toBeInTheDocument();
    fireEvent.click(screen.getByText('hive.deleteBtn'));
    expect(screen.getByText('hive.deleteConfirmBtn')).toBeInTheDocument();
    expect(screen.getByText('hive.deleteConfirmText')).toBeInTheDocument();
  });

  it('confirming delete calls deleteHive', async () => {
    setupMocks();
    mockDeleteHive.mockResolvedValueOnce(undefined);
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.deleteBtn'));
    fireEvent.click(screen.getByText('hive.deleteConfirmBtn'));
    await waitFor(() => expect(mockDeleteHive).toHaveBeenCalledWith('hive-1'));
  });

  it('shows error message when deleteHive fails', async () => {
    setupMocks();
    mockDeleteHive.mockRejectedValueOnce(new Error('Delete failed'));
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.deleteBtn'));
    fireEvent.click(screen.getByText('hive.deleteConfirmBtn'));
    await waitFor(() => expect(screen.getByText('Delete failed')).toBeInTheDocument());
    expect(screen.getByText('hive.deleteBtn')).toBeInTheDocument();
  });

  // ── Inspection CRUD ────────────────────────────────────────────────────────

  it('shows New Inspection button after load', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText('hive.newInspectionBtn')).toBeInTheDocument();
  });

  it('clicking New Inspection shows the create form', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    expect(screen.getByText('hive.addInspectionTitle')).toBeInTheDocument();
    expect(screen.getByText('hive.inspectionSaveBtn')).toBeInTheDocument();
  });

  it('cancel hides the inspection form', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    fireEvent.click(screen.getByText('apiaries.cancel'));
    expect(screen.queryByText('hive.addInspectionTitle')).not.toBeInTheDocument();
  });

  it('submitting create form calls createInspection and prepends the new row', async () => {
    setupMocks();
    const newInspection = { id: 'i-new', date: '2024-08-01', varroa_level: 1, mood: 'calm', queen_seen: true, brood_frames: 4 };
    mockCreateInspection.mockResolvedValueOnce(newInspection);
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));

    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    fireEvent.submit(screen.getByText('hive.inspectionSaveBtn').closest('form')!);

    await waitFor(() => expect(mockCreateInspection).toHaveBeenCalledWith(
      'hive-1', expect.objectContaining({ date: expect.any(String) })
    ));
    await waitFor(() => expect(screen.getByText('hive.varroaLevel1')).toBeInTheDocument());
    expect(screen.queryByText('hive.addInspectionTitle')).not.toBeInTheDocument();
    expect(screen.getByText('hive.inspectionSaveSuccess')).toBeInTheDocument();
  });

  it('records honey frames, weight, treatment and notes — the four the web was missing', async () => {
    // docs/features.md claimed the web recorded these, with a tick, while the form had five
    // fields: date, varroa, mood, queen, brood frames. Either four fields were missing or the
    // table had a tick too many (#447); these are the four.
    setupMocks();
    mockCreateInspection.mockResolvedValueOnce({ id: 'i-new', date: '2024-08-01' });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));

    fireEvent.change(screen.getByLabelText('hive.honey'), { target: { value: '4' } });
    fireEvent.change(screen.getByLabelText('hive.weight'), { target: { value: '42.5' } });
    fireEvent.change(screen.getByLabelText('hive.treatmentApplied'), { target: { value: 'Formic acid 60%' } });
    fireEvent.change(screen.getByLabelText('hive.notes'), { target: { value: 'Calm, two frames of stores.' } });
    fireEvent.submit(screen.getByText('hive.inspectionSaveBtn').closest('form')!);

    await waitFor(() => expect(mockCreateInspection).toHaveBeenCalledWith('hive-1', expect.objectContaining({
      honey_frames: 4,
      // parseFloat, not parseInt: a hive weighs 42.5 kg as readily as 42.
      weight_kg: 42.5,
      treatment_applied: 'Formic acid 60%',
      notes: 'Calm, two frames of stores.',
    })));
  });

  it('sends null rather than an empty string for the four it was given', async () => {
    // "" would reach the server as a value and fail its own validation; the other fields in this
    // form already send null, and these must not be the exception.
    setupMocks();
    mockCreateInspection.mockResolvedValueOnce({ id: 'i-new', date: '2024-08-01' });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    fireEvent.submit(screen.getByText('hive.inspectionSaveBtn').closest('form')!);

    await waitFor(() => expect(mockCreateInspection).toHaveBeenCalledWith('hive-1', expect.objectContaining({
      honey_frames: null, weight_kg: null, treatment_applied: null, notes: null,
    })));
  });

  it('every field in the inspection form has a label pointing at it', async () => {
    // getByLabelText only finds a field whose label is actually connected — which is the point.
    // Before #447 the house pattern was a <label> with no htmlFor next to the input, so this
    // would have found nothing while the form looked perfectly normal on screen.
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));

    for (const label of ['hive.date', 'hive.varroa', 'hive.mood', 'hive.queen', 'hive.brood',
                         'hive.honey', 'hive.weight', 'hive.treatmentApplied', 'hive.notes']) {
      expect(screen.getByLabelText(label), `${label} has no connected label`).toBeInTheDocument();
    }
  });

  it('loads the four back into the form when an inspection is edited', async () => {
    setupMocks({
      inspections: [{
        id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true,
        brood_frames: 5, honey_frames: 3, weight_kg: 38.5,
        treatment_applied: 'Thymol', notes: 'Queen marked.',
      }],
    });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));

    fireEvent.click(screen.getByText('hive.inspectionEditBtn'));

    await waitFor(() => expect(screen.getByLabelText('hive.honey')).toHaveValue(3));
    expect(screen.getByLabelText('hive.weight')).toHaveValue(38.5);
    expect(screen.getByLabelText('hive.treatmentApplied')).toHaveValue('Thymol');
    expect(screen.getByLabelText('hive.notes')).toHaveValue('Queen marked.');
  });

  it('shows error banner when createInspection fails', async () => {
    setupMocks();
    mockCreateInspection.mockRejectedValueOnce(new Error('Create failed'));
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    fireEvent.submit(screen.getByText('hive.inspectionSaveBtn').closest('form')!);
    await waitFor(() => expect(screen.getByText('Create failed')).toBeInTheDocument());
  });

  it('Edit button on inspection row opens edit form pre-filled', async () => {
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }],
    });
    render(<HivePage />);
    await waitFor(() => screen.getByText('hive.varroaLevel2'));
    fireEvent.click(screen.getByText('hive.inspectionEditBtn'));
    expect(screen.getByText('hive.editInspectionTitle')).toBeInTheDocument();
    expect(screen.getByText('hive.inspectionUpdateBtn')).toBeInTheDocument();
    expect(screen.getByDisplayValue('2024-06-01')).toBeInTheDocument();
    expect(screen.getByDisplayValue('hive.varroaLevel2')).toBeInTheDocument();
  });

  it('submitting edit form calls updateInspection and updates the row', async () => {
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }],
    });
    const updated = { id: 'i-1', date: '2024-06-01', varroa_level: 3, mood: 'nervous', queen_seen: false, brood_frames: 5 };
    mockUpdateInspection.mockResolvedValueOnce(updated);
    render(<HivePage />);
    await waitFor(() => screen.getByText('hive.varroaLevel2'));

    fireEvent.click(screen.getByText('hive.inspectionEditBtn'));
    const varroaSelect = screen.getByDisplayValue('hive.varroaLevel2');
    fireEvent.change(varroaSelect, { target: { value: '3' } });
    fireEvent.submit(screen.getByText('hive.inspectionUpdateBtn').closest('form')!);

    await waitFor(() => expect(mockUpdateInspection).toHaveBeenCalledWith(
      'i-1', expect.objectContaining({ varroa_level: 3 })
    ));
    await waitFor(() => expect(screen.getByText('hive.varroaLevel3')).toBeInTheDocument());
    expect(screen.queryByText('hive.editInspectionTitle')).not.toBeInTheDocument();
    expect(screen.getByText('hive.inspectionUpdateSuccess')).toBeInTheDocument();
  });

  it('Delete button shows confirmation step', async () => {
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }],
    });
    render(<HivePage />);
    await waitFor(() => screen.getByText('hive.varroaLevel2'));
    fireEvent.click(screen.getByText('hive.inspectionDeleteBtn'));
    expect(screen.getByText('hive.inspectionConfirmDeleteText')).toBeInTheDocument();
    expect(screen.getByText('hive.inspectionConfirmDeleteBtn')).toBeInTheDocument();
  });

  it('confirming delete calls deleteInspection and removes the row', async () => {
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }],
    });
    mockDeleteInspection.mockResolvedValueOnce(undefined);
    render(<HivePage />);
    await waitFor(() => screen.getByText('hive.varroaLevel2'));
    fireEvent.click(screen.getByText('hive.inspectionDeleteBtn'));
    fireEvent.click(screen.getByText('hive.inspectionConfirmDeleteBtn'));
    await waitFor(() => expect(mockDeleteInspection).toHaveBeenCalledWith('i-1'));
    expect(screen.queryByText('hive.varroaLevel2')).not.toBeInTheDocument();
  });

  it('shows error when deleteInspection fails and row stays', async () => {
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }],
    });
    mockDeleteInspection.mockRejectedValueOnce(new Error('Delete failed'));
    render(<HivePage />);
    await waitFor(() => screen.getByText('hive.varroaLevel2'));
    fireEvent.click(screen.getByText('hive.inspectionDeleteBtn'));
    fireEvent.click(screen.getByText('hive.inspectionConfirmDeleteBtn'));
    await waitFor(() => expect(screen.getByText('Delete failed')).toBeInTheDocument());
    expect(screen.getByText('hive.varroaLevel2')).toBeInTheDocument();
  });

  it('shows inspection count stat pill', async () => {
    setupMocks({ stats: { inspection_count: 7, varroa_trend: [], mood_distribution: { calm: 0, nervous: 0, aggressive: 0 } } });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText('7')).toBeInTheDocument();
  });

  it('shows mood distribution title', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText('hive.moodTitle')).toBeInTheDocument();
  });

  it('shows mood percentages when mood data is present', async () => {
    setupMocks({
      stats: { inspection_count: 10, varroa_trend: [], mood_distribution: { calm: 5, nervous: 4, aggressive: 1 } },
    });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText(/50%/)).toBeInTheDocument();
    expect(screen.getByText(/40%/)).toBeInTheDocument();
    expect(screen.getByText(/10%/)).toBeInTheDocument();
  });

  it('shows no-mood-data message when all mood counts are zero', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText('hive.noMoodData')).toBeInTheDocument();
  });

  // Same sparse shape as on the apiary page: a hive with no inspections gets
  // `{}` from the server, which used to render "NaN% ()" (#483).
  it('shows no-mood-data message when the distribution is empty', async () => {
    setupMocks({ stats: { inspection_count: 0, varroa_trend: [], mood_distribution: {} } });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText('hive.noMoodData')).toBeInTheDocument();
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
  });

  it('shows percentages for a partially filled distribution without NaN', async () => {
    setupMocks({ stats: { inspection_count: 4, varroa_trend: [], mood_distribution: { nervous: 1, aggressive: 3 } } });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.getByText(/25%/)).toBeInTheDocument();
    expect(screen.getByText(/75%/)).toBeInTheDocument();
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
  });

  // ── Custom fields ──────────────────────────────────────────────────────────

  it('renders custom field inputs in inspection form when field defs are present', async () => {
    const fieldDef = { id: 'fd-1', scope: 'user', apiary_id: null, target: 'inspection', name: 'Honey kg', type: 'number', options: [], required: false, default_value: null, sort_order: 0 };
    mockGetUserFieldDefs.mockResolvedValueOnce([fieldDef]);
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    await waitFor(() => expect(screen.getByText('Honey kg')).toBeInTheDocument());
    expect(screen.getByText('fieldDefs.title')).toBeInTheDocument();
  });

  it('only shows inspection-target field defs, not hive-target ones', async () => {
    const inspectionDef = { id: 'fd-1', scope: 'user', apiary_id: null, target: 'inspection', name: 'Honey kg', type: 'number', options: [], required: false, default_value: null, sort_order: 0 };
    const hiveDef = { id: 'fd-2', scope: 'user', apiary_id: null, target: 'hive', name: 'Location notes', type: 'text', options: [], required: false, default_value: null, sort_order: 1 };
    mockGetUserFieldDefs.mockResolvedValueOnce([inspectionDef, hiveDef]);
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    await waitFor(() => expect(screen.getByText('Honey kg')).toBeInTheDocument());
    expect(screen.queryByText('Location notes')).not.toBeInTheDocument();
  });

  it('includes custom_fields in createInspection payload when filled', async () => {
    const fieldDef = { id: 'fd-1', scope: 'user', apiary_id: null, target: 'inspection', name: 'Honey kg', type: 'number', options: [], required: false, default_value: null, sort_order: 0 };
    mockGetUserFieldDefs.mockResolvedValueOnce([fieldDef]);
    setupMocks();
    const newInspection = { id: 'i-new', date: '2024-08-01', varroa_level: null, mood: null, queen_seen: null, brood_frames: null, custom_fields: { 'fd-1': 12.5 } };
    mockCreateInspection.mockResolvedValueOnce(newInspection);
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    await waitFor(() => expect(screen.getByText('Honey kg')).toBeInTheDocument());
    const inputs = screen.getAllByRole('spinbutton');
    const honeyInput = inputs[inputs.length - 1];
    fireEvent.change(honeyInput, { target: { value: '12.5' } });
    fireEvent.submit(screen.getByText('hive.inspectionSaveBtn').closest('form')!);
    await waitFor(() => expect(mockCreateInspection).toHaveBeenCalledWith(
      'hive-1', expect.objectContaining({ custom_fields: { 'fd-1': 12.5 } })
    ));
  });

  it('populates custom fields when editing an existing inspection', async () => {
    const fieldDef = { id: 'fd-1', scope: 'user', apiary_id: null, target: 'inspection', name: 'Honey kg', type: 'number', options: [], required: false, default_value: null, sort_order: 0 };
    mockGetUserFieldDefs.mockResolvedValueOnce([fieldDef]);
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5, custom_fields: { 'fd-1': 8 } }],
    });
    render(<HivePage />);
    await waitFor(() => screen.getByText('hive.varroaLevel2'));
    fireEvent.click(screen.getByText('hive.inspectionEditBtn'));
    await waitFor(() => expect(screen.getByText('Honey kg')).toBeInTheDocument());
    expect(screen.getByDisplayValue('8')).toBeInTheDocument();
  });

  it('renders select-type custom field with options', async () => {
    const fieldDef = { id: 'fd-1', scope: 'apiary', apiary_id: 'apiary-1', target: 'inspection', name: 'Treatment', type: 'select', options: ['Apivar', 'Oxalic acid'], required: false, default_value: null, sort_order: 0 };
    mockGetApiaryFieldDefs.mockResolvedValueOnce([fieldDef]);
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    fireEvent.click(screen.getByText('hive.newInspectionBtn'));
    await waitFor(() => expect(screen.getByText('Treatment')).toBeInTheDocument());
    expect(screen.getByText('Apivar')).toBeInTheDocument();
    expect(screen.getByText('Oxalic acid')).toBeInTheDocument();
  });

  // ── Pagination ─────────────────────────────────────────────────────────────

  it('shows Load More button when multiple pages exist and appends next page on click', async () => {
    const page1 = [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }];
    const page2 = [{ id: 'i-2', date: '2024-07-01', varroa_level: 3, mood: 'nervous', queen_seen: false, brood_frames: 2 }];
    mockGetHive.mockResolvedValueOnce({ id: 'hive-1', name: 'Hive Alpha', hive_type: 'langstroth', apiary_id: 'apiary-1' });
    mockGetHiveStats.mockResolvedValueOnce({ inspection_count: 2, varroa_trend: [], mood_distribution: { calm: 0, nervous: 0, aggressive: 0 } });
    mockGetInspections.mockResolvedValueOnce({ items: page1, total: 2, page: 1, per_page: 1, pages: 2 });
    mockGetInspections.mockResolvedValueOnce({ items: page2, total: 2, page: 2, per_page: 1, pages: 2 });

    render(<HivePage />);
    await waitFor(() => expect(screen.getByText('hive.inspectionLoadMore')).toBeInTheDocument());
    expect(screen.getByText('hive.varroaLevel2')).toBeInTheDocument();
    expect(screen.queryByText('hive.varroaLevel3')).not.toBeInTheDocument();

    fireEvent.click(screen.getByText('hive.inspectionLoadMore'));

    await waitFor(() => expect(mockGetInspections).toHaveBeenCalledWith('hive-1', 2));
    await waitFor(() => expect(screen.getByText('hive.varroaLevel3')).toBeInTheDocument());
    expect(screen.getByText('hive.varroaLevel2')).toBeInTheDocument();
    expect(screen.queryByText('hive.inspectionLoadMore')).not.toBeInTheDocument();
  });

  // ── Export ─────────────────────────────────────────────────────────────────

  it('shows Export CSV and Export JSON buttons when inspections exist', async () => {
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }],
    });
    render(<HivePage />);
    await waitFor(() => screen.getByText('hive.varroaLevel2'));
    expect(screen.getByText('hive.exportCsv')).toBeInTheDocument();
    expect(screen.getByText('hive.exportJson')).toBeInTheDocument();
  });

  it('does not show export buttons when there are no inspections', async () => {
    setupMocks();
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.queryByText('hive.exportCsv')).not.toBeInTheDocument();
    expect(screen.queryByText('hive.exportJson')).not.toBeInTheDocument();
  });

  it('calls exportHiveInspections with csv format when Export CSV is clicked', async () => {
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }],
    });
    mockExportHiveInspections.mockResolvedValueOnce(new Blob(['date,varroa\n2024-06-01,3'], { type: 'text/csv' }));
    const createObjectURL = vi.fn(() => 'blob:fake');
    const revokeObjectURL = vi.fn();
    vi.stubGlobal('URL', { createObjectURL, revokeObjectURL });

    render(<HivePage />);
    await waitFor(() => screen.getByText('hive.exportCsv'));
    fireEvent.click(screen.getByText('hive.exportCsv'));
    await waitFor(() => expect(mockExportHiveInspections).toHaveBeenCalledWith('hive-1', 'csv'));
  });

  it('hides Load More button when on last page', async () => {
    setupMocks({
      inspections: [{ id: 'i-1', date: '2024-06-01', varroa_level: 2, mood: 'calm', queen_seen: true, brood_frames: 5 }],
    });
    render(<HivePage />);
    await waitFor(() => screen.getByText('Hive Alpha'));
    expect(screen.queryByText('hive.inspectionLoadMore')).not.toBeInTheDocument();
  });
});
