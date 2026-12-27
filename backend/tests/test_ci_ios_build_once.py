"""The iPhone and the iPad run of the `ios` job compile the app once (step 2.4 of the CI plan).

Both runs used `xcodebuild test`, which builds first, so the app and its tests were compiled
twice in a job that takes an hour. Now one `build-for-testing` is followed by two
`test-without-building` runs from the same derived data.
"""
import pathlib
import re

CI = (pathlib.Path(__file__).resolve().parents[2] / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def ios_job() -> str:
    start = CI.index("\n  ios:\n")
    end = CI.index("\n  android-hornets:", start)
    return CI[start:end]


def test_the_app_is_built_once_and_both_devices_only_run_it():
    job = ios_job()
    assert job.count("xcodebuild build-for-testing") == 1
    assert job.count("xcodebuild test-without-building") == 2
    assert not re.search(r"xcodebuild test(?!-)", job), "a plain `xcodebuild test` would compile again"
    assert job.count("-derivedDataPath DerivedData") == 3, "build and both runs must share one derived data folder"


def test_both_simulators_are_known_before_the_build_and_the_build_comes_first():
    job = ios_job()
    build = job.index("xcodebuild build-for-testing")
    assert job.index("name: Resolve iPad simulator") < build
    assert job.index("SIMULATOR_UDID=$UDID") < build
    assert build < job.index("xcodebuild test-without-building")


def test_the_iphone_run_still_retries_and_writes_screenshots_and_the_ipad_run_stays_small():
    job = ios_job()
    iphone = job[job.index("name: Build & test"):job.index("name: Test on iPad")]
    assert "-retry-tests-on-failure" in iphone and "TEST_RUNNER_SCREENSHOT_DIR" in iphone
    ipad = job[job.index("name: Test on iPad"):job.index("name: Upload iPad test results")]
    assert "-only-testing:HivePulseUITests/IPadLayoutUITests" in ipad and "-retry-tests-on-failure" in ipad
