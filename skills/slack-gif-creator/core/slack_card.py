"""The data for slack-gif-creator's slack-check card, ui/slack-check.xml."""

import json
from pathlib import Path

from PIL import Image

from .validators import validate_gif

MAX_SIZE_MB = 5.0
FPS_RANGE = (10, 30)
MAX_COLORS = 128


def write_slack_card(
    gif_path: str | Path, card_path: str | Path, is_emoji: bool = True
) -> bool:
    """
    Write the GIF's Slack checks as JSON for the slack-check card.

    Args:
        gif_path: Path to GIF file
        card_path: Where to write the card's JSON
        is_emoji: True for emoji GIF, False for message GIF

    Returns:
        True if every check passes
    """
    dim_pass, info = validate_gif(gif_path, is_emoji, verbose=False)
    if "error" in info:
        raise ValueError(info["error"])
    fps, colors = _frame_stats(gif_path)

    low, high = FPS_RANGE
    checks = [
        _check(
            "Dimensions",
            f"{info['width']}x{info['height']}",
            dim_pass,
            "Emoji should be square, 64 to 128 px"
            if is_emoji
            else "Keep the short side 320 to 640 px, at most 2:1",
        ),
        _check(
            "Size",
            f"{info['size_kb']:.1f} KB",
            info["size_mb"] <= MAX_SIZE_MB,
            f"Over {MAX_SIZE_MB:g} MB: use fewer frames or colors",
        ),
        _check(
            "Frame rate", f"{fps} fps", low <= fps <= high, f"Use {low} to {high} fps"
        ),
        _check(
            "Colors",
            "256+" if colors > 256 else str(colors),
            colors <= MAX_COLORS,
            f"Over {MAX_COLORS}: fewer colors make a smaller file",
        ),
    ]
    failing = sum(not check["passed"] for check in checks)
    card = {
        "verdict": f"{failing} of {len(checks)} checks need a look"
        if failing
        else "Ready for Slack",
        "file": Path(gif_path).name,
        "kind": "Emoji" if is_emoji else "Message GIF",
        "checks": checks,
    }
    Path(card_path).write_text(json.dumps(card, indent=2))
    return not failing


def _frame_stats(gif_path: str | Path) -> tuple[int, int]:
    """The frame rate over every frame's own delay, and the most colors one frame uses."""
    frames = duration_ms = colors = 0
    with Image.open(gif_path) as img:
        try:
            while True:
                img.seek(frames)
                frames += 1
                duration_ms += img.info.get("duration", 100)
                # Frames after the first decode as RGB composites, which can
                # pass 256 colors; getcolors then gives None.
                found = img.getcolors(maxcolors=257)
                colors = max(colors, len(found) if found else 257)
        except EOFError:
            pass
    fps = round(frames * 1000 / duration_ms) if duration_ms else 0
    return fps, colors


def _check(name: str, value: str, passed: bool, problem: str) -> dict:
    """One row of the card; the problem is only said when the check fails."""
    check = {"name": name, "value": value, "passed": passed}
    if not passed:
        check["problem"] = problem
    return check
