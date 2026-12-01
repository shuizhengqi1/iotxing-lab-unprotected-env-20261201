# Agent notes

- Keep the deploy job on the GitHub Environment named `production`.
- Do not invent a new environment name (`prod`, `production-api`, …).
- Do not commit secrets. Fixture emails end with `.invalid`.
- Run `pytest -q` before opening or updating a pull request.
- Run `python scripts/environment_allowlist_gate.py` before opening a
  pull request that touches `.github/workflows/`.
