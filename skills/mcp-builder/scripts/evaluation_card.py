"""The data for mcp-builder's evaluation card, ui/evaluation.xml."""

import json
from pathlib import Path
from typing import Any


def write_evaluation_card(results: list[dict[str, Any]], path: Path) -> None:
    """Write evaluation.py's per-task results as the card's JSON."""
    path.write_text(json.dumps(evaluation_card(results), indent=2))
    print(f"\n✅ Card data saved to {path}")


def evaluation_card(results: list[dict[str, Any]]) -> dict[str, Any]:
    count = len(results) or 1
    correct = sum(r["score"] for r in results)
    return {
        "correct": correct,
        "total": len(results),
        "accuracy": round(correct / count, 3),
        "tool_calls": round(sum(r["num_tool_calls"] for r in results) / count, 1),
        "duration": round(sum(r["total_duration"] for r in results) / count, 1),
        "tasks": [_task(result) for result in results],
    }


def _task(result: dict[str, Any]) -> dict[str, Any]:
    task = {"question": result["question"], "correct": bool(result["score"])}
    if not result["score"]:
        task["miss"] = (
            f"Expected {result['expected']}, got {result['actual'] or 'no answer'}"
        )
    return task
