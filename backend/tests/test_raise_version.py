"""One step raises the version everywhere a release reads it (#832)."""
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import raise_version as rv  # noqa: E402

FILES = [rv.PLIST, rv.LISTING] + [f"distribution/whatsnew/whatsnew-{locale}" for locale in rv.LOCALES]


@pytest.fixture
def copy(tmp_path):
    for name in FILES:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    return tmp_path


def test_every_place_carries_the_new_version_and_nothing_else_changes(copy):
    rv.raise_version("99.0.1", copy)

    for name in FILES:
        before = (ROOT / name).read_bytes().splitlines(keepends=True)
        after = (copy / name).read_bytes().splitlines(keepends=True)
        changed = [line for old, line in zip(before, after) if old != line]
        assert len(before) == len(after) and len(changed) == 1, name
        assert b"99.0.1" in changed[0], name


@pytest.mark.parametrize("bad", ["1.0.0", "2.0", "99.0.1; rm -rf ."])
def test_a_version_that_cannot_be_released_changes_nothing(copy, bad):
    with pytest.raises(SystemExit):
        rv.raise_version(bad, copy)

    for name in FILES:
        assert (copy / name).read_bytes() == (ROOT / name).read_bytes(), name
