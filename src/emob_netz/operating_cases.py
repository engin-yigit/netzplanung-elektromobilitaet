"""Load the shared operating conditions for the reference study."""

import json
from pathlib import Path


_ROOT = Path(__file__).resolve().parents[2]
OPERATING_CASES = json.loads((_ROOT / "config/operating_cases.json").read_text())
STUDY_CONFIG = json.loads((_ROOT / "config/study.json").read_text())
SIMBEV_CONFIG = json.loads((_ROOT / "config/simbev.json").read_text())
