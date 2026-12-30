# HivePulse — API Contract

Base URL: `http://<host>:8000/api/v1`

All endpoints require `Authorization: Bearer <access_token>` unless marked **public**.

A request without that header is refused with **401 `TOKEN_INVALID`**, in the error-envelope shape
below, exactly as a request carrying an invalid one is — the two are indistinguishable to a client,
so the one rule "refresh the token on 401" covers both. It used to be 422 with pydantic's array of
validation errors, because the header was declared as a required request field and FastAPI's own
validation answered before the dependency ran; a client refreshing on 401 sailed straight past it
(#482). An **expired** token is 401 `TOKEN_EXPIRED`.

---

## Table of Contents

1. [Conventions](#conventions)
2. [Auth](#auth)
3. [Users & Preferences](#users--preferences)
4. [Notifications](#notifications)
5. [Custom Field Definitions](#custom-field-definitions)
6. [Apiaries](#apiaries)
7. [QR Batches](#qr-batches)
8. [Hives](#hives)
9. [Inspections](#inspections)
10. [Home Summary](#home-summary)
11. [Planned Treatments](#planned-treatments)
12. [Beekeeping Year](#beekeeping-year)
13. [Moving Hives](#moving-hives)
14. [Sharing](#sharing)
15. [Offline Sync](#offline-sync)
16. [Stats](#stats)
17. [Export](#export)
18. [Public Dashboard](#public-dashboard)
19. [Hornet Tracker](#hornet-tracker)
20. [Admin](#admin)
21. [News](#news)
22. [Subscriptions](#subscriptions)
23. [Invoicing](#invoicing)
24. [Beta Programme](#beta-programme)
25. [Object Reference](#object-reference)
26. [Error Codes](#error-codes)

---

## Conventions

### Pagination

All list endpoints accept:

| Query param | Default | Description |
|-------------|---------|-------------|
| `page` | 1 | Page number |
| `per_page` | 20 | Items per page (max 100) |

List responses wrap items in:

```json
{
  "items": [],
  "total": 42,
  "page": 1,
  "per_page": 20,
  "pages": 3
}
```

### Dates & Times

- **Dates:** `YYYY-MM-DD`.
- **Datetimes:** UTC, ISO 8601, with microseconds and **without a `Z` or an offset** —
  `2026-09-13T13:18:13.734534`. They are naive: the value is UTC, the string does not say so.
  Decoding one with a strict ISO-8601 parser fails, which once broke login and every list against
  production while mock-based tests passed. iPhone uses `.hivePulseBackend`
  (`Network/BackendDateDecoding.swift`), never `.iso8601`.
- **The server's "today" is the UTC day.** It has to be: every stored timestamp is UTC, and a
  "today" from the server's own timezone would make the answer depend on where the process runs
  (#443). `app/clock.py` is the only place that reads the clock.
- **The UTC day is not the caller's day.** At 23:30 in Berlin the beekeeper is already on tomorrow
  and UTC is not. The server has no timezone for the account and does not guess, so **a client
  sends the day it means** wherever a date can be left out — `done_on`, `moved_on`, an
  inspection's `date`, a trap catch's `caught_on`. A server default is the fallback for a caller
  that sends nothing, not the expected path.
- **Every day a client sends is bounded**: not after tomorrow (UTC), not before 1900-01-01. The
  day of slack is deliberate — a caller east of UTC is already on tomorrow's date and must not be
  rejected for it. The floor catches a mistyped year (`1026`, `0226`) rather than any real record.

  This paragraph used to say the inspection `date` was validated that way while nothing in the
  backend checked it: a visit dated in the year 3000 was stored without complaint, and so was one
  dated 1026 (#446). The contract promised it first and the code followed later, which is the
  order this file exists to prevent.

### Localisation

The API returns error messages in the language indicated by the `Accept-Language` request header
(`en`, `fr`, `de`, `es`, `pl` — Polish was missing from this sentence long after it shipped
everywhere else). An unsupported tag falls back to English. All other user-facing strings (field
names, labels) are managed client-side, **except** the field names inside a validation message,
which the server has to translate because it is the one naming the field. The user's preferred
locale is stored on the user object.

### Error envelope

```json
{
  "detail": {
    "code": "HIVE_NOT_FOUND",
    "message": "No hive found with the given ID."
  }
}
```

The key is **`detail`**, because FastAPI wraps whatever is given to `HTTPException(detail=...)`
under that name and there is no exception handler that renames it.

This section said `error` from the beginning and the backend never sent it. The web client and
Android were written against the wire and read `detail`; the iPhone was written against this
document, so `message` never decoded and **every refusal there read "Unknown error"** — for two
years of entries in this file, and no test caught it because none assert on a message. Corrected
here rather than in the backend: two clients and their tests already speak `detail`, and a
rename would break them to match a sentence.

A few errors come from FastAPI itself rather than from us, and those carry a plain string:
`{"detail": "Not Found"}`. A client has to read both shapes.

Every error body in this document uses this shape.

### Validation errors (422)

A rejected field keeps **pydantic's array shape**, because the web client and Android were
written against it and read it already:

```json
{
  "detail": [
    {
      "type": "less_than_equal",
      "loc": ["body", "brood_frames"],
      "msg": "Brutrahmen: höchstens 10.",
      "input": 12,
      "ctx": {"le": 10}
    }
  ]
}
```

**`msg` is a finished sentence for the user, in the `Accept-Language` language**, naming the field
the way the interface names it. It used to be pydantic's own English — *"Input should be less than
or equal to 10"* — and `lib/api.ts` joins those straight into what the beekeeper reads, so a German
user who mistyped the frame count was shown an English sentence about input (#446). The rest of the
item is untouched, so a client that wants to mark the offending field still reads `loc`, and one
that wants its own wording still reads `type` and `ctx`.

`type` and `ctx` are pydantic's. A client should not parse `msg`.

**Authentication never arrives in this shape.** A missing, malformed, invalid or expired
`Authorization` header is a 401 with the error envelope above, not a 422 (#482).

### Value ranges

Anything outside these is refused with a 422. They exist to catch a typo, not to be clever: the
ceilings are generous for any real practice.

| Field | Range |
|---|---|
| `brood_frames`, `honey_frames` | 0–10 |
| `population_strength` | 1–3 |
| `varroa_level` | 0–3 |
| `varroa_count` | 0–1000 |
| `weight_kg` | 0–500 |
| `latitude` | −90 to 90 |
| `longitude` | −180 to 180 |
| a date a client **records** — `date`, `caught_on`, `done_on`, `moved_on`, `acquisition_date` | 1900-01-01 to tomorrow (UTC) — see **Dates & Times** |
| a date a client **plans** — `due_on` | 1900-01-01 to 31 December fifty years from now |
| trap catch `count` | 1–500 |
| hornet sighting `count` | 1–1000 |

A planned day has no ceiling at today: a treatment is due precisely in the future, and the bound
that is right for a visit would make planning impossible. It keeps the floor, and a far ceiling
for the same typo in the other direction (`3026` for `2026`).

`acquisition_date` is in the recorded list and was the one this table missed on the first pass: a
guard that knew four field names by heart passed while it sat unbounded in three schemas. The
guard now demands that *every* date in a request schema is bounded, or named with its reason.

`latitude` and `longitude` were bounded only on a hive move; an apiary, a sighting and a trap all
accepted `999` and put it on the **public** community map (#446).

---

## Auth

All auth endpoints are **public** (no token required).

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/register` | Create account |
| POST | `/auth/login` | Obtain token pair |
| POST | `/auth/social` | Sign in with an Apple or Google identity token |
| GET | `/auth/providers` | Which sign-in providers this server accepts |
| POST | `/auth/refresh` | Refresh access token |
| POST | `/auth/logout` | Invalidate refresh token |
| POST | `/auth/forgot-password` | Request a password-reset email |
| POST | `/auth/reset-password` | Set a new password using a reset token |

### POST `/auth/register`

**Request**
```json
{
  "email": "user@example.com",
  "password": "string (min 8 chars)",
  "name": "string",
  "locale": "en"
}
```

**Response 201**
```json
{
  "access_token": "string",
  "refresh_token": "string",
  "user": { /* User object */ }
}
```

### POST `/auth/login`

**Request**
```json
{
  "email": "user@example.com",
  "password": "string"
}
```

**Response 200** — same shape as register.

### POST `/auth/social`

Signs in with an identity token issued by Apple or Google. Creates the account on first use,
so there is no separate registration step.

**Request**
```json
{
  "provider": "apple" | "google",
  "id_token": "string",
  "name": "Ada Lovelace",
  "authorization_code": "string"
}
```

Invitations (see [Invitations](#invitations)) that were made out to the provider's verified address
before the account existed are attached to the account, so they show up under
`GET /shares/incoming` like one made to an existing account. They stay pending: nobody joins an
apiary without accepting.

`name` is optional and only used when the account is created. Apple sends a name exactly
once — in the authorization response of the very first sign-in, never in the token itself —
so the client has to pass it on or it is lost for good. Google carries the name in the token
and clients may omit the field.

`authorization_code` is optional and only read for `provider: "apple"`. It is the one-time
code from the same Apple authorization as the `id_token`. The server trades it for a refresh
token and keeps it, so that it can revoke the token when the account is deleted, which Apple
requires of every app that offers Sign in with Apple. A failed exchange never fails the
sign-in. The token is never returned to a client.

**Response 200** — same shape as register.

**Errors**

| Code | Meaning |
|------|---------|
| 401 `INVALID_IDENTITY_TOKEN` | Signature, issuer, audience or expiry did not check out |
| 401 `EMAIL_NOT_VERIFIED` | The provider did not vouch for the address |
| 503 `SOCIAL_SIGN_IN_UNCONFIGURED` | The server has no client IDs for this provider |

**How an account is found**

The provider's subject identifier (`sub`) is the key, not the email address: an Apple user
can hide their address behind a relay, and addresses change hands. The `sub` never changes
for the same person and app.

When a `sub` arrives that is unknown but the verified email matches an existing account, the
two are linked and the user keeps their hives. The address must be verified by the provider,
or anybody who can register an unverified address at either provider could walk into a
stranger's account.

**What the server must be told**

`GOOGLE_CLIENT_IDS` and `APPLE_CLIENT_IDS` (comma-separated) list the audiences a token may
carry — one per platform. A token whose `aud` is not on the list is refused, which is what
stops a token minted for an unrelated app from working here.

### GET `/auth/providers`

Public. Tells a client which providers are configured and under which client ID, so that
nothing has to carry a copy of it.

**Response 200**
```json
{
  "google": { "client_id": "1057...apps.googleusercontent.com" },
  "apple": { "client_id": "com.hivepulse.app" }
}
```

A provider the server cannot verify tokens for is `null`, and the client hides its button.
That way the buttons appear everywhere the moment the server is configured, with no client
release — and a button can never offer a sign-in the server would reject.

Client IDs are public by design: Google's sits in the markup of every page showing its
button, Apple's is the bundle identifier. The client *secret* takes no part in this flow and
is never sent anywhere.

### POST `/auth/refresh`

**Request**
```json
{ "refresh_token": "string" }
```

**Response 200**
```json
{ "access_token": "string" }
```

### POST `/auth/logout`

**Request**
```json
{ "refresh_token": "string" }
```

**Response 204** — no body.

---

### POST `/auth/forgot-password`

Sends a password-reset email containing a single-use link. Always returns 204 regardless of whether the email is registered (prevents user enumeration). The reset link is valid for 15 minutes.

**Request**
```json
{ "email": "user@example.com" }
```

**Response 204** — no body.

---

### POST `/auth/reset-password`

Sets a new password. The token is the value from the reset link. On success all existing refresh tokens for the user are revoked.

**Request**
```json
{
  "token": "string",
  "new_password": "string (min 8 chars)"
}
```

**Response 204** — no body.

**Errors**

| Code | HTTP | Meaning |
|------|------|---------|
| `RESET_TOKEN_INVALID` | 400 | Token not found, already used, or expired |
| `VALIDATION_ERROR` | 422 | Password too short |

---

## Users & Preferences

| Method | Path | Description |
|--------|------|-------------|
| GET | `/users/me` | Get own profile |
| PUT | `/users/me` | Update profile |
| DELETE | `/users/me` | Delete the account and everything in it |

### User object

```json
{
  "id": "uuid",
  "email": "string",
  "name": "string",
  "locale": "en | fr | de | es",
  "has_password": true,
  "created_at": "datetime"
}
```

`has_password` is `false` for an account created through Apple or Google, which has no
password at all. Clients use it to show "Change password" only where there is something to
change.

### PUT `/users/me`

All fields optional.

```json
{
  "name": "string",
  "locale": "en | fr | de | es",
  "password": "string (min 8 chars)",
  "current_password": "string"
}
```

Changing the password needs `current_password`. An account without a password has none to
check against, so asking to change it is refused with **400 `NO_PASSWORD_SET`** rather than
failing: such an account sets a password through `/auth/forgot-password`, which proves control
of the mailbox, instead of through an access token that may have been lifted.

### DELETE `/users/me`

Deletes the account, its apiaries, hives and inspections. **204**, no body.

What the account shared with others is not deleted with it: see
[When an owner deletes their account](#when-an-owner-deletes-their-account).

If the account was signed in through Apple with an `authorization_code` (see
`POST /auth/social`), the server first revokes the stored Apple token, as Apple requires.
That call is best effort: when Apple is unreachable or refuses, the account is deleted anyway,
because nobody's right to delete their own data may depend on a third party answering.

### GET `/users/me/reminder`

Returns the current user's inspection reminder preferences.

The season is a first and a last month (1–12), both included; a first month after the last one is a season
across the new year. Clients show "all year" for any pair that covers twelve months and save it as 1 and 12.

**Response 200**
```json
{
  "reminder_enabled": true,
  "reminder_interval_days": 7,
  "reminder_season_start": 4,
  "reminder_season_end": 8,
  "reminder_email_enabled": false,
  "push_token_apns": null,
  "push_token_fcm": null
}
```

### PUT `/users/me/reminder`

Updates reminder preferences. All fields optional.

**Request**
```json
{
  "reminder_enabled": false,
  "reminder_interval_days": 14,
  "reminder_season_start": 3,
  "reminder_season_end": 9,
  "reminder_email_enabled": true
}
```

**Response 200** — same shape as GET.

`reminder_email_enabled` (default `false`) is an independent delivery channel, additive to push: if `true`, `POST /notifications/send-reminders` emails the user (via Resend, to their account email — no separate address to manage) whenever they have overdue hives, regardless of whether a push token is registered. A user can have both channels on at once and receives both. This is the only reminder channel available to web-only users, since push tokens are only ever registered by the iOS/Android apps (`POST /users/me/push-token`) — there is no browser-push mechanism. Account settings (including reminder prefs) are already shared across web/iOS/Android: it's the same user record regardless of which client reads or writes it.

### POST `/users/me/push-token`

Registers or replaces a device push token.

**Request**
```json
{
  "platform": "ios | android",
  "token": "string"
}
```

**Response 200**
```json
{ "ok": true }
```

---

## Notifications

| Method | Path | Description |
|--------|------|-------------|
| GET | `/notifications/send-reminders` | The daily run (Vercel Cron) |
| POST | `/notifications/send-reminders` | The same run by hand |

### POST `/notifications/send-reminders`

Protected by `X-Cron-Secret` header. The run by hand (GitHub → Actions → "Send Inspection
Reminders"). Returns 401 if the header is missing or incorrect.

`GET` on the same path is what Vercel Cron calls daily at 06:00 UTC (`vercel.json`, production
only), with `Authorization: Bearer <CRON_SECRET>`; same work, same response. It checks in with the
Sentry cron monitor `send-reminders`, which raises an issue when a morning is missed.

An account is reminded at most once in 20 hours, however often the run is started; `sent` counts
only those reminded by this run.

A reminder counts only when at least one channel (FCM, APNs or email) accepted it. When none did,
the account is counted in `failed` instead of `sent` and is **not** marked as reminded, so the next
run tries again.

For each eligible user (enabled, in season, has overdue hives) with a registered push token, sends a push notification (FCM for Android, APNs for iPhone). Independently, for each eligible user with `reminder_email_enabled = true`, sends a real email via Resend regardless of push-token state. A user with both a push token and `reminder_email_enabled = true` receives both.

**Request headers**
```
X-Cron-Secret: <secret>
```

**Response 200**
```json
{
  "sent": 3,
  "failed": 0,
  "skipped_off_season": 12,
  "skipped_disabled": 1,
  "skipped_no_channel": 5,
  "subscriptions_lapsed": 0
}
```

`subscriptions_lapsed`: supporters whose subscription had quietly ended. Everything about entitlements is event-driven, which works until an event does not arrive — a deploy at the wrong moment is enough — so this run also checks the cached flag against the records. It lives on this endpoint rather than a cron of its own because this one already runs daily and an extra schedule is an extra thing to forget; the cost is that the endpoint does slightly more than its name says. See [Subscriptions](#subscriptions).

`skipped_no_channel` (renamed from `skipped_no_token`): counts users who are enabled and in-season but have neither a push token nor `reminder_email_enabled`, so there is no channel to notify them through.

---

## Custom Field Definitions

Custom fields extend the built-in hive and inspection fields. Definitions are scoped either to the **user** (apply to all hives/inspections) or to a specific **apiary** (apply only within that location). When rendering a form, merge user-scope and apiary-scope definitions; apiary-scope takes precedence on name conflicts.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/field-definitions` | List all definitions (user-scope) |
| POST | `/field-definitions` | Create user-scope definition |
| PUT | `/field-definitions/{id}` | Update definition |
| DELETE | `/field-definitions/{id}` | Delete definition |
| GET | `/apiaries/{id}/field-definitions` | List apiary-scope definitions |
| POST | `/apiaries/{id}/field-definitions` | Create apiary-scope definition |
| PUT | `/apiaries/{id}/field-definitions/{fid}` | Update apiary-scope definition |
| DELETE | `/apiaries/{id}/field-definitions/{fid}` | Delete apiary-scope definition |

### FieldDefinition object

```json
{
  "id": "uuid",
  "scope": "user | apiary",
  "apiary_id": "uuid | null",
  "target": "hive | inspection",
  "name": "string",
  "type": "text | number | boolean | date | select",
  "options": ["string"],
  "required": false,
  "default_value": "any | null",
  "sort_order": 0
}
```

`options` is only used when `type` is `select`.

### POST `/field-definitions` — Request body

```json
{
  "target": "hive | inspection",
  "name": "string",
  "type": "text | number | boolean | date | select",
  "options": ["string"],
  "required": false,
  "default_value": null,
  "sort_order": 0
}
```

---

## Apiaries

An apiary is a named location. Hives belong to exactly one apiary.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/apiaries` | List apiaries |
| POST | `/apiaries` | Create apiary |
| GET | `/apiaries/{id}` | Get apiary detail |
| PUT | `/apiaries/{id}` | Update apiary |
| DELETE | `/apiaries/{id}` | Delete apiary (must have no hives) |

### Apiary object

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string | null",
  "latitude": "float | null",
  "longitude": "float | null",
  "address": "string | null",
  "hive_count": 3,
  "is_public": false,
  "access": "owner | shared | partial",
  "owner_name": "string | null",
  "created_at": "datetime"
}
```

`access` and `owner_name` are explained under [Sharing](#sharing): `owner_name` is `null` for the
caller's own apiaries, and `hive_count` counts only the hives the caller can see.

`is_public` controls whether this apiary appears on the public map. Defaults to `false` (opt-in). Apiaries with `is_public = false` are invisible to the public endpoints even if they have GPS coordinates.

If a public apiary has an `address` but no `latitude`/`longitude`, the server forward-geocodes the address on create/update and stores the result in `latitude`/`longitude` — this is what lets address-only apiaries (the common case for web-created ones) still appear as pins in `GET /public/stats`. If geocoding fails (unmatched address, upstream outage), the apiary keeps `latitude`/`longitude = null` and is simply omitted from the pin list until its address is corrected and saved again.

### POST / PUT `/apiaries` — Request body

```json
{
  "name": "Garden apiary",
  "description": "string | null",
  "latitude": 48.8566,
  "longitude": 2.3522,
  "address": "string | null",
  "is_public": false
}
```

---

## QR Batches

QR codes are generated in advance ("pre-printed"), before any hive exists. Each token in a batch is an unlinked UUID. When a user scans an unlinked token for the first time, the app starts the hive initialisation wizard.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/qr-batches` | List batches |
| POST | `/qr-batches` | Generate a new batch |
| GET | `/qr-batches/{id}` | Get batch with all tokens |
| GET | `/qr-batches/{id}/pdf` | Download printable PDF (`application/pdf`) |
| DELETE | `/qr-batches/{id}` | Delete a batch none of whose codes is attached to a hive |

### DELETE `/qr-batches/{id}`

**204**, no body. Deletes the batch and all its codes.

**409 `QR_BATCH_IN_USE`** when at least one code of the batch is attached to a hive: scanning
that sticker is how the hive is found again, so the batch stays until the hives are gone. The
`linked_count` of the batch summary says in advance whether deleting can succeed, which lets a
client hide or disable the action instead of offering one that is going to be refused.
**404 `QR_BATCH_NOT_FOUND`** for a batch that is not the caller's.

### POST `/qr-batches` — Request body

```json
{ "count": 5 }
```

`count` must be between 1 and 50.

### QrBatch object

```json
{
  "id": "uuid",
  "count": 5,
  "created_at": "datetime",
  "tokens": [
    {
      "token": "string (uuid)",
      "linked_hive_id": "uuid | null"
    }
  ]
}
```

The PDF endpoint returns a printable A4 document with one QR code per label.

---

## Hives

### Scan / resolve a QR token

| Method | Path | Description |
|--------|------|-------------|
| GET | `/hives/by-qr/{token}` | Resolve QR token |

**Response — token is linked**

HTTP 200, returns the full Hive object.

**Response — token exists but is unlinked**

HTTP 200:
```json
{ "status": "unlinked", "token": "string" }
```

The app should start the hive initialisation wizard and call `POST /hives/initialize`.

**Response — token unknown**

HTTP 404, error code `QR_TOKEN_NOT_FOUND`.

---

### Hive CRUD

| Method | Path | Description |
|--------|------|-------------|
| GET | `/apiaries/{id}/hives` | List hives in an apiary |
| POST | `/apiaries/{id}/hives` | Create a hive (auto-generates QR token) |
| POST | `/hives/initialize` | Link an existing QR token to a new hive (mobile) |
| GET | `/hives/{id}` | Get hive detail |
| PUT | `/hives/{id}` | Update hive |
| DELETE | `/hives/{id}` | Delete hive and all inspections |
| GET | `/hives/{id}/qr` | Get QR image (`image/png`) |

### Hive object

```json
{
  "id": "uuid",
  "qr_token": "string",
  "apiary_id": "uuid",
  "name": "string",
  "hive_type": "langstroth | dadant | top_bar | warre | other",
  "latitude": "float | null",
  "longitude": "float | null",
  "acquisition_date": "date | null",
  "notes": "string | null",
  "custom_fields": {
    "<field_definition_id>": "value"
  },
  "initialized_at": "datetime",
  "last_inspection_at": "datetime | null",
  "access": "owner | shared",
  "created_at": "datetime"
}
```

### POST `/apiaries/{id}/hives` — Request body

Creates a hive without a pre-printed QR token. A QR token UUID is auto-generated and attached. Used by the web dashboard.

```json
{
  "name": "Hive 3",
  "hive_type": "langstroth",
  "acquisition_date": "2026-04-01",
  "notes": "string | null"
}
```

**Response 201** — full Hive object.

---

### POST `/hives/initialize` — Request body

GPS coordinates are captured by the mobile app on the first scan and sent here.

```json
{
  "qr_token": "string",
  "apiary_id": "uuid",
  "name": "Hive 3",
  "hive_type": "langstroth",
  "latitude": 48.8566,
  "longitude": 2.3522,
  "acquisition_date": "2026-04-01",
  "notes": "string | null",
  "custom_fields": {}
}
```

**Response 201** — full Hive object.

Errors: `QR_TOKEN_NOT_FOUND`, `QR_TOKEN_ALREADY_LINKED`.

### PUT `/hives/{id}` — Request body

All fields optional.

```json
{
  "apiary_id": "uuid",
  "name": "string",
  "hive_type": "langstroth | dadant | top_bar | warre | other",
  "latitude": "float | null",
  "longitude": "float | null",
  "acquisition_date": "date | null",
  "notes": "string | null",
  "custom_fields": {}
}
```

---

## Inspections

| Method | Path | Description |
|--------|------|-------------|
| GET | `/hives/{id}/inspections` | List inspections (paginated, newest first) |
| POST | `/hives/{id}/inspections` | Add inspection |
| GET | `/inspections/{id}` | Get single inspection |
| PUT | `/inspections/{id}` | Update inspection |
| DELETE | `/inspections/{id}` | Delete inspection |

### Inspection object

```json
{
  "id": "uuid",
  "hive_id": "uuid",
  "date": "2026-04-23",
  "queen_seen": "boolean | null",
  "queen_color": "white | yellow | red | green | blue | null",
  "brood_frames": "integer 0–10 | null",
  "honey_frames": "integer 0–10 | null",
  "mood": "calm | nervous | aggressive | null",
  "population_strength": "integer 1–3 | null",
  "varroa_level": "integer 0–3 | null",
  "varroa_count": "integer | null",
  "swarm_cells_seen": "boolean | null",
  "treatment_applied": "string | null",
  "feeding_done": "boolean | null",
  "feeding_type": "string | null",
  "weight_kg": "float | null",
  "notes": "string | null",
  "custom_fields": {
    "<field_definition_id>": "value"
  },
  "created_by_name": "string | null",
  "created_at": "datetime"
}
```

`created_by_name` is who recorded the inspection, so that two people working on one hive can see
who did what. `null` for records made before sharing existed, or whose author has deleted their
account.

### Rating scales

| Field | Values | Meaning |
|-------|--------|---------|
| `population_strength` | 1, 2, 3 | weak, medium, strong (subjective colony strength) |
| `varroa_level` | 0, 1, 2, 3 | none, low, medium, high (subjective mite load) |

Clients show these as word choices, not numbers. `varroa_count` is the retired mite count: it is still returned for older inspections, and a client that sends only `varroa_count` gets `varroa_level` derived from it (0 → 0, 1–2 → 1, 3–5 → 2, > 5 → 3). When both are sent, `varroa_level` wins. Migration 011 backfilled `varroa_level` the same way and rescaled `population_strength` from 1–5 (1–2 → 1, 3 → 2, 4–5 → 3).

### Queen color — SICAMM year cycle

| Color | Years ending |
|-------|-------------|
| White | 1 or 6 |
| Yellow | 2 or 7 |
| Red | 3 or 8 |
| Green | 4 or 9 |
| Blue | 5 or 0 |

### POST / PUT `/hives/{id}/inspections` — Request body

All inspection fields are optional. Send only what was recorded during the visit.

```json
{
  "date": "2026-04-23",
  "queen_seen": true,
  "queen_color": "white",
  "brood_frames": 4,
  "honey_frames": 3,
  "mood": "calm",
  "population_strength": 2,
  "varroa_level": 1,
  "swarm_cells_seen": false,
  "treatment_applied": "Oxalic acid",
  "feeding_done": false,
  "feeding_type": null,
  "weight_kg": 34.5,
  "notes": "Free text notes",
  "custom_fields": {},
  "client_id": "6f1c0f3e-9a1e-4c0a-9a5b-1e2d3c4b5a6f"
}
```

#### `client_id` — safe retries for offline clients

`client_id` is optional and only meaningful on **POST**. An app that records an inspection
without a connection queues it and retries later; a retry that is sent after the server
already stored the first attempt would otherwise create a duplicate.

- The client generates a UUID once per recorded inspection and reuses it for every retry.
- The first POST stores it and returns `201`.
- A later POST with the same `client_id` **for the same hive** does not create a second
  inspection: it returns the stored one with `200` and leaves it unchanged.
- Omitting `client_id` keeps the old behaviour — every POST creates an inspection.
- `client_id` is echoed in `InspectionOut` so a client can match a queued entry to the
  stored one; it is at most 64 characters.

---

## Home Summary

What a beekeeper wants to know on opening the app: what is due, how the hives are, what is
coming up. One request, so the three clients show the same thing.

### GET `/home`

Everything the caller can see, including hives other beekeepers shared with them.

```json
{
  "today": "2026-10-07",
  "in_season": true,
  "apiary_count": 3,
  "hive_count": 12,
  "inspections": {
    "interval_days": 7,
    "overdue_count": 2,
    "due_soon_count": 3,
    "next": [
      { "hive_id": "uuid", "hive_name": "string", "apiary_name": "string",
        "last_inspection_on": "2026-09-28 | null", "due_on": "2026-10-05", "overdue_days": 2 }
    ]
  },
  "health": {
    "ok": 7, "watch": 2, "alert": 1, "unknown": 2,
    "attention": [
      { "hive_id": "uuid", "hive_name": "string", "apiary_name": "string",
        "status": "alert | watch", "reasons": ["varroa_high", "swarm_cells"] }
    ]
  },
  "treatments": {
    "open_count": 4,
    "overdue_count": 1,
    "upcoming": [ <PlannedTreatment> ]
  },
  "ad": null
}
```

**Inspections.** A hive is due `interval_days` after its last inspection (the day entered on the
inspection, not the day it was typed in). `interval_days` is the user's reminder interval from
`/users/me/reminder`, so the reminders and this screen agree. A hive that was never inspected is due
that many days after it was created. `overdue_count` counts hives due before `today`;
`due_soon_count` those due within the next three days. `next` is the five hives due soonest,
overdue ones first. `in_season` says whether `today` lies in the user's reminder season; the lists
are filled either way, and a client may soften them outside the season.

**Health** is read from each hive's latest inspection:

| Status | When |
|--------|------|
| `alert` | varroa level 3, swarm cells seen, or an aggressive mood |
| `watch` | varroa level 2, a nervous mood, or the queen not seen |
| `unknown` | never inspected |
| `ok` | everything else |

`reasons` of an attention entry: `varroa_high`, `swarm_cells`, `aggressive`, `varroa_medium`,
`nervous`, `queen_not_seen`. `attention` lists up to five hives that are `alert` or `watch`, alerts
first.

**Treatments.** `open_count` is every planned treatment not yet done, `overdue_count` those due before
`today`. `upcoming` is up to five open ones due within thirty days, overdue ones first.

**`ad`** is `null` unless the operator switched an announcement on, then
`{ "id": "string", "label": "string", "title": "string", "body": "string", "url": "string | null" }`.
Clients show it as a card that carries its `label` (for example "Ad") and say nothing when it is
`null`. No advertising SDK is involved: it is text the server sends.

---

## Planned Treatments

A treatment that is going to happen: which product, for which hive or apiary, by when. Recording
a treatment that has happened stays what it was, the `treatment_applied` text of an inspection.

### POST `/treatments`

```json
{
  "hive_id": "uuid",
  "product": "Formic acid 60%",
  "due_on": "2026-08-20",
  "note": "string | null",
  "amount": "2 \u00d7 15 ml per colony | null",
  "withdrawal_days": 0
}
```

Exactly one of `hive_id` and `apiary_id` (a treatment for all hives of an apiary). `product` up to
200 characters, `note` up to 2000, `amount` up to 100. **201** with a
[PlannedTreatment](#plannedtreatment-object).

#### `amount` and `withdrawal_days`, and why they are text and a number

Both exist for the treatment record (#477), where the quantity of the medicine is not decoration:
the German record of veterinary medicines (§§ 1–2 Tierhalter-Arzneimittelanwendungs- und
Nachweisverordnung, Art. 108(5) of EU Regulation 2019/6) names it explicitly, and the equivalent
elsewhere in the EU comes from the same regulation.

`amount` is **free text, not a number with a unit.** Beekeepers write a dose the way the product
is applied — "2 × 15 ml per colony", "60 g", "one strip per 5 frames" — and forcing that into a
number would either lose the meaning or be filled in wrongly. The record wants what was really
given, not something tidy.

Both are **optional**, including on treatments recorded before they existed. The record prints a
blank where one is missing and says how many entries are incomplete, rather than refusing to
exist: a document that shows its gaps tells a beekeeper what to go and fill in, while one that
will not print tells them nothing.

Whoever may work on the hive may plan a treatment for it; for an apiary, whoever may edit it (not
somebody who has only single hives of it).

| Error | Meaning |
|-------|---------|
| 404 `HIVE_NOT_FOUND` / `APIARY_NOT_FOUND` | Not visible to the caller |
| 403 `OWNER_ONLY` | Apiary seen only through single shared hives |
| 422 | Neither or both targets, or an empty product |

### GET `/treatments`

Optional `status` (`open` | `done`, default `open`), `hive_id`, `apiary_id`. Open ones by due date,
done ones newest first. Only what the caller can see. Array of
[PlannedTreatment](#plannedtreatment-object).

### PUT `/treatments/{id}`

Change `product`, `due_on` or `note`. **200** with the treatment. 404 `TREATMENT_NOT_FOUND` when it is
not visible to the caller.

### POST `/treatments/{id}/done`

```json
{ "done_on": "2026-08-21" }
```

`done_on` may not lie in the future (one day of slack for time zones). Marking it done again
changes the day. Omitted, it falls back to the server's **UTC** day — so the clients send their own local
date instead, because after about 22:00 in Europe the two are not the same day (#443).
**200** with the treatment. To undo, `POST /treatments/{id}/reopen`: **200**, `done_on` becomes `null`.

**Marking it done freezes how many colonies it covered** into `hive_count_treated` — one for a
hive, the apiary's current hive count for an apiary. This is not a convenience: a record assembled
later would count the colonies that exist *then*. A beekeeper who treats ten colonies in August
and gives three away in October would get a document claiming they treated seven, which is a false
statement in a record an authority may ask to see. Reopening clears it again, so the number only
ever exists alongside a date it belongs to.

### DELETE `/treatments/{id}`

**204.** Anyone who may plan it may delete it.

### GET `/apiaries/{id}/treatment-record`

`?year=2026` (defaults to the current year). Requires `Authorization: Bearer <access_token>`.

Returns a **PDF**: every treatment of that apiary carried out in that year, as one document to
print and keep. `Content-Type: application/pdf`, `Content-Disposition: attachment` with a file
name carrying the apiary and the year.

Part of the supporter subscription — 403 `SUPPORTER_REQUIRED` otherwise, judged by the **apiary's
owner**, so somebody invited onto an apiary can print the record of the person who pays.

| Error | Meaning |
|-------|---------|
| 404 `APIARY_NOT_FOUND` | Not visible to the caller |
| 403 `SUPPORTER_REQUIRED` | The apiary's owner has no subscription |
| 422 | `year` outside 2000–2100 |

A year with nothing carried out still returns a PDF, with the heading and an empty table. An empty
record is an answer — "nothing was treated here in 2026" is exactly what somebody may need to show.

#### What the document is, and what it is not

It contains what the record of veterinary medicines asks for: the beekeeper's name, the apiary and
its location, the year, and per treatment the product, the amount, the number of colonies, the
planned and the actual date, the withdrawal period and who recorded it. The varroa readings around
each treatment are printed with it, because they are the reason a treatment happened.

**It is a document to keep, not a claim of compliance.** The regulation lets the record be loose
leaves and allows an electronic one only where the data cannot be altered afterwards — which a
document regenerated from rows somebody can still edit is not. So HivePulse prints the record,
dated, and the beekeeper keeps it for the five years the regulation asks for, exactly as they
would keep a paper one. Nothing in the product claims it is itself a legally compliant electronic
record, and nothing should start to.

### PlannedTreatment object

```json
{
  "id": "uuid",
  "target": { "type": "hive | apiary", "id": "uuid", "name": "string" },
  "apiary_name": "string | null",
  "product": "string",
  "due_on": "2026-08-20",
  "note": "string | null",
  "amount": "string | null",
  "withdrawal_days": 0,
  "done_on": "date | null",
  "hive_count_treated": 0,
  "overdue": false,
  "created_by_name": "string | null",
  "created_at": "datetime"
}
```

`hive_count_treated` is null while the treatment is open and carries the frozen count once it is
done (see above). `amount` and `withdrawal_days` are null on anything recorded before they
existed.

`apiary_name` is set when the target is a hive. `overdue` is true for an open treatment due before
today. A treatment follows its target: when a hive moves it goes with it, and it is deleted with the
hive or apiary.

---

## Beekeeping Year

A timeline of what a beekeeper does when: feeding with candy in February, the first inspections, swarm
control at least every nine days, drone frames against varroa, when to move for which honey and when to
extract it, preparing for winter. The three clients show the same endless timeline.

The content lives on the server (`backend/app/beekeeping_year.py`, five languages) and is written for a
reference region, central Germany. It is moved earlier or later for the beekeeper's own place. The dates
are guide values from usual beekeeping practice, not rules: bloom and weather decide, and medicines are
subject to the approvals of the country. Clients say so under the timeline.

### GET `/users/me/region`, PUT `/users/me/region`

```json
{
  "country": "DE",
  "postal_code": "20095",
  "latitude": 53.55,
  "longitude": 9.99,
  "adjust_days": 0,
  "shift_days": 15,
  "source": "postal_code",
  "located": true
}
```

PUT takes any of `country` (two letters, an empty string clears), `postal_code` (an empty string clears) and
`adjust_days` (-28 to 28). When the country or the postal code changes, the postal code is looked up once
(Nominatim) and only the position is kept. `source` says where the position comes from: `postal_code`, else
`apiary` (the first of the caller's apiaries that has a position), else `default` (no position, no shift).
`located` is `false` when a postal code was given that could not be found; the caller is then on the apiary
or the default, and a client should say so.

`shift_days` is how far the reference dates move: positive is later. It is about four days per degree of
latitude and four per five degrees of longitude against Frankfurt (Hopkins' bioclimatic law), capped at 30
days, plus `adjust_days`. Altitude is not known from a postal code, which is what `adjust_days` is for.

### GET `/calendar`

Query: `from` (date, default the first of this month), `days` (1 to 800, default 120), `lang` (`en`, `de`,
`fr`, `es`; default `Accept-Language`, then the account's language).

```json
{
  "region": { "...": "as above" },
  "today": "2026-10-07",
  "start": "2026-10-01",
  "end": "2027-01-28",
  "entries": [
    { "key": "winter-prep", "category": "winter", "title": "string", "body": "string",
      "start": "2026-10-01", "end": "2026-11-20", "interval_days": null, "honey": null, "active": true }
  ]
}
```

Entries are sorted by start. An entry is repeated for every year the window reaches, so a client builds an
endless timeline by asking for the next window (`from` = the previous `end` + 1) when the user scrolls, and
the previous one when they scroll up. `interval_days` is set for a task that repeats within the entry (swarm
control: 9). `honey` is a forage key (`rapeseed`, `acacia`, `linden`, `chestnut`, `fir`, `heather`,
`sunflower`, `lavender`) when the entry is about one kind of honey. `category` is one of `inspection`,
`swarm`, `feeding`, `varroa`, `harvest`, `migration`, `bloom`, `care`, `winter`.

### The questionnaire — why it exists

The 38 entries and their dates were written once, for central Germany, and moved elsewhere by a
formula. Nobody has checked them against what beekeepers in those places actually do. The
questionnaire collects that, from anybody, without an account — a beekeeper who is asked to rate a
calendar should not have to register first — and the answers turn into corrections an admin
approves.

What is stored is deliberately thin: the country, a position **rounded to one decimal place**
(about 11 km, enough for a region and too coarse for an apiary), optionally the years of
experience, and the ratings. No name, no address, no exact postal code, no account link. The
postal code is looked up once and then dropped.

### GET `/public/calendar`

The same timeline as `GET /calendar`, without a token, so the questionnaire can show what it asks
about. No `from`/`days` window: it returns every entry of one reference year, which is what a
questionnaire rates.

Query: `lang` (`en`, `de`, `fr`, `es`, `pl`; default `Accept-Language`), `country` (two letters) and
`postal_code` — both optional, and given together they shift the dates to that place so the
beekeeper rates the dates they would actually see.

```json
{
  "shift_days": 15,
  "located": true,
  "entries": [
    { "key": "winter-rest", "category": "winter", "title": "string", "body": "string",
      "start": "2026-01-01", "end": "2026-02-10", "interval_days": null, "honey": null }
  ]
}
```

`located` is `false` when a country and postal code were given but could not be looked up; the
dates are then unshifted and a client should say so. There is no `region` object and no `active`
flag — nobody is signed in, and the questionnaire is not a calendar.

### POST `/public/calendar/feedback`

```json
{
  "country": "DE",
  "postal_code": "20095",
  "device_id": "a client-generated opaque string, at least 16 characters",
  "years_keeping": 12,
  "ratings": [
    { "key": "winter-rest", "verdict": "fits" },
    { "key": "candy-feeding", "verdict": "too_early", "shift_days": 14, "note": "Usually mid-February here." }
  ]
}
```

`country` and `postal_code` are **required** — a rating without a place cannot be weighted and is
worth nothing. `device_id` is required and is hashed before it is stored; it is what makes a
second submission from the same browser replace the first instead of counting twice.
`years_keeping` is optional, 0 to 80.

`ratings` holds between 1 and 60 ratings, at most one per entry — they are ratings, not entries, and the two were worth telling apart. `key` must be one of the keys `GET /public/calendar` returned.
`verdict` is one of:

| verdict | meaning |
|---|---|
| `fits` | the dates match what the beekeeper does |
| `too_early` | it happens later there |
| `too_late` | it happens earlier there |
| `wrong` | the entry does not apply there at all |

`shift_days` (-120 to 120) is optional and only meaningful with `too_early` or `too_late`; it is
**how far** the entry is off, in days.

**The direction is the verdict's, not the number's.** `too_early` says the calendar is too early,
so the entry belongs later: the server reads the number as `+abs(shift_days)` for `too_early` and
`-abs(shift_days)` for `too_late`, and ignores the sign it was sent. A sign therefore carries no
information, and a client that has it backwards still sends usable data. That is the point of
normalising rather than rejecting: the correction is a median, and one client with the sign the
wrong way round would pull a group that agrees back towards zero — a correction nobody proposed,
which an admin would be shown and could approve.

`note` is optional free text, at most 500 characters, and is shown to admins only — never to other
users.

Response `201`:

```json
{ "accepted": 12, "replaced": 3, "located": true }
```

`replaced` counts the entries this device had already rated. `located` is `false` when the postal
code could not be looked up — the ratings are then **rejected**, because an unplaceable rating is
the one thing this endpoint cannot use:

```json
{ "detail": { "code": "POSTAL_CODE_NOT_FOUND", "message": "…" } }
```

Rate limited to 5 submissions per hour per client address.

### How ratings become proposals

Nothing a beekeeper submits changes what anybody sees. A background aggregation groups the ratings
of one entry by place and offers the result to the admins:

- ratings for the same entry within **150 km** of each other form a group;
- a group needs at least **5** ratings before it is offered at all;
- the proposed correction is the **median** of the submitted `shift_days` of the `too_early` and
  `too_late` ratings in that group, so one strong opinion cannot carry it. The signs were already
  normalised to their verdicts when the ratings were stored, so the median is of numbers that all
  mean what they say;
- a group whose majority says `wrong` proposes hiding the entry in that region instead.

Only an admin decision has an effect. See [Admin](#admin) for the queue.

### GET `/calendar` and the approved corrections

An approved correction is applied on top of `shift_days`, per entry, for callers whose position is
inside its radius. A calendar entry therefore gains two fields:

```json
{ "key": "candy-feeding", "regional_shift_days": -7, "rating_count": 11 }
```

`regional_shift_days` is 0 when no approved correction covers the caller's place. `rating_count` is
how many ratings the approved correction rests on, so a client can say *"11 beekeepers in your
region put this a week earlier"*. An entry hidden for a region is left out of `entries` entirely.

---

## Moving Hives

Migratory beekeepers take their hives to where something is in bloom: acacia in May, fir in
June, heather in August. Moving hives is a function of its own, not an edit of the hive: it
moves several hives at once, records when and for which forage, and keeps the history so the
journey of a hive, and of all hives, can be seen on a map.

A move needs a connection. Unlike an inspection it is not queued while offline.

### POST `/hives/move`

Owner only: every hive must stand in an apiary owned by the caller, and so must the target.
Nothing is moved unless all of it can be.

```json
{
  "hive_ids": ["uuid", "uuid"],
  "to_apiary_id": "uuid",
  "new_apiary": { "name": "Schwarzwald Tanne", "address": "Titisee", "latitude": 47.9, "longitude": 8.1 },
  "moved_on": "2026-06-14",
  "forage": "fir",
  "note": "string | null"
}
```

* Exactly one of `to_apiary_id` and `new_apiary`. A new apiary is created for the caller; `address`,
  `latitude` and `longitude` are optional. With an address and no coordinates the server looks the
  coordinates up, as it does for the public map; when that fails the apiary has no position and its
  moves appear in lists but not on the map.
* `hive_ids`: 1 to 200 hives. Hives that already stand in the target are left alone.
* `moved_on` may not lie in the future (one day of slack for time zones). Omitted, it falls back
  to the server's **UTC** day; the clients send their own local date instead (#443).
* `forage` is free text up to 100 characters. The clients offer these keys and show them in the
  user's language; any other text is shown as written: `acacia`, `rapeseed`, `orchard`, `dandelion`,
  `linden`, `chestnut`, `fir`, `heather`, `sunflower`, `lavender`, `other`.
* Shares follow the hive: a hive shared on its own stays shared wherever it goes, a hive covered by
  the share of a whole apiary leaves that share with it when it moves to an apiary that is not shared
  with the same person.

**Response 201** — `{ "moved": 2, "apiary": <Apiary>, "moves": [<HiveMove>] }`

| Error | Meaning |
|-------|---------|
| 404 `HIVE_NOT_FOUND` / `APIARY_NOT_FOUND` | Not visible to the caller |
| 403 `OWNER_ONLY` | Visible to the caller as a collaborator, but not theirs to move |
| 400 `NOTHING_TO_MOVE` | Every hive already stands in the target |
| 422 | Neither or both targets, an empty list, or a date in the future |

### GET `/hives/{id}/moves`

The moves of one hive, newest first, for anybody who can see the hive. Array of
[HiveMove](#hivemove-object). A hive that never moved has none.

### GET `/hives/moves/overview`

Every move of every hive the caller owns, newest first, for the map of all journeys. Optional
`from` and `to` (`YYYY-MM-DD`) limit it by the day of the move. Array of [HiveMove](#hivemove-object).

### HiveMove object

```json
{
  "id": "uuid",
  "hive_id": "uuid",
  "hive_name": "string",
  "moved_on": "2026-06-14",
  "forage": "fir | null",
  "note": "string | null",
  "from": { "apiary_id": "uuid | null", "name": "Rheinebene", "latitude": 48.1, "longitude": 8.0 },
  "to":   { "apiary_id": "uuid | null", "name": "Schwarzwald Tanne", "latitude": 47.9, "longitude": 8.1 },
  "created_by_name": "string | null",
  "created_at": "datetime"
}
```

Name and coordinates of both ends are copied when the move is made, so the history stays true when an
apiary is renamed, moved or deleted (`apiary_id` is then `null`). The route of a hive on the map is the
`from` of its oldest move followed by the `to` of each move in order.

---

## Sharing

Two beekeepers can work on the same apiary, or on single hives, together. The person who made
the thing is its **owner** and invites another by email address; the invited person is a
**collaborator** once they accept.

### What can be shared

| Target | Collaborator gets |
|--------|-------------------|
| An **apiary** | The apiary and **every hive in it**, including hives added later. |
| A single **hive** | That hive only. The apiary shows up in their list under its name so they can find their way, but they see none of its other hives, cannot edit the apiary and cannot add hives to it. |

To share some hives but not all, put them in an apiary of their own and share that.

A hive belongs to whoever owns the apiary it stands in, not to whoever created the record. A
collaborator who adds a hive to a shared apiary therefore cannot delete it or invite anybody to
it, and loses sight of it, like everything else in the apiary, once the apiary is no longer
shared with them. Somebody who sees an apiary only through single shared hives gets its name and
nothing else: no address, coordinates or description.

### Access levels

`access` appears on apiaries and hives so a client can show or hide actions:

| Value | On | Meaning |
|-------|----|---------|
| `owner` | apiary, hive | The caller's own apiary, and every hive standing in it, whoever added the hive. |
| `shared` | apiary, hive | Shared with the caller as a whole apiary, or the caller holds a share on this hive. |
| `partial` | apiary | The caller holds shares on some hives in it, not on the apiary. |

### Who may do what

All collaborators are equal: they can look and they can change. What stays with the owner is
whatever cannot be taken back or concerns people outside the apiary.

| Action | Owner | Collaborator (`shared`) | Collaborator (`partial`) |
|--------|:-----:|:-----------------------:|:------------------------:|
| See apiary, hives, inspections, stats, export | yes | yes | only the shared hives |
| Record, edit and delete inspections | yes | yes | on the shared hives |
| Edit a hive | yes | yes | on the shared hives |
| Add hives to the apiary | yes | yes | no |
| Edit the apiary (name, address, notes) | yes | yes | no |
| Edit the apiary's custom fields | yes | yes | no |
| Change `is_public` (the public map) | yes | **no** | no |
| Delete a hive or the apiary | yes | **no** | no |
| Invite, list and revoke collaborators | yes | no | no |
| Leave | | yes | yes |

A refused action answers **403 `OWNER_ONLY`**. Anything the caller cannot see at all answers
404, as it always did, so that the existence of other people's apiaries is not revealed.

Custom fields: an apiary's own fields are shared with its collaborators. A user's personal
fields (`scope: "user"`) are not; a collaborator sees the values stored under them as
unlabelled data and does not get the owner's personal form fields.

QR codes: scanning a code that is attached to a hive the caller can access resolves to that
hive. A code that is attached to nothing can only be used by whoever printed it.

### Invitations

An invitation goes to an email address and is **pending** until the invited person accepts.

* If an account with that address exists, the invitation is bound to it at once and shows up
  under `GET /shares/incoming`.
* If none exists, the invitation is kept for the address and an email with a link
  (`/dashboard/invitations?token=…`) is sent. Whoever opens the link and signs in or registers
  can accept it with `POST /shares/accept-by-token`. The token proves control of the mailbox,
  which a password registration does not, so an address cannot be claimed merely by
  registering it first.
* In both cases an email tells the person about it, and the answer to the owner is identical,
  so the endpoint cannot be used to find out which addresses have an account.

### POST `/shares`

Owner only.

```json
{ "email": "partner@example.com", "apiary_id": "uuid" }
```

Exactly one of `apiary_id` and `hive_id`. **201** with a [Share](#share-object).

| Error | Meaning |
|-------|---------|
| 422 | Neither or both of `apiary_id` and `hive_id` |
| 404 `APIARY_NOT_FOUND` / `HIVE_NOT_FOUND` | Not the caller's to share |
| 403 `OWNER_ONLY` | The caller can see it as a collaborator but does not own it |
| 403 `SUPPORTER_REQUIRED` | The caller has no supporter subscription; the message says so and where to find it |
| 400 `SHARE_WITH_SELF` | The address belongs to the caller |
| 409 `SHARE_ALREADY_EXISTS` | That address already has this invitation or access |

Limited to 20 invitations per hour per user.

### GET `/shares?apiary_id=…` or `?hive_id=…`

Owner only. The collaborators and open invitations for one target, newest first. Array of
[Share](#share-object).

### GET `/shares/incoming`

The caller's open invitations. Array of [IncomingShare](#incomingshare-object). Accepted shares
are not listed here: they are simply there, in the apiary and hive lists, with
`access: "shared"`.

### POST `/shares/{id}/accept` and `/shares/{id}/decline`

For the invited person. Accept makes the target visible to them; decline deletes the
invitation. **204**. 404 `SHARE_NOT_FOUND` for an invitation that is not theirs.

### POST `/shares/accept-by-token`

```json
{ "token": "string" }
```

For an invitation sent to an address that had no account when it was made. Binds it to the
caller and accepts it. **200** with the [IncomingShare](#incomingshare-object) it became.
**404 `SHARE_TOKEN_INVALID`** for an unknown, used or revoked token. A token works once.

### DELETE `/shares/{id}`

The owner revokes a collaborator or withdraws an invitation, or a collaborator leaves. **204**.
Nothing the collaborator recorded is removed: inspections stay with the hive.

### Share object

```json
{
  "id": "uuid",
  "email": "partner@example.com",
  "status": "pending | accepted",
  "target": { "type": "apiary | hive", "id": "uuid", "name": "string" },
  "collaborator_name": "string | null",
  "created_at": "datetime",
  "accepted_at": "datetime | null"
}
```

`collaborator_name` is only set once the invitation is accepted. The invitation token is never
part of any response.

### IncomingShare object

```json
{
  "id": "uuid",
  "owner_name": "string",
  "target": { "type": "apiary | hive", "id": "uuid", "name": "string" },
  "apiary_name": "string | null",
  "created_at": "datetime"
}
```

`apiary_name` is set when the target is a hive, so the invitation can say where it sits.

### Effect on the other endpoints

* `GET /apiaries` lists owned, shared and `partial` apiaries. Apiary objects carry `access`,
  and `owner_name` when the caller is not the owner. `hive_count` counts only the hives the
  caller can see.
* `GET /apiaries/{id}/hives` returns the hives the caller can see.
* Hive objects carry `access` (`owner` | `shared`).
* Inspection objects carry `created_by_name`: who recorded it, `null` for records made before
  sharing existed or whose author deleted their account.
* Stats, overview stats and exports cover everything the caller can see.
* Inspection reminders count and notify for every hive the caller can see, so two beekeepers
  on the same hive both get the reminder.
* `PUT /apiaries/{id}` answers 403 `OWNER_ONLY` when a collaborator changes `is_public`.

### When an owner deletes their account

What others work on does not disappear with it. For every apiary the owner shared, ownership
passes to the collaborator who accepted first. A hive shared on its own passes to its
collaborator, in a new apiary of theirs with the old apiary's name. Everything the owner did
not share is deleted as before. The collaborators' open invitations to the leaving owner's
other things are removed.

---

## Offline Sync

What the apps need to work without a connection: a full copy of what the caller may see, ids they
can assign themselves, and updates that do not overwrite somebody else's work unnoticed. All of it
is optional: a client that sends none of the new fields behaves as before.

### `version` and `updated_at`

Apiaries, hives, inspections, planned treatments and custom field definitions carry
`"version": 1` and `"updated_at": "datetime"`. Every change of the object raises `version` by one.
Recording an inspection does not change the version of its hive, although `last_inspection_at` does
change.

### `base_version` on PUT

`PUT` on those five objects accepts an optional `base_version`: the version the client had when the
user made the edit. A client sends **only the fields the user changed**, together with it.

- `base_version` is current, or omitted: the update is applied.
- `base_version` is out of date, but every sent value already equals the stored one (a resend whose
  first answer was lost): 200 with the object, nothing changes.
- otherwise: **409 `VERSION_CONFLICT`**, nothing changes. `detail.current` holds the object as it is
  now; the client merges and sends again with its `version`.

```json
{ "detail": { "code": "VERSION_CONFLICT", "message": "...", "current": { } } }
```

### Client-assigned ids

`POST` on apiaries (and `new_apiary` of a move), hives (both ways), inspections, treatments and custom
field definitions accepts an optional `id`, a UUID made by the client. The server answers ids in
lower case.

- unknown id: created as usual, **201**.
- the same request again (same caller, same parent): **200** with the stored object, which stays
  unchanged. No plan limit is checked for it.
- an id that is in use for anything else: **409 `ID_ALREADY_USED`**, without saying what holds it.

`POST /hives/move` accepts `id` for the move itself: a repeat answers 200 with the moves already made.

`POST /treatments/{id}/done` on a treatment already done, with the same day or none, changes nothing.

A `DELETE` answered with 404 means the object is already gone; a client treats it as done.

### GET `/sync/snapshot`

Everything the caller may see, in pages. A client that reads all pages can replace its local copy
with it (keeping what it has not uploaded yet): what is missing was deleted or is no longer shared.

| Query param | Default | Description |
|-------------|---------|-------------|
| `limit` | 500 | Objects per page across all lists (1 to 1000) |
| `cursor` | — | `next_cursor` of the previous page |

```json
{
  "apiaries": [], "hives": [], "inspections": [], "treatments": [],
  "field_definitions": [], "moves": [], "qr_tokens": ["string"],
  "next_cursor": "string | null"
}
```

The objects have the same shape as on their own endpoints. `qr_tokens` are the caller's codes that
are not attached to a hive yet. Every object that exists for the whole time of the reading appears
exactly once; a client does not upload while it is reading, or it could take its own new object for a
deleted one. A cursor the server did not make answers **422 `INVALID_CURSOR`**.

---

## Stats

Stats can be filtered by a preset window or an explicit date range. Both query parameters are optional; if neither is supplied the full history is used.

| Query param | Values | Description |
|-------------|--------|-------------|
| `preset` | `30d \| 90d \| 365d \| all` | Preset time window |
| `from` | `YYYY-MM-DD` | Start of custom range |
| `to` | `YYYY-MM-DD` | End of custom range |

`preset` and `from`/`to` are mutually exclusive. `from`/`to` take precedence.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/hives/{id}/stats` | Stats for one hive |
| GET | `/apiaries/{id}/stats` | Aggregated stats for all hives in apiary |
| GET | `/stats/overview` | Overview across all apiaries |
| GET | `/stats/community-heatmap` | Multi-metric heatmap across all public apiaries (supporter/admin only) |

### HiveStats object

```json
{
  "hive_id": "uuid",
  "period": {
    "from": "date",
    "to": "date",
    "preset": "30d | 90d | 365d | all | custom"
  },
  "inspection_count": 12,
  "days_since_last_inspection": 7,
  "queen_seen_rate": 0.83,
  "mood_distribution": {
    "calm": 9,
    "nervous": 2,
    "aggressive": 1
  },
  "swarm_cells_count": 1,
  "treatments": [
    { "date": "2026-03-01", "treatment": "Oxalic acid" }
  ],
  "varroa_trend": [
    { "date": "2026-04-01", "value": 2 }
  ],
  "_note": "varroa_trend values are varroa_level (0–3)",
  "brood_frames_trend": [{ "date": "date", "value": "int" }],
  "honey_frames_trend": [{ "date": "date", "value": "int" }],
  "population_strength_trend": [{ "date": "date", "value": "int" }],
  "weight_trend": [{ "date": "date", "value": "float" }],
  "custom_field_stats": {
    "<field_definition_id>": {
      "field_name": "string",
      "type": "number | boolean | select | text | date",
      "trend": [{ "date": "date", "value": "any" }],
      "distribution": { "option_a": 4, "option_b": 2 }
    }
  }
}
```

`trend` is returned for `number` and `date` types. `distribution` is returned for `boolean` and `select` types. `text` fields are omitted from stats.

`mood_distribution` holds **raw counts per recorded mood, and only the moods that were recorded** — it is built from the inspections that set `mood`, so a mood nobody recorded is absent and a hive or apiary without inspections gets `{}`, not three zeroes. Clients must treat every key as optional and guard the total before computing a share (see `lib/mood.ts` on the web; #483).

### ApiaryStats object

```json
{
  "apiary_id": "uuid",
  "period": { "from": "date", "to": "date", "preset": "string" },
  "hive_count": 5,
  "inspections_total": 48,
  "hives_inspected_last_30d": 4,
  "hives_not_inspected_30d": 1,
  "average_varroa": 1.4,
  "average_brood_frames": 4.8,
  "average_honey_frames": 3.2,
  "mood_distribution": { "calm": 40, "nervous": 6, "aggressive": 2 },
  "swarm_alerts": 2,
  "per_hive": [ /* array of HiveStats summary */ ]
}
```

`mood_distribution` is sparse here too — see the note under HiveStats above.

### OverviewStats object

```json
{
  "period": { "from": "date", "to": "date", "preset": "string" },
  "apiary_count": 3,
  "hive_count": 14,
  "inspections_total": 130,
  "per_apiary": [ /* array of ApiaryStats summary */ ]
}
```

### GET `/stats/community-heatmap`

Requires `Authorization: Bearer <access_token>` for a **supporter or admin** account (`403 SUPPORTER_REQUIRED` otherwise) — this backs the members-only dashboard page. Aggregates inspection data from **public apiaries only** into a coarse grid (0.5° cells, ~50km) and returns it as a GeoJSON `Polygon` FeatureCollection for the members-dashboard heatmap — the same grid-aggregation pattern used by `GET /public/heatmap` (Public Dashboard section above), which is why individual apiary locations are never exposed at this resolution.

**Response 200**

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Polygon", "coordinates": [[ /* 5-point cell boundary */ ]] },
      "properties": {
        "avg_varroa": 2.4,
        "mood_score": 78,
        "avg_brood": 5.1,
        "swarm_pct": 12,
        "apiary_count": 6,
        "inspection_count": 34
      }
    }
  ]
}
```

`avg_varroa` is the mean `varroa_level` (0–3). `mood_score` and `swarm_pct` are percentages (0–100). `avg_varroa`/`mood_score`/`avg_brood` are `null` for a cell if no inspections in that cell reported the underlying field.

---

## Export

All export endpoints require authentication. The authenticated user must own the hive or apiary.

### `GET /hives/{hive_id}/inspections/export`

Download all inspections for a single hive.

| Query param | Type | Default | Values |
|-------------|------|---------|--------|
| `format` | string | `json` | `json`, `csv` |

**JSON response** (`application/json`, `Content-Disposition: attachment; filename="hive_{id}_inspections.json"`):
```json
[ /* array of InspectionOut objects, newest first */ ]
```

**CSV response** (`text/csv`, `Content-Disposition: attachment; filename="hive_{id}_inspections.csv"`):
Flat rows with columns: `id`, `hive_id`, `date`, `queen_seen`, `queen_color`, `brood_frames`, `honey_frames`, `mood`, `population_strength`, `varroa_level`, `varroa_count`, `swarm_cells_seen`, `treatment_applied`, `feeding_done`, `feeding_type`, `weight_kg`, `notes`, `created_at`, followed by one column per distinct custom-field key found across all inspections.

---

### `GET /apiaries/{apiary_id}/inspections/export`

Download all inspections for every hive in an apiary.

| Query param | Type | Default | Values |
|-------------|------|---------|--------|
| `format` | string | `json` | `json`, `csv` |

**JSON response**: same structure as the hive endpoint — flat array of `InspectionOut` objects.

**CSV response**: same columns as the hive endpoint plus a leading `hive_name` column identifying which hive each row belongs to.

---

## Public Dashboard

All endpoints in this section are **public** — no `Authorization` header required.
They expose only aggregate, anonymised data. Individual inspection records and user identity are never exposed.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/public/stats` | Global aggregate stats + all apiary pins |
| GET | `/public/apiaries/{id}` | Public detail for one apiary |
| GET | `/public/heatmap` | Varroa density GeoJSON for public map overlay |

---

### GET `/public/heatmap`

Returns a GeoJSON FeatureCollection of ~0.5° grid cells (~50 km) showing the average `varroa_level` (0–3) from all public apiaries. Only cells with at least one varroa reading are included. Coordinates use city-level precision (privacy-protected centroids).

**Response 200**

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Polygon",
        "coordinates": [[[9.75, 47.75], [10.25, 47.75], [10.25, 48.25], [9.75, 48.25], [9.75, 47.75]]]
      },
      "properties": {
        "avg_varroa": 3.2,
        "apiary_count": 4,
        "inspection_count": 23
      }
    }
  ]
}
```

---

### GET `/public/stats`

Returns platform-wide aggregate numbers and the coordinates of every apiary that has opted in to the public map, for use as map markers.

**Response 200**

```json
{
  "apiary_count": 12,
  "hive_count": 87,
  "inspection_count": 634,
  "avg_varroa_count": 2.8,
  "mood_distribution": { "calm": 410, "nervous": 89, "aggressive": 23 },
  "avg_brood_frames": 5.2,
  "avg_inspection_interval_days": 14.3,
  "apiaries": [
    {
      "id": "uuid",
      "name": "string",
      "latitude": 48.8566,
      "longitude": 2.3522,
      "hive_count": 7,
      "city_name": "string | null"
    }
  ]
}
```

The `apiaries` pin list includes **only** apiaries where `is_public = true` and coordinates could be resolved (either direct `latitude`/`longitude`, or forward-geocoded from the free-text `address` — see `POST /apiaries`). All other fields (`apiary_count`, `hive_count`, `inspection_count`, and the aggregates below) are computed over **all public apiaries**, regardless of whether coordinates could be resolved.

Aggregate fields (computed over **all public apiaries**, not just those with GPS):
- `avg_varroa_count` — mean `varroa_level` (0–3) across public inspections that recorded it; `null` if none (name kept for compatibility)
- `mood_distribution` — raw counts per mood value for public inspections that recorded mood
- `avg_brood_frames` — mean `brood_frames` across public inspections that recorded it; `null` if none
- `avg_inspection_interval_days` — mean days between consecutive inspections, averaged per hive then across all hives with ≥ 2 inspections; `null` if no hive qualifies

---

### GET `/public/apiaries/{id}`

Returns a public summary of one apiary: location, hives, and aggregated inspection activity. No user-identifiable information is included.

**Response 200**

```json
{
  "id": "uuid",
  "name": "string",
  "description": "string | null",
  "latitude": "float | null",
  "longitude": "float | null",
  "address": "string | null",
  "hive_count": 7,
  "inspection_count": 52,
  "last_inspection_date": "date | null",
  "average_varroa": 1.4,
  "mood_distribution": { "calm": 40, "nervous": 8, "aggressive": 2 },
  "hives": [
    {
      "id": "uuid",
      "name": "string",
      "hive_type": "langstroth",
      "last_inspection_date": "date | null"
    }
  ]
}
```

**Response 404** — `APIARY_NOT_FOUND` (also returned when the apiary exists but `is_public = false`)

---

## Hornet Tracker

All endpoints in this section are **public** — no `Authorization` header required.
They allow any citizen (no account needed) to report Asian hornet (*Vespa velutina*) catches and nests, submit photo sightings for community identification, and view aggregated data.

| Method | Path | Access | Description |
|--------|------|--------|-------------|
| GET | `/hornets/stats` | Public | Global aggregate statistics |
| POST | `/hornets/catches` | Public | Report a catch (count + optional GPS) |
| GET | `/hornets/nests` | Public | All nests as a GeoJSON FeatureCollection |
| POST | `/hornets/nests` | Public | Report a new nest sighting |
| GET | `/hornets/sightings` | Public | Paginated photo sightings |
| POST | `/hornets/sightings` | Public | Submit a photo sighting |
| POST | `/hornets/sightings/{id}/vote` | Public | Vote yes/no on a sighting |
| POST | `/hornets/sightings/{id}/report` | Public | Report a sighting as objectionable |
| GET | `/admin/hornets/sightings` | Admin | Reported sightings, hidden ones included |
| PUT | `/admin/hornets/sightings/{id}/status` | Admin | Override sighting status |
| PUT | `/admin/hornets/sightings/{id}/hide` | Admin | Keep a photo off the public list |
| GET | `/hornets/traps` | Auth | List traps owned by the current user |
| POST | `/hornets/traps` | Public (optional auth) | Create a named trap |
| GET | `/hornets/traps/nearby` | Public | Traps within `radius_m` of a GPS point |
| GET | `/hornets/traps/geojson` | Public | All traps as a GeoJSON FeatureCollection |
| GET | `/hornets/traps/{access_code}` | Public | Trap detail + catch history |
| POST | `/hornets/traps/{access_code}/catches` | Public | Log/update a daily catch count |

---

### GET `/hornets/stats`

Returns platform-wide aggregate numbers for the hornet tracker.

**Response 200**

```json
{
  "total_caught": 1284,
  "total_nests": 47,
  "destroyed_nests": 12,
  "pending_sightings": 8,
  "confirmed_sightings": 31
}
```

---

### POST `/hornets/catches`

Report one or more caught Asian hornets. Location is optional (allows anonymous reporting without GPS).

**Request**

```json
{
  "latitude": 48.8566,
  "longitude": 2.3522,
  "count": 3,
  "reporter_name": "string | null"
}
```

| Field | Required | Constraints |
|-------|----------|-------------|
| `latitude` | No | -90 to 90 |
| `longitude` | No | -180 to 180 |
| `count` | No (default 1) | 1–1000 |
| `reporter_name` | No | max 100 chars |

**Response 201**

```json
{
  "id": "uuid",
  "count": 3,
  "latitude": 48.8566,
  "longitude": 2.3522,
  "created_at": "datetime"
}
```

---

### GET `/hornets/nests`

Returns all reported nests as a GeoJSON FeatureCollection, suitable for map rendering. Each feature is colour-coded by `status`.

Public/unauthenticated. Coordinates are rounded to 3 decimal places (~111m) and `reporter_name` is omitted — this endpoint is world-readable, so exact home coordinates + a reporter's name are never published.

**Response 200**

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Point",
        "coordinates": [2.352, 48.857]
      },
      "properties": {
        "id": "uuid",
        "status": "found",
        "notes": "string | null",
        "photo_url": "string | null",
        "created_at": "datetime"
      }
    }
  ]
}
```

`status` values: `found` (active nest) · `destruction_ordered` (removal ordered) · `destroyed` (removed)

---

### POST `/hornets/nests`

Report a new nest. GPS coordinates are required; a photo may be attached (upload via `/api/hornets/upload` first).

**Request**

```json
{
  "latitude": 48.8566,
  "longitude": 2.3522,
  "reporter_name": "string | null",
  "notes": "string | null",
  "photo_url": "string | null"
}
```

| Field | Required | Constraints |
|-------|----------|-------------|
| `latitude` | Yes | -90 to 90 |
| `longitude` | Yes | -180 to 180 |
| `reporter_name` | No | max 100 chars |
| `notes` | No | max 2000 chars |
| `photo_url` | No | `http://`/`https://` URL only, max 2000 chars |

**Response 201** — HornetNest object (see below).

---

### GET `/hornets/sightings`

Returns paginated community photo sightings for identification, newest first.

Accepts standard pagination params (`page`, `per_page`).

Public/unauthenticated. `reporter_name` is returned as-is (an intentional, user-opted-in attribution shown on the community page), but `latitude`/`longitude` are rounded to 3 decimal places (~111m) — the UI never displays sighting coordinates, so there's no reason to expose exact GPS via the raw API.

**Response 200** — wrapped in the standard pagination envelope:

```json
{
  "items": [ /* array of HornetSighting objects */ ],
  "total": 42,
  "page": 1,
  "per_page": 20,
  "pages": 3
}
```

---

### POST `/hornets/sightings`

Submit a photo for community identification. The photo must be uploaded first via the Next.js upload proxy route (`POST /api/hornets/upload`), which returns a Vercel Blob URL.

**Request**

```json
{
  "photo_url": "https://...",
  "description": "string | null",
  "reporter_name": "string | null",
  "latitude": 48.8566,
  "longitude": 2.3522
}
```

| Field | Required | Constraints |
|-------|----------|-------------|
| `photo_url` | Yes | `http://`/`https://` URL only, max 2000 chars |
| `description` | No | max 2000 chars |
| `reporter_name` | No | max 100 chars |
| `latitude` | No | -90 to 90 |
| `longitude` | No | -180 to 180 |

**Response 201** — HornetSighting object (see below).

---

### POST `/hornets/sightings/{id}/vote`

Cast a yes/no vote on whether the photo shows an Asian hornet. Each call counts as one vote (no deduplication — rate limiting is handled by Vercel Firewall).

**Auto-confirm rule:** if `yes_votes > no_votes × 2` and `yes_votes + no_votes ≥ 5`, the sighting status is automatically set to `confirmed`.

**Request**

```json
{ "vote": "yes" }
```

`vote` must be `"yes"` or `"no"`.

**Response 204** — no body.

**Response 404** — `HORNET_SIGHTING_NOT_FOUND`

---

### POST `/hornets/sightings/{id}/report`

Report a photo sighting as objectionable — a wrong photo, something offensive, spam. Both
stores require an in-app way to report publicly visible user content, and a community vote
is not one: "this is not a hornet" and "this photo does not belong here" are different
statements.

Public and unauthenticated, like voting, because the community page can be read without an
account. Rate limited per client (10 per hour), and a client counts **once per sighting**: a second
report of the same photo from the same address within six hours is answered `429 RATE_LIMITED`
and does not raise `report_count`, so one person cannot reach three alone in an afternoon.

**No request body.**

**Response 200:**

```json
{ "id": "uuid", "report_count": 2, "hidden": false }
```

| Field | Meaning |
|-------|---------|
| `report_count` | How many reports this sighting has now |
| `hidden` | `true` once the third report arrives: the sighting disappears from the public list until an admin decides |

**Hiding is reversible and never silent.** The admin sighting list shows `report_count` and
`hidden`, and `PUT /admin/hornets/sightings/{id}/status` clears both — an admin decision
overrides the reports, in either direction.

Three reports rather than one, because a single click would otherwise let anybody remove
any photo.

**Response 404** — `HORNET_SIGHTING_NOT_FOUND`

**Response 429** — `RATE_LIMITED`

**Hidden sightings are not in `GET /hornets/sightings`** and are not counted in the
`pending_sightings` / `confirmed_sightings` of `GET /hornets/stats`.

### GET `/admin/hornets/sightings`

Admin only. Sightings that have been reported or are hidden, newest first, so a hidden photo can be
looked at and decided on. Query: `hidden=true` limits the list to the hidden ones; `page`, `per_page` as elsewhere.

**Response 200** — a paginated list of the HornetSighting object plus `report_count` and `hidden`.

---

### PUT `/admin/hornets/sightings/{id}/status`

Admin-only override to set the status of a sighting to `confirmed` or `rejected`. The status says
whether it is an Asian hornet, so both put the photo back on the public list and clear the reports.
To keep a photo off the list use `/hide`.

**Request**

```json
{ "status": "confirmed" }
```

`status` must be `"confirmed"` or `"rejected"`.

**Response 204** — no body.

**Response 404** — `HORNET_SIGHTING_NOT_FOUND`

---

### PUT `/admin/hornets/sightings/{id}/hide`

Admin only. Takes the photo off the public list, or keeps it off after reports hid it. Nothing is
deleted and the reports are kept; a later `/status` call shows the photo again.

**Response 204** — no body.

**Response 404** — `HORNET_SIGHTING_NOT_FOUND`

---

### HornetNest object

```json
{
  "id": "uuid",
  "latitude": 48.8566,
  "longitude": 2.3522,
  "status": "found | destruction_ordered | destroyed",
  "reporter_name": "string | null",
  "notes": "string | null",
  "photo_url": "string | null",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### HornetSighting object

```json
{
  "id": "uuid",
  "photo_url": "string",
  "description": "string | null",
  "reporter_name": "string | null",
  "latitude": "float | null",
  "longitude": "float | null",
  "status": "pending | confirmed | rejected",
  "yes_votes": 4,
  "no_votes": 1,
  "created_at": "datetime"
}
```

---

### Hornet Traps

A trap is a named, physical device with a fixed GPS location and a randomly generated 8-character `access_code` (e.g. `A7B2K9XZ`). Anyone who finds a trap in person can look it up by code and log a daily catch — catch logging is intentionally anonymous/unauthenticated (crowd-sourced), while trap *ownership* (for the "my traps" list) is optional and only tracked when the creator is logged in.

#### GET `/hornets/traps`

Requires `Authorization: Bearer <access_token>`. Returns all traps owned by the current user (`user_id` set at creation time), each with its full catch history.

**Response 200** — array of `HornetTrap` objects (see below).

---

#### POST `/hornets/traps`

Create a new trap. Auth is optional — if a valid Bearer token is supplied the trap is linked to that user (appears in their `GET /hornets/traps` list); otherwise it's created anonymously.

**Request**

```json
{
  "name": "string",
  "latitude": 48.8566,
  "longitude": 2.3522,
  "notes": "string | null",
  "owner_name": "string | null"
}
```

| Field | Required | Constraints |
|-------|----------|-------------|
| `name` | Yes | 1–200 chars |
| `latitude` | Yes | -90 to 90 |
| `longitude` | Yes | -180 to 180 |
| `notes` | No | max 2000 chars |
| `owner_name` | No | max 100 chars |

**Response 201** — `HornetTrap` object, including the generated `access_code`. This is the only response that returns the code — write it down / print it on the physical trap.

---

#### GET `/hornets/traps/nearby`

Find traps within a radius of a GPS point (e.g. "what trap am I standing next to?"). Public — no auth.

| Query param | Required | Constraints |
|-------------|----------|-------------|
| `lat` | Yes | -90 to 90 |
| `lon` | Yes | -180 to 180 |
| `radius_m` | No (default 50) | 1–500 |

**Response 200** — array of up to 20 results, sorted by distance ascending:

```json
[
  {
    "access_code": "A7B2K9XZ",
    "name": "string",
    "latitude": 48.8566,
    "longitude": 2.3522,
    "distance_m": 12,
    "total_caught": 34
  }
]
```

Coordinates here are exact (not fuzzed) — the caller must already be within `radius_m` (max 500m) for a trap to appear, so this only ever confirms a location the caller is already standing at.

---

#### GET `/hornets/traps/geojson`

Returns all traps as a GeoJSON FeatureCollection for map rendering. Public/unauthenticated — coordinates are rounded to 3 decimal places (~111m), same rationale as `GET /hornets/nests` above. `access_code` and `owner_name` are not included.

**Response 200**

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [2.352, 48.857] },
      "properties": {
        "access_code": "string",
        "name": "string",
        "total_caught": 34,
        "created_at": "datetime"
      }
    }
  ]
}
```

---

#### GET `/hornets/traps/{access_code}`

Look up a trap by its access code (case-insensitive). Public — this is how someone standing at the physical trap finds it to log a catch.

**Response 200** — `HornetTrap` object.

**Response 404** — `TRAP_NOT_FOUND`

---

#### POST `/hornets/traps/{access_code}/catches`

Log the catch count for one day. Upsert — a second call for the same `caught_on` date overwrites the count rather than adding a new row.

**Request**

```json
{ "count": 3, "caught_on": "2026-07-08" }
```

| Field | Required | Constraints |
|-------|----------|-------------|
| `count` | No (default 1) | 1–500 |
| `caught_on` | Yes | date |

**Response 201** — `HornetTrapCatch` object.

**Response 404** — `TRAP_NOT_FOUND`

---

### HornetTrap object

```json
{
  "id": "uuid",
  "access_code": "string",
  "name": "string",
  "latitude": 48.8566,
  "longitude": 2.3522,
  "notes": "string | null",
  "owner_name": "string | null",
  "created_at": "datetime",
  "total_caught": 34,
  "catches": [ /* array of HornetTrapCatch objects */ ]
}
```

### HornetTrapCatch object

```json
{
  "id": "uuid",
  "trap_id": "uuid",
  "count": 3,
  "caught_on": "date",
  "created_at": "datetime"
}
```

---

## Admin

All endpoints in this section require `Authorization: Bearer <access_token>` for an account with `is_admin = true`. Non-admins receive `403 FORBIDDEN`.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/admin/ping` | Health-check — confirms admin access |
| GET | `/admin/users` | Paginated user list with per-user counts |
| GET | `/admin/users/{user_id}` | Single user detail |
| PUT | `/admin/users/{user_id}/supporter` | Grant or revoke supporter status |
| DELETE | `/admin/users/{user_id}` | Permanently delete a user and all their data |
| GET | `/admin/stats` | Platform-wide aggregate stats (with preset filter) |
| GET | `/admin/apiaries` | Paginated list of all public apiaries |
| GET | `/admin/apiaries/flagged` | Apiaries flagged for review |
| PUT | `/admin/apiaries/{apiary_id}/set-private` | Force an apiary to private |
| GET | `/admin/health/summary` | System health summary |
| GET | `/admin/health/inactive-users` | Users with no activity in the last 30 days |
| GET | `/admin/health/no-varroa-inspections` | Apiaries whose hives have never recorded varroa |
| GET | `/admin/health/zero-inspection-hives` | Hives that have never been inspected |
| GET | `/admin/tokens/stats` | Active session counts |
| GET | `/admin/users/{user_id}/tokens` | Active sessions for one user |
| DELETE | `/admin/users/{user_id}/tokens` | Revoke all sessions for one user |
| GET | `/admin/hornets/sightings` | Reported hornet sightings, hidden ones included |
| PUT | `/admin/hornets/sightings/{id}/status` | Override a hornet sighting status |
| PUT | `/admin/hornets/sightings/{id}/hide` | Keep a hornet photo off the public list |
| POST | `/admin/self-test/error` | Send a deliberate test error to the crash reporter |
| POST | `/admin/self-test/push` | Send a test push to the calling admin's own devices |
| GET | `/admin/health/configuration` | What the running server actually received — environment, signing key, reporting |

---

### POST `/admin/self-test/push`

Sends a test notification, in the account's language, to the device tokens of the **calling admin
only**. A token the platform reports as dead is removed, as in the reminder run. No body.

**Response 200:**

```json
{ "android": "sent", "ios": "no_token" }
```

Each value is one of `sent` (the platform accepted it), `failed` (refused or unreachable; the
server log says why), `skipped` (no credentials on the server), `unregistered` (dead token, now
removed) or `no_token` (no device of that kind is registered).

---

### GET `/admin/health/configuration`

Reports what the **running process** received, which is not necessarily what the hosting
dashboard shows: a variable that never reaches the function is invisible everywhere else,
because the application keeps working with its default.

**Response 200:**

```json
{
  "environment": "production",
  "signing_key_is_the_public_default": false,
  "crash_reporting_configured": true,
  "push_android_configured": true,
  "push_ios_configured": false,
  "web_checkout_enabled": false,
  "store_checkout_enabled": false,
  "paddle_key_expiry_known": false,
  "paddle_key_expires_at": null,
  "paddle_key_days_left": null,
  "paddle_key_expiring_soon": false,
  "paddle_key_expired": false
}
```

The two push flags are `true` only when **every** value that channel needs is present —
`FIREBASE_PROJECT_ID` plus the service account JSON for Android, and the key id, team id and
`.p8` for iPhones. Two of three is not configured: APNs refuses a token signed without all
of them. Push is designed to fail quietly, so without this nothing anywhere says that
reminders never leave the building.

`signing_key_is_the_public_default: true` is a security problem, not a note: the default
lives in this repository, so anyone could forge an access token for any account. The
dashboard shows a warning for it. Values are never echoed, only answers about them.

The `paddle_key_*` fields are `app/utils/paddle_key.py` verbatim; `paddle_key_days_left` is
**negative** once the date has passed, and `paddle_key_expiring_soon` stays `true` then as
well, so a page that warns cannot fall silent the moment the thing it warned about happens.

**The two checkout flags are here so a half-configured deployment can be seen rather than
guessed.** `web_checkout_enabled` is `WEB_CHECKOUT_ENABLED` as the running process received it
— the same value `GET /subscriptions/me` reports — and `store_checkout_enabled` is the apps'
switch beside it. Neither is a secret: both say only whether a buy button exists.

They are reported because selling on the website needs **two** things that live in different
places, and only one of them is visible from the server: this flag, and the public SDK key in
the *build* (`NEXT_PUBLIC_REVENUECAT_WEB_KEY`). Either one missing produces the same sentence
for a visitor — "cannot be bought here yet" — which is correct for them and useless for us,
because it does not say which half is missing. The flag on with no key in the build is the one
combination that is nobody's intention: selling is switched on and nothing can be sold. The
admin health page pairs the two and says so (`webCheckoutNotice` in `lib/adminHealthNotices.ts`);
the reverse — a key shipped while the flag is off — is the normal state before launch and
deliberately silent, because deploying the key is meant to change nothing on its own.

---

### POST `/admin/self-test/error`

Proves that crash reporting is actually wired up, instead of waiting for a real crash to find
out it was not. Raises an error on purpose, reports it, and tells you where it went.

No body. Nothing is written to the database.

**Response 200:**

```json
{
  "reporting_enabled": true,
  "event_id": "708b97e0f3984e2ebe7337c4012eadc7",
  "environment": "production",
  "release": "4e4e0fa",
  "diagnosis": {
    "dsn_characters_in_settings": 97,
    "dsn_characters_in_process_env": 97
  }
}
```

| Field | Meaning |
|-------|---------|
| `reporting_enabled` | `false` when no `SENTRY_DSN` is configured — then nothing was sent and `event_id` is `null` |
| `event_id` | Search for it in Sentry; `null` if the report could not be handed over |
| `environment` | Which environment the report is tagged with (`production`, `staging`, `development`) |
| `release` | The configured release, empty string when unset |

A `reporting_enabled: true` with an `event_id` that never appears in Sentry means the DSN is
syntactically valid but rejected — most often a key and project number that do not belong
together.

`diagnosis` carries lengths, never the value. Both zero means the hosting platform never
passed the variable to the server — on Vercel, a variable only reaches deployments created
after it was saved, and a Secret-type variable is withheld from CLI builds entirely. A
non-zero process value with zero in settings would mean the server received it and failed
to read it, which is a different bug in a different place.

---

### GET `/admin/users`

**Query params:** `q` (email search), `supporter` (bool filter), `page`, `per_page`

**Response 200** — paginated list of `AdminUserOut`:

```json
{
  "items": [
    {
      "id": "uuid",
      "email": "string",
      "name": "string",
      "locale": "en | fr | de | es",
      "is_admin": false,
      "is_supporter": false,
      "created_at": "datetime",
      "apiary_count": 3,
      "hive_count": 12,
      "inspection_count": 87
    }
  ],
  "total": 1,
  "page": 1,
  "per_page": 20,
  "pages": 1
}
```

---

### PUT `/admin/users/{user_id}/supporter`

**Request**

```json
{ "is_supporter": true }
```

**Response 200** — `UserOut`

---

### DELETE `/admin/users/{user_id}`

Permanently deletes the user and all their apiaries, hives, and inspections.

**Response 204** No Content

---

### GET `/admin/stats`

**Query params:** `preset` — `30d` (default), `90d`, `365d`, `all`

**Response 200**

```json
{
  "preset": "30d",
  "total_users": 142,
  "new_users_in_period": 18,
  "supporter_count": 23,
  "total_apiaries": 87,
  "public_apiaries": 34,
  "total_hives": 412,
  "total_inspections": 2841,
  "active_users_30d": 61,
  "signups_by_day": [
    { "date": "2026-05-01", "count": 3 }
  ]
}
```

---

### PUT `/admin/hornets/sightings/{id}/status`

**Request**

```json
{ "status": "confirmed" }
```

`status` must be `confirmed` or `rejected`.

**Response 204** No Content

---

### Beekeeping-year proposals

The questionnaire (see [Beekeeping Year](#beekeeping-year)) collects ratings from beekeepers with no
account. They never change a date by themselves: they are grouped per entry and region and wait
here for a decision.

#### GET `/admin/year-proposals`

Query: `status` (`pending`, `approved`, `rejected`, `all`; default `pending`).

```json
[
  {
    "id": "uuid",
    "entry_key": "candy-feeding",
    "entry_title": "Feed candy if the stores run low",
    "kind": "shift",
    "shift_days": 7,
    "rating_count": 11,
    "latitude": 53.5,
    "longitude": 10.0,
    "radius_km": 150,
    "country": "DE",
    "verdict_counts": { "fits": 2, "too_early": 8, "too_late": 1, "wrong": 0 },
    "shift_days_range": [3, 14],
    "notes": ["Usually mid-February here."],
    "status": "pending",
    "created_at": "2026-11-03T10:00:00Z",
    "decided_at": null
  }
]
```

`kind` is `shift` (move the entry by `shift_days`) or `hide` (the entry does not apply in that
region; `shift_days` is then null). `notes` holds the free-text notes of that group, for reading —
they are not shown to users anywhere. `shift_days_range` is the smallest and largest correction in
the group, so an admin can see how much the beekeepers disagree before approving the median.

#### POST `/admin/year-proposals/recompute`

Groups the ratings again and creates proposals that do not exist yet. Existing `approved` and
`rejected` proposals are left alone, so a decision is never undone by a recompute; a `pending`
proposal whose group has changed is updated in place.

```json
{ "created": 3, "updated": 1, "unchanged": 7 }
```

#### POST `/admin/year-proposals/{id}/approve`, `/reject`

Takes an optional body `{ "shift_days": 5 }` on approve, to approve a different correction than
the proposed median — an admin who knows the region may overrule it. This one *is* signed and is
taken as given: an admin is deciding, not rating, so there is no verdict to take the direction
from. Positive moves the entry later. Returns the proposal.

An approved proposal takes effect immediately for every caller of `GET /calendar` whose position is
inside its radius. Rejecting is not deleting: the proposal stays, so the same group is not offered
again at the next recompute.

## News

The public news page of the website shows the entries written in the admin editor together with
the older ones that are part of the website's source (`lib/news.ts`). The apps show the entries
of `GET /public/news` too (#736): Settings → News, plus a banner for important entries. The older
entries of `lib/news.ts` are not in the apps. What was considered and left out: `docs/news-in-apps.md`.

An entry:

```json
{
  "id": "uuid",
  "date": "2026-12-10",
  "tag": "fix",
  "important": false,
  "text": {
    "en": { "title": "...", "body": "..." },
    "de": { "title": "...", "body": "..." },
    "fr": { "title": "...", "body": "..." },
    "es": { "title": "...", "body": "..." },
    "pl": { "title": "...", "body": "..." }
  }
}
```

`tag` is one of `feature`, `fix`, `design`, `release`, `privacy`. `body` is plain text; blank
lines separate paragraphs. `title` is at most 200 characters, `body` at most 20000.

`important` (default `false`) marks an entry the apps also show **once** as a dismissible banner on
the apiary list, above the list. Only the admin editor sets it: the draft token cannot (a body with
`important` is a 422 there, like `published`).

**What the apps do with it** (identical on Android and iPhone): they fetch `GET /public/news`, show
`text[<app language>]` and fall back to `en`. The unread dot on Settings → News and the dismissed
banner are remembered on the device only (last-seen date, dismissed entry ids); the server stores
nothing per user.

### GET `/public/news` — **public**

The published entries, newest `date` first. Each carries `important`.

### GET `/admin/news`

All entries including drafts, newest first. Each also has `published` and `updated_at`.

### POST `/admin/news`

Body: `date`, `tag`, `text`, `published` (default `false`), `important` (default `false`). Returns 201 and the entry.

A draft may leave languages empty. With `published: true`, every one of the five languages needs
a title and a body, otherwise 422 `NEWS_INCOMPLETE`.

### POST `/admin/news/draft` — **draft token**

Files an entry as an **unpublished draft**, authorised by the header `X-News-Token` instead of an
admin login, so an assistant can capture an entry for a person to read and publish. Body: `date`,
`tag`, `text` — and nothing else; a body that contains `published` is a 422, so nobody believes it
went live. Returns 201 and the entry (`published: false`).

The token is `NEWS_DRAFT_TOKEN` on the server and opens exactly this route: it cannot publish, list,
change or delete. Unset, shorter than 32 characters, missing or wrong all give the same 403
`FORBIDDEN`, so the answer does not say which. `scripts/news_draft.py` is the client.

### PUT `/admin/news/{id}`

Replaces the entry; same body and rules as POST. `published: false` takes it off the page.
404 `NEWS_NOT_FOUND`.

### DELETE `/admin/news/{id}`

204. 404 `NEWS_NOT_FOUND`.

## Subscriptions

The supporter tier. Until #17 `is_supporter` was a flag an admin set by hand (see
[Admin](#admin)); it is now **derived** from the records described here, and the manual grant
becomes one source among four rather than the only one.

**The clients do not verify purchases.** RevenueCat does — for the App Store, for Google Play and
for the web — and tells this API through a signed webhook. A client's only job is to buy through
the RevenueCat SDK and then ask for a refresh, so the unlock is immediate rather than
webhook-fast.

**The binding that matters:** every client sets RevenueCat's `app_user_id` to the HivePulse
`user.id`. Without it a purchase cannot be attributed to an account, and the point of the whole
arrangement — buy on the iPhone, use it on the website — falls apart.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/subscriptions/me` | What the signed-in account is entitled to |
| POST | `/subscriptions/sync` | Refresh this account's entitlement from the provider now |
| POST | `/subscriptions/webhook` | RevenueCat events: renewal, cancellation, refund, expiry |

### GET `/subscriptions/me`

Requires `Authorization: Bearer <access_token>`.

Always returns an object, never `null`: an account without a subscription has
`"status": "none"`. One shape is easier to decode on three platforms than a sometimes-absent body.

**Response 200**
```json
{
  "status": "active",
  "source": "apple",
  "product_id": "supporter_yearly",
  "current_period_end": "2027-11-17T09:14:22.108431",
  "will_renew": true,
  "store_managed": true,
  "manage_url": null,
  "hives_used": 7,
  "hive_limit": 10,
  "store_checkout_enabled": false,
  "web_checkout_enabled": false
}
```

| Field | Meaning |
|-------|---------|
| `status` | See the `subscription_status` enum. `none` when the account has never bought anything. |
| `source` | Where it came from; `null` when `status` is `none`. |
| `current_period_end` | When access lapses if nothing renews. `null` for `manual`, which does not expire. |
| `will_renew` | What the store last said about auto-renewal. False after a cancellation that has not yet lapsed. |
| `store_managed` | `true` for `apple` and `google`: **the app cannot cancel it** and must send the user to the store. |
| `manage_url` | Where a web subscriber manages or cancels. Present only for `source: "web"`. |
| `hives_used` | Colonies this account **owns**. Colonies shared *with* it count against their owner. |
| `hive_limit` | How many it may own, or `null` for no limit. |
| `store_checkout_enabled` | Whether **this deployment** lets the apps sell. See below. |
| `web_checkout_enabled` | Whether **this deployment** lets the website sell. See below. |

`status: "grace"` means the store is retrying payment and access **continues** — do not gate on
`active` alone.

#### The two switches, and why they are the server's answer

`store_checkout_enabled` is the apps, `web_checkout_enabled` is the website. **Both are off
unless somebody switched them on** (#530, #17), both come from an environment variable
(`STORE_CHECKOUT_ENABLED`, `WEB_CHECKOUT_ENABLED`), and a client that finds its own one false
says the subscription cannot be bought there yet — the same sentence it shows in a build with
no SDK key at all.

They are two switches rather than one because the two sides go live on different days: Apple
and Google approve products on their own schedule, and Paddle approves a checkout domain on
its. Each side opens when its own approval lands.

They are fields on this response rather than build values for one reason: a build value in an
app can only be changed by shipping a new app through review. The store products appear
when Apple and Google approve them, which is not a date anybody controls, and the switch has
to be ready that morning rather than a week later. Every client already fetches this endpoint
before offering anything, so the gate costs no extra request — and since #541 the website
reads its switch here too, instead of discovering it from a second call that answered 503.

**A client that cannot read this response must not sell.** Not because selling is dangerous,
but because the only honest reading of silence here is "unknown", and the whole point of the
flag is that going live is an act somebody performs. An older client that does not know the
field at all keeps its previous behaviour; a current one treats absent as false.

#### The two counters, and why they are here

`hives_used` and `hive_limit` exist so a client can say "7 of 10" and explain the limit **before**
somebody fills in a form, instead of letting them name a colony and then refusing it. That is the
difference between a limit and a rejection.

**The number lives only on the server.** No client hardcodes 10 — four copies of a number that is a
product decision would drift the first time it moves, and the one in the error message is already
pinned to it by a test. A client that finds `hive_limit` missing from an older response treats it
as "no limit known" and simply lets the server answer, which is the behaviour before this field
existed.

`hive_limit` is `null`, not a large number, for a supporter: a client must render "unlimited" rather
than a ratio. `hives_used` may **exceed** `hive_limit` — somebody whose subscription lapsed keeps
every colony they had (see *What the subscription includes*), so `7 of 10` and `15 of 10` are both
states a client has to display without clipping or scolding.

### How the website sells — no endpoint

The website buys through `@revenuecat/purchases-js`, which runs the **Paddle checkout on our own
page**. There is nothing for the server to hand out: the browser configures the SDK with
`appUserId = user.id`, reads the current offering and calls `purchase()`. Whether the site may
sell at all is `web_checkout_enabled` on `GET /subscriptions/me`, and the public SDK key is a
build value (`NEXT_PUBLIC_REVENUECAT_WEB_KEY`), the way the apps carry theirs.

`GET /subscriptions/web-checkout` used to exist and is **gone** (#541). It returned a hosted
link, `https://pay.rev.cat/<token>/<app_user_id>`, and with it went
`REVENUECAT_WEB_PURCHASE_TOKEN(_SANDBOX)` and the `WEB_CHECKOUT_UNCONFIGURED` answer.

#### Why the hosted link had to go

Paddle only lets a checkout run from a domain it has approved, and it approves a domain only if
that domain **contains or links to the seller's terms of service, privacy notice and refund
policy**. `pay.rev.cat` is RevenueCat's domain; nothing in RevenueCat puts those three links on
it, and there is no custom domain for purchase links. So the hosted link could never be
approved, while `hivepulse.multihead.de` was approved the day it was submitted.

RevenueCat's own Paddle page names this as the supported arrangement: of the domains a seller
may need approved, the third is *"your own domain — if you're self-hosting purchases with
RevenueCat's Web SDK"*.

#### What the browser must still get right

The reason the old endpoint existed was that the account id was a **path segment** of a URL, and
a client that encoded it wrong produced a successful payment attached to no account. The SDK
removes that hazard — `appUserId` is a named argument — but the rule it protected is unchanged
and now lives in the browser:

**`appUserId` is the HivePulse `user.id`, and nothing else.** Not the email, not an anonymous id.
The webhook matches on it, and a purchase it cannot attribute is money taken for nothing. The
page therefore configures the SDK only once it knows the signed-in account, and never with a
value read from a query string.

`customerEmail` is passed so nobody retypes it at the till, and `selectedLocale` so the checkout
speaks the account's language — purchases-js covers all five of ours.

#### Why the apps must not do this

Buying inside the iPhone and Android apps goes through StoreKit and Play Billing. A web purchase
path shown in an app is a store-review rejection, so this is the website's way in and the apps
have their own. The entitlement that a web purchase grants is of course honoured everywhere —
that is the whole point of deriving `is_supporter` on the server.

### POST `/subscriptions/sync`

Requires `Authorization: Bearer <access_token>`. Empty body.

Called by a client right after a purchase completes. The server asks the provider for this
account's current entitlement and writes it, rather than waiting for the webhook — which usually
arrives within seconds but is not something a person should watch a spinner for.

Idempotent: calling it when nothing changed rewrites the same row. Safe to call on app start.

**Response 200** — the same object as `GET /subscriptions/me`.

### POST `/subscriptions/webhook`

**Not authenticated as a user.** RevenueCat sends the shared secret in an `Authorization` header,
compared in constant time, the same way `/notifications/send-reminders` checks `X-Cron-Secret`.

This is the authoritative path for everything a client never sees: a renewal while the phone is
off, a cancellation made in the App Store, a refund granted weeks later, a payment that failed.

**Must be idempotent.** RevenueCat retries on any non-2xx, and events can arrive out of order; an
event older than the row it would overwrite is dropped rather than applied.

**The event's environment has to match the deployment.** RevenueCat labels every event
`SANDBOX` or `PRODUCTION`. The server accepts only the one named by `REVENUECAT_ENVIRONMENT`
(default `PRODUCTION`) and answers `handled: false` to the other, the way it does to a store
it does not know. An event carrying no label at all is refused too. RevenueCat's webhook
configuration offers Production, Sandbox or **Both**, and Both is its default — on a
webhook pointing at production that would let a purchase paid for with a test card unlock
the paid features for real (#506). The same check applies to `POST /subscriptions/sync`,
where the subscriber API labels each subscription with an `is_sandbox` boolean instead.

**Request headers**
```
Authorization: Bearer <REVENUECAT_WEBHOOK_SECRET>
```

**Response 200**
```json
{ "handled": true }
```

`handled: false` means the event was understood and deliberately not acted on — an
ignored event type or store, the wrong environment, or an account that no longer exists.
It is still a 200, because anything else has RevenueCat retry it forever.

**Response 401** — `WEBHOOK_UNAUTHORIZED`, missing or wrong secret. No body detail: an endpoint
open to the internet says as little as possible about why it refused.

### What the apps implement

Both apps buy through the RevenueCat SDK, which buys through StoreKit 2 and Play Billing. The
same five things on both, because a difference here is a difference a store reviewer sees.

0. **Nothing is offered until `GET /subscriptions/me` says `store_checkout_enabled`.** The
   paywall is reachable either way — it explains what the subscription is — but the prices
   appear only when the server says this deployment sells.
1. **`logIn(user.id)` before anything is offered.** RevenueCat's `app_user_id` is the HivePulse
   `user.id` and nothing else — the webhook matches on it, and a purchase made while the SDK
   still holds an anonymous id is a successful payment attached to no account. `logOut()` on
   sign-out, or the next person to use the phone inherits the subscription.
2. **One entitlement, `supporter`, and one offering.** The app asks for the current offering
   rather than naming products, so a price or a product can change in the dashboard without a
   release.
3. **Restore, reachable without buying.** Apple requires it, and it is the only way somebody
   who reinstalled or changed phone gets their subscription back.
4. **`POST /subscriptions/sync` right after a purchase and after a restore**, so the unlock is
   immediate rather than webhook-fast. Not instead of the webhook: that stays the authority,
   and everything the app never sees — a renewal while the phone is off, a refund granted
   weeks later — arrives only that way.
5. **Managing the subscription leaves the app.** Neither app can cancel: iOS opens
   `showManageSubscriptions`, Android the Play subscription page. A Cancel button an app
   cannot honour is worse than a sentence saying where to go.

**Without a key the apps do not sell, and say so.** The public SDK key arrives as a build value
from a secret, the way the Sentry DSN already does. An empty one leaves the paywall saying it
cannot be bought here rather than crashing on a client that was never configured — the same
position `WEB_CHECKOUT_ENABLED` holds on the website (#530), and the same one the backend holds
with no RevenueCat key at all.

**What the apps never do** is offer the website's way in. The web checkout runs in a browser
on our own domain (#541); a web purchase path shown in an app is a store-review rejection.

### What the subscription includes

Decided while the application had no users, because a quantity limit cannot be introduced once
people have crossed it (#478).

| Free, permanently | With a subscription |
|---|---|
| up to **10 colonies**; apiaries unlimited | unlimited |
| QR codes, scanning, offline inspections | the treatment record and yearly report |
| the beekeeping year, moves, reminders | **inviting** somebody to an apiary or a hive |
| the hornet tracker, in full | custom fields |
| statistics for the last 365 days | the whole history, and the regional health map |
| the raw data export | |

Three rules that the endpoints above enforce and that a client must not work around:

1. **Reaching a limit never closes what already exists.** `FREE_HIVE_LIMIT_REACHED` is returned by
   `POST /apiaries/{id}/hives` and `POST /hives/initialize` and by nothing else. Every read, every
   inspection and every edit goes on unchanged, including for an account that was a supporter and
   is not any more.
2. **The person who invites needs it; the guest does not.** `POST /shares` requires it —
   *after* the ownership check, so somebody pointing at an apiary that is not theirs is told it
   does not exist rather than sold a subscription. `POST /shares/{id}/accept` and
   `/shares/accept-by-token` require nothing.
3. **An apiary's custom fields go by its owner's subscription**, not the caller's. A collaborator
   invited by a supporter may add and remove them; charging them separately would make "working
   together" mean "working together, separately".

Statistics are **narrowed, not refused**: a free account's window may not begin earlier than 365
days ago, and asking for more answers `200` with a shorter window rather than an error. A page that
answers 403 teaches somebody the app is broken; one that shows a year teaches them what the
subscription is for.

The narrowing applies to the **window**, not to the `preset` label, so every way of asking is
covered — including the two that are easy to miss:

| asked for | a free account receives |
|---|---|
| `preset=30d`, `90d`, `365d` | exactly that |
| `preset=all` | `period.preset` = `365d`, `period.from` = today − 365 days |
| no parameters at all | the same as `preset=all`, because the default *is* everything |
| `from=2000-01-01` | `period.preset` = `custom`, `period.from` pulled forward to today − 365 days |
| `from` within the last year | exactly as asked — narrowing only ever pulls the start forward |

`period` in the response is therefore always the window that was really used, and a client should
read it rather than assume it got what it asked for. A client that wants to explain the smaller
number compares `period.from` against what it sent.

### How `is_supporter` is derived

The field keeps its place in the user object and its meaning for every client; only its origin
changes. It is `true` when the account has a subscription whose `status` is `active` or `grace`,
or a `manual` grant, and `false` otherwise.

`manual` exists for two reasons that are not negotiable: **the store review account** must see the
paid feature, or a review fails with "we could not test it", and a comped account is occasionally
the right answer. `PUT /admin/users/{id}/supporter` is unchanged and writes a `manual` record.

---

## Invoicing

**Web only, on purpose** (#567). An invoice is made at a desk, not with gloves on in front of a hive, so the
apps have no invoicing screen and the rule "every change lands on all three clients" does not extend to it
(same decision as the admin area, #441). It is French law for now: invoices and credit notes as **Factur-X**
(readable PDF with the EN 16931 XML inside).

**HivePulse is not a *plateforme de dématérialisation partenaire*.** The file is produced here; sending it goes
through the beekeeper's own approved platform or accountant. The XML of an invoice and of a credit note is
checked against the official EN 16931 and BR-FR schematron rules in `backend/tests/test_invoices.py`.

**Behind `INVOICES_ENABLED`** (on by default;
`0` switches it off, then only an admin gets through and everybody else gets `INVOICING_NOT_AVAILABLE`).
All paths are under `/invoicing`, need `Authorization: Bearer`, and
**everything is filtered by the caller**: an id of somebody else's is a 404, the same as one that does not exist.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/invoicing/status` | `{"enabled": bool}` for this user. **Never a 404**: the website asks it to decide whether to show the menu entry. |
| GET / PUT | `/invoicing/company` | The seller's details (name, legal form, capital, address, SIRET, VAT number, RCS, IBAN, BIC, `tva_exempt`, `payment_days`, `late_rate`, footer, colours, and the number format: `prefix`, `number_reset` `yearly` \| `continuous`, `number_digits` 3–8, `number_start`). `complete` is true once name, address and SIRET are set; `numbering_locked` once an invoice exists for this year. |
| PUT / DELETE | `/invoicing/company/logo` | Upload (multipart, at most 2 MB, resized to a small PNG) or remove the logo. |
| GET / POST | `/invoicing/company/preview.pdf` | A sample PDF with the given or stored layout. Nothing is stored. |
| GET / POST | `/invoicing/customers` | The customer list (at most 2000). |
| PUT / DELETE | `/invoicing/customers/{id}` | Change or delete a stored customer. Invoices already issued keep their own copy. |
| GET / POST | `/invoicing/products` | The product list (at most 500). Prices are stored net with up to four decimals; the gross price is derived. |
| PUT / DELETE | `/invoicing/products/{id}` | — |
| GET | `/invoicing/invoices` | Invoices and credit notes, newest first. `?year=` limits to one year. |
| POST | `/invoicing/invoices` | Issue an invoice. 201 with the stored invoice. |
| GET | `/invoicing/invoices/{id}` | One invoice or credit note, with `creditable` (what is left to credit per line) and `credits`. |
| GET | `/invoicing/invoices/{id}/pdf` | The Factur-X PDF, made from the stored data when asked; nothing is stored. |
| GET | `/invoicing/invoices/{id}/xml` | The EN 16931 XML on its own. |
| POST | `/invoicing/invoices/{id}/credit` | Issue a credit note for lines of an invoice. 201. |
| GET | `/invoicing/backup.zip` | Every invoice and credit note as PDF and XML plus the file the import reads. `?year=` limits it. |
| POST | `/invoicing/backup/import` | Multipart `file` (and `overwrite_company`). Adds what the backup has and the account does not; nothing that exists is changed, a number already taken is skipped. Answers what was added and what was skipped. |

**The rules, each with a test:**

- **Invoices are never changed or deleted.** There is no PUT or DELETE for them. A mistake is corrected by a
  credit note; a credit note repeats lines of the invoice with a negative quantity and may never take back more
  than what is left of it (`INVOICE_CREDIT_INVALID`). A credit note cannot be credited again.
- **One number sequence per user**, shared by invoices and credit notes: `<prefix>-<year>-<seq>` when
  `number_reset` is `yearly` (`FA-2026-0001`, the default), `<prefix>-<seq>` when it is `continuous`. `seq` is
  padded to `number_digits` digits; the prefix is the company's own (`FA` by default) and `AV` for a credit
  note. `number_start` is the number of the **account's very first** invoice, for somebody who has issued some
  elsewhere. Numbers cannot be typed by hand. The database enforces uniqueness; a collision is retried with the
  next number, and after five attempts the answer is `INVOICE_NUMBER_CONFLICT` (409, try again).
- **The format is fixed once the year has an invoice.** Changing `prefix`, `number_reset`, `number_digits` or
  `number_start` then answers `INVOICE_NUMBERING_LOCKED` (409); a backup import keeps the stored format.
- **Numbers follow the dates.** A new invoice or credit note cannot be dated before the last document of the
  same count (the year, or all of them when `continuous`): `INVOICE_DATE_TOO_EARLY` (422). Nor later than
  tomorrow (UTC): `INVOICE_DATE_IN_FUTURE` (422). A credit note sent without a date takes today, or the last
  document's date if that is later. `GET /invoicing/company` answers `last_issue_date` for the form's hint.
  A backup import restores old dates as they are.
- **A copy, not a link.** An invoice stores the seller and the customer as they were on the day, so editing the
  company or a customer never rewrites an invoice that was issued.
- **Money is text, never a float.** A line total is rounded to two decimals; VAT is worked out **per rate on the
  sum** of the lines at that rate, then rounded. The seller types the rate; accepted
  are the ones the French e-invoicing rules (BR-FR-16) accept: `20`, `10`, `5.5`, `2.1`, `0`, `8.5`, `13`, `19.6`,
  `7`, `20.6`, `1.05`, `0.9`, `1.75`, `9.2`, `9.6`. Anything else is 422. A seller with `tva_exempt` has every rate forced to `0` and prices taken net.
- **A 0 % line needs a reason** (unless the seller is `tva_exempt`): `vat_exemption` on the invoice, at most 200
  characters, else `INVOICE_VAT_EXEMPTION_REQUIRED` (422). It is stored on the 0 % lines, printed on the PDF
  and sent in the XML as category `E` with that reason.
- **An invoice needs the company's name, address and SIRET** (`INVOICE_COMPANY_INCOMPLETE`, 422).

### POST `/invoicing/invoices`

```json
{
  "customer": {"name": "Épicerie du Marché", "address": "1 rue Haute", "zip": "67000", "city": "Strasbourg",
               "country": "France", "siret": "", "tva_number": "", "email": "", "is_business": true},
  "save_customer": true,
  "issue_date": "2026-12-27",
  "delivery_date": null,
  "due_date": null,
  "operation": "Livraison de biens",
  "payment_method": "Virement",
  "notes": "",
  "vat_exemption": "",
  "lines": [{"name": "Miel de fleurs 500 g", "desc": "", "qty": "24", "unit": "pot", "vat": "5.5",
             "price_basis": "ht", "price_ht": "4.50", "price_ttc": null}]
}
```

`delivery_date` defaults to the issue date, `due_date` to the issue date plus the company's `payment_days`.
At most 100 lines. Answer: `InvoiceOut` — `id`, `number`, `kind` (`invoice` | `credit`), `year`, `seq`, the dates,
`seller`, `customer`, `lines` (each with `name`, `desc`, `qty`, `unit`, `price`, `vat`, `total`), `total_ht`,
`total_tva`, `total_ttc`, and for a credit note `ref_id`, `ref_number`, `ref_date` and `reason`.

### POST `/invoicing/invoices/{id}/credit`

```json
{"reason": "Pots cassés", "issue_date": null, "lines": [{"index": 0, "qty": "3"}]}
```

`index` is the position of the line in the invoice, `qty` how much to take back. `issue_date` defaults to today.

---

## Beta Programme

Public — no `Authorization` header. One endpoint, used by `/beta` on the website to recruit the
twelve testers Google requires for a closed test before a new developer may publish at all.

| Method | Path | Description |
|--------|------|-------------|
| POST | `/beta/signup` | Ask to be added to a store test. Sends one e-mail; stores nothing. |

---

### POST `/beta/signup`

**Nothing is written to the database.** The server builds one e-mail from the body, sends it to
the address that runs the test programme, and forgets the request. That is the whole endpoint,
and it is why the privacy policy needs no new paragraph: there is no record to keep, export or
delete.

It exists because a closed test on Google Play only admits accounts that were put on the tester
list beforehand — everybody else opens the opt-in link and is told the app is not available. The
address has to reach a human before the link can work.

**Request**

```json
{
  "email": "tester@gmail.com",
  "platform": "android",
  "name": "Camille",
  "device": "Pixel 7a",
  "note": "Je tiens 12 ruches en Alsace."
}
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `email` | string | yes | The **store account**: a Google account for Android, an Apple ID for iPhone. Validated as an address; not checked against the users table, because a tester usually has no HivePulse account yet. |
| `platform` | `android` \| `ios` | yes | Which test track is meant. |
| `name` | string | no | Max 80 characters. |
| `device` | string | no | Max 80 characters. Which phone, so a report can be placed. |
| `note` | string | no | Max 500 characters. |

**Response 200**

```json
{ "received": true }
```

**Errors**

| Code | HTTP | When |
|------|------|------|
| `VALIDATION_ERROR` | 422 | Address is not an address, a field is too long, `platform` is neither value |
| `RATE_LIMITED` | 429 | More than 3 submissions an hour from one client, or more than 40 an hour in total |
| `BETA_SIGNUP_FAILED` | 503 | The e-mail could not be sent |

The 503 is deliberate. Elsewhere `utils/mail.py` swallows a failed send, because the thing the
caller asked for has already been stored and must not look broken over a mail provider's bad
minute. Here nothing is stored, so the mail **is** the request: answering "thanks" when it did
not go out would cost exactly the tester the page exists to find. The message names the address
to write to instead.

The global cap is counted on a fixed identity rather than the client IP, so the mailbox is
protected no matter how many addresses the requests come from.

---

## Object Reference

### Enums

| Enum | Values |
|------|--------|
| `locale` | `en`, `fr`, `de`, `es`, `pl` |
| `hive_type` | `langstroth`, `dadant`, `top_bar`, `warre`, `other` |
| `queen_color` | `white`, `yellow`, `red`, `green`, `blue` |
| `mood` | `calm`, `nervous`, `aggressive` |
| `field_type` | `text`, `number`, `boolean`, `date`, `select` |
| `field_scope` | `user`, `apiary` |
| `field_target` | `hive`, `inspection` |
| `stats_preset` | `30d`, `90d`, `365d`, `all` |
| `nest_status` | `found`, `destruction_ordered`, `destroyed` |
| `sighting_status` | `pending`, `confirmed`, `rejected` |
| `subscription_source` | `apple`, `google`, `web`, `manual` |
| `subscription_status` | `none`, `active`, `grace`, `expired`, `refunded`, `revoked` |

---

## Error Codes

| Code | HTTP | Meaning |
|------|------|---------|
| `INVALID_CREDENTIALS` | 401 | Wrong email or password |
| `TOKEN_EXPIRED` | 401 | Access token has expired |
| `TOKEN_INVALID` | 401 | Token cannot be verified |
| `FORBIDDEN` | 403 | Resource belongs to another user |
| `USER_NOT_FOUND` | 404 | — |
| `APIARY_NOT_FOUND` | 404 | — |
| `HIVE_NOT_FOUND` | 404 | — |
| `INSPECTION_NOT_FOUND` | 404 | — |
| `FIELD_DEFINITION_NOT_FOUND` | 404 | — |
| `QR_BATCH_NOT_FOUND` | 404 | — |
| `QR_TOKEN_NOT_FOUND` | 404 | Token does not exist in any batch |
| `QR_TOKEN_ALREADY_LINKED` | 409 | Token is already assigned to a hive |
| `APIARY_HAS_HIVES` | 409 | Cannot delete apiary while hives exist |
| `QR_BATCH_IN_USE` | 409 | A code of the batch is attached to a hive |
| `TREATMENT_NOT_FOUND` | 404 | Planned treatment that is not visible to the caller |
| `VERSION_CONFLICT` | 409 | The object changed since `base_version`; `detail.current` holds it |
| `ID_ALREADY_USED` | 409 | The client-assigned id is in use |
| `INVALID_CURSOR` | 422 | Unknown `cursor` of `/sync/snapshot` |
| `NOTHING_TO_MOVE` | 400 | Every hive of a move already stands in the target |
| `OWNER_ONLY` | 403 | Visible to the caller as a collaborator, but only the owner may do this |
| `SHARE_NOT_FOUND` | 404 | Invitation or share that is not the caller's |
| `SHARE_TOKEN_INVALID` | 404 | Unknown, used or revoked invitation token |
| `SHARE_ALREADY_EXISTS` | 409 | That address already has this invitation or access |
| `SHARE_WITH_SELF` | 400 | The address belongs to the caller |
| `EMAIL_ALREADY_REGISTERED` | 409 | — |
| `BETA_SIGNUP_FAILED` | 503 | The beta signup e-mail could not be sent |
| `VALIDATION_ERROR` | 422 | Request body failed validation (details in `error.fields`) |
| `QR_BATCH_LIMIT_EXCEEDED` | 422 | Requested count > 50 |
| `HORNET_SIGHTING_NOT_FOUND` | 404 | — |
| `HORNET_NEST_NOT_FOUND` | 404 | — |
| `INVALID_VOTE` | 422 | `vote` must be `yes` or `no` |
| `INVOICING_NOT_AVAILABLE` | 404 | Invoicing is switched off (`INVOICES_ENABLED=0`) and the caller is not an admin |
| `INVOICE_NOT_FOUND` | 404 | Not found, or belongs to somebody else |
| `INVOICE_CUSTOMER_NOT_FOUND` | 404 | — |
| `INVOICE_PRODUCT_NOT_FOUND` | 404 | — |
| `INVOICE_COMPANY_INCOMPLETE` | 422 | Name, address and SIRET are needed before an invoice can be issued |
| `INVOICE_CREDIT_INVALID` | 422 | The credit note takes back more than what is left, or is made for a credit note |
| `INVOICE_LIMIT_REACHED` | 422 | 2000 customers or 500 products |
| `INVOICE_LOGO_INVALID` | 422 | The logo is not an image; the same code comes with 413 when the file is larger than 2 MB |
| `INVOICE_BACKUP_INVALID` | 422 | The file is not a HivePulse invoice backup |
| `INVOICE_NUMBER_CONFLICT` | 409 | Five attempts to take the next number collided; try again |
| `INVOICE_DATE_TOO_EARLY` | 422 | Dated before the last invoice or credit note of the same count |
| `INVOICE_DATE_IN_FUTURE` | 422 | Dated later than tomorrow |
| `INVOICE_NUMBERING_LOCKED` | 409 | The number format was changed although the year already has an invoice |
| `INVOICE_VAT_EXEMPTION_REQUIRED` | 422 | A 0 % line without the reason why no VAT is charged |
| `INVALID_SIGHTING_STATUS` | 422 | `status` must be `confirmed` or `rejected` |
| `WEBHOOK_UNAUTHORIZED` | 401 | Subscription webhook called without the shared secret |
| `WEB_CHECKOUT_UNCONFIGURED` | 503 | No web purchase link is configured on this deployment |
| `FREE_HIVE_LIMIT_REACHED` | 403 | Ten colonies without a subscription; nothing already kept is affected |
