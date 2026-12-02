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
   Cloud role — the permissions come from the Play Console, not from here.
3. **APIs & Services → Library** → enable the **Google Play Android Developer API**. Skipping
   this produces a permission error later that looks like anything but a missing API.
4. On the service account: **Keys → Add key → JSON**. Downloaded once. **This key can publish
   in your name.**
5. Play Console → **Users and permissions → Invite new user** → the service account address
   (it ends in `.iam.gserviceaccount.com`, and is `client_email` in the JSON). Grant, for
   HivePulse only: *release to testing tracks*, *release to production*, *edit store
   listing*. Not financial data, not user management.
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

The release is shrunk and obfuscated by R8 (Play Console flags a release without it). Before a
build goes to a track, run **Actions → "Android release smoke test"**: it installs that same
variant on an emulator and walks the screens against staging. The debug build the tests use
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

## 6. Selling in the app — the merchant account comes before everything else

Checked in the console on 2026-12-02: **Monetarisierung → Abos** does not open at all. It answers

> Erforderliche Daten, die für den Zugriff auf diese Seite fehlen — Du musst ein Google
> Payments-Händlerkonto einrichten, um auf diese Seite zuzugreifen

So there is no Play subscription product yet, and none can be created. A **Google Payments
merchant account** is the first step, not a formality on the way: it asks for identity and bank
details and is verified by Google, which takes days rather than minutes. Nothing else on the
Android side can start before it, and it is the one step here that nobody but the account holder
can do.

The order afterwards, once it is verified:

1. **Play Console → Monetarisierung → Abos → Abo erstellen.** Product ID `supporter_yearly` — the
   same identifier the App Store and RevenueCat carry — one base plan, auto-renewing, 1 year,
   €19.99, and the store listing texts per language from `docs/store-listing.md`.
2. **A service account with Play Developer API access**, handed to RevenueCat as a JSON key, so it
   can verify purchases and, within three days, *acknowledge* them. This is not optional
   bookkeeping: Google refunds an unacknowledged purchase automatically, which looks exactly like
   a customer who paid and then got their money back for no reason. It is a **different** service
   account from `PLAY_SERVICE_ACCOUNT_JSON` in section 3, which only uploads bundles.
3. **RevenueCat → Apps → New app configuration → Play Store**, package `com.hivepulse.app`, the
   JSON key from step 2, then the product imported and attached to the **same** `supporter`
   entitlement and the **same** `$rc_annual` package of the `default` offering as the App Store
   and Paddle products.
4. The configuration's **public SDK key** into the GitHub secret
   `REVENUECAT_PUBLIC_KEY_ANDROID` (`android-release.yml` reads it). **It does not exist yet**, so
   today's bundles ship saying the subscription cannot be bought here — which is the honest
   answer while there is nothing to buy.
5. **Lizenztester** (Einstellungen → Lizenztests) for the internal channel, so a test purchase
   costs nothing.

Nothing in the app's code is waiting on any of this: `PurchaseGateway.kt` and the paywall are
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
