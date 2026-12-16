import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, afterEach } from 'vitest';
import React from 'react';
import { SUPPORTER_PRICE_EUR, formatFreePrice } from '@/lib/pricing';
import { APP_STORE_URL } from '@/lib/stores';

vi.mock('next-intl', () => ({
  useTranslations: () => (key: string) => key,
  // The pricing card formats the price for the reader's own language (#504).
  useLocale: () => 'en',
}));

// The download section links to the beta page through the locale-aware Link, which pulls in
// next-intl's navigation and cannot be resolved under vitest.
vi.mock('@/i18n/navigation', () => ({
  Link: ({ href, children, className }: { href: string; children: React.ReactNode; className?: string }) => (
    <a href={href} className={className}>{children}</a>
  ),
}));

vi.mock('next/dynamic', () => ({
  default: (fn: () => Promise<{ default: React.ComponentType }>) => {
    const Comp = React.lazy(fn);
    return (props: object) => (
      <React.Suspense fallback={null}>
        <Comp {...props} />
      </React.Suspense>
    );
  },
}));

vi.mock('@/components/LiveStats', () => ({
  default: () => <div data-testid="live-stats" />,
}));

import HomePage from '@/app/[locale]/page';

describe('HomePage (landing)', () => {
  it('renders the hero badge, title, and subtitle', () => {
    render(<HomePage />);
    expect(screen.getByText('hero.badge')).toBeTruthy();
    expect(screen.getByText('hero.title1')).toBeTruthy();
    expect(screen.getByText('hero.title2')).toBeTruthy();
    expect(screen.getByText('hero.subtitle')).toBeTruthy();
  });

  // #474: the hero is the LCP element of the public page. It used to ship the two app screens as
  // raw PNGs (603x1311 and 1080x2400) into a ~230px frame; through next/image they are resized and
  // served as WebP/AVIF at the size they are drawn.
  describe('hero pictures', () => {
    it('go through the image optimiser, not as the raw PNG', () => {
      const { container } = render(<HomePage />);
      const imgs = container.querySelectorAll('.hero-phone img');
      expect(imgs).toHaveLength(2);
      imgs.forEach((img) => {
        expect(img.getAttribute('src')).toMatch(/^\/_next\/image\?url=/);
        expect(img.getAttribute('srcset') ?? '').toContain('/_next/image?url=');
      });
    });

    it('are preloaded with high priority, being the first thing a visitor sees', () => {
      const { container } = render(<HomePage />);
      container.querySelectorAll('.hero-phone img').forEach((img) => {
        expect(img.getAttribute("fetchpriority")).toBe("high");
      });
    });
  });

  it('renders the live stats component', async () => {
    render(<HomePage />);
    await waitFor(() => expect(screen.getByTestId('live-stats')).toBeTruthy());
  });

  it('renders all six feature cards', () => {
    render(<HomePage />);
    for (const key of ['qr', 'track', 'global', 'trends', 'batch', 'privacy']) {
      expect(screen.getByText(`feat.${key}.title`)).toBeTruthy();
      expect(screen.getByText(`feat.${key}.desc`)).toBeTruthy();
    }
  });

  it('renders all four mission list items', () => {
    render(<HomePage />);
    expect(screen.getByText('mission.li1')).toBeTruthy();
    expect(screen.getByText('mission.li2')).toBeTruthy();
    expect(screen.getByText('mission.li3')).toBeTruthy();
    expect(screen.getByText('mission.li4')).toBeTruthy();
  });

  it('renders all four community cards', () => {
    const { container } = render(<HomePage />);
    expect(container.querySelectorAll('.community-card')).toHaveLength(4);
  });

  it('renders all five roadmap cards', () => {
    const { container } = render(<HomePage />);
    expect(container.querySelectorAll('.roadmap-card')).toHaveLength(5);
  });

  it('renders the two pricing tiers with correct prices', () => {
    // This test used to assert "€2.99", and so pinned a monthly price that was never sold while
    // the product went out at 19.99 € a year (#504). It now reads the figure from the module the
    // page renders, which is the only way the assertion can stay true when the price changes.
    //
    // There were three tiers until #533. The third was a "pay what you want" donation card
    // carrying a Ko-fi and a PayPal button, and it is why Paddle classified the domain as
    // "Other/Donations" and refused the application to take payments at all.
    const { container } = render(<HomePage />);
    expect(screen.getByText(new RegExp(formatFreePrice('en').replace('€', '\\€')))).toBeTruthy();
    expect(screen.getByText(/19\.99/)).toBeTruthy();
    expect(SUPPORTER_PRICE_EUR).toBe(19.99);
    expect(container.querySelectorAll('.pricing-card')).toHaveLength(2);
  });

  it('links the map preview CTA to /map', () => {
    render(<HomePage />);
    expect(screen.getByText('map.preview.btn')).toHaveAttribute('href', '/map');
  });

  describe('store badges', () => {
    afterEach(() => {
      vi.unstubAllEnvs();
    });

    it('links the App Store with nothing configured, and keeps Google Play "coming soon"', () => {
      vi.stubEnv('NEXT_PUBLIC_APP_STORE_URL', '');
      vi.stubEnv('NEXT_PUBLIC_PLAY_STORE_URL', '');
      const { container } = render(<HomePage />);

      expect(container.querySelector('.apple-badge')).toHaveAttribute('href', APP_STORE_URL);
      const google = container.querySelector('.google-badge')!;
      expect(google.tagName).toBe('SPAN');
      expect(google.classList.contains('is-soon')).toBe(true);
      expect(screen.getAllByText('dl.soon')).toHaveLength(1);
      expect(screen.getByText('dl.subIos')).toBeTruthy();
      expect(container.querySelector('.download-badges a[href="#"]')).toBeNull();
    });

    it('sends the App Store button at the top straight to the store', () => {
      const { container } = render(<HomePage />);

      expect(container.querySelector('.hero .btn-apple')).toHaveAttribute('href', APP_STORE_URL);
      expect(container.querySelector('.hero .btn-android')).toHaveAttribute('href', '#download');
    });

    it('links to the store listings once their URLs are set', () => {
      vi.stubEnv('NEXT_PUBLIC_APP_STORE_URL', 'https://apps.apple.com/app/id123');
      vi.stubEnv('NEXT_PUBLIC_PLAY_STORE_URL', 'https://play.google.com/store/apps/details?id=com.hivepulse.app');
      const { container } = render(<HomePage />);

      expect(container.querySelector('.apple-badge')).toHaveAttribute('href', 'https://apps.apple.com/app/id123');
      expect(container.querySelector('.google-badge')).toHaveAttribute('href', 'https://play.google.com/store/apps/details?id=com.hivepulse.app');
      expect(screen.queryByText('dl.soon')).toBeNull();
      expect(screen.getByText('dl.sub')).toBeTruthy();
    });
  });
});
