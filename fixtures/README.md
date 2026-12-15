# Fixtures (FICTIONAL)

- `pose/*.json` — hand-made keypoints for a 768×1024 portrait frame. Not derived from any real person.
  Used with `--pose fixture:fixtures/pose/<name>.json` so the gate can be tested without the pose model.
- `requests/*.json` — gate test cases: items + expected status + expected blocking codes.
  Validated against `schemas/gate_test_case.schema.json` by `tests/test_schemas.py`.
- Test images are generated in tests (`tests/conftest.py`): synthetic noise "person" + flat garment.

Real evaluation photos go in `data/eval/` (git-ignored). Only use photos you have the right to use.
