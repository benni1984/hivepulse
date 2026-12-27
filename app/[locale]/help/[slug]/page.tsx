import { notFound } from 'next/navigation';
import type { Metadata } from 'next';
import { Link } from '@/i18n/navigation';
import { getTranslations } from 'next-intl/server';
import { getTopicBySlug, HELP_TOPICS } from '@/lib/helpTopics';
import HelpScreenshot from '@/components/HelpScreenshot';

// ── Content imports (English) ───────────────────────────────────
import GettingStartedEn from './content/getting-started';
import AviariesEn from './content/apiaries';
import HivesEn from './content/hives';
import QrCodesEn from './content/qr-codes';
import CustomFieldsEn from './content/custom-fields';
import InspectionsEn from './content/inspections';
import DataExportEn from './content/data-export';
import InvoicingEn from './content/invoicing';
import HiveStatsEn from './content/hive-stats';
import CommunityStatsEn from './content/community-stats';
import HornetTrackerEn from './content/hornet-tracker';
import HornetTrapsEn from './content/hornet-traps';
import RemindersEn from './content/reminders';
import AccountEn from './content/account';
import SubscriptionEn from './content/subscription';
import SharingEn from './content/sharing';
import MovingHivesEn from './content/moving-hives';
import HomeAndTreatmentsEn from './content/home-and-treatments';
import BeekeepingYearEn from './content/beekeeping-year';

// ── Content imports (German) ────────────────────────────────────
import GettingStartedDe from './content/getting-started.de';
import AviariesDe from './content/apiaries.de';
import HivesDe from './content/hives.de';
import QrCodesDe from './content/qr-codes.de';
import CustomFieldsDe from './content/custom-fields.de';
import InspectionsDe from './content/inspections.de';
import DataExportDe from './content/data-export.de';
import InvoicingDe from './content/invoicing.de';
import HiveStatsDe from './content/hive-stats.de';
import CommunityStatsDe from './content/community-stats.de';
import HornetTrackerDe from './content/hornet-tracker.de';
import HornetTrapsDe from './content/hornet-traps.de';
import RemindersDe from './content/reminders.de';
import AccountDe from './content/account.de';
import SubscriptionDe from './content/subscription.de';
import SharingDe from './content/sharing.de';
import MovingHivesDe from './content/moving-hives.de';
import HomeAndTreatmentsDe from './content/home-and-treatments.de';
import BeekeepingYearDe from './content/beekeeping-year.de';

// ── Content imports (French) ────────────────────────────────────
import GettingStartedFr from './content/getting-started.fr';
import AviariesFr from './content/apiaries.fr';
import HivesFr from './content/hives.fr';
import QrCodesFr from './content/qr-codes.fr';
import CustomFieldsFr from './content/custom-fields.fr';
import InspectionsFr from './content/inspections.fr';
import DataExportFr from './content/data-export.fr';
import InvoicingFr from './content/invoicing.fr';
import HiveStatsFr from './content/hive-stats.fr';
import CommunityStatsFr from './content/community-stats.fr';
import HornetTrackerFr from './content/hornet-tracker.fr';
import HornetTrapsFr from './content/hornet-traps.fr';
import RemindersFr from './content/reminders.fr';
import AccountFr from './content/account.fr';
import SubscriptionFr from './content/subscription.fr';
import SharingFr from './content/sharing.fr';
import MovingHivesFr from './content/moving-hives.fr';
import HomeAndTreatmentsFr from './content/home-and-treatments.fr';
import BeekeepingYearFr from './content/beekeeping-year.fr';

// ── Content imports (Spanish) ───────────────────────────────────
import GettingStartedEs from './content/getting-started.es';
import AviariesEs from './content/apiaries.es';
import HivesEs from './content/hives.es';
import QrCodesEs from './content/qr-codes.es';
import CustomFieldsEs from './content/custom-fields.es';
import InspectionsEs from './content/inspections.es';
import DataExportEs from './content/data-export.es';
import InvoicingEs from './content/invoicing.es';
import HiveStatsEs from './content/hive-stats.es';
import CommunityStatsEs from './content/community-stats.es';
import HornetTrackerEs from './content/hornet-tracker.es';
import HornetTrapsEs from './content/hornet-traps.es';
import RemindersEs from './content/reminders.es';
import AccountEs from './content/account.es';
import SubscriptionEs from './content/subscription.es';
import SharingEs from './content/sharing.es';
import MovingHivesEs from './content/moving-hives.es';
import HomeAndTreatmentsEs from './content/home-and-treatments.es';
import BeekeepingYearEs from './content/beekeeping-year.es';
import GettingStartedPl from './content/getting-started.pl';
import AviariesPl from './content/apiaries.pl';
import HivesPl from './content/hives.pl';
import QrCodesPl from './content/qr-codes.pl';
import CustomFieldsPl from './content/custom-fields.pl';
import InspectionsPl from './content/inspections.pl';
import DataExportPl from './content/data-export.pl';
import InvoicingPl from './content/invoicing.pl';
import HiveStatsPl from './content/hive-stats.pl';
import CommunityStatsPl from './content/community-stats.pl';
import HornetTrackerPl from './content/hornet-tracker.pl';
import HornetTrapsPl from './content/hornet-traps.pl';
import RemindersPl from './content/reminders.pl';
import AccountPl from './content/account.pl';
import SubscriptionPl from './content/subscription.pl';
import SharingPl from './content/sharing.pl';
import MovingHivesPl from './content/moving-hives.pl';
import HomeAndTreatmentsPl from './content/home-and-treatments.pl';
import BeekeepingYearPl from './content/beekeeping-year.pl';

type ContentComponent = React.ComponentType<{ Screenshot: typeof HelpScreenshot }>;
type SlugMap = Record<string, ContentComponent>;

const CONTENT: Record<string, SlugMap> = {
  en: {
    'getting-started': GettingStartedEn, 'apiaries': AviariesEn, 'hives': HivesEn,
    'qr-codes': QrCodesEn, 'custom-fields': CustomFieldsEn, 'inspections': InspectionsEn,
    'data-export': DataExportEn, 'invoicing': InvoicingEn, 'hive-stats': HiveStatsEn, 'community-stats': CommunityStatsEn,
    'hornet-tracker': HornetTrackerEn, 'hornet-traps': HornetTrapsEn,
    'reminders': RemindersEn, 'account': AccountEn,
    'subscription': SubscriptionEn,
    'sharing': SharingEn, 'moving-hives': MovingHivesEn, 'home-and-treatments': HomeAndTreatmentsEn, 'beekeeping-year': BeekeepingYearEn,
  },
  de: {
    'getting-started': GettingStartedDe, 'apiaries': AviariesDe, 'hives': HivesDe,
    'qr-codes': QrCodesDe, 'custom-fields': CustomFieldsDe, 'inspections': InspectionsDe,
    'data-export': DataExportDe, 'invoicing': InvoicingDe, 'hive-stats': HiveStatsDe, 'community-stats': CommunityStatsDe,
    'hornet-tracker': HornetTrackerDe, 'hornet-traps': HornetTrapsDe,
    'reminders': RemindersDe, 'account': AccountDe,
    'subscription': SubscriptionDe,
    'sharing': SharingDe, 'moving-hives': MovingHivesDe, 'home-and-treatments': HomeAndTreatmentsDe, 'beekeeping-year': BeekeepingYearDe,
  },
  fr: {
    'getting-started': GettingStartedFr, 'apiaries': AviariesFr, 'hives': HivesFr,
    'qr-codes': QrCodesFr, 'custom-fields': CustomFieldsFr, 'inspections': InspectionsFr,
    'data-export': DataExportFr, 'invoicing': InvoicingFr, 'hive-stats': HiveStatsFr, 'community-stats': CommunityStatsFr,
    'hornet-tracker': HornetTrackerFr, 'hornet-traps': HornetTrapsFr,
    'reminders': RemindersFr, 'account': AccountFr,
    'subscription': SubscriptionFr,
    'sharing': SharingFr, 'moving-hives': MovingHivesFr, 'home-and-treatments': HomeAndTreatmentsFr, 'beekeeping-year': BeekeepingYearFr,
  },
  es: {
    'getting-started': GettingStartedEs, 'apiaries': AviariesEs, 'hives': HivesEs,
    'qr-codes': QrCodesEs, 'custom-fields': CustomFieldsEs, 'inspections': InspectionsEs,
    'data-export': DataExportEs, 'invoicing': InvoicingEs, 'hive-stats': HiveStatsEs, 'community-stats': CommunityStatsEs,
    'hornet-tracker': HornetTrackerEs, 'hornet-traps': HornetTrapsEs,
    'reminders': RemindersEs, 'account': AccountEs,
    'subscription': SubscriptionEs,
    'sharing': SharingEs, 'moving-hives': MovingHivesEs, 'home-and-treatments': HomeAndTreatmentsEs, 'beekeeping-year': BeekeepingYearEs,
  },
  pl: {
    'getting-started': GettingStartedPl, 'apiaries': AviariesPl, 'hives': HivesPl,
    'qr-codes': QrCodesPl, 'custom-fields': CustomFieldsPl, 'inspections': InspectionsPl,
    'data-export': DataExportPl, 'invoicing': InvoicingPl, 'hive-stats': HiveStatsPl, 'community-stats': CommunityStatsPl,
    'hornet-tracker': HornetTrackerPl, 'hornet-traps': HornetTrapsPl,
    'reminders': RemindersPl, 'account': AccountPl,
    'subscription': SubscriptionPl,
    'sharing': SharingPl, 'moving-hives': MovingHivesPl, 'home-and-treatments': HomeAndTreatmentsPl, 'beekeeping-year': BeekeepingYearPl,
  },
};

export async function generateStaticParams() {
  return HELP_TOPICS.map(t => ({ slug: t.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}): Promise<Metadata> {
  const { locale, slug } = await params;
  const topic = getTopicBySlug(slug);
  if (!topic) return {};
  // The topic title and description live in the message files, one set per locale —
  // the English constants are only the fallback.
  const help = await getTranslations({ locale, namespace: 'helpIndex' });
  const meta = await getTranslations({ locale, namespace: 'meta' });
  return {
    title: `${help(`topics.${slug}.title` as never)} — ${meta('helpSuffix')}`,
    description: help(`topics.${slug}.desc` as never),
  };
}

export default async function HelpTopicPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  const topic = getTopicBySlug(slug);
  if (!topic) notFound();

  const localeMap = CONTENT[locale] ?? CONTENT.en;
  const Content = localeMap[slug] ?? CONTENT.en[slug];
  if (!Content) notFound();

  const t = await getTranslations({ locale, namespace: 'helpIndex' });
  const title = t(`topics.${slug}.title`);
  const description = t(`topics.${slug}.desc`);

  return (
    <>
      {/* Breadcrumb */}
      <nav className="help-breadcrumb" aria-label="Breadcrumb">
        <Link href="/help">{t('allTopics')}</Link>
        <i className="fas fa-chevron-right" style={{ fontSize: '.6rem' }} />
        <span>{t(`groups.${topic.group}`)}</span>
        <i className="fas fa-chevron-right" style={{ fontSize: '.6rem' }} />
        <span>{title}</span>
      </nav>

      {/* Title */}
      <h1 className="help-page-title">
        <i className={`fas ${topic.icon}`} style={{ marginRight: '0.5rem', color: '#f59e0b' }} />
        {title}
      </h1>
      <p className="help-page-lead">{description}</p>

      {/* Platform badges */}
      <div className="help-platforms">
        {topic.platforms.includes('web') && (
          <span className="help-platform-badge web"><i className="fas fa-globe" /> Web</span>
        )}
        {topic.platforms.includes('ios') && (
          <span className="help-platform-badge ios"><i className="fab fa-apple" /> iOS</span>
        )}
        {topic.platforms.includes('android') && (
          <span className="help-platform-badge android"><i className="fab fa-android" /> Android</span>
        )}
      </div>

      {/* Page content */}
      <Content Screenshot={HelpScreenshot} />
    </>
  );
}
