import type { Metadata } from 'next';
import { NextIntlClientProvider } from 'next-intl';
import { getMessages, getTranslations } from 'next-intl/server';
import { notFound } from 'next/navigation';
import Script from 'next/script';
import { routing } from '@/i18n/routing';
import { isStaging, tabIcon } from '@/lib/appEnv';
import Nav from '@/components/Nav';
import SiteFrame from '@/components/SiteFrame';
import AosInit from '@/components/AosInit';
import { TourProvider } from '@/components/GuidedTour';
import 'aos/dist/aos.css';
import '@/web/fonts.css';
import '@/web/icons.css';
import '@/web/style.css';
import '@/web/landing.css';
import '@/web/help.css';
import '@/web/staging.css';

// A single static title left every locale with the English one in the browser tab,
// in search results and in link previews.
export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: 'meta' });
  return {
    title: t('siteTitle'),
    description: t('siteDescription'),
    icons: { icon: { url: tabIcon(), type: 'image/svg+xml' } },
  };
}

export function generateStaticParams() {
  return routing.locales.map(locale => ({ locale }));
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!routing.locales.includes(locale as (typeof routing.locales)[number])) {
    notFound();
  }
  const messages = await getMessages();

  return (
    <html lang={locale} data-env={isStaging() ? 'staging' : undefined}>
      <body>
        {isStaging() && <div className="env-ribbon">STAGING</div>}
        <NextIntlClientProvider messages={messages}>
          {/*
            The tour provider sits above the nav and the footer, not inside the dashboard, so a
            tour can walk from the apiary list to an apiary to a colony — and out to the public
            hornet tracker, whose traps are the subject of one of them (#449).
          */}
          <TourProvider>
            <Nav locale={locale} />
            <SiteFrame>{children}</SiteFrame>
          </TourProvider>
        </NextIntlClientProvider>
        <AosInit />
        {process.env.NEXT_PUBLIC_UMAMI_WEBSITE_ID && (
          <Script
            src="https://cloud.umami.is/script.js"
            data-website-id={process.env.NEXT_PUBLIC_UMAMI_WEBSITE_ID}
            strategy="afterInteractive"
          />
        )}
      </body>
    </html>
  );
}
