#!/usr/bin/env python3
"""
Validators - Check if GIFs meet Slack's requirements.

These validators help ensure your GIFs meet Slack's size and dimension constraints.
"""

import json
from pathlib import Path

MAX_SIZE_MB = 5.0
FPS_RANGE = (10, 30)
MAX_COLORS = 128


def validate_gif(
    gif_path: str | Path, is_emoji: bool = True, verbose: bool = True
) -> tuple[bool, dict]:
    """
    Validate GIF for Slack (dimensions, size, frame count).

    Args:
        gif_path: Path to GIF file
        is_emoji: True for emoji (128x128 recommended), False for message GIF
        verbose: Print validation details

    Returns:
        Tuple of (passes: bool, results: dict with all details)
    """
    from PIL import Image

    gif_path = Path(gif_path)

    if not gif_path.exists():
        return False, {"error": f"File not found: {gif_path}"}

    # Get file size
    size_bytes = gif_path.stat().st_size
    size_kb = size_bytes / 1024
    size_mb = size_kb / 1024

    # Get dimensions and frame info
    try:
        with Image.open(gif_path) as img:
            width, height = img.size

            # Count frames, their total duration, and the most colours one
            # frame uses: at most 256 in a GIF, plus transparency.
            frame_count = 0
            duration_ms = 0
            colors = 0
            try:
                while True:
                    img.seek(frame_count)
                    frame_count += 1
                    duration_ms += img.info.get("duration", 100)
                    colors = max(colors, len(img.getcolors(maxcolors=257)))
            except EOFError:
                pass

            total_duration = duration_ms / 1000
            fps = frame_count / total_duration if total_duration > 0 else 0

    except Exception as e:
        return False, {"error": f"Failed to read GIF: {e}"}

    # Validate dimensions
    if is_emoji:
        optimal = width == height == 128
        acceptable = width == height and 64 <= width <= 128
        dim_pass = acceptable
    else:
        aspect_ratio = (
            max(width, height) / min(width, height)
            if min(width, height) > 0
            else float("inf")
        )
        dim_pass = aspect_ratio <= 2.0 and 320 <= min(width, height) <= 640

    results = {
        "file": str(gif_path),
        "passes": dim_pass,
        "width": width,
        "height": height,
        "size_kb": size_kb,
        "size_mb": size_mb,
        "frame_count": frame_count,
        "duration_seconds": total_duration,
        "fps": fps,
        "colors": colors,
        "is_emoji": is_emoji,
        "optimal": optimal if is_emoji else None,
    }

    # Print if verbose
    if verbose:
        print(f"\nValidating {gif_path.name}:")
        print(
            f"  Dimensions: {width}x{height}"
            + (
                f" ({'optimal' if optimal else 'acceptable'})"
                if is_emoji and acceptable
                else ""
            )
        )
        print(
            f"  Size: {size_kb:.1f} KB"
            + (f" ({size_mb:.2f} MB)" if size_mb >= 1.0 else "")
        )
        print(
            f"  Frames: {frame_count}"
            + (f" @ {fps:.1f} fps ({total_duration:.1f}s)" if fps else "")
        )

        if not dim_pass:
            print(
                f"  Note: {'Emoji should be 128x128' if is_emoji else 'Unusual dimensions for Slack'}"
            )

        if size_mb > MAX_SIZE_MB:
            print(f"  Note: Large file size - consider fewer frames/colors")

    return dim_pass, results


def is_slack_ready(
    gif_path: str | Path, is_emoji: bool = True, verbose: bool = True
) -> bool:
    """
    Quick check if GIF is ready for Slack.

    Args:
        gif_path: Path to GIF file
        is_emoji: True for emoji GIF, False for message GIF
        verbose: Print feedback

    Returns:
        True if dimensions are acceptable
    """
    passes, _ = validate_gif(gif_path, is_emoji, verbose)
    return passes


def write_slack_card(
    gif_path: str | Path, card_path: str | Path, is_emoji: bool = True
) -> bool:
    """
    Write the GIF's Slack checks as JSON for the skill's slack-check card.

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

    fps = round(info["fps"])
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
            "Frame rate",
            f"{fps} fps",
            low <= fps <= high,
            f"Use {low} to {high} fps",
        ),
        _check(
            "Colors",
            str(info["colors"]),
            info["colors"] <= MAX_COLORS,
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


def _check(name: str, value: str, passed: bool, problem: str) -> dict:
    """One row of the card; the problem is only said when the check fails."""
    check = {"name": name, "value": value, "passed": passed}
    if not passed:
        check["problem"] = problem
    return check
