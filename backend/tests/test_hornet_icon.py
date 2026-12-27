"""The Asian Hornet Tracker's icon, which lives in three places that nothing else compares.

All three are rendered from distribution/icons-hornets/icon.svg by scripts/render_hornet_icons.cjs.
"""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "distribution/icons-hornets/icon.svg"
IOS = ROOT / "ios/HornetTracker/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"
PLAY = ROOT / "distribution/icons-hornets/play-icon-512.png"
RES = ROOT / "android/hornets/src/main/res"
RGB, RGBA = 2, 6


def _header(path: Path) -> tuple[int, int, int]:
    """Width, height and colour type from the PNG's IHDR chunk."""
    data = path.read_bytes()[:26]
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    width, height = struct.unpack(">II", data[16:24])
    return width, height, data[25]


def test_the_ios_icon_is_1024_square_without_an_alpha_channel():
    assert _header(IOS) == (1024, 1024, RGB)


def test_the_play_listing_icon_is_512_square():
    assert _header(PLAY)[:2] == (512, 512)


def test_android_draws_a_transparent_foreground_on_the_drawings_green():
    assert _header(RES / "drawable-xxxhdpi/ic_launcher_foreground.png") == (432, 432, RGBA)
    # A leftover vector of the same name would be a duplicate resource.
    assert not (RES / "drawable/ic_launcher_foreground.xml").exists()
    assert 'fill="#17452b"' in SOURCE.read_text(encoding="utf-8")
    assert "#17452B" in (RES / "drawable/ic_launcher_background.xml").read_text(encoding="utf-8")
