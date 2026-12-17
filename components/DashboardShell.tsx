'use client';
import { useTranslations } from 'next-intl';
import { Link, useRouter } from '@/i18n/navigation';
import AppSidebar from '@/components/AppSidebar';
import { useDashboardAuth } from '@/hooks/useDashboardAuth';

export default function DashboardShell({ children, adminOnly = false, memberOnly = false }: { children: React.ReactNode; adminOnly?: boolean; memberOnly?: boolean }) {
  const { user, loading, failed } = useDashboardAuth();
  const router = useRouter();
  const t = useTranslations('dash');

  // The account could not be loaded, and the reason was *not* that the session ended — so the
  // tokens are still there and reloading is likely to work. Saying so beats a spinner that never
  // stops, and beats the login page we used to show for a server hiccup (#522).
  if (failed) {
    return (
      <div className="dash-overlay" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <div className="dash-profile-card" style={{ maxWidth: '420px', textAlign: 'center' }}>
          <p>{t('loadFailed')}</p>
          <button className="btn-primary" onClick={() => window.location.reload()}>{t('retry')}</button>
        </div>
      </div>
    );
  }

  if (loading || !user) {
    return (
      <div className="dash-overlay" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <div className="spinner" />
      </div>
    );
  }

  if (adminOnly && !user.is_admin) { router.replace('/dashboard'); return null; }
  if (memberOnly && !user.is_supporter && !user.is_admin) { router.replace('/dashboard'); return null; }

  return (
    <div className="dash-overlay">
      <div className="dash-shell">
        <AppSidebar user={user} onLoggedOut={() => router.replace('/dashboard/login')} />
        <main className="dash-main"><div className="dash-main-inner">{children}</div></main>
      </div>
    </div>
  );
}
