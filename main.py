"""Indgangspunkt for applikationen: `uvicorn main:app`.

Al opsætning ligger i `src/api/app.py` (application factory). Denne fil gør blot
`src/` importerbar og opretter app'en med produktionskonfigurationen.
"""

import logging
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from api.app import create_app  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = create_app()
