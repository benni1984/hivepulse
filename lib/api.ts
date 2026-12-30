import { todayLocal } from './dates';
import type { MoodDistribution } from './mood';

import type { NewsEntry } from './news';

const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api/v1';

/**
 * An error that kept the server's error code, not only its sentence.
 *
 * `extractDetail` deliberately returns a human sentence, already translated by the server, and
 * for almost every failure that is the whole story. A few are different: the free-colony limit
 * is not a fault but an offer, and the page has to answer it with an explanation and a way to
 * subscribe rather than a red banner. Telling those apart by reading the message would mean
 * matching translated prose in five languages, so the code travels with the error instead.
 *
 * It extends Error, so every existing `catch (err) { err instanceof Error ? err.message : … }`
 * keeps behaving exactly as it did.
 */
export class ApiError extends Error {
  readonly code?: string;
  readonly status: number;
  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

/** Reads a failed response once and throws it with its code attached. */
async function failure(res: Response, fallback: string): Promise<never> {
  const err = await res.json().catch(() => ({}));
  const detail = (err as Record<string, unknown>).detail;
  const code = detail && typeof detail === 'object' && !Array.isArray(detail)
    ? (detail as Record<string, unknown>).code
    : undefined;
  throw new ApiError(extractDetail(err as Record<string, unknown>, fallback), res.status,
                     typeof code === 'string' ? code : undefined);
}

function extractDetail(err: Record<string, unknown>, fallback: string): string {
  const d = err.detail;
  if (!d) return fallback;
  if (typeof d === 'string') return d;
  if (typeof d === 'object' && !Array.isArray(d) && (d as Record<string, unknown>).message) {
    return String((d as Record<string, unknown>).message);
  }
  if (Array.isArray(d)) return d.map((e: { msg?: string }) => e.msg ?? '').filter(Boolean).join('; ') || fallback;
  return fallback;
}

function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('access_token');
}
function getRefreshToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('refresh_token');
}
export function clearTokens() {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
}

// Concurrent 401s (e.g. several API calls firing at once with an expired
// access token) must share a single in-flight refresh instead of each
// independently calling /auth/refresh — otherwise a future backend change to
// rotate/invalidate refresh tokens on use would cause spurious logouts for
// whichever concurrent request "loses" the race.
/**
 * No request waits forever (#599).
 *
 * The Android app had no limit on a call at all, and a dashboard spinner that never resolves is
 * the same thing seen from a browser: `fetch` has no timeout of its own, so a connection that
 * goes quiet without closing leaves the page loading with nothing to report. Sixty seconds is
 * longer than anything here asks for -- the largest download is a QR batch of fifty codes -- and
 * it ends as an `AbortError`, which every caller already handles as a failed request.
 */
const REQUEST_TIMEOUT_MS = 60_000;

let refreshPromise: Promise<boolean> | null = null;

async function tryRefresh(): Promise<boolean> {
  if (refreshPromise) return refreshPromise;
  refreshPromise = doRefresh().finally(() => { refreshPromise = null; });
  return refreshPromise;
}

async function doRefresh(): Promise<boolean> {
  const rt = getRefreshToken();
  if (!rt) return false;
  try {
    const res = await fetch(`${BASE}/auth/refresh`, {
      method: 'POST',
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
      headers: jsonHeaders(),
      body: JSON.stringify({ refresh_token: rt }),
    });
    if (!res.ok) return false;
    const data = await res.json();
    localStorage.setItem('access_token', data.access_token);
    return true;
  } catch { return false; }
}

/**
 * The language the server should answer errors in.
 *
 * The backend translates its messages into all five languages and picks by `Accept-Language`.
 * Until this existed the website never sent the header, so a German reader was told
 * "Up to 10 colonies are free" — the translations were there and simply never asked for. Android
 * and iOS have always sent it; only the website did not (#480).
 *
 * `<html lang>` is set by the locale layout, so it is already the right answer on every page and
 * needs no state of its own. Falls back to English off the browser, e.g. in tests.
 */
function acceptLanguage(): string {
  if (typeof document === 'undefined') return 'en';
  return document.documentElement.lang || 'en';
}

/** Headers for the calls that do not go through apiFetch: the auth forms and the public pages. */
function jsonHeaders(): Record<string, string> {
  return { 'Content-Type': 'application/json', 'Accept-Language': acceptLanguage() };
}

/**
 * The session really is gone: a 401 whose refresh also failed.
 *
 * It exists so that callers can tell that one case from "the server had a bad minute". They used
 * to be the same thrown Error, and the dashboard treated both as a lost session — it wiped the
 * tokens and sent people to the login page over a 502 or a cold start, with no way back except
 * signing in again (#522).
 */
export class UnauthorizedError extends Error {
  constructor() {
    super('unauthorized');
    this.name = 'UnauthorizedError';
  }
}

async function apiFetch(
  path: string,
  init: { method?: string; body?: string; headers?: Record<string, string> } = {},
  retry = true,
): Promise<Response> {
  const token = getToken();
  const res = await fetch(`${BASE}${path}`, {
    method: init.method ?? 'GET',
    body: init.body,
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    headers: {
      'Content-Type': 'application/json',
      'Accept-Language': acceptLanguage(),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.headers ?? {}),
    },
  });
  if (res.status === 401 && retry) {
    const refreshed = await tryRefresh();
    if (refreshed) return apiFetch(path, init, false);
    clearTokens();
    throw new UnauthorizedError();
  }
  return res;
}

export async function login(email: string, password: string): Promise<User> {
  const res = await fetch(`${BASE}/auth/login`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Login failed'));
  }
  const data = await res.json();
  localStorage.setItem('access_token', data.access_token);
  localStorage.setItem('refresh_token', data.refresh_token);
  return data.user;
}

export async function register(name: string, email: string, password: string): Promise<User> {
  const res = await fetch(`${BASE}/auth/register`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify({ name, email, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Registration failed'));
  }
  const data = await res.json();
  localStorage.setItem('access_token', data.access_token);
  localStorage.setItem('refresh_token', data.refresh_token);
  return data.user;
}

export interface SignInProvider {
  client_id: string;
}

export interface SignInProviders {
  google: SignInProvider | null;
  apple: SignInProvider | null;
}

/**
 * Which sign-ins the server accepts, and under which client ID.
 *
 * Asked rather than hardcoded: the same ID would otherwise live here and in the server's
 * audience check, and the day the two drift apart a sign-in fails with a complaint about an
 * invalid token that has nothing to do with the token.
 */
export async function getSignInProviders(): Promise<SignInProviders> {
  // Bounded, because the login form now waits for this answer: a server that never replies
  // must not leave the only way in permanently hidden.
  const res = await fetch(`${BASE}/auth/providers`, { signal: AbortSignal.timeout(4000), headers: { 'Accept-Language': acceptLanguage() } });
  if (!res.ok) return { google: null, apple: null };
  return res.json();
}

/** Signs in with an Apple or Google identity token, creating the account on first use. */
export async function socialSignIn(
  provider: 'google' | 'apple',
  idToken: string,
  name?: string,
  authorizationCode?: string,
): Promise<User> {
  const res = await fetch(`${BASE}/auth/social`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify({
      provider, id_token: idToken, name, authorization_code: authorizationCode,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Sign-in failed'));
  }
  const data = await res.json();
  localStorage.setItem('access_token', data.access_token);
  localStorage.setItem('refresh_token', data.refresh_token);
  return data.user;
}

export async function logout() {
  const rt = getRefreshToken();
  if (rt) {
    try { await apiFetch('/auth/logout', { method: 'POST', body: JSON.stringify({ refresh_token: rt }) }); } catch {}
  }
  clearTokens();
}

export async function forgotPassword(email: string): Promise<void> {
  await fetch(`${BASE}/auth/forgot-password`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify({ email }),
  });
  // Always resolves — backend never reveals whether email exists
}

export async function resetPassword(token: string, newPassword: string): Promise<void> {
  const res = await fetch(`${BASE}/auth/reset-password`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify({ token, new_password: newPassword }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data?.detail?.message ?? 'Reset failed. The link may have expired.');
  }
}

export async function getMe(): Promise<User> {
  const res = await apiFetch('/users/me');
  if (!res.ok) throw new Error('Failed to get user');
  return res.json();
}

export async function deleteMe(): Promise<void> {
  const res = await apiFetch('/users/me', { method: 'DELETE' });
  if (!res.ok) throw new Error('Delete failed');
  clearTokens();
}

export async function updateMe(data: { name?: string; locale?: string; password?: string; current_password?: string }): Promise<User> {
  const res = await apiFetch('/users/me', { method: 'PUT', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Update failed'));
  }
  return res.json();
}

export async function getApiaries(): Promise<Paginated<Apiary>> {
  const res = await apiFetch('/apiaries?per_page=100');
  if (!res.ok) throw new Error('Failed to get apiaries');
  return res.json();
}

export async function getApiary(id: string): Promise<Apiary> {
  const res = await apiFetch(`/apiaries/${id}`);
  if (!res.ok) throw new Error('Failed to get apiary');
  return res.json();
}

export async function createApiary(data: { name: string; description?: string; address?: string; is_public: boolean }): Promise<Apiary> {
  const res = await apiFetch('/apiaries', { method: 'POST', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Create failed'));
  }
  return res.json();
}

export async function updateApiary(id: string, data: { name?: string; description?: string; address?: string; is_public?: boolean }): Promise<Apiary> {
  const res = await apiFetch(`/apiaries/${id}`, { method: 'PUT', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Update failed'));
  }
  return res.json();
}

export async function deleteApiary(id: string): Promise<void> {
  const res = await apiFetch(`/apiaries/${id}`, { method: 'DELETE' });
  if (res.status === 409) throw new Error('has_hives');
  if (!res.ok) throw new Error('Delete failed');
}

export async function createHive(apiaryId: string, data: { name: string; hive_type: string; acquisition_date?: string; notes?: string }): Promise<Hive> {
  const res = await apiFetch(`/apiaries/${apiaryId}/hives`, { method: 'POST', body: JSON.stringify(data) });
  // Keeps the code, because FREE_HIVE_LIMIT_REACHED is an offer and not a fault (#478).
  if (!res.ok) await failure(res, 'Create failed');
  return res.json();
}

export async function updateHive(id: string, data: { name?: string; hive_type?: string; acquisition_date?: string; notes?: string }): Promise<Hive> {
  const res = await apiFetch(`/hives/${id}`, { method: 'PUT', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Update failed'));
  }
  return res.json();
}

export async function deleteHive(id: string): Promise<void> {
  const res = await apiFetch(`/hives/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Delete failed');
}

export async function getHives(apiaryId: string): Promise<Paginated<Hive>> {
  const res = await apiFetch(`/apiaries/${apiaryId}/hives?per_page=100`);
  if (!res.ok) throw new Error('Failed to get hives');
  return res.json();
}

export async function getHive(id: string): Promise<Hive> {
  const res = await apiFetch(`/hives/${id}`);
  if (!res.ok) throw new Error('Failed to get hive');
  return res.json();
}

export async function getHiveStats(id: string): Promise<HiveStats> {
  const res = await apiFetch(`/hives/${id}/stats?preset=365d`);
  if (!res.ok) throw new Error('Failed to get hive stats');
  return res.json();
}

export async function getApiaryStats(id: string): Promise<ApiaryStats> {
  const res = await apiFetch(`/apiaries/${id}/stats?preset=365d`);
  if (!res.ok) throw new Error('Failed to get apiary stats');
  return res.json();
}

export async function getInspections(hiveId: string, page = 1, perPage = 10): Promise<Paginated<Inspection>> {
  const res = await apiFetch(`/hives/${hiveId}/inspections?page=${page}&per_page=${perPage}`);
  if (!res.ok) throw new Error('Failed to get inspections');
  return res.json();
}

export async function createInspection(hiveId: string, data: InspectionInput): Promise<Inspection> {
  const res = await apiFetch(`/hives/${hiveId}/inspections`, { method: 'POST', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Create failed'));
  }
  return res.json();
}

export async function updateInspection(id: string, data: InspectionInput): Promise<Inspection> {
  const res = await apiFetch(`/inspections/${id}`, { method: 'PUT', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const detail = err.detail;
    throw new Error(Array.isArray(detail) ? detail.map((e: { msg: string }) => e.msg).join('; ') : (detail ?? 'Update failed'));
  }
  return res.json();
}

export async function deleteInspection(id: string): Promise<void> {
  const res = await apiFetch(`/inspections/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Delete failed');
}

export async function getQrBatches(page = 1): Promise<Paginated<QrBatchSummary>> {
  const res = await apiFetch(`/qr-batches?page=${page}&per_page=20`);
  if (!res.ok) throw new Error('Failed to get QR batches');
  return res.json();
}

export async function createQrBatch(count: number): Promise<QrBatchOut> {
  const res = await apiFetch('/qr-batches', { method: 'POST', body: JSON.stringify({ count }) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Create failed'));
  }
  return res.json();
}

export async function deleteQrBatch(id: string): Promise<void> {
  const res = await apiFetch(`/qr-batches/${id}`, { method: 'DELETE' });
  // A code on a hive is how that hive is found again by scanning it, so the server keeps the batch.
  if (res.status === 409) throw new Error('in_use');
  if (!res.ok) throw new Error('Delete failed');
}

// -- Home summary and planned treatments ---------------------------------------------------

export async function getHome(): Promise<HomeSummary> {
  const res = await apiFetch('/home');
  if (!res.ok) throw new Error('Failed to load the summary');
  return res.json();
}

export async function getTreatments(
  filter: { status?: 'open' | 'done'; hive_id?: string; apiary_id?: string } = {},
): Promise<PlannedTreatment[]> {
  const query = new URLSearchParams();
  if (filter.status) query.set('status', filter.status);
  if (filter.hive_id) query.set('hive_id', filter.hive_id);
  if (filter.apiary_id) query.set('apiary_id', filter.apiary_id);
  const res = await apiFetch(`/treatments${query.size ? `?${query}` : ''}`);
  if (!res.ok) throw new Error('Failed to load treatments');
  return res.json();
}

export async function createTreatment(input: {
  hive_id?: string; apiary_id?: string; product: string; due_on: string; note?: string;
  amount?: string; withdrawal_days?: number | null;
}): Promise<PlannedTreatment> {
  const res = await apiFetch('/treatments', { method: 'POST', body: JSON.stringify(input) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Could not plan the treatment'));
  }
  return res.json();
}

export async function markTreatmentDone(id: string, doneOn?: string): Promise<PlannedTreatment> {
  // Always send a day. Left out, the server falls back to its own UTC day, which from about 22:00
  // in Europe is yesterday — the treatment would be filed a day before it was done (#443).
  const res = await apiFetch(`/treatments/${id}/done`, {
    method: 'POST',
    body: JSON.stringify({ done_on: doneOn ?? todayLocal() }),
  });
  if (!res.ok) throw new Error('Failed to mark the treatment as done');
  return res.json();
}

export async function reopenTreatment(id: string): Promise<PlannedTreatment> {
  const res = await apiFetch(`/treatments/${id}/reopen`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to reopen the treatment');
  return res.json();
}

export async function deleteTreatment(id: string): Promise<void> {
  const res = await apiFetch(`/treatments/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Delete failed');
}

// -- Moving hives --------------------------------------------------------------------------

export async function moveHives(input: MoveInput): Promise<MoveResult> {
  const res = await apiFetch('/hives/move', { method: 'POST', body: JSON.stringify(input) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Move failed'));
  }
  return res.json();
}

export async function getHiveMoves(hiveId: string): Promise<HiveMove[]> {
  const res = await apiFetch(`/hives/${hiveId}/moves`);
  if (!res.ok) throw new Error('Failed to load moves');
  return res.json();
}

export async function getMovesOverview(range: { from?: string; to?: string } = {}): Promise<HiveMove[]> {
  const query = new URLSearchParams();
  if (range.from) query.set('from', range.from);
  if (range.to) query.set('to', range.to);
  const res = await apiFetch(`/hives/moves/overview${query.size ? `?${query}` : ''}`);
  if (!res.ok) throw new Error('Failed to load moves');
  return res.json();
}

// -- Sharing -------------------------------------------------------------------------------

export async function createShare(email: string, target: { apiary_id: string } | { hive_id: string }): Promise<Share> {
  const res = await apiFetch('/shares', { method: 'POST', body: JSON.stringify({ email, ...target }) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Invitation failed'));
  }
  return res.json();
}

export async function getShares(target: { apiary_id: string } | { hive_id: string }): Promise<Share[]> {
  const query = 'apiary_id' in target ? `apiary_id=${target.apiary_id}` : `hive_id=${target.hive_id}`;
  const res = await apiFetch(`/shares?${query}`);
  if (!res.ok) throw new Error('Failed to load collaborators');
  return res.json();
}

export async function getIncomingShares(): Promise<IncomingShare[]> {
  const res = await apiFetch('/shares/incoming');
  if (!res.ok) throw new Error('Failed to load invitations');
  return res.json();
}

export async function acceptShare(id: string): Promise<void> {
  const res = await apiFetch(`/shares/${id}/accept`, { method: 'POST' });
  if (!res.ok) throw new Error('Accept failed');
}

export async function declineShare(id: string): Promise<void> {
  const res = await apiFetch(`/shares/${id}/decline`, { method: 'POST' });
  if (!res.ok) throw new Error('Decline failed');
}

/** The owner revokes or withdraws, or a collaborator leaves. */
export async function deleteShare(id: string): Promise<void> {
  const res = await apiFetch(`/shares/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Delete failed');
}

/** For an invitation that went to an address without an account: the token comes from the email. */
export async function acceptShareByToken(token: string): Promise<IncomingShare> {
  const res = await apiFetch('/shares/accept-by-token', { method: 'POST', body: JSON.stringify({ token }) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Invitation failed'));
  }
  return res.json();
}

export async function getQrBatch(id: string): Promise<QrBatchOut> {
  const res = await apiFetch(`/qr-batches/${id}`);
  if (!res.ok) throw new Error('Failed to get QR batch');
  return res.json();
}

export async function downloadQrBatchPdf(id: string): Promise<Blob> {
  const res = await apiFetch(`/qr-batches/${id}/pdf`);
  if (!res.ok) throw new Error('Failed to download PDF');
  return res.blob();
}

export async function getUserFieldDefs(): Promise<FieldDefinition[]> {
  const res = await apiFetch('/field-definitions');
  if (!res.ok) throw new Error('Failed to get field definitions');
  return res.json();
}

export async function createUserFieldDef(data: FieldDefinitionCreate): Promise<FieldDefinition> {
  const res = await apiFetch('/field-definitions', { method: 'POST', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Create failed'));
  }
  return res.json();
}

export async function updateUserFieldDef(id: string, data: FieldDefinitionUpdate): Promise<FieldDefinition> {
  const res = await apiFetch(`/field-definitions/${id}`, { method: 'PUT', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Update failed'));
  }
  return res.json();
}

export async function deleteUserFieldDef(id: string): Promise<void> {
  const res = await apiFetch(`/field-definitions/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Delete failed');
}

export async function getApiaryFieldDefs(apiaryId: string): Promise<FieldDefinition[]> {
  const res = await apiFetch(`/apiaries/${apiaryId}/field-definitions`);
  if (!res.ok) throw new Error('Failed to get field definitions');
  return res.json();
}

export async function createApiaryFieldDef(apiaryId: string, data: FieldDefinitionCreate): Promise<FieldDefinition> {
  const res = await apiFetch(`/apiaries/${apiaryId}/field-definitions`, { method: 'POST', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Create failed'));
  }
  return res.json();
}

export async function updateApiaryFieldDef(apiaryId: string, fid: string, data: FieldDefinitionUpdate): Promise<FieldDefinition> {
  const res = await apiFetch(`/apiaries/${apiaryId}/field-definitions/${fid}`, { method: 'PUT', body: JSON.stringify(data) });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Update failed'));
  }
  return res.json();
}

export async function deleteApiaryFieldDef(apiaryId: string, fid: string): Promise<void> {
  const res = await apiFetch(`/apiaries/${apiaryId}/field-definitions/${fid}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Delete failed');
}

export async function exportHiveInspections(hiveId: string, format: 'json' | 'csv'): Promise<Blob> {
  const res = await apiFetch(`/hives/${hiveId}/inspections/export?format=${format}`);
  if (!res.ok) throw new Error('Export failed');
  return res.blob();
}

export async function exportApiaryInspections(apiaryId: string, format: 'json' | 'csv'): Promise<Blob> {
  const res = await apiFetch(`/apiaries/${apiaryId}/inspections/export?format=${format}`);
  if (!res.ok) throw new Error('Export failed');
  return res.blob();
}

/**
 * The year's treatments as a PDF to print and keep (#477).
 *
 * Part of the supporter subscription, judged by the apiary's owner, so a 403 here means the
 * owner does not have one — worth saying rather than showing a failed download.
 */
export async function getTreatmentRecord(apiaryId: string, year: number): Promise<Blob> {
  const res = await apiFetch(`/apiaries/${apiaryId}/treatment-record?year=${year}`);
  if (!res.ok) await failure(res, 'Could not create the record');
  return res.blob();
}

export async function getPublicStats(): Promise<PublicStats> {
  const res = await fetch(`${BASE}/public/stats`, { headers: { 'Accept-Language': acceptLanguage() } });
  if (!res.ok) throw new Error('Failed to fetch public stats');
  return res.json();
}

export async function getCommunityHeatmap(): Promise<CommunityHeatmap> {
  const res = await apiFetch('/stats/community-heatmap');
  if (!res.ok) throw new Error('Failed to fetch community heatmap');
  return res.json();
}

// ── Types ──────────────────────────────────────────────────────────────────────
export interface PublicApiary {
  id: string;
  name: string;
  city_name: string | null;
  hive_count: number;
}
export interface CommunityHeatmapProperties {
  avg_varroa: number | null;
  mood_score: number | null;
  avg_brood: number | null;
  swarm_pct: number;
  apiary_count: number;
  inspection_count: number;
}
export interface CommunityHeatmapFeature {
  type: 'Feature';
  geometry: { type: 'Polygon'; coordinates: number[][][] };
  properties: CommunityHeatmapProperties;
}
export interface CommunityHeatmap {
  type: 'FeatureCollection';
  features: CommunityHeatmapFeature[];
}
export interface PublicStats {
  apiary_count: number;
  hive_count: number;
  inspection_count: number;
  avg_varroa_count: number | null;
  mood_distribution: Record<string, number>;
  avg_brood_frames: number | null;
  avg_inspection_interval_days: number | null;
  apiaries: PublicApiary[];
}
export interface User { id: string; email: string; name: string; locale: string; created_at: string; is_admin: boolean; is_supporter: boolean; /** false for an account made through Apple or Google */ has_password?: boolean; }
/** owner: made by the caller; shared: the whole apiary was shared; partial: only some hives were. */
export type ApiaryAccess = 'owner' | 'shared' | 'partial';
export interface Apiary {
  id: string; name: string; hive_count: number; is_public: boolean; description?: string; address?: string;
  latitude?: number; longitude?: number; created_at: string;
  /** Missing on an older server, which only ever returned the caller's own apiaries. */
  access?: ApiaryAccess; owner_name?: string | null;
}
export interface Hive {
  id: string; name: string; hive_type: string; apiary_id: string; last_inspection_at?: string; notes?: string;
  acquisition_date?: string; access?: 'owner' | 'shared';
}
export interface Inspection {
  id: string; date: string; varroa_level?: number | null; varroa_count?: number | null; mood?: string;
  queen_seen?: boolean; brood_frames?: number; honey_frames?: number;
  weight_kg?: number | null; treatment_applied?: string | null; notes?: string | null;
  custom_fields?: Record<string, unknown>;
  created_by_name?: string | null;
}
export interface TreatmentTarget { type: 'hive' | 'apiary'; id: string; name: string; }
export interface PlannedTreatment {
  id: string; target: TreatmentTarget; apiary_name: string | null; product: string; due_on: string;
  note: string | null; done_on: string | null; overdue: boolean; created_by_name: string | null; created_at: string;
  /** The quantity given, as free text — a dose is written the way the product is applied (#477). */
  amount: string | null;
  /** Days before the honey may be taken. Null where a product has none. */
  withdrawal_days: number | null;
  /**
   * How many colonies this covered, frozen when it was marked done. Null while it is still open.
   *
   * Never recompute this from today's hive list: somebody who treated ten colonies in August and
   * gave three away in October would be shown seven, in a number that goes into a document an
   * authority may ask to see.
   */
  hive_count_treated: number | null;
}
export interface HomeSummary {
  today: string; in_season: boolean; apiary_count: number; hive_count: number;
  inspections: {
    interval_days: number; overdue_count: number; due_soon_count: number;
    next: { hive_id: string; hive_name: string; apiary_name: string; last_inspection_on: string | null; due_on: string; overdue_days: number }[];
  };
  health: {
    ok: number; watch: number; alert: number; unknown: number;
    attention: { hive_id: string; hive_name: string; apiary_name: string; status: 'alert' | 'watch'; reasons: string[] }[];
  };
  treatments: { open_count: number; overdue_count: number; upcoming: PlannedTreatment[] };
  ad: { id: string; label: string; title: string; body: string; url: string | null } | null;
}
export interface MovePlace { apiary_id: string | null; name: string; latitude: number | null; longitude: number | null; }
export interface HiveMove {
  id: string; hive_id: string; hive_name: string; moved_on: string; forage: string | null; note: string | null;
  from: MovePlace; to: MovePlace; created_by_name: string | null; created_at: string;
}
export interface MoveInput {
  hive_ids: string[];
  to_apiary_id?: string;
  new_apiary?: { name: string; address?: string; latitude?: number; longitude?: number };
  moved_on?: string;
  forage?: string;
  note?: string;
}
export interface MoveResult { moved: number; apiary: Apiary; moves: HiveMove[]; }
export interface ShareTarget { type: 'apiary' | 'hive'; id: string; name: string; }
export interface Share {
  id: string; email: string; status: 'pending' | 'accepted'; target: ShareTarget;
  collaborator_name: string | null; created_at: string; accepted_at: string | null;
}
export interface IncomingShare {
  id: string; owner_name: string; target: ShareTarget; apiary_name: string | null; created_at: string;
}
export interface InspectionInput {
  date: string;
  /** 0 none, 1 low, 2 medium, 3 high */
  varroa_level?: number | null;
  mood?: string | null;
  queen_seen?: boolean | null;
  brood_frames?: number | null;
  honey_frames?: number | null;
  /** Kilograms. The backend bounds it to 0-500 (#446). */
  weight_kg?: number | null;
  treatment_applied?: string | null;
  notes?: string | null;
  custom_fields?: Record<string, unknown>;
}
export interface QrToken { token: string; linked_hive_id: string | null; }
export interface QrBatchSummary { id: string; count: number; created_at: string; linked_count: number; }
export interface QrBatchOut { id: string; count: number; created_at: string; tokens: QrToken[]; }
export interface HiveStats {
  inspection_count: number;
  varroa_trend: { date: string; value: number }[];
  mood_distribution: MoodDistribution;
}
export interface ApiaryStats {
  hive_count: number;
  inspections_total: number;
  average_varroa?: number;
  mood_distribution: MoodDistribution;
}
export interface Paginated<T> { items: T[]; total: number; page: number; per_page: number; pages: number; }

// ── Field Definition types ─────────────────────────────────────────────────────
export type FieldType = 'text' | 'number' | 'boolean' | 'date' | 'select';
export type FieldTarget = 'hive' | 'inspection';
export type FieldScope = 'user' | 'apiary';
export interface FieldDefinition {
  id: string; scope: FieldScope; apiary_id: string | null;
  target: FieldTarget; name: string; type: FieldType;
  options: string[]; required: boolean;
  default_value: string | number | boolean | null; sort_order: number;
}
export interface FieldDefinitionCreate {
  target: FieldTarget; name: string; type: FieldType;
  options?: string[]; required?: boolean;
  default_value?: string | number | boolean | null; sort_order?: number;
}
export interface FieldDefinitionUpdate {
  name?: string; options?: string[]; required?: boolean;
  default_value?: string | number | boolean | null; sort_order?: number;
}

// ── Overview stats ─────────────────────────────────────────────────────────────
export interface OverviewStats {
  period: { from: string; to: string; preset: string };
  apiary_count: number;
  hive_count: number;
  inspections_total: number;
  per_apiary: { apiary_id: string; apiary_name: string; hive_count: number; inspections_total: number }[];
}

export async function getOverviewStats(preset = '365d'): Promise<OverviewStats> {
  const res = await apiFetch(`/stats/overview?preset=${preset}`);
  if (!res.ok) throw new Error('Failed to get overview stats');
  return res.json();
}

// ── Admin types ────────────────────────────────────────────────────────────────
export interface AdminUser { id: string; email: string; name: string; locale: string; is_admin: boolean; is_supporter: boolean; created_at: string; apiary_count: number; hive_count: number; inspection_count: number; }
export interface AdminApiary { id: string; name: string; owner_email: string; latitude?: number; longitude?: number; hive_count: number; is_public: boolean; created_at: string; }
export interface PlatformStats { preset: string; total_users: number; new_users_in_period: number; supporter_count: number; total_apiaries: number; public_apiaries: number; total_hives: number; total_inspections: number; active_users_30d: number; signups_by_day: { date: string; count: number }[]; }
export interface HealthSummary { inactive_users: number; zero_inspection_hives: number; no_varroa_inspections: number; }
export interface InactiveUser { id: string; email: string; name: string; created_at: string; apiary_count: number; }
export interface NoVarroaApiary { apiary_id: string; apiary_name: string; owner_email: string; missing_varroa_count: number; }
export interface ZeroInspectionHive { id: string; name: string; hive_type: string; apiary_id: string; apiary_name: string; owner_email: string; initialized_at: string; }
export interface TokenStats { total_active_sessions: number; users_with_active_sessions: number; avg_sessions_per_user: number; }

// ── Admin API ──────────────────────────────────────────────────────────────────
export async function adminGetStats(preset = '30d'): Promise<PlatformStats> {
  const res = await apiFetch(`/admin/stats?preset=${preset}`);
  if (!res.ok) throw new Error('Failed to get stats');
  return res.json();
}

export async function adminGetUsers(params: { q?: string; supporter?: boolean; page?: number; per_page?: number } = {}): Promise<Paginated<AdminUser>> {
  const qs = new URLSearchParams();
  if (params.q) qs.set('q', params.q);
  if (params.supporter !== undefined) qs.set('supporter', String(params.supporter));
  if (params.page) qs.set('page', String(params.page));
  if (params.per_page) qs.set('per_page', String(params.per_page));
  const res = await apiFetch(`/admin/users?${qs}`);
  if (!res.ok) throw new Error('Failed to get users');
  return res.json();
}

export async function adminSetSupporter(userId: string, isSupporter: boolean): Promise<AdminUser> {
  const res = await apiFetch(`/admin/users/${userId}/supporter`, { method: 'PUT', body: JSON.stringify({ is_supporter: isSupporter }) });
  if (!res.ok) throw new Error('Failed to update supporter status');
  return res.json();
}

export async function adminDeleteUser(userId: string): Promise<void> {
  const res = await apiFetch(`/admin/users/${userId}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete user');
}

export async function adminRevokeTokens(userId: string): Promise<void> {
  const res = await apiFetch(`/admin/users/${userId}/tokens`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to revoke tokens');
}

export async function adminGetApiaries(params: { page?: number; per_page?: number } = {}): Promise<Paginated<AdminApiary>> {
  const qs = new URLSearchParams();
  if (params.page) qs.set('page', String(params.page));
  if (params.per_page) qs.set('per_page', String(params.per_page));
  const res = await apiFetch(`/admin/apiaries?${qs}`);
  if (!res.ok) throw new Error('Failed to get apiaries');
  return res.json();
}

export async function adminGetFlaggedApiaries(): Promise<AdminApiary[]> {
  const res = await apiFetch('/admin/apiaries/flagged');
  if (!res.ok) throw new Error('Failed to get flagged apiaries');
  return res.json();
}

export interface AdminHornetSighting extends HornetSighting { report_count: number; hidden: boolean; }

/** Photos that were reported or are hidden (#833). */
export async function adminGetReportedSightings(params: { hidden?: boolean; page?: number } = {}): Promise<Paginated<AdminHornetSighting>> {
  const qs = new URLSearchParams({ hidden: String(params.hidden ?? false), page: String(params.page ?? 1), per_page: '20' });
  const res = await apiFetch(`/admin/hornets/sightings?${qs}`);
  if (!res.ok) throw new Error('Failed to get reported sightings');
  return res.json();
}

/** Says whether it is an Asian hornet. Either answer puts the photo back and clears the reports. */
export async function adminSetSightingStatus(id: string, status: 'confirmed' | 'rejected'): Promise<void> {
  const res = await apiFetch(`/admin/hornets/sightings/${id}/status`, { method: 'PUT', body: JSON.stringify({ status }) });
  if (!res.ok) throw new Error('Failed to decide on sighting');
}

export async function adminHideSighting(id: string): Promise<void> {
  const res = await apiFetch(`/admin/hornets/sightings/${id}/hide`, { method: 'PUT' });
  if (!res.ok) throw new Error('Failed to hide sighting');
}

export async function adminSetPrivate(apiaryId: string): Promise<AdminApiary> {
  const res = await apiFetch(`/admin/apiaries/${apiaryId}/set-private`, { method: 'PUT' });
  if (!res.ok) throw new Error('Failed to set apiary private');
  return res.json();
}

export interface CrashReportSelfTestDiagnosis { dsn_characters_in_settings: number; dsn_characters_in_process_env: number; }
export interface CrashReportSelfTest { reporting_enabled: boolean; event_id: string | null; environment: string; release: string; diagnosis: CrashReportSelfTestDiagnosis; }

export async function adminSelfTestError(): Promise<CrashReportSelfTest> {
  const res = await apiFetch('/admin/self-test/error', { method: 'POST' });
  if (!res.ok) throw new Error('Failed to run the crash reporting self-test');
  return res.json();
}

export type PushTestResult = 'sent' | 'failed' | 'skipped' | 'unregistered' | 'no_token';
export interface PushSelfTest { android: PushTestResult; ios: PushTestResult; }

export async function adminSelfTestPush(): Promise<PushSelfTest> {
  const res = await apiFetch('/admin/self-test/push', { method: 'POST' });
  if (!res.ok) throw new Error('Failed to send the test push');
  return res.json();
}

export interface ConfigurationHealth {
  environment: string;
  signing_key_is_the_public_default: boolean;
  crash_reporting_configured: boolean;
  push_android_configured: boolean;
  push_ios_configured: boolean;
  /**
   * When the Paddle API key stops working (#528).
   *
   * The live Paddle account does not allow a key without an expiry date. This server never
   * talks to Paddle — RevenueCat does — so the day it passes, RevenueCat loses Paddle while
   * every endpoint here keeps answering. `known: false` is a finding of its own, not an
   * absence: a key that must expire and whose date nobody recorded is the thing to report.
   */
  paddle_key_expiry_known: boolean;
  paddle_key_expires_at: string | null;
  paddle_key_days_left: number | null;
  paddle_key_expiring_soon: boolean;
  paddle_key_expired: boolean;
  /**
   * Whether this deployment was told to sell, on the website and in the apps.
   *
   * Neither is a secret — they say only whether a buy button exists. They are here because
   * selling on the website needs two things in two places and the server can see one of them:
   * this flag, and `NEXT_PUBLIC_REVENUECAT_WEB_KEY` in the build. Either one missing shows a
   * visitor the same sentence, so only the pair tells you which half is missing.
   */
  web_checkout_enabled: boolean;
  store_checkout_enabled: boolean;
}

export async function adminGetConfigurationHealth(): Promise<ConfigurationHealth> {
  const res = await apiFetch('/admin/health/configuration');
  if (!res.ok) throw new Error('Failed to get configuration health');
  return res.json();
}

export async function adminGetHealthSummary(): Promise<HealthSummary> {
  const res = await apiFetch('/admin/health/summary');
  if (!res.ok) throw new Error('Failed to get health summary');
  return res.json();
}

export async function adminGetInactiveUsers(params: { page?: number; per_page?: number } = {}): Promise<Paginated<InactiveUser>> {
  const qs = new URLSearchParams();
  if (params.page) qs.set('page', String(params.page));
  if (params.per_page) qs.set('per_page', String(params.per_page));
  const res = await apiFetch(`/admin/health/inactive-users?${qs}`);
  if (!res.ok) throw new Error('Failed to get inactive users');
  return res.json();
}

export async function adminGetNoVarroaApiaries(): Promise<NoVarroaApiary[]> {
  const res = await apiFetch('/admin/health/no-varroa-inspections');
  if (!res.ok) throw new Error('Failed to get no-varroa apiaries');
  return res.json();
}

export async function adminGetZeroInspectionHives(): Promise<ZeroInspectionHive[]> {
  const res = await apiFetch('/admin/health/zero-inspection-hives');
  if (!res.ok) throw new Error('Failed to get zero-inspection hives');
  return res.json();
}

export async function adminGetTokenStats(): Promise<TokenStats> {
  const res = await apiFetch('/admin/tokens/stats');
  if (!res.ok) throw new Error('Failed to get token stats');
  return res.json();
}

// ── Hornet Tracker (public, no auth) ───────────────────────────────────────────

export interface HornetStats {
  total_caught: number;
  total_nests: number;
  destroyed_nests: number;
  pending_sightings: number;
  confirmed_sightings: number;
  total_traps: number;
}

export interface HornetCatchCreate {
  latitude?: number | null;
  longitude?: number | null;
  count?: number;
  reporter_name?: string | null;
}

export interface HornetNestCreate {
  latitude: number;
  longitude: number;
  reporter_name?: string | null;
  notes?: string | null;
  photo_url?: string | null;
}

export interface HornetSightingCreate {
  photo_url: string;
  description?: string | null;
  reporter_name?: string | null;
  latitude?: number | null;
  longitude?: number | null;
}

export interface HornetSighting {
  id: string;
  photo_url: string;
  description: string | null;
  reporter_name: string | null;
  latitude: number | null;
  longitude: number | null;
  status: 'pending' | 'confirmed' | 'rejected';
  yes_votes: number;
  no_votes: number;
  created_at: string;
}

export interface HornetNestFeature {
  type: 'Feature';
  geometry: { type: 'Point'; coordinates: [number, number] };
  properties: {
    id: string;
    status: 'found' | 'destruction_ordered' | 'destroyed';
    notes: string | null;
    photo_url: string | null;
    created_at: string;
  };
}

export interface HornetNestGeoJSON {
  type: 'FeatureCollection';
  features: HornetNestFeature[];
}

export async function getHornetStats(): Promise<HornetStats> {
  const res = await fetch(`${BASE}/hornets/stats`, { headers: { 'Accept-Language': acceptLanguage() } });
  if (!res.ok) throw new Error('Failed to get hornet stats');
  return res.json();
}

export async function submitHornetCatch(data: HornetCatchCreate): Promise<void> {
  const res = await fetch(`${BASE}/hornets/catches`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to submit catch');
}

export async function getHornetNests(): Promise<HornetNestGeoJSON> {
  const res = await fetch(`${BASE}/hornets/nests`, { headers: { 'Accept-Language': acceptLanguage() } });
  if (!res.ok) throw new Error('Failed to get nests');
  return res.json();
}

export async function submitHornetNest(data: HornetNestCreate): Promise<void> {
  const res = await fetch(`${BASE}/hornets/nests`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to submit nest');
}

export async function getHornetSightings(page = 1): Promise<Paginated<HornetSighting>> {
  const res = await fetch(`${BASE}/hornets/sightings?page=${page}&per_page=12`, { headers: { 'Accept-Language': acceptLanguage() } });
  if (!res.ok) throw new Error('Failed to get sightings');
  return res.json();
}

export async function submitHornetSighting(data: HornetSightingCreate): Promise<void> {
  const res = await fetch(`${BASE}/hornets/sightings`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to submit sighting');
}

export async function voteOnSighting(id: string, vote: 'yes' | 'no'): Promise<void> {
  const res = await fetch(`${BASE}/hornets/sightings/${id}/vote`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify({ vote }),
  });
  if (!res.ok) throw new Error('Failed to vote');
}

export type ReportSightingResult = 'reported' | 'already_reported';

/** Report a photo as objectionable (#661). A second report from the same client is answered 429. */
export async function reportHornetSighting(id: string): Promise<ReportSightingResult> {
  const res = await fetch(`${BASE}/hornets/sightings/${id}/report`, { method: 'POST' });
  if (res.status === 429) return 'already_reported';
  if (!res.ok) throw new Error('Failed to report sighting');
  return 'reported';
}

// ---------------------------------------------------------------------------
// Hornet Traps (issue #134)
// ---------------------------------------------------------------------------

export interface HornetTrapCatch {
  id: string;
  trap_id: string;
  count: number;
  caught_on: string;
  created_at: string;
}

export interface HornetTrap {
  id: string;
  access_code: string;
  name: string;
  latitude: number;
  longitude: number;
  notes: string | null;
  owner_name: string | null;
  created_at: string;
  total_caught: number;
  catches: HornetTrapCatch[];
}

export interface HornetTrapNearby {
  access_code: string;
  name: string;
  latitude: number;
  longitude: number;
  distance_m: number;
  total_caught: number;
}

export interface HornetTrapCreate {
  name: string;
  latitude: number;
  longitude: number;
  notes?: string;
  owner_name?: string;
}

export interface HornetTrapCatchCreate {
  count: number;
  caught_on: string; // ISO date YYYY-MM-DD
}

export async function createHornetTrap(data: HornetTrapCreate): Promise<HornetTrap> {
  const res = await fetch(`${BASE}/hornets/traps`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to create trap');
  return res.json();
}

export async function getHornetTrap(accessCode: string): Promise<HornetTrap> {
  const res = await fetch(`${BASE}/hornets/traps/${encodeURIComponent(accessCode.toUpperCase())}`, { headers: { 'Accept-Language': acceptLanguage() } });
  if (!res.ok) throw new Error('Trap not found');
  return res.json();
}

export async function addTrapCatch(
  accessCode: string,
  data: HornetTrapCatchCreate,
): Promise<HornetTrapCatch> {
  const res = await fetch(`${BASE}/hornets/traps/${encodeURIComponent(accessCode.toUpperCase())}/catches`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to log catch');
  return res.json();
}

export async function getNearbyTraps(
  lat: number,
  lon: number,
  radiusM = 50,
): Promise<HornetTrapNearby[]> {
  const res = await fetch(
    `${BASE}/hornets/traps/nearby?lat=${lat}&lon=${lon}&radius_m=${radiusM}`,
  );
  if (!res.ok) throw new Error('Failed to fetch nearby traps');
  return res.json();
}

export async function getHornetTrapsGeoJSON(): Promise<{ type: string; features: unknown[] }> {
  const res = await fetch(`${BASE}/hornets/traps/geojson`, { headers: { 'Accept-Language': acceptLanguage() } });
  if (!res.ok) throw new Error('Failed to fetch traps geojson');
  return res.json();
}

/** Returns the authenticated user's own traps (requires login). */
export async function getMyTraps(): Promise<HornetTrap[]> {
  const res = await apiFetch('/hornets/traps');
  if (!res.ok) throw new Error('Failed to fetch traps');
  return res.json();
}

/** Create a trap linked to the current authenticated user. */
export async function createMyTrap(data: HornetTrapCreate): Promise<HornetTrap> {
  const res = await apiFetch('/hornets/traps', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to create trap');
  return res.json();
}

// ---------------------------------------------------------------------------
// Reminder settings & push tokens
// ---------------------------------------------------------------------------

export interface ReminderSettings {
  reminder_enabled: boolean;
  reminder_interval_days: number;
  reminder_season_start: number;
  reminder_season_end: number;
  reminder_email_enabled: boolean;
  push_token_apns: string | null;
  push_token_fcm: string | null;
}

export interface ReminderSettingsUpdate {
  reminder_enabled?: boolean;
  reminder_interval_days?: number;
  reminder_season_start?: number;
  reminder_season_end?: number;
  reminder_email_enabled?: boolean;
}

export interface PushTokenRegister {
  platform: 'ios' | 'android';
  token: string;
}

/** Fetch the current user's inspection reminder preferences. */
export async function getReminderSettings(): Promise<ReminderSettings> {
  const res = await apiFetch('/users/me/reminder');
  if (!res.ok) throw new Error('Failed to fetch reminder settings');
  return res.json();
}

/** Update inspection reminder preferences (partial update). */
export async function updateReminderSettings(
  data: ReminderSettingsUpdate,
): Promise<ReminderSettings> {
  const res = await apiFetch('/users/me/reminder', {
    method: 'PUT',
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to update reminder settings');
  return res.json();
}

// ---------------------------------------------------------------------------
// The beekeeper's year
// ---------------------------------------------------------------------------

export interface Region {
  country: string | null;
  postal_code: string | null;
  latitude: number | null;
  longitude: number | null;
  /** Days added by hand to what the position says. */
  adjust_days: number;
  /** Days the calendar is moved against its reference region (central Germany); positive is later. */
  shift_days: number;
  /** Where the position comes from: the postal code, the first apiary with a position, or nowhere. */
  source: 'postal_code' | 'apiary' | 'default';
  /** False when a postal code was given that could not be found. */
  located: boolean;
}

export interface RegionUpdate {
  /** An empty string clears it. */
  country?: string;
  postal_code?: string;
  adjust_days?: number;
}

export type CalendarCategory =
  | 'inspection' | 'swarm' | 'feeding' | 'varroa' | 'harvest' | 'migration' | 'bloom' | 'care' | 'winter';

export interface CalendarEntry {
  key: string;
  category: CalendarCategory;
  title: string;
  body: string;
  /** YYYY-MM-DD */
  start: string;
  end: string;
  /** Set when the task repeats during the entry ("at least every 9 days"). */
  interval_days: number | null;
  /** A forage key (acacia, rapeseed, ...) when the entry is about one kind of honey. */
  honey: string | null;
  /** Whether today lies within the entry. */
  active: boolean;
  /**
   * Days this one entry is moved on top of `region.shift_days`, because beekeepers of this region
   * said the formula gets it wrong here and an admin approved the correction. 0 when none covers
   * the place.
   */
  regional_shift_days: number;
  /** How many ratings that correction rests on, so the client can say "11 beekeepers near you". */
  rating_count: number;
}

export interface CalendarWindow {
  region: Region;
  today: string;
  start: string;
  end: string;
  entries: CalendarEntry[];
}

export async function getRegion(): Promise<Region> {
  const res = await apiFetch('/users/me/region');
  if (!res.ok) throw new Error('Failed to load the region');
  return res.json();
}

export async function updateRegion(data: RegionUpdate): Promise<Region> {
  const res = await apiFetch('/users/me/region', { method: 'PUT', body: JSON.stringify(data) });
  if (!res.ok) throw new Error(extractDetail(await res.json().catch(() => ({})), 'Failed to save the region'));
  return res.json();
}

/** One window of the beekeeper's year; the page asks for the next and the previous one as it is scrolled. */
export async function getCalendar(start: string, days: number, lang: string): Promise<CalendarWindow> {
  const query = new URLSearchParams({ from: start, days: String(days), lang });
  const res = await apiFetch(`/calendar?${query}`);
  if (!res.ok) throw new Error('Failed to load the calendar');
  return res.json();
}

/** Register or replace a device push token. */
export async function registerPushToken(data: PushTokenRegister): Promise<void> {
  const res = await apiFetch('/users/me/push-token', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to register push token');
}

// ── The questionnaire: the beekeeping year, rated by anybody, without an account ─────────
//
// The 38 entries were written once for central Germany and moved elsewhere by a formula
// nobody has checked against what beekeepers there actually do. These calls are how they say
// so. Nothing posted here changes a date: an admin approves the grouped result or does not.

export interface PublicCalendarEntry {
  key: string;
  category: CalendarCategory;
  title: string;
  body: string;
  /** YYYY-MM-DD, inside the one reference year the questionnaire asks about. */
  start: string;
  end: string;
  interval_days: number | null;
  honey: string | null;
}

export interface PublicCalendar {
  /** Days the dates were moved for the place that was given, 0 when none was. */
  shift_days: number;
  /** False when a country and postal code were given and could not be found. */
  located: boolean;
  entries: PublicCalendarEntry[];
}

/**
 * What a beekeeper says about one entry.
 *
 * `too_early` means *the calendar* is too early -- it happens later there -- and `too_late` the
 * other way round. Easy to read backwards, so nothing in this client ever writes a sign: see
 * `yearShiftDays`.
 */
export type YearVerdict = 'fits' | 'too_early' | 'too_late' | 'wrong';

export interface YearRatingInput {
  key: string;
  verdict: YearVerdict;
  /** How far off, in days. The direction comes from the verdict; the server replaces the sign. */
  shift_days?: number | null;
  /** Shown to admins only, never to other users. */
  note?: string | null;
}

export interface YearFeedbackInput {
  /** Two letters. Required: a rating that cannot be placed cannot be weighted. */
  country: string;
  postal_code: string;
  /** An opaque string the browser keeps, so a second submission replaces the first. */
  device_id: string;
  years_keeping?: number | null;
  ratings: YearRatingInput[];
}

export interface YearFeedbackResult {
  accepted: number;
  /** How many of these entries this browser had rated before. */
  replaced: number;
  located: boolean;
}

/**
 * The signed correction for a verdict and a size.
 *
 * The server normalises this too, so sending it backwards is not fatal -- but a client that
 * derives the sign instead of asking for one cannot ask the beekeeper a question they would get
 * wrong ("is a fortnight later -14 or +14?"). Positive moves the entry later, which is what
 * "the calendar is too early" means.
 */
export function yearShiftDays(verdict: YearVerdict, size: number | null): number | null {
  if (size === null || !Number.isFinite(size)) return null;
  if (verdict !== 'too_early' && verdict !== 'too_late') return null;
  const magnitude = Math.abs(Math.round(size));
  if (magnitude === 0) return null;
  return verdict === 'too_early' ? magnitude : -magnitude;
}

/** The whole reference year, unauthenticated, shifted to a place when one is given. */
export async function getPublicCalendar(
  lang: string,
  place?: { country: string; postalCode: string },
): Promise<PublicCalendar> {
  const query = new URLSearchParams({ lang });
  if (place?.country && place?.postalCode) {
    query.set('country', place.country);
    query.set('postal_code', place.postalCode);
  }
  const res = await fetch(`${BASE}/public/calendar?${query}`, { headers: { 'Accept-Language': acceptLanguage() } });
  if (!res.ok) throw new Error('Failed to load the calendar');
  return res.json();
}

export async function submitYearFeedback(data: YearFeedbackInput): Promise<YearFeedbackResult> {
  const res = await fetch(`${BASE}/public/calendar/feedback`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    throw new Error(extractDetail(await res.json().catch(() => ({})), 'Failed to send the ratings'));
  }
  return res.json();
}

// ── The admin side: the grouped proposals, and the decision ──────────────────────────────

export type YearProposalKind = 'shift' | 'hide';
export type YearProposalStatus = 'pending' | 'approved' | 'rejected';

export interface YearProposal {
  id: string;
  entry_key: string;
  entry_title: string;
  kind: YearProposalKind;
  /** Null for `hide`. Positive moves the entry later. */
  shift_days: number | null;
  rating_count: number;
  latitude: number;
  longitude: number;
  radius_km: number;
  country: string | null;
  verdict_counts: Record<YearVerdict, number>;
  /** The smallest and largest correction in the group, so disagreement is visible. */
  shift_days_range: [number, number] | null;
  notes: string[];
  status: YearProposalStatus;
  created_at: string;
  decided_at: string | null;
}

export interface YearRecomputeResult {
  created: number;
  updated: number;
  unchanged: number;
}

export async function adminGetYearProposals(
  status: YearProposalStatus | 'all' = 'pending',
): Promise<YearProposal[]> {
  const res = await apiFetch(`/admin/year-proposals?status=${status}`);
  if (!res.ok) throw new Error('Failed to load the proposals');
  return res.json();
}

export async function adminRecomputeYearProposals(): Promise<YearRecomputeResult> {
  const res = await apiFetch('/admin/year-proposals/recompute', { method: 'POST' });
  if (!res.ok) throw new Error('Failed to group the ratings again');
  return res.json();
}

/** `shiftDays` overrules the proposed median; an admin who knows the region may. */
export async function adminApproveYearProposal(
  id: string,
  shiftDays?: number | null,
): Promise<YearProposal> {
  const res = await apiFetch(`/admin/year-proposals/${id}/approve`, {
    method: 'POST',
    body: JSON.stringify(shiftDays === null || shiftDays === undefined ? {} : { shift_days: shiftDays }),
  });
  if (!res.ok) throw new Error(extractDetail(await res.json().catch(() => ({})), 'Failed to approve'));
  return res.json();
}

export async function adminRejectYearProposal(id: string): Promise<YearProposal> {
  const res = await apiFetch(`/admin/year-proposals/${id}/reject`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to reject');
  return res.json();
}


// ---------------------------------------------------------------------------------------------
// The supporter subscription (#17, #479)
// ---------------------------------------------------------------------------------------------

export type SubscriptionStatus = 'none' | 'active' | 'grace' | 'expired' | 'refunded' | 'revoked';
export type SubscriptionSource = 'apple' | 'google' | 'web' | 'manual';

export interface Subscription {
  status: SubscriptionStatus;
  source?: SubscriptionSource | null;
  product_id?: string | null;
  current_period_end?: string | null;
  will_renew: boolean;
  /** True for the App Store and Google Play: **this site cannot cancel it**, the store must. */
  store_managed: boolean;
  /** Where a web subscriber manages or cancels. Only ever set for `source: 'web'`. */
  manage_url?: string | null;
  /**
   * Whether this deployment lets the **apps** sell. Nothing on the website reads it, but it is
   * part of this response, and a type that omits a field the server sends is a type that lies to
   * the next person who needs it.
   */
  store_checkout_enabled?: boolean;
  /**
   * Whether this deployment lets the **website** sell (#541).
   *
   * Absent means false. An older server that does not send it has not been told it may sell, and
   * the only honest reading of silence is "unknown" — which is closed.
   */
  web_checkout_enabled?: boolean;
  /** Colonies this account owns. Ones shared *with* it count against their owner. */
  hives_used: number;
  /** How many it may own, or null for no limit. May be *below* hives_used — see below. */
  hive_limit: number | null;
}

/**
 * Does this subscription currently grant access?
 *
 * `grace` means the store is retrying a payment and access **continues**. Gating on `active`
 * alone would lock somebody out over a card that expired, on the day they are most likely to
 * give up on the whole thing.
 */
export function grantsAccess(s: Subscription): boolean {
  return s.status === 'active' || s.status === 'grace';
}

export async function getSubscription(): Promise<Subscription> {
  const res = await apiFetch('/subscriptions/me');
  if (!res.ok) await failure(res, 'Could not load the subscription');
  return res.json();
}

/** Asks the provider now instead of waiting for the webhook. Used after coming back from paying. */
export async function syncSubscription(): Promise<Subscription> {
  const res = await apiFetch('/subscriptions/sync', { method: 'POST' });
  if (!res.ok) await failure(res, 'Could not refresh the subscription');
  return res.json();
}


// ── The beta programme ───────────────────────────────────────────────────────────────────
//
// Public, and the one call on the site made by somebody who has no account yet — which is the
// point of it: a closed test on Google Play only admits accounts put on the list beforehand,
// so the address has to reach a human before the opt-in link does anything (#568).

export interface BetaSignupInput {
  /** The store account: a Google account for Android, an Apple ID for iPhone. */
  email: string;
  platform: 'android' | 'ios';
  name?: string;
  device?: string;
  note?: string;
}

/**
 * Asks to be added to a store test. The server stores nothing — it sends one mail — so there
 * is no record to come back for and nothing to show afterwards but a thank-you.
 */
export async function submitBetaSignup(data: BetaSignupInput): Promise<void> {
  const res = await fetch(`${BASE}/beta/signup`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(data),
  });
  if (!res.ok) await failure(res, 'Could not send the request');
}


// -- Invoicing (French invoices and credit notes as Factur-X PDFs) ----------------------------
//
// Behind a switch on the server: `getInvoicingStatus` says whether this account may use it, and
// every other call answers 404 while it may not.

export interface InvoicingCompany {
  name: string; legal_form: string; capital: string; address: string; zip: string; city: string;
  country: string; siret: string; tva_number: string; rcs: string; email: string; phone: string;
  iban: string; bic: string; tva_exempt: boolean; payment_days: number; late_rate: string;
  prefix: string; footer: string; color: string | null; accent: string | null;
  number_reset: 'yearly' | 'continuous'; number_digits: number; number_start: number;
  has_logo: boolean; logo_data_url: string | null; complete: boolean; numbering_locked: boolean;
  last_issue_date: string | null;
}

export interface InvoicingCustomerInput {
  name: string; address: string; zip: string; city: string; country: string; siret: string;
  tva_number: string; email: string; is_business: boolean;
}
export interface InvoicingCustomer extends InvoicingCustomerInput { id: string }

export interface InvoicingProductInput {
  name: string; description: string; unit: string; vat_rate: string;
  price_basis: 'ht' | 'ttc'; price_ht?: string; price_ttc?: string;
}
export interface InvoicingProduct {
  id: string; name: string; description: string; unit: string; vat_rate: string;
  price_ht: string; price_ttc: string;
}

export interface InvoicingLineInput {
  name: string; desc: string; qty: string; unit: string; vat: string;
  price_basis: 'ht' | 'ttc'; price_ht?: string; price_ttc?: string;
}
export interface InvoicingInvoiceInput {
  customer: InvoicingCustomerInput; save_customer: boolean; issue_date: string;
  delivery_date?: string; due_date?: string; operation: string; payment_method: string;
  notes: string; lines: InvoicingLineInput[]; vat_exemption?: string;
}
export interface InvoicingSummary {
  id: string; number: string; kind: 'invoice' | 'credit'; year: number; issue_date: string;
  customer_name: string; total_ttc: string; ref_number: string | null;
}
export interface InvoicingLine {
  name: string; desc: string; qty: string; unit: string; price: string; vat: string; total: string;
}
export interface InvoicingInvoice {
  id: string; number: string; kind: 'invoice' | 'credit'; year: number; seq: number;
  issue_date: string; delivery_date: string | null; due_date: string | null;
  operation: string | null; payment_method: string | null; notes: string | null;
  seller: Record<string, unknown>; customer: Record<string, unknown>; lines: InvoicingLine[];
  total_ht: string; total_tva: string; total_ttc: string;
  ref_id: string | null; ref_number: string | null; ref_date: string | null; reason: string | null;
  creditable: Record<string, string>; credits: InvoicingSummary[];
}

async function invoicingJson<T>(path: string, init: { method?: string; body?: unknown } = {}, fallback = 'Request failed'): Promise<T> {
  const res = await apiFetch(`/invoicing${path}`, {
    method: init.method,
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
  });
  if (!res.ok) await failure(res, fallback);
  if (res.status === 204) return undefined as T;
  return res.json();
}

export async function getInvoicingStatus(): Promise<boolean> {
  try {
    const res = await apiFetch('/invoicing/status');
    return res.ok && (await res.json()).enabled === true;
  } catch {
    return false;
  }
}

export const getInvoicingCompany = () => invoicingJson<InvoicingCompany>('/company');
export const saveInvoicingCompany = (data: Partial<InvoicingCompany>) =>
  invoicingJson<InvoicingCompany>('/company', { method: 'PUT', body: data });
export const deleteInvoicingLogo = () => invoicingJson<InvoicingCompany>('/company/logo', { method: 'DELETE' });

export async function uploadInvoicingLogo(file: File): Promise<InvoicingCompany> {
  const send = () => {
    const form = new FormData();
    form.append('file', file);
    const token = getToken();
    return fetch(`${BASE}/invoicing/company/logo`, {
      method: 'PUT', body: form,
      headers: { 'Accept-Language': acceptLanguage(), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    });
  };
  let res = await send();
  if (res.status === 401 && (await tryRefresh())) res = await send();
  if (!res.ok) await failure(res, 'Upload failed');
  return res.json();
}

/** The sample invoice drawn from the form as it stands (not yet saved), for the live preview. */
export async function getInvoicingPreview(company: Partial<InvoicingCompany>): Promise<Blob> {
  const res = await apiFetch('/invoicing/company/preview.pdf', { method: 'POST', body: JSON.stringify(company) });
  if (!res.ok) await failure(res, 'Preview failed');
  return res.blob();
}

/** Every invoice and credit note as Factur-X PDF and XML, plus the file the import reads. */
export async function downloadInvoicingBackup(year?: number): Promise<Blob> {
  const res = await apiFetch(`/invoicing/backup.zip${year ? `?year=${year}` : ''}`);
  if (!res.ok) await failure(res, 'Download failed');
  return res.blob();
}

export interface InvoicingRestoreResult {
  invoices: number; skipped: number; customers: number; products: number; company: boolean;
}

/** Reads a backup ZIP back in: adds what is missing, changes nothing that exists. */
export async function importInvoicingBackup(file: File, overwriteCompany: boolean): Promise<InvoicingRestoreResult> {
  const send = () => {
    const form = new FormData();
    form.append('file', file);
    form.append('overwrite_company', overwriteCompany ? 'true' : 'false');
    const token = getToken();
    return fetch(`${BASE}/invoicing/backup/import`, {
      method: 'POST', body: form,
      headers: { 'Accept-Language': acceptLanguage(), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    });
  };
  let res = await send();
  if (res.status === 401 && (await tryRefresh())) res = await send();
  if (!res.ok) await failure(res, 'Import failed');
  return res.json();
}

export const getInvoicingCustomers = () => invoicingJson<InvoicingCustomer[]>('/customers');
export const createInvoicingCustomer = (data: InvoicingCustomerInput) =>
  invoicingJson<InvoicingCustomer>('/customers', { method: 'POST', body: data });
export const updateInvoicingCustomer = (id: string, data: InvoicingCustomerInput) =>
  invoicingJson<InvoicingCustomer>(`/customers/${id}`, { method: 'PUT', body: data });
export const deleteInvoicingCustomer = (id: string) => invoicingJson<void>(`/customers/${id}`, { method: 'DELETE' });

export const getInvoicingProducts = () => invoicingJson<InvoicingProduct[]>('/products');
export const createInvoicingProduct = (data: InvoicingProductInput) =>
  invoicingJson<InvoicingProduct>('/products', { method: 'POST', body: data });
export const updateInvoicingProduct = (id: string, data: InvoicingProductInput) =>
  invoicingJson<InvoicingProduct>(`/products/${id}`, { method: 'PUT', body: data });
export const deleteInvoicingProduct = (id: string) => invoicingJson<void>(`/products/${id}`, { method: 'DELETE' });

export const getInvoicingInvoices = (year?: number) =>
  invoicingJson<InvoicingSummary[]>(`/invoices${year ? `?year=${year}` : ''}`);
export const getInvoicingInvoice = (id: string) => invoicingJson<InvoicingInvoice>(`/invoices/${id}`);
export const createInvoicingInvoice = (data: InvoicingInvoiceInput) =>
  invoicingJson<InvoicingInvoice>('/invoices', { method: 'POST', body: data });
export const createInvoicingCredit = (id: string, data: { reason: string; issue_date?: string; lines: { index: number; qty: string }[] }) =>
  invoicingJson<InvoicingInvoice>(`/invoices/${id}/credit`, { method: 'POST', body: data });

export async function downloadInvoicingFile(id: string, kind: 'pdf' | 'xml'): Promise<Blob> {
  const res = await apiFetch(`/invoicing/invoices/${id}/${kind}`);
  if (!res.ok) await failure(res, 'Download failed');
  return res.blob();
}

// ── News (written in the admin editor) ───────────────────────────────────────

export interface RemoteNewsEntry extends NewsEntry { id: string; important?: boolean; }
export interface AdminNewsEntry extends RemoteNewsEntry { published: boolean; updated_at: string; }
export type NewsInput = NewsEntry & { published: boolean; important?: boolean };

export async function getPublicNews(): Promise<RemoteNewsEntry[]> {
  const res = await fetch(`${BASE}/public/news`, {
    headers: { 'Accept-Language': acceptLanguage() },
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
  });
  if (!res.ok) throw new Error('Failed to load news');
  return res.json();
}

export async function adminGetNews(): Promise<AdminNewsEntry[]> {
  const res = await apiFetch('/admin/news');
  if (!res.ok) throw new Error('Failed to load news');
  return res.json();
}

/** Creates the entry, or replaces the one with this id. */
export async function adminSaveNews(input: NewsInput, id?: string): Promise<AdminNewsEntry> {
  const res = await apiFetch(id ? `/admin/news/${id}` : '/admin/news', {
    method: id ? 'PUT' : 'POST',
    body: JSON.stringify(input),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(extractDetail(err, 'Failed to save news'));
  }
  return res.json();
}

export async function adminDeleteNews(id: string): Promise<void> {
  const res = await apiFetch(`/admin/news/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete news');
}
