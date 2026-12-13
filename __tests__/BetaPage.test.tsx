import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('next-intl/server', () => ({
  getTranslations: async () => (key: string) => key,
}));

// The page now embeds the signup form, which is a client component and reads its own strings.
vi.mock('next-intl', () => ({
  useLocale: () => 'en',
  useTranslations: () => (key: string) => key,
}));

const links = vi.hoisted(() => ({
  current: { android: '', ios: '', email: 'hivepulse@multihead.de' } as import('@/lib/beta').BetaLinks,
}));
vi.mock('@/lib/beta', async () => {
  const actual = await vi.importActual<typeof import('@/lib/beta')>('@/lib/beta');
  return {
    ...actual,
    get BETA() { return links.current; },
    hasAnyBetaLink: (l?: Parameters<typeof actual.hasAnyBetaLink>[0]) =>
      actual.hasAnyBetaLink(l ?? (links.current as Parameters<typeof actual.hasAnyBetaLink>[0])),
  };
});

import BetaPage from '@/app/[locale]/beta/page';
import en from '@/messages/en.json';
import de from '@/messages/de.json';
import fr from '@/messages/fr.json';
import es from '@/messages/es.json';
import pl from '@/messages/pl.json';

const render_ = async () =>
  render(await BetaPage({ params: Promise.resolve({ locale: 'de' }) }));

describe('BetaPage', () => {
  beforeEach(() => {
    links.current = { android: '', ios: '', email: 'hivepulse@multihead.de' };
  });

  it('says the test is not open yet instead of offering a dead button', async () => {
    const { container } = await render_();

    expect(screen.getByText('notOpenYet')).toBeTruthy();
    expect(container.querySelector('.beta-actions')).toBeNull();
  });

  it('offers each platform only once its link exists', async () => {
    links.current = { ...links.current, android: 'https://play.google.com/apps/testing/x' };

    const { container } = await render_();

    const buttons = container.querySelectorAll('.beta-actions a');
    expect(buttons).toHaveLength(1);
    expect(buttons[0].getAttribute('href')).toContain('play.google.com');
    expect(screen.queryByText('notOpenYet')).toBeNull();
  });

  it('offers both when both exist', async () => {
    links.current = {
      android: 'https://play.google.com/apps/testing/x',
      ios: 'https://testflight.apple.com/join/y',
      email: 'hivepulse@multihead.de',
    };

    const { container } = await render_();

    expect(container.querySelectorAll('.beta-actions a')).toHaveLength(2);
  });

  it('sends iPhone owners to the App Store, whatever the test links say', async () => {
    const { container } = await render_();

    expect(container.querySelector('[data-testid="beta-app-store"] a')?.getAttribute('href'))
      .toBe('https://apps.apple.com/app/id6812500923');
  });

  it('gives a route for feedback that needs no account', async () => {
    const { container } = await render_();

    const mail = container.querySelector('a[href^="mailto:"]');
    expect(mail?.getAttribute('href')).toContain('hivepulse@multihead.de');
    // A prefilled subject so a reply lands in the right place.
    expect(mail?.getAttribute('href')).toContain('subject=');
  });

  it('lists what a tester is being asked for', async () => {
    const { container } = await render_();

    expect(container.querySelectorAll('ul.legal-list li')).toHaveLength(4);
  });
});

describe('the beta texts', () => {
  const locales = { en, de, fr, es, pl } as Record<string, { beta: Record<string, string> }>;
  const required = [
    'title', 'intro', 'iosStore', 'iosStoreLink', 'joinTitle', 'joinAndroid', 'joinIos', 'notOpenYet', 'joinNote',
    'expectTitle', 'expect1', 'expect2', 'expect3', 'expect4',
    'feedbackTitle', 'feedbackBody', 'feedbackSubject', 'feedbackHint',
    'dataTitle', 'dataBody',
    // The signup form (#568). Every label, or a reader meets an untranslated key.
    'formTitle', 'formLead', 'formEmail', 'formEmailHint', 'formPlatform',
    'formPlatformAndroid', 'formPlatformIos', 'formName', 'formDevice', 'formNote',
    'formSubmit', 'formSending', 'formSent', 'formOrMail', 'formError',
    // The tester group that replaces the request form once it exists.
    'groupStep1', 'groupJoin', 'groupStep2', 'groupNote', 'groupSoon',
  ];

  it('exist in all five languages', () => {
    for (const [name, messages] of Object.entries(locales)) {
      for (const key of required) {
        expect(messages.beta?.[key], `${name} is missing ${key}`).toBeTruthy();
      }
    }
  });

  it('name the fourteen days, because leaving early resets them for everyone', () => {
    expect(en.beta.expect3).toMatch(/two weeks|14|fourteen/i);
    expect(de.beta.expect3).toMatch(/zwei wochen|14/i);
    expect(fr.beta.expect3).toMatch(/deux semaines|14/i);
    expect(es.beta.expect3).toMatch(/dos semanas|14/i);
  });

  // The reset above belongs to the other describe; without this the group set by one test
  // leaks into the next.
  beforeEach(() => {
    links.current = { android: '', ios: '', email: 'hivepulse@multihead.de' };
  });

  describe('the tester group', () => {
    const withGroup = {
      android: 'https://play.google.com/apps/testing/x',
      ios: '',
      group: 'https://groups.google.com/g/hivepulse-testers',
      email: 'hivepulse@multihead.de',
    };

    it('replaces the request form with two steps: join the group, then open the link', async () => {
      links.current = withGroup;

      const { container } = await render_();

      const steps = container.querySelectorAll('[data-testid="beta-group-steps"] li a');
      expect(steps).toHaveLength(2);
      expect(steps[0].getAttribute('href')).toBe(withGroup.group);
      expect(steps[1].getAttribute('href')).toBe(withGroup.android);
      expect(container.querySelector('[data-testid="beta-signup-form"]')).toBeNull();
      expect(screen.getByText('groupNote')).toBeTruthy();
    });

    it('says the test has not started while testOpen is off, and stops once it is on', async () => {
      links.current = { ...withGroup, testOpen: false };
      let r = await render_();
      expect(r.container.querySelector('[data-testid="beta-test-soon"]')).not.toBeNull();
      r.unmount();

      links.current = { ...withGroup, testOpen: true };
      r = await render_();
      expect(r.container.querySelector('[data-testid="beta-test-soon"]')).toBeNull();
    });

    it('still offers the iPhone test next to the group steps', async () => {
      links.current = { ...withGroup, ios: 'https://testflight.apple.com/join/y' };

      const { container } = await render_();

      const ios = container.querySelector('.beta-actions a');
      expect(ios?.getAttribute('href')).toContain('testflight.apple.com');
    });

    it('keeps the request form while there is no group yet', async () => {
      links.current = { ...withGroup, group: '' };

      const { container } = await render_();

      expect(container.querySelector('[data-testid="beta-group-steps"]')).toBeNull();
      expect(container.querySelector('[data-testid="beta-signup-form"]')).not.toBeNull();
    });

    it('needs the Android link too, since the group is only the way in', async () => {
      links.current = { ...withGroup, android: '' };

      const { container } = await render_();

      expect(container.querySelector('[data-testid="beta-group-steps"]')).toBeNull();
    });
  });

  describe('the Android invitation note', () => {
    it('tells Android visitors they must be added first, once there is an Android link', async () => {
      links.current = { ...links.current, android: 'https://play.google.com/apps/testing/x' };

      const { container } = await render_();

      // Google lets only listed accounts into a closed test; anybody else opens the link and
      // meets "App not available". The page has to say so rather than let people find out.
      const note = container.querySelector('[data-testid="android-invitation-note"]');
      expect(note).not.toBeNull();
      // The note used to end in a mailto link. It now ends in a sentence pointing at the form
      // below it (#568), so what has to exist is the form, not a link inside this paragraph.
      expect(container.querySelector('[data-testid="beta-signup-form"]')).not.toBeNull();
    });

    it('is absent when there is no Android link', async () => {
      // Stated outright: this block sits next to others that leave their links behind.
      links.current = { android: '', ios: 'https://testflight.apple.com/join/y', email: 'hivepulse@multihead.de' };

      const { container } = await render_();

      expect(container.querySelector('[data-testid="android-invitation-note"]')).toBeNull();
    });

    it('does not apply to iPhone, whose link is open to anyone', async () => {
      links.current = { android: '', ios: 'https://testflight.apple.com/join/y', email: 'hivepulse@multihead.de' };

      const { container } = await render_();

      expect(container.querySelector('[data-testid="android-invitation-note"]')).toBeNull();
      expect(container.querySelectorAll('.beta-actions a')).toHaveLength(1);
    });

    it('exists in every language', () => {
      for (const messages of [en, de, fr, es, pl]) {
        const beta = (messages as { beta: Record<string, string> }).beta;
        expect(beta.androidNote).toBeTruthy();
        expect(beta.androidNoteSubject).toBeTruthy();
      }
    });
  });

});
