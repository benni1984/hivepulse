"""Each part of the iOS tests compiles the app once and only runs it (step 2.4 of the CI plan).

`xcodebuild test` builds first, so a second run in one job compiled everything twice. One
`build-for-testing` is followed by one `test-without-building` from the same derived data. The
parts run side by side on three runners (#797), so each needs its own build.
"""
import pathlib
import re

CI = (pathlib.Path(__file__).resolve().parents[2] / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def ios_job() -> str:
    start = CI.index("\n  ios-tests:\n")
    end = CI.index("\n  ios:\n", start)
    return CI[start:end]


def test_the_app_is_built_once_and_the_tests_only_run_it():
    job = ios_job()
    assert job.count("xcodebuild build-for-testing") == 1
    assert job.count("xcodebuild test-without-building") == 1
    assert not re.search(r"xcodebuild test(?!-)", job), "a plain `xcodebuild test` would compile again"
    assert job.count("-derivedDataPath DerivedData") == 2, "build and run must share one derived data folder"


def test_the_simulator_is_known_before_the_build_and_the_build_comes_first():
    job = ios_job()
    build = job.index("xcodebuild build-for-testing")
    assert job.index("name: Resolve iPad simulator") < build
    assert job.index("SIMULATOR_UDID=$UDID") < build
    assert build < job.index("xcodebuild test-without-building")


def test_every_part_retries_and_writes_screenshots_and_the_ipad_part_stays_small():
    job = ios_job()
    run = job[job.index("name: Test\n"):job.index("name: Upload test results")]
    assert "-retry-tests-on-failure" in run and "TEST_RUNNER_SCREENSHOT_DIR" in run and "$TESTS" in run
    ipad = job[job.index("- part: iPad"):job.index("    steps:")]
    assert "-only-testing:HivePulseUITests/IPadLayoutUITests" in ipad
