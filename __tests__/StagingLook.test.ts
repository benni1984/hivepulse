import { afterEach, describe, expect, it, vi } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { isStaging, tabIcon } from '@/lib/appEnv';

const read = (path: string) => readFileSync(join(process.cwd(), path), 'utf8');

/** The text of one job in ci.yml: from its key to the next key at the same depth. */
function job(name: string): string {
  const workflow = read('.github/workflows/ci.yml').replace(/\r\n/g, '\n');
  const rest = workflow.split(`\n  ${name}:\n`)[1];
  expect(rest, `no job ${name} in ci.yml`).toBeTruthy();
  return rest.split(/\n {2}[a-z0-9-]+:\n/)[0];
}

describe('the staging look (#626)', () => {
  afterEach(() => vi.unstubAllEnvs());

  it('is on for a staging build, with its own tab icon', () => {
    vi.stubEnv('NEXT_PUBLIC_APP_ENV', 'staging');
    expect(isStaging()).toBe(true);
    expect(tabIcon()).toBe('/icon-staging.svg');
  });

  it('is off when nothing says staging', () => {
    vi.stubEnv('NEXT_PUBLIC_APP_ENV', '');
    expect(isStaging()).toBe(false);
    expect(tabIcon()).toBe('/icon.svg');
  });

  it('ships both icons, and no app/icon.svg that would override the choice', () => {
    expect(existsSync(join(process.cwd(), 'public/icon.svg'))).toBe(true);
    expect(existsSync(join(process.cwd(), 'public/icon-staging.svg'))).toBe(true);
    // Next gives a file-based icon priority over generateMetadata.
    expect(existsSync(join(process.cwd(), 'app/icon.svg'))).toBe(false);
  });

  it('is switched on by the staging deploy and not by the production one', () => {
    expect(job('deploy-staging')).toContain('NEXT_PUBLIC_APP_ENV: staging');
    expect(job('deploy-production')).not.toContain('NEXT_PUBLIC_APP_ENV');
  });

  it('is taken off again for the help-page screenshots, which are made on staging', () => {
    expect(read('scripts/web-screenshots.mjs')).toContain("removeAttribute('data-env')");
  });
});
