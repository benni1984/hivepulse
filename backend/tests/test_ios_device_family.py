"""That the iPhone app is also an iPad app, guarded where it does not need a Mac.

`AppBundleTests.test_deviceFamily_includesTheIPad` reads UIDeviceFamily out of the built
bundle, which is the real check -- but it only runs in the `ios` job, on a macOS runner, and
only when that job runs. This one reads the setting the build is made from, so a revert of a
single character in `ios/project.yml` fails on every push instead of on the next release (#581).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = (ROOT / "ios/project.yml").read_text(encoding="utf-8")


def _device_family() -> str:
    match = re.search(r'^\s*TARGETED_DEVICE_FAMILY:\s*"([^"]+)"', PROJECT, re.MULTILINE)
    assert match, "ios/project.yml no longer sets TARGETED_DEVICE_FAMILY at all"
    return match.group(1)


def test_the_app_is_built_for_iphone_and_ipad():
    families = [part.strip() for part in _device_family().split(",")]

    assert "1" in families, f"iPhone must stay supported, got {families}"
    assert "2" in families, (
        f"iPad support is gone, got {families} -- and with it the reason the 13-inch store "
        "screenshots exist"
    )


def test_it_is_declared_once_and_for_every_target():
    # `settings.base` reaches the app, the unit tests and the UI tests. A per-target copy would
    # let them drift, and a UI test running as a phone app against an iPad build proves nothing.
    assert PROJECT.count("TARGETED_DEVICE_FAMILY") == 1
    base = PROJECT.index("settings:\n  base:")
    assert PROJECT.index("TARGETED_DEVICE_FAMILY") > base
    assert PROJECT.index("TARGETED_DEVICE_FAMILY") < PROJECT.index("packages:")
