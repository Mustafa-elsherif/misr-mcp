# Contributing

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check . && pytest -q
```

- A change to the model must keep `tests/test_model.py` passing against pvlib.
- A new tool needs a schema with `additionalProperties: false`, bounds on every number and string, the read-only annotations, and tests for its refusals in `tests/test_mcp.py`.
- New figures come from `python scripts/build.py` followed by `python scripts/findings.py` and `python scripts/site_data.py`.
