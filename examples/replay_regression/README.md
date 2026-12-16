# Example: Offline replay and pytest regression

Demonstrates:

1. Recording a local tool call
2. Saving an explicit golden fixture (`update=True` only)
3. Offline replay with `wrap_tool` (no live side effects)
4. A pytest regression that loads the golden and asserts structure

## Run the demo script

```bash
pip install -e ".[dev]"
python examples/replay_regression/main.py
```

## Run the regression test

```bash
pytest examples/replay_regression/test_regression_example.py -q
```

To rewrite the example golden intentionally:

```bash
pytest examples/replay_regression/test_regression_example.py --agentreplay-update-goldens
```

Never pass `--agentreplay-update-goldens` in CI.
