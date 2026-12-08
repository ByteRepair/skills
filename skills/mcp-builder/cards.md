# Showing an Evaluation as a Card

Run the evaluation with `scripts/evaluation.py`, adding `--card evaluation_card.json`:

```bash
python scripts/evaluation.py -t stdio -c python -a my_server.py --card evaluation_card.json evaluation.xml
```

Then call `show_card` with skill `mcp-builder`, card `evaluation` and `file` set to that JSON, so the user sees the score and which questions missed. Don't repeat the score in your reply; say what the misses suggest about the tools.
