# Contributing

Bug reports and pull requests are welcome.

## Setup
```bash
pip install -e ".[dev]"
pytest                       # on a server without a display: xvfb-run -a pytest
```
Tests that execute DobotLab scripts require a local `src/magician_go_sim/runtime/vendor/MagicianGo.py`; without it, those integration tests are skipped.

## Guidelines
- Keep to centimetres, seconds and degrees everywhere inside the package.
- A behaviour that is a guess belongs in `core/profile.py` with an `[assumed]` tag, not hard-coded in the engine.
- Add a test for every fix. Validation scripts (`validation/V*.py`) may use only `go`, `beta_go`, `m_lite` and `time`,
  and must print `RESULT <name> <value>` lines, so they run identically on the real robot.
- If you have real-robot measurements, share sanitized results and the firmware version in an issue. Real-result `.txt` files are ignored by default; force-add one to a PR only when you intend to publish it.
