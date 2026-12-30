"""The screenshot workflow is only worth anything if it keeps working by itself.

Nothing exercises it until a green CI on main sets it off, so its wiring is checked here: the platforms
it plans are the ones the freshness script knows, every capture is gated on its plan, the store
workflows can be called, and what is committed is recorded in the manifest.
"""
import importlib.util
import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def _workflow(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / f"{name}.yml").read_text(encoding="utf-8"))


def _ios_leg(device: str) -> dict:
    """The per-device half of the iPhone/iPad matrix: simulators, accepted sizes, artifact names."""
    matrix = _workflow("ios-store-screenshots")["jobs"]["capture"]["strategy"]["matrix"]
    legs = [leg for leg in matrix["include"] if leg["device"] == device]
    assert len(legs) == 1, f"{device} is not in the matrix exactly once: {legs}"
    return legs[0]


def _triggers(workflow: dict) -> dict:
    # YAML reads a bare `on:` as the boolean True.
    return workflow.get("on") or workflow.get(True)


def _text(name: str) -> str:
    return (WORKFLOWS / f"{name}.yml").read_text(encoding="utf-8")


def test_it_runs_after_every_green_ci_on_main_and_on_demand():
    triggers = _triggers(_workflow("update-help-screenshots"))

    assert triggers["workflow_run"]["workflows"] == ["CI"]
    assert triggers["workflow_run"]["branches"] == ["main"]
    assert "workflow_dispatch" in triggers
    assert triggers["workflow_dispatch"]["inputs"]["platform"]["default"] == "stale"


def test_it_plans_exactly_the_platforms_the_freshness_check_knows():
    spec = importlib.util.spec_from_file_location("fresh", ROOT / "scripts" / "check_screenshot_freshness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    plan = _workflow("update-help-screenshots")["jobs"]["plan"]

    assert sorted(plan["outputs"]) == sorted(set(module.WATCHED) | {"ref"})


def test_every_capture_runs_only_when_its_platform_is_stale():
    jobs = _workflow("update-help-screenshots")["jobs"]

    assert "outputs.web == 'true'" in jobs["web"]["if"]
    assert "outputs.android == 'true'" in jobs["android"]["if"]
    assert "outputs.android == 'true'" in jobs["store-android"]["if"]
    assert "outputs.ios == 'true'" in jobs["store-ios"]["if"]
    for name in ("web", "android", "store-android", "store-ios"):
        assert "plan" in jobs[name]["needs"] if isinstance(jobs[name]["needs"], list) else jobs[name]["needs"] == "plan"


def test_every_capture_photographs_the_commit_the_manifest_describes():
    text = _text("update-help-screenshots")

    # The plan, the captures and the manifest all start from the commit CI just tested.
    assert "github.event.workflow_run.head_sha" in text
    assert text.count("ref: ${{ needs.plan.outputs.ref }}") >= 4


def test_the_store_workflows_can_be_called_with_a_commit():
    for name in ("android-store-screenshots", "ios-store-screenshots"):
        triggers = _triggers(_workflow(name))

        assert "workflow_dispatch" in triggers, f"{name} lost its manual trigger"
        assert "ref" in triggers["workflow_call"]["inputs"], f"{name} cannot be called with a commit"
        assert "ref: ${{ inputs.ref }}" in _text(name)


def test_the_web_artifact_holds_no_picture_of_another_platform():
    """It is unpacked over what the open pull request already holds (#859)."""
    steps = _workflow("update-help-screenshots")["jobs"]["web"]["steps"]
    upload = next(s for s in steps if s.get("with", {}).get("name") == "web-screenshots")
    assert upload["with"]["path"].split() == [
        "public/docs/screenshots/*.png",
        "!public/docs/screenshots/android-*.png",
        "!public/docs/screenshots/ios-*.png",
    ]


def test_the_iphone_help_images_come_from_the_english_store_set():
    commit = _text("update-help-screenshots")

    # One artifact per language, named after it; the English one is what the help images are cut from.
    # One artifact per language and device family. Since #581 the name comes from the matrix,
    # and the iPhone leg is the one that has to keep the old name.
    assert "name: ${{ matrix.all_artifact }}-${{ matrix.language }}" in _text("ios-store-screenshots")
    assert _ios_leg("iphone")["all_artifact"] == "all-screenshots"
    assert "language: [de, en, fr, es, pl]" in _text("ios-store-screenshots")
    assert "name: all-screenshots-en" in commit
    assert "pick_ios_help_screenshots.py" in commit


def test_the_iphone_help_images_do_not_hang_on_the_other_four_store_languages():
    """Cut from the English set alone - but the steps that do it were gated on
    needs.store-ios.result, the result of a matrix of five store languages. A flaky simulator leg
    in German therefore lost the iPhone help images for a whole run, and the run stayed green,
    because this job's own condition is satisfied by web or Android alone (#462, run
    43953941991). The gate has to ask whether the English set arrived, nothing else."""
    commit = _workflow("update-help-screenshots")["jobs"]["commit"]
    steps = {s.get("name"): s for s in commit["steps"]}

    download = steps["Download the English App Store set"]
    cut = steps["Cut the iPhone help images from it"]
    record = steps["Record what the pictures were taken from"]

    # "Was it attempted at all", not "did all five go well".
    assert download["if"] == "needs.store-ios.result != 'skipped'"
    assert download["continue-on-error"] is True, "a missing English set must not fail the job"
    # And everything after it asks the step before, not the matrix.
    assert cut["if"] == "steps." + download["id"] + ".outcome == 'success'"
    assert record["env"]["IOS"] == "${{ steps." + cut["id"] + ".outcome }}"

    for step in (download, cut, record):
        assert "needs.store-ios.result == 'success'" not in str(step), (
            repr(step.get("name")) + " is tied to all five store languages again")


def test_the_commit_job_still_runs_when_one_store_language_failed():
    """The other half of #462: when the iPhone was the only stale platform and one of its five
    languages failed, the old condition skipped this job altogether, and the English set was
    thrown away with the runner that held it."""
    commit = _workflow("update-help-screenshots")["jobs"]["commit"]

    assert "needs.store-ios.result != 'skipped'" in commit["if"]
    assert "needs.store-ios.result == 'success'" not in commit["if"]


def test_what_was_retaken_is_recorded_in_the_manifest_in_the_same_pull_request():
    commit = _text("update-help-screenshots")

    for platform in ("web", "android", "ios"):
        assert f"--platform {platform}" in commit
    assert commit.index("check_screenshot_freshness.py --update") < commit.index("create-pull-request")
    # A failed platform must stay stale, so the manifest is updated per platform and not as a whole.
    assert 'check_screenshot_freshness.py --update $args' in commit


def test_the_commit_job_does_not_wait_for_a_platform_that_was_not_due():
    commit = _workflow("update-help-screenshots")["jobs"]["commit"]

    assert "always()" in commit["if"]
    assert set(commit["needs"]) >= {"plan", "web", "android", "store-ios"}


def test_both_stores_are_photographed_in_the_same_languages_and_the_same_eight_screens():
    """The two apps look and behave alike, and so do their listings. Polish was missing from the
    iPhone set while the Android one had it, and the eight screens were chosen for one platform."""
    android = _workflow("android-store-screenshots")["jobs"]["capture"]["strategy"]["matrix"]["language"]
    iphone = _workflow("ios-store-screenshots")["jobs"]["capture"]["strategy"]["matrix"]["language"]

    assert android == iphone
    assert "pl" in iphone

    pick = _text("ios-store-screenshots")
    for name in ("23-home-summary", "05-hive-detail", "18-inspection-form", "19-inspection-frames",
                 "27-beekeeping-year", "28-moves-map", "29-treatments-planned", "30-health-map"):
        assert name in pick, f"{name} is not in the iPhone listing set"
        assert f'snap("{name}"' in (ROOT / "ios/HivePulseUITests/ScreenshotUITests.swift").read_text(encoding="utf-8")


def _freshness_module(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / "check_screenshot_freshness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_fingerprint_ignores_the_line_endings_of_the_clone():
    """A Windows clone with core.autocrlf=true holds every watched source file with CRLF; the
    Linux runner that writes the manifest holds it with LF. Hashing the raw bytes reported all
    three platforms stale on Windows however current the pictures were — a notice nobody could
    act on, which is worse than no notice, because it hides the real one."""
    fresh = _freshness_module("fresh_eol")

    lines = [b"export const a = 1;", b"export const b = 2;", b""]
    lf = ROOT / "backend" / "tests" / "__eol_lf.tmp"
    crlf_file = ROOT / "backend" / "tests" / "__eol_crlf.tmp"
    try:
        lf.write_bytes(bytes([10]).join(lines))
        crlf_file.write_bytes(bytes([13, 10]).join(lines))
        assert lf.read_bytes() != crlf_file.read_bytes()
        assert fresh._digest(lf) == fresh._digest(crlf_file)
    finally:
        lf.unlink(missing_ok=True)
        crlf_file.unlink(missing_ok=True)


def test_the_fold_changes_nothing_for_the_runner_that_writes_the_manifest():
    """The fingerprints in the manifest were written on Linux, where no file holds a CRLF. The
    fold has to be a no-op there, or every platform goes stale at once and the screenshot
    workflow retakes everything for nothing.

    This replaces an earlier test that compared the manifest against this checkout. That one
    went red on every interface change — before the screenshots had been retaken, which is the
    normal state of a branch — so it reported the thing the non-blocking freshness job already
    reports, as a failure. A test that fails when nothing is wrong is the alarm this fold was
    written to remove."""
    import hashlib

    fresh = _freshness_module("fresh_noop")

    lf = ROOT / "backend" / "tests" / "__eol_runner.tmp"
    try:
        content = bytes([10]).join([b"a = 1", b"b = 2", b""])
        lf.write_bytes(content)
        assert fresh._digest(lf) == hashlib.sha256(content).hexdigest()
    finally:
        lf.unlink(missing_ok=True)


def test_every_playwright_job_runs_on_a_pinned_ubuntu():
    """Playwright's chromium builds lag a new Ubuntu release.

    When `ubuntu-latest` became Ubuntu 26.04 the web screenshot job died with
    "Playwright does not support chromium on ubuntu26.04-x64" (#510). Raising the Playwright
    version was tried and changed nothing (#512), because the missing piece is upstream's browser
    build. The runner is pinned instead (#516), and this keeps it pinned: a later tidy-up that
    puts `ubuntu-latest` back would not fail until the next capture, which nobody is watching.

    Jobs that drive a browser only. The Android emulator jobs are deliberately not covered.
    """
    offenders = []
    for name in ("update-help-screenshots", "ci"):
        for job_id, job in (_workflow(name).get("jobs") or {}).items():
            steps = job.get("steps") or []
            drives_a_browser = any(
                "playwright" in str(step.get("run", "")).lower() for step in steps
            )
            if drives_a_browser and job.get("runs-on") == "ubuntu-latest":
                offenders.append(f"{name}.yml::{job_id}")

    assert not offenders, (
        "these jobs install or run Playwright on ubuntu-latest and will break on the next "
        f"runner rollover: {', '.join(offenders)}"
    )


def test_the_two_jobs_that_use_playwright_are_the_ones_we_think():
    """A guard for the guard above: if a job stops matching, the check silently covers nothing."""
    found = set()
    for name in ("update-help-screenshots", "ci"):
        for job_id, job in (_workflow(name).get("jobs") or {}).items():
            if any("playwright" in str(s.get("run", "")).lower() for s in (job.get("steps") or [])):
                found.add(f"{name}::{job_id}")

    assert found == {
        "update-help-screenshots::web",  # captures the help-page pictures
        "ci::web",                       # installs chromium, runs the local e2e suite
        "ci::e2e-staging",               # drives the deployed staging site
    }, found


def test_the_gate_in_front_of_production_installs_from_the_lockfile():
    """The E2E job decides whether a commit reaches production (#513).

    It used to run `rm -f package-lock.json && npm install`, so it re-resolved every semver range
    on each run: two runs of one commit could install different dependencies, and a bad release
    of any transitive package reached the gate the day it was published. It also hid #510 -- the
    screenshot job broke on the pinned Playwright while this job silently floated past it, so the
    correct job failed and the incorrect one was saved by its own incorrectness.

    Safe here because this job drives Playwright against deployed staging and builds nothing.
    The jobs that do build still delete the lock file; see the comment on the web job.
    """
    job = _workflow("ci")["jobs"]["e2e-staging"]
    installs = [
        str(step.get("run", ""))
        for step in job["steps"]
        if "npm" in str(step.get("run", "")) and "playwright" not in str(step.get("run", ""))
    ]

    assert installs, "the E2E job no longer installs anything -- has it been restructured?"
    assert any(run.strip() == "npm ci" for run in installs), installs
    for run in installs:
        assert "rm -f package-lock.json" not in run, (
            "the lock file deletion is back in the gate in front of the production deploy"
        )


# --- The iPad set (#581) -------------------------------------------------------------------
# Apple keeps one screenshot set per device family and refuses a version that supports the iPad
# without 13" pictures. The second leg of the matrix is the whole of that requirement, and none of
# it can be seen before a release is sent off, so it is pinned here.


def test_both_device_families_are_photographed_in_every_language():
    matrix = _workflow("ios-store-screenshots")["jobs"]["capture"]["strategy"]["matrix"]

    assert matrix["device"] == ["iphone", "ipad"]
    assert matrix["language"] == ["de", "en", "fr", "es", "pl"]


def test_the_ipad_leg_asks_for_a_size_the_thirteen_inch_slot_accepts():
    sizes = _ios_leg("ipad")["accepted"].split()

    # What an iPad Pro 13-inch simulator writes, and the older 12.9" pixel size Apple still takes.
    assert "2064x2752" in sizes
    assert "2048x2732" in sizes
    # The iPhone sizes must not be accepted here: a run that quietly photographed a phone would
    # upload eight pictures Apple rejects, and the error arrives in the console.
    assert "1320x2868" not in sizes


def test_every_ipad_candidate_is_a_thirteen_inch_device():
    for candidate in _ios_leg("ipad")["candidates"].split("|"):
        assert "13-inch" in candidate or "12.9-inch" in candidate, candidate


def test_the_simulator_is_found_by_the_shape_of_its_uuid():
    """simctl prints "iPad Pro 13-inch (M4) (UUID) (Shutdown)". The iPhone step used to split on
    brackets and take the second field, which on an iPad is the chip, not the device - the
    destination would then be a name xcodebuild has never heard of."""
    action = WORKFLOWS.parent / "actions" / "resolve-simulator" / "action.yml"
    text = action.read_text(encoding="utf-8")

    for name in ("ios-store-screenshots", "hornets-ios-store-screenshots"):
        assert "uses: ./.github/actions/resolve-simulator" in _text(name), name
        assert "uses: ./.github/actions/check-screenshot-sizes" in _text(name), name
    assert "shell: bash -e {0}" in text, "pipefail would end the search at the first missing device"
    assert "[0-9A-Fa-f]{8}-([0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}" in text
    assert "awk -F'[()]'" not in text, "back to splitting a device name on its brackets"


def test_the_two_sets_cannot_overwrite_each_other():
    """Both end up in one folder per language for the upload, and the eight file names are the
    same on both devices. Without the prefix the iPad pictures would land on top of the iPhone
    ones and the listing would lose a device family without a word being said."""
    assert _ios_leg("iphone")["prefix"] == ""
    assert _ios_leg("ipad")["prefix"] == "ipad-"
    assert _ios_leg("iphone")["store_artifact"] == "app-store-screenshots"
    assert _ios_leg("ipad")["store_artifact"] == "app-store-screenshots-ipad"
    assert "${{ matrix.prefix }}" in _text("ios-store-screenshots")


def test_the_upload_sends_both_sets_to_the_console():
    """The pictures are of no use in an artifact nobody reads: App Store Metadata is what puts
    them in the console, and it has to ask for the iPad set by name."""
    text = _text("app-store-metadata")

    assert 'for artifact in "$PICTURES" "$PICTURES-ipad"; do' in text
    # And it must notice a run from before the iPad was supported instead of uploading half a
    # listing and leaving the 13" slot empty.
    assert "no iPad screenshots for $lang" in text


def test_no_matrix_value_with_a_quote_in_it_is_pasted_into_a_shell_script():
    """A `${{ }}` expression inside a `run:` is pasted in before bash ever sees the script.

    The slot names carry a double quote -- `6.9" iPhone`, `13" iPad` -- and substituted into a
    double-quoted shell string that quote ended the string. All ten legs of the first real run
    died on `syntax error near unexpected token '}'`, pointing at the step summary's block three
    lines further down, and the capture itself had already succeeded: the pictures were taken and
    then thrown away. Such a value belongs in `env:`, where the shell reads it as data.

    This is a rule about every matrix key, not about `slot`, because the next one will be a
    simulator name or a store slot too.
    """
    job = _workflow("ios-store-screenshots")["jobs"]["capture"]
    matrix = job["strategy"]["matrix"]

    values: dict[str, list[str]] = {}
    for key, entry in matrix.items():
        if key == "include":
            continue
        values.setdefault(key, []).extend(str(v) for v in entry)
    for leg in matrix["include"]:
        for key, value in leg.items():
            values.setdefault(key, []).append(str(value))

    risky = sorted(key for key, seen in values.items()
                   if any('"' in v or "'" in v for v in seen))
    assert "slot" in risky, (
        "the slot names no longer carry a quote, so this test has stopped testing anything: "
        f"{values.get('slot')}"
    )

    for step in job["steps"]:
        script = step.get("run")
        if not script:
            continue
        name = step.get("name", "an unnamed step")
        for key in risky:
            for spelling in (f"${{{{ matrix.{key} }}}}", f"${{{{matrix.{key}}}}}"):
                assert spelling not in script, (
                    f"{name!r} pastes matrix.{key} into its shell script, and that value holds a "
                    f"quote. Pass it through the step's env: and read it as $"
                    f"{key.upper()} instead."
                )


def test_the_suites_an_ipad_runs_do_not_go_through_tab_bars():
    """`app.tabBars` is empty on an iPad, so a query through it can only fail there.

    Two suites run on an iPad simulator: `IPadLayoutUITests` (the iPad leg of CI) and
    `ScreenshotUITests` (every leg of the store-screenshot workflow). Both did go through
    `app.tabBars`, and it cost two full runs to find out -- the first killed three of four iPad
    layout tests, the second nine of nineteen captures, each roughly forty minutes after the push
    and none of it visible in a screenshot. They use `XCUIApplication.tabButton(_:)` instead,
    which prefers the real bar where there is one.

    The other UI suites are not listed on purpose: they only ever run on an iPhone, where the bar
    is real and the query is the more precise of the two.
    """
    tests = ROOT / "ios" / "HivePulseUITests"
    shared = (tests / "TabAndBarQueries.swift").read_text(encoding="utf-8")
    assert "func tabButton(" in shared and "func barButton(" in shared, (
        "the shared queries have moved or been renamed; this test and the suites below need to "
        "follow them"
    )

    for name in ("IPadLayoutUITests.swift", "ScreenshotUITests.swift"):
        source = (tests / name).read_text(encoding="utf-8")
        # Code only: both files explain in prose why `app.tabBars` is the wrong query here, and
        # that explanation is the reason the next person does not repeat it.
        code = [line for line in source.splitlines()
                if not line.lstrip().startswith("//")]
        offenders = [line.strip() for line in code if ".tabBars" in line]
        assert not offenders, (
            f"{name} runs on an iPad, where app.tabBars finds nothing. Use app.tabButton(label) "
            f"from TabAndBarQueries.swift. Found: {offenders}"
        )


def test_every_toolbar_lookup_on_an_ipad_carries_a_label():
    """A folded toolbar item keeps its label, not its identifier.

    `barButton` taps the "More" button iPadOS folds the overflow into -- and the first run with
    that handling still failed, because the menu it opens holds no `editApiaryButton`: UIKit
    rebuilds the folded items as menu entries and does not carry the accessibility identifier
    over. The label is all that is left, so every call site passes the localized one.

    Without it a leg fails ten minutes in, on a macOS runner, once per language.
    """
    tests = ROOT / "ios" / "HivePulseUITests"
    source = (tests / "ScreenshotUITests.swift").read_text(encoding="utf-8")

    calls = re.findall(r"barButton\((.*?)\)\s*(?:\.|$)", source, re.MULTILINE)
    assert calls, "no barButton call sites found -- has the helper been renamed?"

    without_label = [call for call in calls if "label:" not in call]
    assert not without_label, (
        "these toolbar lookups would fail on an iPad as soon as iPadOS folds them into the "
        f"overflow menu, where only the label is left: {without_label}"
    )


# The three screens whose toolbars the store screenshots are taken through, and the icons that
# must stay reachable on each. iPadOS folds what does not fit beside its floating tab bar into a
# menu that is not in the app's element tree at all -- tapping "More" and then looking for the
# item finds nothing, by identifier or by label. Four of the eight store pictures are taken
# through buttons that were landing there.
TOOLBAR_SCREENS = {
    "Views/Apiaries/ApiaryListView.swift": ["qrBatchesButton", "movesOverviewButton",
                                            "beekeepingYearButton"],
    "Views/Apiaries/ApiaryDetailView.swift": ["moveHivesButton", "shareApiaryButton",
                                              "apiaryTreatmentsButton", "apiaryFieldsButton",
                                              "editApiaryButton"],
    "Views/Hives/HiveDetailView.swift": ["shareHiveButton", "editHiveButton", "hiveQRButton",
                                         "hiveStatsButton"],
}


@pytest.mark.parametrize("view", sorted(TOOLBAR_SCREENS))
def test_the_toolbars_the_store_pictures_go_through_split_on_an_ipad(view: str):
    """Each of them puts its first icons on the leading side when `splitsToolbar` says so.

    Without the split the last icons are folded away and the 13" listing is four pictures
    instead of eight.
    """
    source = (ROOT / "ios" / "HivePulse" / view).read_text(encoding="utf-8")

    assert "ToolbarItemGroup(placement: .topBarLeading)" in source, (
        f"{view} puts its whole toolbar on the trailing side, where an iPad folds the end of it "
        "into a menu no test can open"
    )
    assert "if splitsToolbar {" in source and "if !splitsToolbar {" in source, (
        f"{view} must place the same icons on one side or the other, not on both: see "
        "ToolbarSplit"
    )


@pytest.mark.parametrize("view,identifiers", sorted(TOOLBAR_SCREENS.items()))
def test_every_toolbar_icon_is_named(view: str, identifiers: list):
    """An icon with no accessibility label is a nameless entry wherever it ends up.

    The hive page's QR and statistics buttons had none. That is a screen reader's problem first
    and a test's second, and both are the same fix.
    """
    lines = (ROOT / "ios" / "HivePulse" / view).read_text(encoding="utf-8").splitlines()

    for identifier in identifiers:
        where = [i for i, line in enumerate(lines)
                 if f'accessibilityIdentifier("{identifier}")' in line]
        assert where, f"{identifier} is gone from {view}"
        around = "\n".join(lines[max(0, where[0] - 8):where[0] + 3])
        assert ".accessibilityLabel(" in around, (
            f"{identifier} in {view} has no accessibilityLabel"
        )


def test_the_android_screenshot_emulators_get_more_than_the_actions_two_cores_and_2gb():
    """The launcher of a 2-core, 2 GB Pixel 6 emulator with software graphics hangs and Android
    shows "Pixel Launcher isn't responding" until the app never reaches its login screen (runs
    49161457426 and 49517322042, Play fr, pl, de). The hosted runner has 4 cores and 16 GB, and
    the build is a separate step, so the emulator may have half of it."""
    import re
    # The sizes live in one action; both workflows must call it for every emulator step.
    text = (ROOT / ".github/actions/run-android-emulator/action.yml").read_text(encoding="utf-8")
    cores = int(re.search(r"^\s+cores:\s*(\d+)", text, re.M).group(1))
    ram = int(re.search(r"^\s+ram-size:\s*(\d+)M", text, re.M).group(1))
    assert cores >= 4 and ram >= 4096, (cores, ram)
    for name in ("android-store-screenshots.yml", "update-help-screenshots.yml"):
        workflow = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
        assert "android-emulator-runner" not in workflow, f"{name} sizes an emulator of its own"


# --- Web and Android do not wait for the iPhone (#779) --------------------------------------


def test_ci_starts_web_and_android_without_waiting_for_the_ios_job():
    job = _workflow("ci")["jobs"]["early-screenshots"]

    assert "ios" not in job["needs"], "it would wait for the job it exists to get ahead of"
    assert {"web", "android-unit", "android-ui", "e2e-staging"} <= set(job["needs"])
    assert job["permissions"] == {"actions": "write"}
    run = job["steps"][0]["run"]
    assert "platform=early" in run and 'sha="$GITHUB_SHA"' in run


def test_the_early_start_only_follows_a_green_merge_that_runs_the_ios_job():
    condition = _workflow("ci")["jobs"]["early-screenshots"]["if"]

    assert "github.event_name == 'push' && github.ref == 'refs/heads/main'" in condition
    assert "needs.changes.outputs.ios == 'true'" in condition
    assert "!contains(needs.*.result, 'failure')" in condition
    # A failed deploy leaves the E2E job skipped, not failed, so the deploy is asked itself.
    assert "deploy-staging" in _workflow("ci")["jobs"]["early-screenshots"]["needs"]


def test_the_early_run_leaves_the_iphone_to_the_run_after_ci():
    workflow = _workflow("update-help-screenshots")

    assert "early" in _triggers(workflow)["workflow_dispatch"]["inputs"]["platform"]["options"]
    decide = next(s for s in workflow["jobs"]["plan"]["steps"] if s.get("name") == "Decide")
    assert 'early) if [ "$platform" = "ios" ]; then value=false' in decide["run"]
    assert "ref: ${{ inputs.sha ||" in _text("update-help-screenshots")


# --- The emulator that never gets going (#752) ----------------------------------------------


@pytest.mark.parametrize("name,job", [("android-store-screenshots", "capture"),
                                      ("update-help-screenshots", "android")])
def test_the_android_capture_is_tried_a_second_time_with_the_same_settings(name, job):
    steps = _workflow(name)["jobs"][job]["steps"]
    first, second = [s for s in steps if s.get("uses") == "./.github/actions/run-android-emulator"]

    assert first["id"] == "emulator" and first["continue-on-error"] is True
    assert second["if"] == "steps.emulator.outcome == 'failure'"
    assert "continue-on-error" not in second, "a second failure must stay red"
    assert first["with"] == second["with"] and first.get("env") == second.get("env")


@pytest.mark.parametrize("script,function", [("android-screenshots.py", "def install_and_launch"),
                                             ("android-store-screenshots.py", "def install_in_language")])
def test_the_capture_switches_system_dialogs_off_before_installing(script, function):
    body = (ROOT / "scripts" / script).read_text(encoding="utf-8").split(function)[1]

    assert 0 <= body.index("quiet_system_dialogs()") < body.index('adb("install"')
    assert '"hide_error_dialogs", "1"' in (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")


# --- #819: the iPhone is photographed for a release, not for a merge -------------------------


def test_no_merge_starts_the_iphone_capture():
    decide = next(s for s in _workflow("update-help-screenshots")["jobs"]["plan"]["steps"]
                  if s.get("name") == "Decide")["run"]

    assert 'stale|early) if [ "$platform" = "ios" ]; then value=false' in decide


def test_the_release_is_started_by_hand_and_sends_nothing_unless_asked():
    release = _workflow("release")
    triggers = _triggers(release)

    assert list(triggers) == ["workflow_dispatch"]
    assert triggers["workflow_dispatch"]["inputs"]["dry_run"]["default"] is True
    assert release["jobs"]["pictures"]["needs"] == "check", "no Mac runner before the cheap checks"


def test_the_release_uploads_the_pictures_it_took_itself():
    jobs = _workflow("release")["jobs"]

    assert jobs["pictures"]["with"]["platform"] == "all"
    for store in ("app-store", "play"):
        assert jobs[store]["needs"] == "pictures"
        assert jobs[store]["with"]["screenshots"] == "run_id"
        assert jobs[store]["with"]["screenshots_run_id"] == "${{ github.run_id }}"


@pytest.mark.parametrize("name", ["update-help-screenshots", "app-store-metadata", "play-metadata"])
def test_what_the_release_calls_takes_the_inputs_it_is_given(name):
    calls = [j for j in _workflow("release")["jobs"].values() if j.get("uses", "").endswith(f"/{name}.yml")]
    accepted = _triggers(_workflow(name))["workflow_call"]["inputs"]

    assert len(calls) == 1
    assert set(calls[0]["with"]) <= set(accepted)


def test_the_upload_refuses_a_latest_set_that_shows_an_older_interface():
    assert "app-store-screenshots-fingerprint" in _text("ios-store-screenshots")
    upload = _text("app-store-metadata")
    assert "--name app-store-screenshots-fingerprint" in upload
    assert "--fingerprint ios" in upload
