/**
 * Whether this build is the staging site. Set by the "Deploy staging" job in ci.yml and nowhere
 * else, so production and a local build both look like production.
 *
 * VERCEL_ENV cannot answer this: staging is its own Vercel project and deploys with `--prod`.
 */
export function isStaging(): boolean {
  return process.env.NEXT_PUBLIC_APP_ENV === 'staging';
}

/** The browser-tab icon. Both files live in public/. */
export function tabIcon(): string {
  return isStaging() ? '/icon-staging.svg' : '/icon.svg';
}
