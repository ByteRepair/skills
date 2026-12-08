"""
Record a Playwright run's checks as JSON for the skill's test-run card.

    import sys; sys.path.insert(0, "scripts")
    from check_run import CheckRun

    run = CheckRun("Checkout flow")
    run.watch(page)                      # counts console errors
    with run.check("Cart shows the item"):
        expect(page.locator(".cart li")).to_have_count(1)
    run.write("test_run.json")

A failed check records its error and the run carries on to the next one.
"""

import json
from contextlib import contextmanager
from pathlib import Path


class CheckRun:
    def __init__(self, title: str):
        self.title = title
        self.checks: list[dict] = []
        self.console_errors = 0

    def watch(self, page) -> None:
        """Count the page's console errors and uncaught exceptions."""
        page.on("console", self._on_console)
        page.on("pageerror", self._on_page_error)

    def _on_console(self, message) -> None:
        self.console_errors += message.type == "error"

    def _on_page_error(self, _error) -> None:
        self.console_errors += 1

    @contextmanager
    def check(self, name: str):
        """One named check: it passes unless its block raises."""
        try:
            yield
        except Exception as error:  # noqa: BLE001 - any failure fails the check
            lines = str(error).strip().splitlines()
            reason = lines[0] if lines else type(error).__name__
            self.checks.append({"name": name, "passed": False, "error": reason})
            print(f"FAIL {name}: {error}")
        else:
            self.checks.append({"name": name, "passed": True})
            print(f"PASS {name}")

    def write(self, path: str | Path) -> None:
        passed = sum(check["passed"] for check in self.checks)
        card = {
            "title": self.title,
            "verdict": f"{passed} of {len(self.checks)} checks passed",
            "progress": round(passed / len(self.checks), 3) if self.checks else 0,
            "checks": self.checks,
        }
        if self.console_errors:
            plural = "" if self.console_errors == 1 else "s"
            card["console"] = f"{self.console_errors} console error{plural}"
        Path(path).write_text(json.dumps(card, indent=2))


if __name__ == "__main__":
    print(__doc__)
