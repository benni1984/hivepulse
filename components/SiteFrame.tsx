'use client';
import { useEffect, useState } from 'react';
import { usePathname, useRouter } from '@/i18n/navigation';
import AppSidebar from '@/components/AppSidebar';
import Footer from '@/components/Footer';
import { getMe, clearTokens, UnauthorizedError, type User } from '@/lib/api';
import { useStored } from '@/hooks/useStored';

/**
 * Puts the signed-in person's menu beside every public page (map, hornets, news, help ...),
 * so it is not something that exists only inside /dashboard. Signed out, the page is drawn
 * exactly as before. The landing page keeps its full-width hero, and /dashboard draws its own
 * shell (DashboardShell), so neither gets a second menu.
 *
 * The children sit at the same place in the tree whether or not the menu is there, so signing
 * in or out does not remount the page.
 */
export default function SiteFrame({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);

  const ownShell = pathname === '/' || pathname.startsWith('/dashboard');
  const signedIn = useStored(() => !!localStorage.getItem('access_token'), false);
  // Signed out: forget who it was, so the next sign-in is asked for again.
  if (!signedIn && user) setUser(null);

  useEffect(() => {
    if (ownShell || !signedIn) return;
    if (user) return;
    let cancelled = false;
    getMe()
      .then(u => { if (!cancelled) setUser(u); })
      .catch(e => {
        // Only a session that has really ended signs anybody out. A slow server just means
        // no menu on this page — the page itself is public and works without it.
        if (e instanceof UnauthorizedError) clearTokens();
      });
    return () => { cancelled = true; };
  }, [pathname, ownShell, signedIn, user]);

  const framed = !ownShell && user !== null;

  return (
    <div className={framed ? 'site-frame' : undefined}>
      {framed && <AppSidebar user={user} onLoggedOut={() => { setUser(null); router.replace('/'); }} />}
      <div className={framed ? 'site-frame-main' : undefined}>
        {children}
        <Footer />
      </div>
    </div>
  );
}
