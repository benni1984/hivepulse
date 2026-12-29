'use client';
import { useEffect, useState } from 'react';
import { useLocale, useTranslations } from 'next-intl';
import { formatDay } from '@/lib/dates';
import InvoiceDeleteWarning from '@/components/invoicing/InvoiceDeleteWarning';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import TourList from '@/components/TourList';
import { useRouter } from '@/i18n/navigation';
import DashboardShell from '@/components/DashboardShell';
import {
  updateMe, deleteMe, getReminderSettings, updateReminderSettings, ReminderSettings,
  getSubscription, grantsAccess, type Subscription,
  getRegion, updateRegion, type Region,
} from '@/lib/api';
import { countriesByName } from '@/lib/calendar';
import { useDashboardAuth } from '@/hooks/useDashboardAuth';
import { inSeason, seasonKind } from '@/lib/reminderSeason';

const MONTHS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];

export default function ProfilePage() {
  const t = useTranslations('dash.profile');
  useDocumentTitle(t('title'));
  const siteLocale = useLocale();
  const { user, loading } = useDashboardAuth();
  const router = useRouter();

  const [name, setName] = useState('');
  const [locale, setLocale] = useState('');
  const [profileMsg, setProfileMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [profileSaving, setProfileSaving] = useState(false);

  const [currentPw, setCurrentPw] = useState('');
  const [newPw, setNewPw] = useState('');
  const [confirmPw, setConfirmPw] = useState('');
  // Only to warn before deleting: a subscription this server cannot cancel (#494).
  const [subscription, setSubscription] = useState<Subscription | null>(null);
  const [pwMsg, setPwMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [pwSaving, setPwSaving] = useState(false);

  const [deleteConfirm, setDeleteConfirm] = useState(false);
  const [deleting, setDeleting] = useState(false);

  // ── Reminder state ──────────────────────────────────────────────────────
  const [reminderEnabled, setReminderEnabled] = useState(true);
  const [reminderInterval, setReminderInterval] = useState(7);
  const [reminderSeasonStart, setReminderSeasonStart] = useState(4);
  const [reminderSeasonEnd, setReminderSeasonEnd] = useState(8);
  const [reminderEmailEnabled, setReminderEmailEnabled] = useState(false);
  const [reminderAllYear, setReminderAllYear] = useState(false);
  const [reminderLoaded, setReminderLoaded] = useState(false);
  const [reminderMsg, setReminderMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [reminderSaving, setReminderSaving] = useState(false);

  // ── Region (for the beekeeping year) ────────────────────────────────────
  const [region, setRegion] = useState<Region | null>(null);
  const [regionCountry, setRegionCountry] = useState('');
  const [regionPostal, setRegionPostal] = useState('');
  const [regionAdjust, setRegionAdjust] = useState(0);
  const [regionMsg, setRegionMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [regionSaving, setRegionSaving] = useState(false);

  // Initialise profile fields once user loads
  if (!loading && user && name === '' && locale === '') {
    setName(user.name);
    // The picker starts on the language the page is in. The account's stored language only says what e-mails
    // are written in, and for somebody who never picked one it still says English.
    setLocale(siteLocale);
  }

  // Load reminder settings once auth resolves
  useEffect(() => {
    if (loading || !user) return;
    getReminderSettings()
      .then((s: ReminderSettings) => {
        setReminderEnabled(s.reminder_enabled);
        setReminderInterval(s.reminder_interval_days);
        // A whole year keeps the default months, for whoever switches "all year" off again.
        const allYear = seasonKind(s.reminder_season_start, s.reminder_season_end) === 'allYear';
        setReminderAllYear(allYear);
        if (!allYear) {
          setReminderSeasonStart(s.reminder_season_start);
          setReminderSeasonEnd(s.reminder_season_end);
        }
        setReminderEmailEnabled(s.reminder_email_enabled);
        setReminderLoaded(true);
      })
      .catch(() => setReminderLoaded(true));
    // A failure here must stay silent: not knowing about a subscription is no reason to spoil
    // the profile page, and the public /delete-account text covers the general case anyway.
    getSubscription().then(setSubscription).catch(() => {});
  }, [loading, user]);

  async function handleProfileSave(e: React.FormEvent) {
    e.preventDefault();
    setProfileMsg(null);
    setProfileSaving(true);
    try {
      await updateMe({ name, locale });
      setProfileMsg({ type: 'ok', text: t('profileSaved') });
      // A new language switches the site, and the beekeeper stays on this page.
      if (locale !== siteLocale) router.replace('/dashboard/profile', { locale });
    } catch (err) {
      setProfileMsg({ type: 'err', text: err instanceof Error ? err.message : t('errorGeneric') });
    } finally {
      setProfileSaving(false);
    }
  }

  async function handlePasswordSave(e: React.FormEvent) {
    e.preventDefault();
    setPwMsg(null);
    if (newPw !== confirmPw) {
      setPwMsg({ type: 'err', text: t('passwordMismatch') });
      return;
    }
    setPwSaving(true);
    try {
      await updateMe({ password: newPw, current_password: currentPw });
      setPwMsg({ type: 'ok', text: t('passwordSaved') });
      setCurrentPw('');
      setNewPw('');
      setConfirmPw('');
    } catch (err) {
      setPwMsg({ type: 'err', text: err instanceof Error ? err.message : t('errorGeneric') });
    } finally {
      setPwSaving(false);
    }
  }

  const seasonStart = reminderAllYear ? 1 : reminderSeasonStart;
  const seasonEnd = reminderAllYear ? 12 : reminderSeasonEnd;
  const thisMonth = new Date().getUTCMonth() + 1; // the server decides by the UTC month

  // Month names are capitalised as list entries; inside a sentence French, Spanish and Polish are not.
  function monthInSentence(m: number) {
    const name = t(`month.${m}`);
    return ['fr', 'es', 'pl'].includes(siteLocale) ? name.toLocaleLowerCase(siteLocale) : name;
  }

  function seasonSummary() {
    const from = monthInSentence(seasonStart);
    const to = monthInSentence(seasonEnd);
    switch (seasonKind(seasonStart, seasonEnd)) {
      case 'allYear': return t('reminderSeasonAllYear');
      case 'one': return t('reminderSeasonOne', { month: from });
      case 'range': return t('reminderSeasonRange', { from, to });
      default: return t('reminderSeasonWraps', { from, to });
    }
  }

  async function handleReminderSave(e: React.FormEvent) {
    e.preventDefault();
    setReminderMsg(null);
    setReminderSaving(true);
    try {
      await updateReminderSettings({
        reminder_enabled: reminderEnabled,
        reminder_interval_days: reminderInterval,
        reminder_season_start: seasonStart,
        reminder_season_end: seasonEnd,
        reminder_email_enabled: reminderEmailEnabled,
      });
      setReminderMsg({ type: 'ok', text: t('reminderSaved') });
    } catch (err) {
      setReminderMsg({ type: 'err', text: err instanceof Error ? err.message : t('errorGeneric') });
    } finally {
      setReminderSaving(false);
    }
  }

  useEffect(() => {
    if (loading || !user) return;
    getRegion()
      .then((r: Region) => {
        setRegion(r);
        setRegionCountry(r.country ?? '');
        setRegionPostal(r.postal_code ?? '');
        setRegionAdjust(r.adjust_days);
      })
      .catch(() => {});
  }, [loading, user]);

  async function handleRegionSave(e: React.FormEvent) {
    e.preventDefault();
    setRegionSaving(true);
    setRegionMsg(null);
    try {
      const saved = await updateRegion({
        country: regionCountry,
        postal_code: regionPostal.trim(),
        adjust_days: regionAdjust,
      });
      setRegion(saved);
      setRegionMsg(saved.located
        ? { type: 'ok', text: t('regionSaved') }
        : { type: 'err', text: t('regionNotLocated') });
    } catch {
      setRegionMsg({ type: 'err', text: t('regionError') });
    } finally {
      setRegionSaving(false);
    }
  }

  async function handleDelete() {
    setDeleting(true);
    try {
      await deleteMe();
      router.replace('/dashboard/login');
    } catch {
      setDeleting(false);
      setDeleteConfirm(false);
    }
  }

  return (
    <DashboardShell>
      <h1 className="dash-page-title">{t('title')}</h1>

      {user && (
        <div className="dash-profile-meta">
          <div className="dash-profile-email">{user.email}</div>
          <div className="dash-profile-badges">
            {user.is_admin && <span className="dash-profile-badge dash-profile-badge-admin">{t('badgeAdmin')}</span>}
            {user.is_supporter && <span className="dash-profile-badge dash-profile-badge-supporter">{t('badgeSupporter')}</span>}
            <span className="dash-profile-since">{t('memberSince')} {formatDay(user.created_at, siteLocale)}</span>
          </div>
        </div>
      )}

      <div className="dash-profile-grid">
        {/* ── Edit profile ─────────────────────────────────────────── */}
        <div className="dash-profile-card">
          <h2 className="dash-section-title">{t('editTitle')}</h2>
          {profileMsg && (
            <div className={profileMsg.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}>
              {profileMsg.text}
            </div>
          )}
          <form onSubmit={handleProfileSave}>
            <div className="dash-form-group">
              <label htmlFor="profile-name">{t('name')}</label>
              <input id="profile-name" autoComplete="name"
                type="text"
                value={name}
                onChange={e => setName(e.target.value)}
                required
                minLength={1}
              />
            </div>
            <div className="dash-form-group">
              <label htmlFor="profile-language">{t('language')}</label>
              <select id="profile-language"
                className="dash-profile-select"
                value={locale}
                onChange={e => setLocale(e.target.value)}
              >
                <option value="en">English</option>
                <option value="de">Deutsch</option>
                <option value="fr">Français</option>
                <option value="es">Español</option>
                <option value="pl">Polski</option>
              </select>
            </div>
            <button className="dash-submit-btn" type="submit" disabled={profileSaving}>
              {profileSaving ? '…' : t('saveProfile')}
            </button>
          </form>
        </div>

        {/* ── Change password ───────────────────────────────────────── */}
        {/* An account made through Apple or Google has no password, so there is nothing to
            change — and asking the server to would only be refused. */}
        {user?.has_password !== false && (
          <div className="dash-profile-card">
            <h2 className="dash-section-title">{t('passwordTitle')}</h2>
            {pwMsg && (
              <div className={pwMsg.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}>
                {pwMsg.text}
              </div>
            )}
            <form onSubmit={handlePasswordSave}>
              <div className="dash-form-group">
                <label htmlFor="profile-current-password">{t('currentPassword')}</label>
                <input id="profile-current-password"
                  type="password"
                  value={currentPw}
                  onChange={e => setCurrentPw(e.target.value)}
                  required
                  autoComplete="current-password"
                />
              </div>
              <div className="dash-form-group">
                <label htmlFor="profile-new-password">{t('newPassword')}</label>
                <input id="profile-new-password"
                  type="password"
                  value={newPw}
                  onChange={e => setNewPw(e.target.value)}
                  required
                  minLength={8}
                  autoComplete="new-password"
                />
              </div>
              <div className="dash-form-group">
                <label htmlFor="profile-confirm-password">{t('confirmPassword')}</label>
                <input id="profile-confirm-password"
                  type="password"
                  value={confirmPw}
                  onChange={e => setConfirmPw(e.target.value)}
                  required
                  minLength={8}
                  autoComplete="new-password"
                />
              </div>
              <button className="dash-submit-btn" type="submit" disabled={pwSaving}>
                {pwSaving ? '…' : t('savePassword')}
              </button>
            </form>
          </div>
        )}
      </div>

      {/* ── Inspection Reminders ─────────────────────────────────────── */}
      {reminderLoaded && (
        <div className="dash-profile-card" style={{ marginTop: 24 }}>
          <h2 className="dash-section-title">
            <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"
                 style={{ display: 'inline', verticalAlign: 'middle', marginRight: 6 }}>
              <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/>
              <path d="M13.73 21a2 2 0 0 1-3.46 0"/>
            </svg>
            {t('reminderTitle')}
          </h2>
          {reminderMsg && (
            <div className={reminderMsg.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}>
              {reminderMsg.text}
            </div>
          )}
          <form onSubmit={handleReminderSave}>
            <div className="dash-form-group" style={{ marginBottom: 12 }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={reminderEnabled}
                  onChange={e => setReminderEnabled(e.target.checked)}
                  style={{ width: 16, height: 16 }}
                />
                {t('reminderEnabled')}
              </label>
            </div>

            <div style={{ opacity: reminderEnabled ? 1 : 0.4, pointerEvents: reminderEnabled ? 'auto' : 'none' }}>
              <div className="dash-form-group">
                <label htmlFor="profile-reminder-interval">{t('reminderInterval')}</label>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <input id="profile-reminder-interval"
                    type="number"
                    min={1}
                    max={365}
                    value={reminderInterval}
                    onChange={e => setReminderInterval(Number(e.target.value))}
                    style={{ width: 80 }}
                    disabled={!reminderEnabled}
                  />
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>{t('reminderIntervalUnit')}</span>
                </div>
              </div>

              <div className="dash-form-group">
                <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={reminderAllYear}
                    onChange={e => setReminderAllYear(e.target.checked)}
                    style={{ width: 16, height: 16 }}
                    disabled={!reminderEnabled}
                  />
                  {t('reminderAllYear')}
                </label>
              </div>

              {!reminderAllYear && (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div className="dash-form-group">
                  <label htmlFor="profile-season-start">{t('reminderSeasonStart')}</label>
                  <select id="profile-season-start"
                    className="dash-profile-select"
                    value={reminderSeasonStart}
                    onChange={e => setReminderSeasonStart(Number(e.target.value))}
                    disabled={!reminderEnabled}
                  >
                    {MONTHS.map(m => (
                      <option key={m} value={m}>{t(`month.${m}`)}</option>
                    ))}
                  </select>
                </div>
                <div className="dash-form-group">
                  <label htmlFor="profile-season-end">{t('reminderSeasonEnd')}</label>
                  <select id="profile-season-end"
                    className="dash-profile-select"
                    value={reminderSeasonEnd}
                    onChange={e => setReminderSeasonEnd(Number(e.target.value))}
                    disabled={!reminderEnabled}
                  >
                    {MONTHS.map(m => (
                      <option key={m} value={m}>{t(`month.${m}`)}</option>
                    ))}
                  </select>
                </div>
              </div>
              )}
              <p style={{ color: 'var(--text-muted)', fontSize: '0.8125rem', marginTop: 4 }}>
                {seasonSummary()}
                {!inSeason(thisMonth, seasonStart, seasonEnd) && (
                  <strong style={{ display: 'block' }}>{t('reminderSeasonNone', { month: monthInSentence(thisMonth) })}</strong>
                )}
              </p>

              <div className="dash-form-group" style={{ marginTop: 12 }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={reminderEmailEnabled}
                    onChange={e => setReminderEmailEnabled(e.target.checked)}
                    style={{ width: 16, height: 16 }}
                    disabled={!reminderEnabled}
                  />
                  {t('reminderEmailEnabled')}
                </label>
                <p style={{ color: 'var(--text-muted)', fontSize: '0.8125rem', marginTop: 4 }}>
                  {t('reminderEmailHint')}
                </p>
              </div>
            </div>

            <button className="dash-submit-btn" type="submit" disabled={reminderSaving} style={{ marginTop: 16 }}>
              {reminderSaving ? '…' : t('reminderSave')}
            </button>
          </form>
        </div>
      )}

      {/* ── Region for the beekeeping year ───────────────────────────── */}
      {region && (
        <div className="dash-profile-card" id="region" style={{ marginTop: 24 }} data-testid="region-card">
          <h2 className="dash-section-title">{t('regionTitle')}</h2>
          <p className="dash-card-meta">{t('regionIntro')}</p>
          {regionMsg && (
            <div className={regionMsg.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}>{regionMsg.text}</div>
          )}
          <form className="dash-region-form" onSubmit={handleRegionSave}>
            <div className="dash-region-row">
              <div className="dash-form-group">
                <label htmlFor="region-country">{t('regionCountry')}</label>
                <select
                  id="region-country"
                  className="dash-region-select"
                  value={regionCountry}
                  onChange={e => setRegionCountry(e.target.value)}
                >
                  <option value="">{t('regionCountryNone')}</option>
                  {countriesByName(siteLocale)
                    .map(c => <option key={c.code} value={c.code}>{c.name}</option>)}
                </select>
              </div>
              <div className="dash-form-group">
                <label htmlFor="region-postal">{t('regionPostal')}</label>
                <input
                  id="region-postal"
                  type="text"
                  autoComplete="postal-code"
                  maxLength={20}
                  value={regionPostal}
                  onChange={e => setRegionPostal(e.target.value)}
                />
              </div>
            </div>
            <div className="dash-form-group">
              <label htmlFor="region-adjust">{t('regionAdjust')}</label>
              <input
                id="region-adjust"
                type="number"
                min={-28}
                max={28}
                value={regionAdjust}
                onChange={e => setRegionAdjust(Math.max(-28, Math.min(28, Number(e.target.value) || 0)))}
              />
              <small className="dash-card-meta">{t('regionAdjustHint')}</small>
            </div>
            <button className="dash-submit-btn" type="submit" disabled={regionSaving}>
              {regionSaving ? '…' : t('regionSave')}
            </button>
          </form>
        </div>
      )}

      {/* ── Guided tours ───────────────────────────────────────────────
          Here, and not at the top: somebody opens Settings to change something, and finds the
          tours on the way past. The apps put them in the same place, between the region and the
          danger zone. */}
      <TourList />

      {/* ── Danger zone ─────────────────────────────────────────────── */}
      <div className="dash-profile-danger">
        <h2 className="dash-section-title">{t('dangerTitle')}</h2>
        <p className="dash-profile-danger-desc">{t('dangerDesc')}</p>
        {/* Named, not listed. A page that recites all three places somebody *might* have bought
            is a page nobody reads; this one knows which it was and says only that (#494). */}
        {subscription && grantsAccess(subscription) && (
          <p className="dash-profile-danger-warning" data-testid="delete-subscription-warning">
            {t(subscription.source === 'apple' ? 'deleteSubApple'
              : subscription.source === 'google' ? 'deleteSubGoogle'
              : subscription.source === 'manual' ? 'deleteSubManual'
              : 'deleteSubWeb')}
          </p>
        )}
        <InvoiceDeleteWarning />
        {!deleteConfirm ? (
          <button className="dash-admin-btn dash-admin-btn-danger" onClick={() => setDeleteConfirm(true)}>
            {t('deleteAccount')}
          </button>
        ) : (
          <div className="dash-profile-danger-confirm">
            <p className="dash-profile-danger-warning">{t('deleteConfirm')}</p>
            <div className="dash-profile-danger-actions">
              <button className="dash-admin-btn dash-admin-btn-danger" onClick={handleDelete} disabled={deleting}>
                {deleting ? '…' : t('deleteConfirmBtn')}
              </button>
              <button className="dash-admin-btn" onClick={() => setDeleteConfirm(false)} disabled={deleting}>
                {t('deleteCancel')}
              </button>
            </div>
          </div>
        )}
      </div>
    </DashboardShell>
  );
}
