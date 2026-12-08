# Showing a Test Run as a Card

When the run checks behaviour the user asked about, record it with `scripts/check_run.py` (`--help` shows how): make a `CheckRun`, `watch(page)`, wrap each check in `with run.check("..."):`, then `write("test_run.json")`.

Then call `show_card` with skill `webapp-testing`, card `test-run` and `file` set to that JSON. The card shows each check passing or failing with its error, and a count of console errors. Screenshots still go to the user as files.
