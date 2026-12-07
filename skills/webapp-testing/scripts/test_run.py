"""
Record a Playwright test run as JSON for the skill's test-run card.

    import sys; sys.path.insert(0, "scripts")
    from test_run import TestRun

    run = TestRun("Checkout flow")
    run.watch(page)                      # counts console errors
    with run.check("Cart shows the item"):
        expect(page.locator(".cart li")).to_have_count(1)
    run.write("test_run.json")

A failed check records its error and the run carries on to the next one.
"""

import json
from contextlib import contextmanager
from pathlib import Path


class TestRun:
    def __init__(self, title: str):
        self.title = title
        self.checks: list[dict] = []
        self.console_errors: list[str] = []

    def watch(self, page) -> None:
        """Count the page's console errors and uncaught exceptions."""
        page.on(
            "console",
            lambda msg: msg.type == "error" and self.console_errors.append(msg.text),
        )
        page.on("pageerror", lambda error: self.console_errors.append(str(error)))

    @contextmanager
    def check(self, name: str):
        """One named check: it passes unless its block raises."""
        try:
            yield
        except Exception as error:  # noqa: BLE001 - any failure fails the check
            message = str(error).strip().splitlines()
            self.checks.append(
                {
                    "name": name,
                    "passed": False,
                    "error": message[0] if message else type(error).__name__,
                }
            )
            print(f"FAIL {name}: {error}")
        else:
            self.checks.append({"name": name, "passed": True, "error": ""})
            print(f"PASS {name}")

    def write(self, path: str | Path) -> None:
        passed = sum(1 for c in self.checks if c["passed"])
        errors = len(self.console_errors)
        card = {
            "title": self.title,
            "verdict": f"{passed} of {len(self.checks)} checks passed",
            "progress": round(passed / len(self.checks), 3) if self.checks else 0,
            "console": f"{errors} console error{'s' if errors != 1 else ''}"
            if errors
            else "",
            "first_console_error": self.console_errors[0] if errors else "",
            "checks": self.checks,
        }
        Path(path).write_text(json.dumps(card, indent=2))
