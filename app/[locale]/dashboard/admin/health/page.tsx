'use client';
import { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import DashboardShell from '@/components/DashboardShell';
import { useDashboardReady } from '@/hooks/useDashboardAuth';
import {
  adminGetHealthSummary, adminGetInactiveUsers, adminGetNoVarroaApiaries, adminGetZeroInspectionHives,
  adminSelfTestError, adminSelfTestPush, adminGetConfigurationHealth,
  type HealthSummary, type InactiveUser, type NoVarroaApiary, type ZeroInspectionHive, type Paginated,
  type CrashReportSelfTest, type ConfigurationHealth, type PushSelfTest,
} from '@/lib/api';
import { paddleKeyNotice, webCheckoutNotice } from '@/lib/adminHealthNotices';
import { webCheckoutKey } from '@/lib/revenuecatWeb';
import { useLoad } from '@/hooks/useLoad';

type Section = 'inactive' | 'zeroHives' | 'noVarroa';

export default function AdminHealthPage() {
  const t = useTranslations('dash');
  useDocumentTitle(t('admin.health.title'));
  const ready = useDashboardReady();
  const [summary, setSummary] = useState<HealthSummary | null>(null);
  const [section, setSection] = useState<Section | null>(null);
  const [inactiveData, setInactiveData] = useState<Paginated<InactiveUser> | null>(null);
  const [inactivePage, setInactivePage] = useState(1);
  const [noVarroaData, setNoVarroaData] = useState<NoVarroaApiary[]>([]);
  const [zeroHivesData, setZeroHivesData] = useState<ZeroInspectionHive[]>([]);

  const loading = useLoad(ready ? 'summary' : null, adminGetHealthSummary, setSummary);

  // Each card has its own list, so one hook per list; only the open one has a key.
  const open = ready ? section : null;
  const inactiveLoading = useLoad(
    open === 'inactive' ? `inactive:${inactivePage}` : null,
    () => adminGetInactiveUsers({ page: inactivePage, per_page: 20 }),
    setInactiveData,
  );
  const noVarroaLoading = useLoad(open === 'noVarroa' ? 'noVarroa' : null, adminGetNoVarroaApiaries, setNoVarroaData);
  const zeroLoading = useLoad(open === 'zeroHives' ? 'zeroHives' : null, adminGetZeroInspectionHives, setZeroHivesData);
  const drillLoading =
    (section === 'inactive' && inactiveLoading) ||
    (section === 'noVarroa' && noVarroaLoading) ||
    (section === 'zeroHives' && zeroLoading);

  return (
    <DashboardShell adminOnly>
      <h1 className="dash-page-title">{t('admin.health.title')}</h1>

      {loading && <div className="spinner" />}

      {!loading && summary && (
        <div className="dash-admin-health-cards">
          <HealthCard
            label={t('admin.health.inactiveUsers')}
            desc={t('admin.health.inactiveDesc')}
            count={summary.inactive_users}
            active={section === 'inactive'}
            onClick={() => setSection(section === 'inactive' ? null : 'inactive')}
          />
          <HealthCard
            label={t('admin.health.zeroHives')}
            desc={t('admin.health.zeroDesc')}
            count={summary.zero_inspection_hives}
            active={section === 'zeroHives'}
            onClick={() => setSection(section === 'zeroHives' ? null : 'zeroHives')}
          />
          <HealthCard
            label={t('admin.health.noVarroa')}
            desc={t('admin.health.noVarroaDesc')}
            count={summary.no_varroa_inspections}
            active={section === 'noVarroa'}
            onClick={() => setSection(section === 'noVarroa' ? null : 'noVarroa')}
          />
        </div>
      )}

      {drillLoading && <div className="spinner" style={{ marginTop: '1.5rem' }} />}

      {!drillLoading && section === 'inactive' && inactiveData && (
        <>
          <div className="dash-admin-table-wrap" style={{ marginTop: '1.5rem' }}>
            <table className="dash-admin-table">
              <thead><tr>
                <th>{t('admin.health.email')}</th>
                <th>{t('admin.health.joined')}</th>
                <th>{t('admin.health.apiaries')}</th>
              </tr></thead>
              <tbody>
                {inactiveData.items.length === 0
                  ? <tr><td colSpan={3} className="dash-empty">{t('admin.health.noData')}</td></tr>
                  : inactiveData.items.map(u => (
                    <tr key={u.id}>
                      <td>{u.email}</td>
                      <td>{u.created_at.slice(0, 10)}</td>
                      <td>{u.apiary_count}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
          <div className="dash-admin-pagination">
            <button className="dash-admin-btn" disabled={inactivePage <= 1} onClick={() => setInactivePage(p => p - 1)}>←</button>
            <span>{inactivePage} / {inactiveData.pages}</span>
            <button className="dash-admin-btn" disabled={inactivePage >= inactiveData.pages} onClick={() => setInactivePage(p => p + 1)}>→</button>
          </div>
        </>
      )}

      {!drillLoading && section === 'noVarroa' && (
        <div className="dash-admin-table-wrap" style={{ marginTop: '1.5rem' }}>
          <table className="dash-admin-table">
            <thead><tr>
              <th>{t('admin.health.apiary')}</th>
              <th>{t('admin.health.email')}</th>
              <th>{t('admin.health.missing')}</th>
            </tr></thead>
            <tbody>
              {noVarroaData.length === 0
                ? <tr><td colSpan={3} className="dash-empty">{t('admin.health.noData')}</td></tr>
                : noVarroaData.map(a => (
                  <tr key={a.apiary_id}>
                    <td>{a.apiary_name}</td>
                    <td>{a.owner_email}</td>
                    <td>{a.missing_varroa_count}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {!drillLoading && section === 'zeroHives' && (
        <div className="dash-admin-table-wrap" style={{ marginTop: '1.5rem' }}>
          <table className="dash-admin-table">
            <thead><tr>
              <th>{t('admin.health.hive')}</th>
              <th>{t('admin.health.apiary')}</th>
              <th>{t('admin.health.email')}</th>
              <th>{t('admin.health.joined')}</th>
            </tr></thead>
            <tbody>
              {zeroHivesData.length === 0
                ? <tr><td colSpan={4} className="dash-empty">{t('admin.health.noData')}</td></tr>
                : zeroHivesData.map(h => (
                  <tr key={h.id}>
                    <td>{h.name}</td>
                    <td>{h.apiary_name}</td>
                    <td>{h.owner_email}</td>
                    <td>{h.initialized_at.slice(0, 10)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      <ConfigurationWarnings />
      <PushDeliverySelfTest />
      <CrashReportingSelfTest />
    </DashboardShell>
  );
}

/** A variable that never reached the server is invisible everywhere else. */
function ConfigurationWarnings() {
  const t = useTranslations('dash');
  const ready = useDashboardReady();
  const [config, setConfig] = useState<ConfigurationHealth | null>(null);

  useEffect(() => {
    if (!ready) return;
    adminGetConfigurationHealth().then(setConfig).catch(() => {});
  }, [ready]);

  if (!config) return null;

  const notices: string[] = [];
  if (config.signing_key_is_the_public_default) notices.push(t('admin.health.defaultSigningKey'));
  // Push fails quietly without credentials, so its absence has to be said out loud.
  if (!config.push_android_configured) notices.push(t('admin.health.pushAndroidMissing'));
  if (!config.push_ios_configured) notices.push(t('admin.health.pushIosMissing'));
  // The Paddle key is the quietest failure this system has: RevenueCat loses Paddle, purchases
  // stop, and nothing on this server turns red (#528). The daily cron warns as well, because a
  // page only warns somebody who opens it.
  const paddle = paddleKeyNotice(config);
  if (paddle) notices.push(t(paddle.key, paddle.values));
  // The server knows whether it was told to sell; only the browser knows whether this build
  // carries the SDK key. Neither half can see the gap alone, and a visitor is shown the same
  // sentence either way — so the pair is checked here, where both are in reach.
  const webCheckout = webCheckoutNotice(config, webCheckoutKey() !== '');
  if (webCheckout) notices.push(t(webCheckout.key));

  if (notices.length === 0) return null;

  return (
    <>
      {notices.map((notice, i) => (
        <p key={i} className="dash-admin-config-warning">{notice}</p>
      ))}
    </>
  );
}

/** A refused push only shows up in the server log, so it can be tried out here. */
function PushDeliverySelfTest() {
  const t = useTranslations('dash');
  const [state, setState] = useState<'idle' | 'sending' | 'done' | 'failed'>('idle');
  const [result, setResult] = useState<PushSelfTest | null>(null);

  const run = () => {
    setState('sending');
    adminSelfTestPush()
      .then(data => { setResult(data); setState('done'); })
      .catch(() => setState('failed'));
  };

  return (
    <section className="dash-admin-selftest">
      <h2 className="dash-section-title">{t('admin.health.pushTitle')}</h2>
      <p className="dash-admin-selftest-desc">{t('admin.health.pushDesc')}</p>
      <button className="btn-outline" onClick={run} disabled={state === 'sending'}>
        {state === 'sending' ? t('admin.health.pushSending') : t('admin.health.pushButton')}
      </button>

      {state === 'done' && result && (
        <>
          <p className="dash-admin-selftest-result">Android: {t(`admin.health.pushResult.${result.android}`)}</p>
          <p className="dash-admin-selftest-result">iPhone: {t(`admin.health.pushResult.${result.ios}`)}</p>
        </>
      )}
      {state === 'failed' && (
        <p className="dash-admin-selftest-result error">{t('admin.health.pushTestFailed')}</p>
      )}
    </section>
  );
}

/** Crash reporting is the one thing nobody notices is broken until it is needed. */
function CrashReportingSelfTest() {
  const t = useTranslations('dash');
  const [state, setState] = useState<'idle' | 'sending' | 'done' | 'failed'>('idle');
  const [result, setResult] = useState<CrashReportSelfTest | null>(null);

  const run = () => {
    setState('sending');
    adminSelfTestError()
      .then(data => { setResult(data); setState('done'); })
      .catch(() => setState('failed'));
  };

  return (
    <section className="dash-admin-selftest">
      <h2 className="dash-section-title">{t('admin.health.crashTitle')}</h2>
      <p className="dash-admin-selftest-desc">{t('admin.health.crashDesc')}</p>
      <button className="btn-outline" onClick={run} disabled={state === 'sending'}>
        {state === 'sending' ? t('admin.health.crashSending') : t('admin.health.crashButton')}
      </button>

      {state === 'done' && result && (
        <>
          <p className="dash-admin-selftest-result">
            {result.reporting_enabled && result.event_id
              ? t('admin.health.crashSent', { id: result.event_id, environment: result.environment })
              : t('admin.health.crashOff')}
          </p>
          {!result.reporting_enabled && result.diagnosis && (
            <p className="dash-admin-selftest-result muted">
              {t('admin.health.crashDiagnosis', {
                settingsChars: result.diagnosis.dsn_characters_in_settings,
                envChars: result.diagnosis.dsn_characters_in_process_env,
              })}
            </p>
          )}
        </>
      )}
      {state === 'failed' && (
        <p className="dash-admin-selftest-result error">{t('admin.health.crashFailed')}</p>
      )}
    </section>
  );
}

function HealthCard({ label, desc, count, active, onClick }: {
  label: string; desc: string; count: number; active: boolean; onClick: () => void;
}) {
  return (
    <button
      className={`dash-admin-health-card${active ? ' active' : ''}`}
      onClick={onClick}
    >
      <div className="dash-admin-health-count">{count.toLocaleString()}</div>
      <div className="dash-admin-health-label">{label}</div>
      <div className="dash-admin-health-desc">{desc}</div>
    </button>
  );
}
