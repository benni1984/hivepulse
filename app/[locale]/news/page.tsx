import type { Metadata } from 'next';
import { useTranslations } from 'next-intl';
import NewsList from '@/components/NewsList';
import { getTranslations } from 'next-intl/server';

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: 'meta' });
  return {
    title: `${t('newsTitle')} — HivePulse`,
    description: t('newsDescription'),
  };
}

export default function NewsPage() {
  const t = useTranslations('news');
  return (
    <>
      <section className="page-hero news-page-hero">
        <div className="container">
          <div className="section-tag light" data-aos="fade-down">{t('tag')}</div>
          <h1 data-aos="fade-up" data-aos-delay="80">{t('title')}</h1>
          <p data-aos="fade-up" data-aos-delay="160">{t('sub')}</p>
        </div>
      </section>

      <section className="news-section">
        <div className="container">
          <NewsList />
        </div>
      </section>
    </>
  );
}
