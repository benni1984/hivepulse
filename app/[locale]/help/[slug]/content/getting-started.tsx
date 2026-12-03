import type HelpScreenshot from '@/components/HelpScreenshot';

export default function GettingStartedContent({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">What is HivePulse?</h2>
        <p>
          HivePulse is a beekeeping inspection and community platform for iOS, Android, and the web.
          It lets you log every hive visit — varroa counts, colony mood, queen sightings, brood frames,
          and more — and turns that data into charts and trend analysis over time.
        </p>
        <p>
          Every inspection you record also contributes (anonymously) to platform-wide statistics
          that help the broader beekeeping community understand colony health trends across regions.
        </p>
        <Screenshot src="/docs/screenshots/dashboard-apiary-list.png" caption="HivePulse dashboard showing apiary overview and hive list" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">The three apps</h2>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name"><i className="fas fa-globe" style={{ marginRight: 6 }} />Web dashboard</div>
            <div className="help-stat-card-desc">
              Full-featured dashboard at <strong>hivepulse.multihead.de</strong>. Best for managing apiaries,
              viewing detailed charts, generating QR batches, and exporting data. Works on any browser.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name"><i className="fab fa-apple" style={{ marginRight: 6 }} />iOS app</div>
            <div className="help-stat-card-desc">
              Native iPhone app optimised for field use. Scan a QR code on a hive box to open it instantly,
              log an inspection, and view hive stats — all without opening a browser. It is the same app on
              an iPad, from the App Store, with the tabs along the top where iPadOS puts them, and the
              hive page on a screen large enough to read at the kitchen table.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name"><i className="fab fa-android" style={{ marginRight: 6 }} />Android app</div>
            <div className="help-stat-card-desc">
              Native Android app with the same field-first design. Supports QR scanning via the camera
              and works on phones running Android 8 (API 26) and above.
            </div>
          </div>
        </div>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Creating your account</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Open the registration page</strong>
              <p>Go to <strong>/dashboard/register</strong> on the web, or tap <em>Create account</em> on the login screen of the mobile apps.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Enter your details</strong>
              <p>Provide an email address, a display name, your preferred language (English, French, German, Spanish, or Polish), and a password of at least 8 characters.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Start adding apiaries</strong>
              <p>After registering you land on the apiary list. Tap the <strong>+</strong> button to create your first apiary.</p>
            </div>
          </li>
        </ol>
        <Screenshot src="/docs/screenshots/register-form.png" caption="Registration form on the web dashboard" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Recommended first steps</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Create an apiary</strong>
              <p>Give it a name and optionally a GPS location so it appears on the community map.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Add your hives</strong>
              <p>Create one entry per physical hive box. Choose the hive type that matches your equipment.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Generate and print QR codes</strong>
              <p>From the web, generate a QR batch and print the PDF. Attach one label to each hive box.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Log your first inspection</strong>
              <p>Scan the QR code with your phone, tap <em>New Inspection</em>, and fill in what you observe.</p>
            </div>
          </li>
        </ol>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Log inspections consistently — even if you only record the varroa count — and HivePulse will build meaningful trend charts after a few visits.</p>
        </div>
      </section>
      <section className="help-section">
        <h2 className="help-section-title">Guided tours</h2>
        <p>
          On the website a tour does not describe the app — it points at the actual button on the
          actual screen and waits for you to press it. The rest of the page stays where it is, lit
          around the one control that matters, with a sentence saying why it is the one.
        </p>
        <p>
          There are nine of them: a first colony from an empty account, QR stickers, recording
          without a signal, hornet traps, the beekeeping year, treatments, sharing an apiary,
          your own inspection fields, and moving colonies. Every feature carries a small amber{' '}
          <strong>?</strong> next to its heading that starts the one about it, and{' '}
          <strong>Settings → Guided tours</strong> lists all nine. None of them is spent by being
          watched: start any of them again, a year later, as often as you like.
        </p>
        <p>
          A tour never traps you. Escape leaves it, every step has a way out, and if the control it
          wants is not on the screen it says so instead of dimming the page at nothing.
        </p>
        <p>
          The iPhone and Android apps have the same nine, and they work the same way: the screen
          dims around one real control and waits for you to tap it. Opening the app for the first
          time no longer replaces the apiary list with a slideshow — it lands on the apiary list,
          and the first step points at the amber button. <strong>Settings → Guided tours</strong>
          lists all nine there too, and starting one takes you to the screen it begins on.
        </p>
      </section>


      <section className="help-section">
        <h2 className="help-section-title">Finding your way in the apps</h2>
        <p>
          The iPhone and Android apps are laid out the same way.
        </p>
        <ul style={{ paddingLeft: 20, color: 'var(--text-secondary)', lineHeight: 1.8, fontSize: '.9rem' }}>
          <li><strong>Tabs at the bottom:</strong> Apiaries, Scan, Hornets, Members, Settings.</li>
          <li><strong>Toolbar of the apiary list:</strong> statistics, QR batches, map of moves, beekeeping year.</li>
          <li><strong>Creating something</strong> (an apiary, an inspection, a QR batch, a custom field) is always the amber button at the bottom right.</li>
          <li><strong>Settings</strong> has this help, the release notes with the full list of features, and the guided tour.</li>
        </ul>
      </section>
    </>
  );
}
