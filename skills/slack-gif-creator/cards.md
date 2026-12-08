# Showing the Checks as a Card

After saving a GIF, write its checks for the `slack-check` card:

```python
from core.slack_card import write_slack_card

ready = write_slack_card('my.gif', 'slack_check.json', is_emoji=True)
```

Then call `show_card` with skill `slack-gif-creator`, card `slack-check` and `file` set to `slack_check.json`. The card shows dimensions, size, frame rate and colors, each passing or with what to change. `ready` says whether all four pass, so this replaces `is_slack_ready`. Send the GIF itself as a file as usual.
