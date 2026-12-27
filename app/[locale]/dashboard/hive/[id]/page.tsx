'use client';
import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { useLocale, useTranslations } from 'next-intl';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import { Link, useRouter } from '@/i18n/navigation';
import dynamic from 'next/dynamic';
import DashboardShell from '@/components/DashboardShell';
import TourHint from '@/components/TourHint';
import SharingPanel from '@/components/SharingPanel';
import HiveMovesSection from '@/components/HiveMovesSection';
import MoveHivesPanel from '@/components/MoveHivesPanel';
import TreatmentsPanel from '@/components/TreatmentsPanel';
import { useDashboardReady } from '@/hooks/useDashboardAuth';
import { getApiary, getHive, getHives, getHiveStats, getInspections, updateHive, deleteHive, createInspection, updateInspection, deleteInspection, getUserFieldDefs, getApiaryFieldDefs, exportHiveInspections, type Hive, type HiveStats, type MoveResult, type Inspection, type InspectionInput, type FieldDefinition } from '@/lib/api';
import { todayLocal, formatDay } from '@/lib/dates';
import { moodPct } from '@/lib/mood';

const VarroaChart = dynamic(() => import('@/components/VarroaChart'), { ssr: false });

const HIVE_TYPES = ['langstroth', 'dadant', 'top_bar', 'warre', 'other'] as const;


/** Varroa is recorded as a level: 0 none, 1 low, 2 medium, 3 high. */
const VARROA_LEVELS = [0, 1, 2, 3] as const;
export default function HivePage() {
  const { id } = useParams<{ id: string }>();
  const t = useTranslations('dash');
  const locale = useLocale();
  const tht = useTranslations('hiveTypes');
  const router = useRouter();
  const ready = useDashboardReady();

  const [hive, setHive] = useState<Hive | null>(null);
  // the tab carries the hive's own name, which exists only after the fetch
  useDocumentTitle(hive?.name);
  // the back link names where it leads: the apiary, not the hive
  const [apiaryName, setApiaryName] = useState<string | null>(null);
  const apiaryId = hive?.apiary_id;
  useEffect(() => {
    if (!apiaryId) return;
    let current = true;
    getApiary(apiaryId).then(a => { if (current) setApiaryName(a.name); }).catch(() => {});
    return () => { current = false; };
  }, [apiaryId]);
  const [stats, setStats] = useState<HiveStats | null>(null);
  const [inspections, setInspections] = useState<Inspection[]>([]);
  const [loading, setLoading] = useState(true);

  const [showEdit, setShowEdit] = useState(false);
  // The hive can be taken to another apiary from here; the panel lists the hives of its apiary with this one ticked.
  const [showMove, setShowMove] = useState(false);
  const [siblings, setSiblings] = useState<Hive[]>([]);
  const [moveMessage, setMoveMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [editForm, setEditForm] = useState({ name: '', hive_type: 'langstroth', acquisition_date: '', notes: '' });
  const [editMessage, setEditMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const [deleteStage, setDeleteStage] = useState<'idle' | 'confirm'>('idle');
  const [deleting, setDeleting] = useState(false);
  const [deleteMessage, setDeleteMessage] = useState<string | null>(null);

  const [inspPage, setInspPage] = useState(1);
  const [inspTotal, setInspTotal] = useState(0);
  const [inspPages, setInspPages] = useState(1);
  const [loadingMore, setLoadingMore] = useState(false);

  const [showInspectionForm, setShowInspectionForm] = useState(false);
  const [inspectionFormMode, setInspectionFormMode] = useState<'create' | 'edit'>('create');
  const [editingInspectionId, setEditingInspectionId] = useState<string | null>(null);
  const [inspectionForm, setInspectionForm] = useState({
    date: '', varroa_level: '', mood: '', queen_seen: '', brood_frames: '',
    honey_frames: '', weight_kg: '', treatment_applied: '', notes: '',
  });
  const [inspectionFieldDefs, setInspectionFieldDefs] = useState<FieldDefinition[]>([]);
  const [customFieldValues, setCustomFieldValues] = useState<Record<string, string>>({});
  const [savingInspection, setSavingInspection] = useState(false);
  const [inspectionMessage, setInspectionMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);
  const [deletingInspectionId, setDeletingInspectionId] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    Promise.all([getHive(id), getHiveStats(id), getInspections(id, 1)])
      .then(([h, s, i]) => {
        setHive(h);
        setStats(s);
        setInspections(i.items);
        setInspTotal(i.total);
        setInspPages(i.pages);
        setEditForm({
          name: h.name,
          hive_type: h.hive_type,
          acquisition_date: h.acquisition_date ?? '',
          notes: h.notes ?? '',
        });
        return Promise.all([getUserFieldDefs(), getApiaryFieldDefs(h.apiary_id)]);
      })
      .then(([userDefs, apiaryDefs]) => {
        const merged = [...userDefs, ...apiaryDefs]
          .filter(fd => fd.target === 'inspection')
          .sort((a, b) => a.sort_order - b.sort_order);
        setInspectionFieldDefs(merged);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [ready, id]);

  async function openMove() {
    if (!hive) return;
    setMoveMessage(null);
    try {
      const page = await getHives(hive.apiary_id);
      setSiblings(page.items.some(h => h.id === hive.id) ? page.items : [hive, ...page.items]);
    } catch {
      setSiblings([hive]);
    }
    setShowMove(true);
  }

  async function handleMoved(result: MoveResult) {
    setShowMove(false);
    setMoveMessage(t('moves.success', { name: result.apiary.name }));
    // The hive stands in another apiary now, and its back link and history follow it.
    try { setHive(await getHive(id)); } catch { /* the old page stays until the next visit */ }
  }

  function openEdit() {
    if (hive) {
      setEditForm({ name: hive.name, hive_type: hive.hive_type, acquisition_date: hive.acquisition_date ?? '', notes: hive.notes ?? '' });
    }
    setEditMessage(null);
    setShowEdit(true);
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setEditMessage(null);
    try {
      const updated = await updateHive(id, {
        name: editForm.name,
        hive_type: editForm.hive_type,
        acquisition_date: editForm.acquisition_date || undefined,
        notes: editForm.notes || undefined,
      });
      setHive(updated);
      setShowEdit(false);
      setEditMessage({ type: 'ok', text: t('hive.saveSuccess') });
    } catch (err) {
      setEditMessage({ type: 'err', text: err instanceof Error ? err.message : t('hive.errorGeneric') });
    } finally {
      setSaving(false);
    }
  }

  function openCreateInspection() {
    setInspectionFormMode('create');
    setEditingInspectionId(null);
    setInspectionForm({
      date: todayLocal(), varroa_level: '', mood: '', queen_seen: '', brood_frames: '',
      honey_frames: '', weight_kg: '', treatment_applied: '', notes: '',
    });
    const defaults: Record<string, string> = {};
    for (const fd of inspectionFieldDefs) {
      defaults[fd.id] = fd.default_value != null ? String(fd.default_value) : '';
    }
    setCustomFieldValues(defaults);
    setInspectionMessage(null);
    setShowInspectionForm(true);
  }

  function openEditInspection(ins: Inspection) {
    setInspectionFormMode('edit');
    setEditingInspectionId(ins.id);
    setInspectionForm({
      date: ins.date,
      varroa_level: ins.varroa_level != null ? String(ins.varroa_level) : '',
      mood: ins.mood ?? '',
      queen_seen: ins.queen_seen == null ? '' : ins.queen_seen ? 'true' : 'false',
      brood_frames: ins.brood_frames != null ? String(ins.brood_frames) : '',
      honey_frames: ins.honey_frames != null ? String(ins.honey_frames) : '',
      weight_kg: ins.weight_kg != null ? String(ins.weight_kg) : '',
      treatment_applied: ins.treatment_applied ?? '',
      notes: ins.notes ?? '',
    });
    const existing: Record<string, string> = {};
    for (const fd of inspectionFieldDefs) {
      const val = ins.custom_fields?.[fd.id];
      existing[fd.id] = val != null ? String(val) : (fd.default_value != null ? String(fd.default_value) : '');
    }
    setCustomFieldValues(existing);
    setInspectionMessage(null);
    setShowInspectionForm(true);
  }

  async function handleSaveInspection(e: React.FormEvent) {
    e.preventDefault();
    setSavingInspection(true);
    setInspectionMessage(null);
    const custom_fields: Record<string, unknown> = {};
    for (const fd of inspectionFieldDefs) {
      const val = customFieldValues[fd.id] ?? '';
      if (val === '') continue;
      if (fd.type === 'number') {
        const n = parseFloat(val);
        if (!isNaN(n)) custom_fields[fd.id] = n;
      } else if (fd.type === 'boolean') {
        custom_fields[fd.id] = val === 'true';
      } else {
        custom_fields[fd.id] = val;
      }
    }
    const data: InspectionInput = {
      date: inspectionForm.date,
      varroa_level: inspectionForm.varroa_level !== '' ? parseInt(inspectionForm.varroa_level) : null,
      mood: inspectionForm.mood || null,
      queen_seen: inspectionForm.queen_seen === '' ? null : inspectionForm.queen_seen === 'true',
      brood_frames: inspectionForm.brood_frames !== '' ? parseInt(inspectionForm.brood_frames) : null,
      honey_frames: inspectionForm.honey_frames !== '' ? parseInt(inspectionForm.honey_frames) : null,
      // parseFloat, not parseInt: a hive weighs 42.5 kg as readily as 42.
      weight_kg: inspectionForm.weight_kg !== '' ? parseFloat(inspectionForm.weight_kg) : null,
      treatment_applied: inspectionForm.treatment_applied || null,
      notes: inspectionForm.notes || null,
      custom_fields: Object.keys(custom_fields).length > 0 ? custom_fields : undefined,
    };
    try {
      if (inspectionFormMode === 'create') {
        const created = await createInspection(id, data);
        setInspections(prev => [created, ...prev]);
        setShowInspectionForm(false);
        setInspectionMessage({ type: 'ok', text: t('hive.inspectionSaveSuccess') });
      } else if (editingInspectionId) {
        const updated = await updateInspection(editingInspectionId, data);
        setInspections(prev => prev.map(ins => ins.id === editingInspectionId ? updated : ins));
        setShowInspectionForm(false);
        setInspectionMessage({ type: 'ok', text: t('hive.inspectionUpdateSuccess') });
      }
    } catch (err) {
      setInspectionMessage({ type: 'err', text: err instanceof Error ? err.message : t('hive.errorGeneric') });
    } finally {
      setSavingInspection(false);
    }
  }

  async function handleDeleteInspection(insId: string) {
    setDeletingInspectionId(insId);
    try {
      await deleteInspection(insId);
      setInspections(prev => prev.filter(ins => ins.id !== insId));
      setDeleteConfirmId(null);
    } catch (err) {
      setInspectionMessage({ type: 'err', text: err instanceof Error ? err.message : t('hive.errorGeneric') });
    } finally {
      setDeletingInspectionId(null);
    }
  }

  async function handleExport(format: 'json' | 'csv') {
    try {
      const blob = await exportHiveInspections(id, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `hive_${id}_inspections.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {}
  }

  async function loadMoreInspections() {
    setLoadingMore(true);
    try {
      const next = await getInspections(id, inspPage + 1);
      setInspections(prev => [...prev, ...next.items]);
      setInspPage(next.page);
      setInspTotal(next.total);
      setInspPages(next.pages);
    } catch {}
    setLoadingMore(false);
  }

  async function handleDelete() {
    setDeleting(true);
    setDeleteMessage(null);
    try {
      await deleteHive(id);
      router.replace(hive ? `/dashboard/apiary/${hive.apiary_id}` : '/dashboard');
    } catch (err) {
      setDeleteMessage(err instanceof Error ? err.message : t('hive.errorGeneric'));
      setDeleteStage('idle');
      setDeleting(false);
    }
  }

  return (
    <DashboardShell>
      {hive && (
        <Link href={`/dashboard/apiary/${hive.apiary_id}`} className="dash-back">← {apiaryName ?? hive.name}</Link>
      )}
      {loading && <div className="spinner" />}
      {!loading && hive && (
        <>
          <h1 className="dash-page-title">{hive.name}</h1>
          <p className="dash-hive-type-label">{tht(hive.hive_type)}</p>

          {/* Stats row */}
          {stats && (
            <div className="dash-stat-row">
              <div className="dash-stat-pill">
                <div className="dash-stat-pill-header">
                  <span className="lbl">{t('hive.inspections')}</span>
                  <div className="dash-stat-icon dash-stat-icon-amber">
                    <svg fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
                  </div>
                </div>
                <div className="num">{stats.inspection_count}</div>
              </div>
            </div>
          )}

          {/* Varroa chart */}
          <h2 className="dash-section-title">{t('hive.varroaTrend')}</h2>
          <div className="dash-chart-box">
            {stats?.varroa_trend.length
              ? <VarroaChart data={stats.varroa_trend} levelLabels={VARROA_LEVELS.map(level => t(`hive.varroaLevel${level}` as never))} />
              : <p className="dash-empty">{t('hive.noTrend')}</p>}
          </div>

          {/* Mood distribution */}
          {stats && (() => {
            const mood = moodPct(stats.mood_distribution);
            return (
              <div className="dash-mood-section">
                <h2 className="dash-section-title">{t('hive.moodTitle')}</h2>
                {mood ? (
                  <>
                    <div className="dash-mood-bar">
                      {mood.calmPct > 0 && <div className="dash-mood-calm" style={{ width: `${mood.calmPct}%` }} />}
                      {mood.nervousPct > 0 && <div className="dash-mood-nervous" style={{ width: `${mood.nervousPct}%` }} />}
                      {mood.aggressivePct > 0 && <div className="dash-mood-aggressive" style={{ width: `${mood.aggressivePct}%` }} />}
                    </div>
                    <div className="dash-mood-legend">
                      <span><span className="dash-mood-dot dash-mood-calm" />{t('hive.moodCalm')} {mood.calmPct}% ({mood.calm})</span>
                      <span><span className="dash-mood-dot dash-mood-nervous" />{t('hive.moodNervous')} {mood.nervousPct}% ({mood.nervous})</span>
                      <span><span className="dash-mood-dot dash-mood-aggressive" />{t('hive.moodAggressive')} {mood.aggressivePct}% ({mood.aggressive})</span>
                    </div>
                  </>
                ) : (
                  <p className="dash-empty">{t('hive.noMoodData')}</p>
                )}
              </div>
            );
          })()}

          {/* Inspection table */}
          <div className="dash-page-header" style={{ marginTop: 24 }}>
            <h2 className="dash-section-title" style={{ margin: 0 }}>{t('hive.inspections')}</h2>
            <span className="dash-row-actions">
              {inspections.length > 0 && (
                <>
                  <button className="dash-row-btn" onClick={() => handleExport('csv')}>{t('hive.exportCsv')}</button>
                  <button className="dash-row-btn" onClick={() => handleExport('json')}>{t('hive.exportJson')}</button>
                </>
              )}
              {!showInspectionForm && (
                <>
                  <button className="dash-new-btn" onClick={openCreateInspection} data-tour="new-inspection">{t('hive.newInspectionBtn')}</button>
                  <TourHint tour="offline" />
                </>
              )}
            </span>
          </div>

          {inspectionMessage && (
            <div className={inspectionMessage.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}>
              {inspectionMessage.text}
            </div>
          )}

          {showInspectionForm && (
            <div className="dash-inline-form">
              <h2>{inspectionFormMode === 'create' ? t('hive.addInspectionTitle') : t('hive.editInspectionTitle')}</h2>
              <form onSubmit={handleSaveInspection}>
                <div className="dash-form-group">
                  <label htmlFor="inspection-date">{t('hive.date')}</label>
                  {/* A visit cannot have happened tomorrow. todayLocal() and not the UTC day:
                      from about 22:00 in Europe those are different days (#443). */}
                  <input id="inspection-date" type="date" value={inspectionForm.date} required max={todayLocal()}
                    onChange={e => setInspectionForm(f => ({ ...f, date: e.target.value }))} />
                </div>
                <div className="dash-form-group">
                  <label htmlFor="inspection-varroa">{t('hive.varroa')}</label>
                  <select id="inspection-varroa" className="dash-profile-select" value={inspectionForm.varroa_level}
                    onChange={e => setInspectionForm(f => ({ ...f, varroa_level: e.target.value }))}>
                    <option value="">—</option>
                    {VARROA_LEVELS.map(level => (
                      <option key={level} value={level}>{t(`hive.varroaLevel${level}` as never)}</option>
                    ))}
                  </select>
                </div>
                <div className="dash-form-group">
                  <label htmlFor="inspection-mood">{t('hive.mood')}</label>
                  <select id="inspection-mood" className="dash-profile-select" value={inspectionForm.mood}
                    onChange={e => setInspectionForm(f => ({ ...f, mood: e.target.value }))}>
                    <option value="">—</option>
                    <option value="calm">{t('hive.moodCalm')}</option>
                    <option value="nervous">{t('hive.moodNervous')}</option>
                    <option value="aggressive">{t('hive.moodAggressive')}</option>
                  </select>
                </div>
                <div className="dash-form-group">
                  <label htmlFor="inspection-queen">{t('hive.queen')}</label>
                  <select id="inspection-queen" className="dash-profile-select" value={inspectionForm.queen_seen}
                    onChange={e => setInspectionForm(f => ({ ...f, queen_seen: e.target.value }))}>
                    <option value="">{t('hive.queenNotRecorded')}</option>
                    <option value="true">{t('hive.yes')}</option>
                    <option value="false">{t('hive.no')}</option>
                  </select>
                </div>
                <div className="dash-form-group">
                  <label htmlFor="inspection-brood">{t('hive.brood')}</label>
                  <input id="inspection-brood" type="number" min="0" max="10" value={inspectionForm.brood_frames}
                    onChange={e => setInspectionForm(f => ({ ...f, brood_frames: e.target.value }))} />
                </div>
                {/* These four were in docs/features.md with a tick for the web long before they
                    were in this form. The bounds are the server's own (#446). */}
                <div className="dash-form-group">
                  <label htmlFor="inspection-honey">{t('hive.honey')}</label>
                  <input id="inspection-honey" type="number" min="0" max="10" value={inspectionForm.honey_frames}
                    onChange={e => setInspectionForm(f => ({ ...f, honey_frames: e.target.value }))} />
                </div>
                <div className="dash-form-group">
                  <label htmlFor="inspection-weight">{t('hive.weight')}</label>
                  <input id="inspection-weight" type="number" min="0" max="500" step="0.1" value={inspectionForm.weight_kg}
                    onChange={e => setInspectionForm(f => ({ ...f, weight_kg: e.target.value }))} />
                </div>
                <div className="dash-form-group">
                  <label htmlFor="inspection-treatment">{t('hive.treatmentApplied')}</label>
                  <input id="inspection-treatment" type="text" maxLength={500} value={inspectionForm.treatment_applied}
                    onChange={e => setInspectionForm(f => ({ ...f, treatment_applied: e.target.value }))} />
                </div>
                <div className="dash-form-group">
                  <label htmlFor="inspection-notes">{t('hive.notes')}</label>
                  <textarea id="inspection-notes" maxLength={2000} value={inspectionForm.notes}
                    onChange={e => setInspectionForm(f => ({ ...f, notes: e.target.value }))} />
                </div>
                {inspectionFieldDefs.length > 0 && (
                  <>
                    <h3 className="dash-section-title" style={{ margin: '16px 0 8px', fontSize: '.85rem' }}>{t('fieldDefs.title')}</h3>
                    {inspectionFieldDefs.map(fd => (
                      <div key={fd.id} className="dash-form-group">
                        <label htmlFor={`cf-${fd.id}`}>{fd.name}{fd.required && ' *'}</label>
                        {fd.type === 'text' && (
                          <input id={`cf-${fd.id}`} type="text" value={customFieldValues[fd.id] ?? ''} required={fd.required}
                            onChange={e => setCustomFieldValues(v => ({ ...v, [fd.id]: e.target.value }))} />
                        )}
                        {fd.type === 'number' && (
                          <input id={`cf-${fd.id}`} type="number" value={customFieldValues[fd.id] ?? ''} required={fd.required}
                            onChange={e => setCustomFieldValues(v => ({ ...v, [fd.id]: e.target.value }))} />
                        )}
                        {fd.type === 'date' && (
                          <input id={`cf-${fd.id}`} type="date" value={customFieldValues[fd.id] ?? ''} required={fd.required}
                            onChange={e => setCustomFieldValues(v => ({ ...v, [fd.id]: e.target.value }))} />
                        )}
                        {fd.type === 'boolean' && (
                          <select id={`cf-${fd.id}`} className="dash-profile-select" value={customFieldValues[fd.id] ?? ''} required={fd.required}
                            onChange={e => setCustomFieldValues(v => ({ ...v, [fd.id]: e.target.value }))}>
                            {!fd.required && <option value="">—</option>}
                            <option value="true">{t('hive.yes')}</option>
                            <option value="false">{t('hive.no')}</option>
                          </select>
                        )}
                        {fd.type === 'select' && (
                          <select id={`cf-${fd.id}`} className="dash-profile-select" value={customFieldValues[fd.id] ?? ''} required={fd.required}
                            onChange={e => setCustomFieldValues(v => ({ ...v, [fd.id]: e.target.value }))}>
                            {!fd.required && <option value="">—</option>}
                            {fd.options.map(opt => (
                              <option key={opt} value={opt}>{opt}</option>
                            ))}
                          </select>
                        )}
                      </div>
                    ))}
                  </>
                )}
                <div className="dash-form-actions">
                  <button className="dash-submit-btn" type="submit" disabled={savingInspection}>
                    {savingInspection ? '…' : inspectionFormMode === 'create' ? t('hive.inspectionSaveBtn') : t('hive.inspectionUpdateBtn')}
                  </button>
                  <button className="dash-cancel-btn" type="button" onClick={() => setShowInspectionForm(false)}>
                    {t('apiaries.cancel')}
                  </button>
                </div>
              </form>
            </div>
          )}

          {inspections.length === 0 && !showInspectionForm
            ? <p className="dash-empty">{t('hive.noInspections')}</p>
            : inspections.length > 0 && (
              <>
              <p className="dash-inspection-count">
                {t('hive.inspectionShowing', { shown: inspections.length, total: inspTotal })}
              </p>
              <div style={{ overflowX: 'auto' }}>
                <table className="dash-inspection-table">
                  <thead>
                    <tr>
                      <th>{t('hive.date')}</th>
                      <th>{t('hive.varroa')}</th>
                      <th>{t('hive.mood')}</th>
                      <th>{t('hive.queen')}</th>
                      <th>{t('hive.brood')}</th>
                      <th>{t('hive.actions')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {inspections.map(ins => (
                      <tr key={ins.id}>
                        <td>
                          {formatDay(ins.date, locale)}
                          {ins.created_by_name && (
                            <div style={{ fontSize: '.75rem', color: 'var(--muted)' }}>
                              {t('hive.recordedBy', { name: ins.created_by_name })}
                            </div>
                          )}
                        </td>
                        <td>{ins.varroa_level != null ? t(`hive.varroaLevel${ins.varroa_level}` as never) : '—'}</td>
                        <td>{ins.mood ? t(`hive.mood${ins.mood[0].toUpperCase()}${ins.mood.slice(1)}` as never) : '—'}</td>
                        <td>{ins.queen_seen == null ? '—' : ins.queen_seen ? t('hive.yes') : t('hive.no')}</td>
                        <td>{ins.brood_frames ?? '—'}</td>
                        <td>
                          {deleteConfirmId === ins.id ? (
                            <span className="dash-row-actions">
                              <span style={{ fontSize: '.8rem', color: 'var(--muted)' }}>{t('hive.inspectionConfirmDeleteText')}</span>
                              <button className="dash-row-btn dash-row-btn-danger"
                                onClick={() => handleDeleteInspection(ins.id)}
                                disabled={deletingInspectionId === ins.id}>
                                {deletingInspectionId === ins.id ? '…' : t('hive.inspectionConfirmDeleteBtn')}
                              </button>
                              <button className="dash-row-btn" onClick={() => setDeleteConfirmId(null)}>
                                {t('apiaries.cancel')}
                              </button>
                            </span>
                          ) : (
                            <span className="dash-row-actions">
                              <button className="dash-row-btn" onClick={() => openEditInspection(ins)}>
                                {t('hive.inspectionEditBtn')}
                              </button>
                              <button className="dash-row-btn dash-row-btn-danger" onClick={() => setDeleteConfirmId(ins.id)}>
                                {t('hive.inspectionDeleteBtn')}
                              </button>
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {inspPage < inspPages && (
                <div style={{ textAlign: 'center', marginTop: 12 }}>
                  <button className="dash-admin-btn" onClick={loadMoreInspections} disabled={loadingMore}>
                    {loadingMore ? t('hive.inspectionLoadingMore') : t('hive.inspectionLoadMore')}
                  </button>
                </div>
              )}
              </>
            )}

          {/* ── Edit hive ────────────────────────────────────────────── */}
          {editMessage && (
            <div className={`${editMessage.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}`} style={{ marginTop: 24 }}>
              {editMessage.text}
            </div>
          )}
          {!showEdit ? (
            <>
            <div style={{ marginTop: 24, display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              <button className="dash-admin-btn" onClick={openEdit}>{t('hive.editBtn')}</button>
              {(hive.access ?? 'owner') === 'owner' && !showMove && (
                <button className="dash-admin-btn" onClick={openMove} data-testid="move-this-hive">{t('moves.moveHive')}</button>
              )}
            </div>
            {moveMessage && <div className="dash-success-banner" style={{ marginTop: 16 }}>{moveMessage}</div>}
            {showMove && (
              <MoveHivesPanel
                apiaryId={hive.apiary_id}
                hives={siblings}
                selectedIds={[hive.id]}
                onMoved={handleMoved}
                onCancel={() => setShowMove(false)}
              />
            )}
            </>
          ) : (
            <div className="dash-inline-form" style={{ marginTop: 24 }}>
              <h2>{t('hive.editTitle')}</h2>
              <form onSubmit={handleSave}>
                <div className="dash-form-group">
                  <label htmlFor="hive-edit-name">{t('apiaries.name')}</label>
                  <input id="hive-edit-name"
                    type="text"
                    value={editForm.name}
                    onChange={e => setEditForm(f => ({ ...f, name: e.target.value }))}
                    required
                    autoFocus
                  />
                </div>
                <div className="dash-form-group">
                  <label htmlFor="hive-edit-type">{t('hive.hiveType')}</label>
                  <select id="hive-edit-type"
                    className="dash-profile-select"
                    value={editForm.hive_type}
                    onChange={e => setEditForm(f => ({ ...f, hive_type: e.target.value }))}
                  >
                    {HIVE_TYPES.map(ht => (
                      <option key={ht} value={ht}>{tht(ht)}</option>
                    ))}
                  </select>
                </div>
                <div className="dash-form-group">
                  <label htmlFor="hive-edit-acquisition">{t('hive.acquisitionDate')}</label>
                  <input id="hive-edit-acquisition"
                    type="date"
                    value={editForm.acquisition_date}
                    max={todayLocal()}
                    onChange={e => setEditForm(f => ({ ...f, acquisition_date: e.target.value }))}
                  />
                </div>
                <div className="dash-form-group">
                  <label htmlFor="hive-edit-notes">{t('hive.notes')}</label>
                  <textarea id="hive-edit-notes"
                    value={editForm.notes}
                    onChange={e => setEditForm(f => ({ ...f, notes: e.target.value }))}
                  />
                </div>
                <div className="dash-form-actions">
                  <button className="dash-submit-btn" type="submit" disabled={saving}>
                    {saving ? '…' : t('hive.saveBtn')}
                  </button>
                  <button className="dash-cancel-btn" type="button" onClick={() => setShowEdit(false)}>
                    {t('apiaries.cancel')}
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* ── Treatments planned for this hive ───────────────────── */}
          <TreatmentsPanel type="hive" id={id} />

          {/* ── Where the hive has stood ───────────────────────────── */}
          <HiveMovesSection hiveId={id} />

          {/* ── Sharing and deleting stay with the owner ────────────── */}
          {(hive.access ?? 'owner') === 'owner' && <SharingPanel type="hive" id={id} />}

          {/* ── Delete hive ──────────────────────────────────────────── */}
          {(hive.access ?? 'owner') === 'owner' && <div className="dash-danger-zone">
            <h3>{t('hive.dangerTitle')}</h3>
            {deleteMessage && <div className="dash-error-banner">{deleteMessage}</div>}
            {deleteStage === 'idle' ? (
              <button
                className="dash-admin-btn dash-admin-btn-danger"
                onClick={() => setDeleteStage('confirm')}
              >
                {t('hive.deleteBtn')}
              </button>
            ) : (
              <>
                <p>{t('hive.deleteConfirmText')}</p>
                <div className="dash-danger-actions">
                  <button
                    className="dash-admin-btn dash-admin-btn-danger"
                    onClick={handleDelete}
                    disabled={deleting}
                  >
                    {deleting ? '…' : t('hive.deleteConfirmBtn')}
                  </button>
                  <button
                    className="dash-admin-btn"
                    onClick={() => setDeleteStage('idle')}
                    disabled={deleting}
                  >
                    {t('apiaries.cancel')}
                  </button>
                </div>
              </>
            )}
          </div>}
        </>
      )}
    </DashboardShell>
  );
}
