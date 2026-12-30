# Android release — what is done and what you have to set up

The app can be built as a signed `.aab`, the format Google Play accepts. What only you can
do is create the signing key and put it into the repository secrets, because a signing key
identifies you as the publisher and must never live in a repository.

**Lose the key and you lose the ability to update the app** under that listing, so the
backup below is not optional advice.

---

## 1. Create the upload key (you, once)

Run this on your machine. It asks for a password twice — once for the keystore, once for
the key. Use the same one for both unless you enjoy bookkeeping.

```bash
keytool -genkeypair -v -keystore hivepulse-upload.jks -alias upload \
  -keyalg RSA -keysize 4096 -validity 10000
```

`keytool` ships with the JDK. On Windows it is at
`C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe` if it is not on your PATH.

It will ask for your name and location; these end up in the certificate and are not shown
to users. Anything accurate is fine.

**Then back it up** — the file plus the passwords, somewhere that survives this laptop.
A password manager entry with the file attached is enough. This is the one secret in the
project that cannot be regenerated.

## 2. Put it into the repository secrets (you)

The workflow needs the keystore as text, so encode it:

```bash
base64 -w0 hivepulse-upload.jks > hivepulse-upload.jks.base64
```

On Windows PowerShell:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("hivepulse-upload.jks")) | Set-Content hivepulse-upload.jks.base64
```

Then add four secrets under **GitHub → Settings → Secrets and variables → Actions**:

| Name | Value |
|------|-------|
| `ANDROID_KEYSTORE_BASE64` | the whole content of the `.base64` file, one line |
| `ANDROID_KEYSTORE_PASSWORD` | the keystore password |
| `ANDROID_KEY_ALIAS` | `upload` |
| `ANDROID_KEY_PASSWORD` | the key password |

Delete the `.base64` file afterwards; keep the `.jks`.

## 3. A service account, so uploads do not need the console (you, once)

Without this, step 4 is clicking. With it, a release is a workflow run.

1. <https://console.cloud.google.com> → create a project (any name).
2. **IAM & Admin → Service Accounts → Create**, name `play-publisher`. Assign **no** Google
   Cloud role — the permissions come from the Play Console, not from here. (This holds for
   *this* account, which only uploads. The second one, `revenuecat`, does need Cloud roles —
   see section 6.)
3. **APIs & Services → Library** → enable the **Google Play Android Developer API**. Skipping
   this produces a permission error later that looks like anything but a missing API.
4. On the service account: **Keys → Add key → JSON**. Downloaded once. **This key can publish
   in your name.**
5. Play Console → **Users and permissions → Invite new user** → the service account address
   (it ends in `.iam.gserviceaccount.com`, and is `client_email` in the JSON). Grant, for
   HivePulse only: *release to testing tracks*, *release to production*, *edit store
   listing*. Not financial data, not user management. (The German console calls the listing right
   *App-Präsenz im Play Store verwalten*.) **Every further app needs its own grant**, and **an app
   that is still a draft also needs *Edit and delete draft apps*** (*App-Entwürfe bearbeiten und
   löschen*): without it the upload runs through and is refused at the last step with
   `403 The caller does not have permission` (#873).
6. GitHub secret **`PLAY_SERVICE_ACCOUNT_JSON`** = the whole file contents. Then delete the
   file or keep it in a password manager.

## 4. Build a bundle, and optionally publish it (either of us)

**GitHub → Actions → "Android Release Bundle" → Run workflow.** It asks for:

- **version_name** — what users see, e.g. `1.0.0`
- **version_code** — optional. Leave it empty and the run number is used. Play rejects any
  upload whose code it has seen before, so it only ever goes up.

Pick a **track** to upload straight to Play, or `none` to only get the artifact. `status:
draft` leaves the release for you to roll out in the console; `completed` releases it to that
track. Tick **changes_not_sent_for_review** when the console already has pending changes —
otherwise Play refuses the upload with a message about unreviewed changes.

Release notes come from `distribution/whatsnew/whatsnew-<locale>`, one file per store
language. The workflow refuses to upload when one is missing or over 500 characters, because
a rejected upload burns the version code: the next attempt needs a higher one.

**They come from the commit the run checks out, and nothing warns you.** The workflow only
checks that the five files exist and fit in 500 characters — never that they describe the
version being uploaded. On 9 December a run started five minutes before the pull request
carrying the 1.1.1 notes was merged, so a bundle calling itself 1.1.1 handed Play the full
1.1.0 feature text, and the mistake is invisible until somebody opens the store listing. So:
merge the notes first, then run this, and check the run's commit (`gh run view <id>
--json headSha`) before believing the upload. `android-release.yml` is also the **only**
workflow that sends `distribution/whatsnew/` to Play — "Play Metadata" uploads the store
listing and never touches release notes, so there is no second chance to correct them except
another upload with a higher version code.

**`alpha` is the closed test.** The track names in the dropdown are Play's API names, not the
console's labels: `alpha` is "Geschlossener Test", `beta` is the open test, `internal` is the
internal track. The same 9 December run went to `internal`, where none of the testers are, and
nobody noticed until the release was looked for on the closed track. The combination that goes
through for a closed-test release is `track: alpha`, `status: completed`,
`changes_not_sent_for_review: false`.

**The closed test is fed by itself (#772).** *Android nightly upload* runs at 01:17 UTC (GitHub
often starts it later). If the app or `hornetkit` changed since the last `play-alpha-<code>` tag, it
starts this workflow with `track: alpha`, `status: completed`, the version from the first line of
`distribution/whatsnew/whatsnew-en-US`, and the run number as version code. A failure opens the
issue *The automatic Android upload failed*. To pause it, disable the workflow under Actions.
A version code typed by hand that is higher than the run number would make the next nightly upload
fail, so leave that field empty. The Hornet tracker app is not uploaded automatically.

**An upload to a track waits and checks first (#766).** The commit has to have passed
`Android unit tests`, `Android UI tests (emulator)` and `Backend (pytest)` in CI; if CI is still
running, the workflow waits for it. The two iPhone uploads do the same with their iOS job, and
TestFlight, which starts on the same push as CI, therefore arrives that much later.

The release is shrunk and obfuscated by R8 (Play Console flags a release without it). Before the
upload, the workflow runs the **"Android release smoke test"**: it installs that same
variant on an emulator and walks the screens against staging (about half an hour; it can also be
started by hand). The debug build the tests use
never runs R8, so this is the only check that a keep rule is missing. The mapping file is inside
the `.aab`; Play Console uses it to read crash reports.

The signed `.aab` is attached to the run as an artifact, kept for 30 days. It is not
published anywhere: a bundle signed with your upload key belongs in the Play Console, not
on a download page. The public preview APK is a different workflow
(`android-preview.yml`).

The workflow refuses to start when a secret is missing, checks that the decoded keystore is
actually readable, and verifies the finished bundle carries a signature — an unsigned
bundle builds happily and is only rejected on upload, which is a slow way to find out.

## 5. Play Console (you)

1. <https://play.google.com/console>, one-off developer registration (25 USD).
2. Create the app, package name `com.hivepulse.app`.
3. Leave **Play App Signing** enabled — the default. Google then holds the key that signs
   what users install, and your key only authorises uploads. That is what makes a lost
   upload key survivable.
4. Upload the `.aab` to internal testing first, install it on your own phone from there,
   and only then promote it.
5. The listing needs: short and full description in each language you want to list,
   screenshots per device size, a 512×512 icon, a 1024×500 feature graphic, a privacy
   policy URL (<https://hivepulse.multihead.de/privacy>) and the **Data safety** form.

### What the Data safety form has to say

Based on what the app actually does:

- **Collected:** email address, name, approximate location (only for apiaries you enter),
  app activity (inspections), **crash logs and diagnostics**.
- **Shared with third parties:** no. Processors acting on our behalf (Sentry, the hosting
  provider) do not count as sharing.
- **Encrypted in transit:** yes.
- **Deletion:** yes, users can request it — the app has account deletion built in.

Declare crash logs. Sentry is active in release builds, and an undeclared category is a
common reason for a rejection.

## 6. Selling in the app — done on 2026-12-02, and what each step actually cost

All of it is in place: merchant account, subscription product, a second service account, the
purchase-validation link to RevenueCat and real-time notifications proven by a test message.
What is written below is what was done, in the order it had to happen, with the two places
that cost time marked. A third — the price field — is in `docs/store-listing.md`, because what
it does belongs next to the texts it is printed beside.

### The merchant account

Until it exists, **Monetarisierung → Abos** does not open at all; it answers

> Erforderliche Daten, die für den Zugriff auf diese Seite fehlen — Du musst ein Google
> Payments-Händlerkonto einrichten, um auf diese Seite zuzugreifen

**Correction to what this page said before:** it does *not* necessarily take days. It asks for
identity, address and a bank account, and it was active within minutes, because the Google
payments profile and its verified identity already existed from other Google services — only
the payout bank account had to be chosen. Plan for days only if no payments profile exists yet.
The account type is fixed to *Organisation* on an existing business profile and cannot be
changed there.

### The subscription product

**Monetarisierung → Abos → Abo erstellen**, product ID `supporter_yearly` — the same identifier
the App Store and RevenueCat carry. One base plan, `yearly`, auto-renewing, 1 year. The
localised name, the four benefits per language, the base-plan settings and — importantly — the
price are in `docs/store-listing.md` under "In-app purchase". **Read the price note there
before touching the price:** the Play field is tax-exclusive, so the figure typed in is not the
figure the customer pays.

Two permanences to get right the first time: the **subscription ID can never be changed or
reused**, and a **base plan ID** takes only lowercase letters, digits and hyphens — no
underscore, which is why the base plan is `yearly` and not `supporter_yearly`.

### The second service account — read-only on purpose

`revenuecat@hivepulse-publishing.iam.gserviceaccount.com`, created in the same Cloud project as
`play-publisher` but **separate from it**: a leaked RevenueCat key must not be able to publish a
release.

In the **Play Console → Nutzer und Berechtigungen**, invited for HivePulse only, with:

- *Finanzdaten, Bestellungen und Antworten aus der Kündigungsumfrage ansehen*
- *Bestellungen und Abos verwalten* — this is the one that lets RevenueCat **acknowledge** a
  purchase within three days. Without acknowledgement Google refunds it automatically, which
  looks to the customer exactly like a payment reversed for no reason.
- *App-Informationen ansehen und Bulk-Berichte herunterladen (schreibgeschützt)*, which pulls in
  *Informationen zur App-Qualität ansehen* by itself

**Not** *Store-Präsenz verwalten* and nothing that releases. This mirrors the decision not to
hand Apple's App Store Connect API key to RevenueCat either: a validation service needs to read
orders, not to ship apps.

In **Google Cloud IAM**, on the project, it also needs two roles — and this is the first place
that costs time, because nothing in RevenueCat says which:

| Role | Why |
|---|---|
| `roles/pubsub.editor` | RevenueCat creates and manages the notification topic itself |
| `roles/monitoring.viewer` | its credential check reads the topic's metrics |

Two APIs have to be enabled in the project: **Google Play Android Developer API** and **Cloud
Pub/Sub API**. Without the second, saving the credentials in RevenueCat answers "Google Cloud
Pub/Sub API must first be enabled" — the JSON is stored anyway, so the error is easy to read as
harmless and is not.

Google documents that **new Play service credentials can take up to 36 hours** to work with the
Play Developer API. Ours worked immediately; do not conclude from a first failure that
something is wrong with the key.

### RevenueCat, and notifications in both directions

**RevenueCat → Apps → HivePulse (Play Store)**, package `com.hivepulse.app`: upload the JSON
key, then press *Connect to Google* under Google developer notifications. Three checks have to
go green — "Valid credentials". While the two Cloud roles were missing, the page said instead

> Service account credentials need attention — We were unable to validate your credentials

and the topic dropdown showed "No options", which is the same cause wearing a different hat.

RevenueCat then creates the topic `projects/hivepulse-publishing/topics/Play-Store-Notifications`.
Two things about it:

1. The first *Connect to Google* threw console errors and did not persist — but it **had**
   created the topic. Reload, pick the topic that now exists, press Connect again.
2. Paste the topic name into **Play Console → Monetarisierung → Einrichtung der Monetarisierung
   → Echtzeitbenachrichtigungen** and send the *Testbenachrichtigung*. It fails with "Die
   Testbenachrichtigung konnte nicht gesendet werden" until
   `google-play-developer-notifications@system.gserviceaccount.com` is added as **Pub/Sub
   Publisher** on that topic. That is the second place that costs time, and it is Google
   publishing into our own project — not RevenueCat.

Verified end to end: RevenueCat recorded *Last received 2026-12-02, 10:37 a.m. UTC*.

Finally, **RevenueCat → Products → HivePulse (Play Store) → Import** finds the product as
`supporter_yearly:yearly` (`<product_id>:<base_plan_id>`). Attach it to the **same** `supporter`
entitlement and add it to the **same** `$rc_annual` package of the **same** `default` offering
as the App Store and Paddle products, so one package now carries all three stores.

### The build value, and the one thing still open

The configuration's **public SDK key** is in the GitHub secret `REVENUECAT_PUBLIC_KEY_ANDROID`
(`android-release.yml` reads it) **as of 2026-12-02**. Bundles built before that date ship
saying the subscription cannot be bought here, which was the honest answer while there was
nothing to buy.

**Lizenztester** are set, on 2026-12-02: *Konto verwalten → Einstellungen für Google Play-Apps
→ Lizenztest*. Note this is an account-level page, not an app-level one, and the change it saves
"betrifft alle deine Apps".

It takes an **e-mail list**, not single addresses, and the closed test's own list — "Geschlossener
Test 1", 14 testers — is the one ticked. That is deliberate: the people who should try the
purchase are exactly the people testing the app, and a tester charged €19.99 for helping is a
tester who stops helping. Licence response stays **RESPOND_NORMALLY**, so a test purchase behaves
like a real one instead of answering with a canned licence state.

A test purchase renews on Play's accelerated clock rather than yearly, so a yearly subscription
expires in minutes. That is the point of it, and the reason a tester's "it cancelled itself" is
not a bug report.

Nothing in the app's code was waiting on any of this: `PurchaseGateway.kt` and the paywall are
finished, and `STORE_CHECKOUT_ENABLED` keeps them quiet until the server says otherwise. See
`docs/subscription-setup.md` for the switch and `docs/app-store-setup.md` for the iPhone's half.

## One upload warning that is expected — and please read this before acting on it

**"Contains native code without debug symbols"** stays, on every upload, and is not a problem.
It has now been investigated **four** times, because each time somebody saw the warning rather
than this page:

1. Originally: the native libraries are third-party and arrive already stripped. Tried
   `ndk { debugSymbolLevel = ... }`, measured the resulting bundle, found zero symbol entries,
   removed it again — and wrote that down, here.
2. #418 set `debugSymbolLevel = "SYMBOL_TABLE"` again and closed the issue. Version codes 10,
   11 and 12 shipped without symbols.
3. #451 found a genuine second cause: AGP needs the NDK's `llvm-strip` and only *warns* when
   it cannot find one, so the setting could not have worked even in principle. The runner's NDK
   is now resolved — and the next bundle still had no symbols.
4. #455 read the ELF section headers of the six libraries, in the published AARs and in the
   bundle Play received for 1.0.4: `.dynsym` in every one, `.symtab` in none. `SYMBOL_TABLE`
   lifts `.symtab`. There is nothing to lift, with or without an NDK. **Decided: the warning
   stays.**

The setting and the NDK resolution are both still in place on purpose, so that native code of
our own — or a dependency that starts publishing unstripped libraries — produces symbols without
anybody having to remember. `scripts/check_native_debug_symbols.py` asks each packaged library
whether it carries a `.symtab` before demanding a symbol file for it, and fails the release only
when symbols that *could* exist were dropped.

The consequence to accept: a crash inside ML Kit's scanner or inside Sentry's own library reads
as bare addresses, in Play and in Sentry. Our Kotlin frames are a separate matter — Play reads
them from the mapping file inside the `.aab`; Sentry does not get that file at all, which is
#452 and is worth fixing.

**"No deobfuscation file"** no longer appears: R8 has been on since #407 and the mapping file
travels inside the bundle.

## A size note, before it alarms somebody

The bundle is ~27 MB, and ~20 MB of that is the ML Kit barcode scanner shipped for four
CPU architectures. **Play serves each device only its own architecture**, so the actual
download is far smaller than the bundle. If it ever needs to shrink further, the unbundled
variant (`play-services-mlkit-barcode-scanning`) keeps the scanner in Play Services instead
of in the app — at the cost of a first-use download on the device.

## Deliberately left off

**Code shrinking (R8) is disabled** for the first release. Hilt, Room, Gson and Sentry all
need keep rules, and a wrong rule breaks the release build only — never the debug build the
tests run against. The bundle is larger than it needs to be; that is a worthwhile trade
until the release build has been smoke-tested on a real device. `isMinifyEnabled` in
`android/app/build.gradle.kts` is the one line to flip, and the first thing to re-test
afterwards is anything that reads JSON.

## The weekly listing check (#774)

*Play listing drift* runs on Monday mornings, reads title, short and full description of all five
languages from Play and compares them with `docs/store-listing.md`. It changes nothing in Play.
While they differ, the issue *The Play listing differs from docs/store-listing.md* is open.
Pictures and the Hornet tracker listing are not compared.
