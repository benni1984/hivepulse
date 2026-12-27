"""Fail when two pictures in a folder are the same file.

A capture that did not scroll, or did not leave a screen, still writes a picture of a valid size,
and the set goes to the store with one screen twice. Usage: check_distinct_pictures.py <folder>
"""
import hashlib
import sys
from pathlib import Path


def identical_pictures(folder: Path) -> list[list[str]]:
    by_digest: dict[str, list[str]] = {}
    for picture in sorted(Path(folder).glob("*.png")):
        digest = hashlib.sha256(picture.read_bytes()).hexdigest()
        by_digest.setdefault(digest, []).append(picture.name)
    return [names for names in by_digest.values() if len(names) > 1]


def main(argv: list[str]) -> int:
    groups = identical_pictures(Path(argv[1]))
    for names in groups:
        print(f"::error::identical pictures: {' = '.join(names)}")
    return 1 if groups else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
