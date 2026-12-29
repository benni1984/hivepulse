'use client';
import { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { Link } from '@/i18n/navigation';
import { usePathname } from 'next/navigation';
import { getInvoicingStatus, logout, type User } from '@/lib/api';

function initials(name: string) {
  return name.split(' ').map(w => w[0]).slice(0, 2).join('').toUpperCase();
}

const I = {
  home:   <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>,
  stats:  <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>,
  info:   <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>,
  mail:   <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m2 7 10 6 10-6"/></svg>,
  users:  <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>,
  cal:    <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>,
  qr:     <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></svg>,
  fields: <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>,
  user:   <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>,
  shield: <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>,
  map:    <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6"/><line x1="8" y1="2" x2="8" y2="18"/><line x1="16" y1="6" x2="16" y2="22"/></svg>,
  heart:  <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.29 1.51 4.04 3 5.5l7 7z"/></svg>,
  hornet: <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M12 2l8.66 5v10L12 22l-8.66-5V7z"/><circle cx="12" cy="12" r="3"/></svg>,
  news:   <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M4 4h13a2 2 0 0 1 2 2v14H6a2 2 0 0 1-2-2z"/><path d="M19 8h1a1 1 0 0 1 1 1v9a2 2 0 0 1-2 2"/><line x1="8" y1="9" x2="15" y2="9"/><line x1="8" y1="13" x2="15" y2="13"/></svg>,
  help:   <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>,
  health: <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>,
};


/**
 * The left-hand menu of a signed-in person. One component, two homes: DashboardShell draws it
 * beside the dashboard pages, SiteFrame draws it beside the public ones (map, hornets, news,
 * community, help ...) so the menu is never further away than the page you are on.
 */
export default function AppSidebar({ user, onLoggedOut }: { user: User; onLoggedOut: () => void }) {
  const pathname = usePathname();
  const t = useTranslations('dash');
  const tn = useTranslations('nav');
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  // Invoicing is behind a switch on the server; the menu entry only exists where it is on.
  const [invoicing, setInvoicing] = useState(false);
  useEffect(() => {
    getInvoicingStatus().then(setInvoicing);
  }, [user]);

  // Public pages (/map, /hornets ...) are matched on the path without its locale prefix and on a
  // whole segment, because '/map' is also a substring of '/dashboard/admin/map' and '/hornets/map'.
  const publicPath = (pathname ?? '').replace(/^\/(en|de|fr|es|pl)(?=\/|$)/, '') || '/';

  const isActive = (href: string) => {
    if (!pathname) return false;
    if (!href.startsWith('/dashboard')) {
      return publicPath === href || publicPath.startsWith(`${href}/`);
    }
    // '/dashboard' and '/dashboard/admin' are both index pages whose path is
    // itself a prefix of several sibling nav items (e.g. '/dashboard/admin'
    // is a substring of '/dashboard/admin/users', '/admin/map', ...) -- a
    // plain substring check would light up more than one nav link at once.
    // Require an exact (suffix) match for these; every other href here is a
    // leaf page with no sibling that prefixes it, so substring matching is
    // still correct (and desired) for those, e.g. keeping "QR Batches"
    // highlighted while on a QR batch detail sub-page.
    if (href === '/dashboard' || href === '/dashboard/admin') {
      return new RegExp(`${href}$`).test(pathname);
    }
    // The e-invoicing guide lives under /dashboard/invoices/, so "Invoices" must not light up with it.
    if (href === '/dashboard/invoices') {
      return pathname.includes(href) && !pathname.endsWith('/dashboard/invoices/guide');
    }
    return pathname.includes(href);
  };

  const closeMobileNav = () => setMobileNavOpen(false);

  const nav = (href: string, icon: React.ReactNode, label: string) => (
    <Link key={href} href={href} className={`dash-nav-link${isActive(href) ? ' active' : ''}`} onClick={closeMobileNav}>
      {icon}{label}
    </Link>
  );

  return (
    <aside className={`dash-sidebar${mobileNavOpen ? ' mobile-open' : ''}`}>

      <Link href="/" className="dash-logo">
        <div className="dash-logo-name">Hive<strong>Pulse</strong></div>
        <div className="dash-logo-tagline">Hive Inspection Platform</div>
      </Link>

      <button
        className="dash-mobile-toggle"
        aria-label={mobileNavOpen ? t('nav.closeMenu') : t('nav.openMenu')}
        aria-expanded={mobileNavOpen}
        onClick={() => setMobileNavOpen(o => !o)}
      >
        {mobileNavOpen ? (
          <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        ) : (
          <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
        )}
        <span className="dash-mobile-toggle-label">{mobileNavOpen ? t('nav.closeMenu') : t('nav.openMenu')}</span>
      </button>

      <div className="dash-user">
        <div className="dash-user-avatar">{initials(user.name)}</div>
        <div className="dash-user-info">
          <div className="dash-user-name">{user.name}</div>
          <div className="dash-user-email">{user.email}</div>
        </div>
      </div>

      <nav className="dash-nav">
        <div className="dash-nav-section">{t('nav.sectionBeekeeping')}</div>
        {nav('/dashboard',                I.home,   t('nav.apiaries'))}
        {nav('/dashboard/stats',           I.stats,  t('nav.stats'))}
        {nav('/dashboard/calendar',        I.cal,    t('nav.calendar'))}
        {nav('/dashboard/qr-batches',      I.qr,     t('nav.qrBatches'))}
        {nav('/dashboard/field-definitions', I.fields, t('nav.customFields'))}
        {invoicing && nav('/dashboard/invoices', I.fields, t('nav.invoices'))}
        {invoicing && nav('/dashboard/invoices/guide', I.info, t('nav.einvoice'))}

        {/* The public half of the site used to be reachable only from the top bar, and the moment
            somebody opened it the menu was gone. These are the same pages, now one click from
            wherever you are. */}
        <div className="dash-nav-section">{t('nav.sectionCommunity')}</div>
        {nav('/map',                       I.map,    tn('map'))}
        {nav('/hornets',                   I.hornet, tn('hornets'))}
        {nav('/news',                      I.news,   tn('news'))}
        {(user.is_supporter || user.is_admin) && nav('/dashboard/members', I.users, t('nav.members'))}

        <div className="dash-nav-section">{t('nav.sectionAccount')}</div>
        {nav('/dashboard/profile',         I.user,   t('nav.profile'))}
        {/* Not hidden from anybody. The members link above is only shown to supporters,
            but the page that explains *why* has to be reachable by the people who are
            not one yet — that is the whole audience for it (#479). */}
        {nav('/dashboard/subscription',    I.heart,  t('nav.subscription'))}
        {nav('/release-notes',             I.fields, t('nav.releaseNotes'))}
        {nav('/help',                      I.help,   tn('help'))}
        {/* The dashboard's half of the Settings entry both apps now carry. A plain anchor
            rather than nav(), because a mailto: is not a route. */}
        <a
          className="dash-nav-link"
          href={`mailto:hivepulse@multihead.de?subject=${encodeURIComponent(t('nav.feedbackSubject'))}`}
          onClick={closeMobileNav}
          data-testid="nav-feedback"
        >
          {I.mail}{t('nav.feedback')}
        </a>
        {user.is_admin && (
          <>
            <div className="dash-nav-section">{t('admin.nav.section')}</div>
            {nav('/dashboard/admin',        I.shield, t('admin.nav.stats'))}
            {nav('/dashboard/admin/users',  I.users,  t('admin.nav.users'))}
            {nav('/dashboard/admin/map',    I.map,    t('admin.nav.map'))}
            {nav('/dashboard/admin/health', I.health, t('admin.nav.health'))}
            {nav('/dashboard/admin/year-proposals', I.cal, t('admin.nav.yearProposals'))}
            {nav('/dashboard/admin/hornets', I.hornet, t('admin.nav.hornetPhotos'))}
            {nav('/dashboard/admin/news',   I.mail,   t('admin.nav.news'))}
          </>
        )}
      </nav>

      <button className="dash-logout" onClick={() => { closeMobileNav(); logout().finally(onLoggedOut); }}>{t('nav.logout')}</button>
    </aside>
  );
}
