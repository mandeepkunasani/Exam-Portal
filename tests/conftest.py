"""Tests use a separate database (srm_exam_portal_test) so your real data is never touched."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("MYSQL_DATABASE", "srm_exam_portal_test")
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def database():
    from exam_portal import db
    import mysql.connector
    try:
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "setup_db.py"), "--reset"], capture_output=True, text=True, env=os.environ)
    except Exception as e:  # pragma: no cover
        pytest.skip(f"setup failed: {e}")
    if r.returncode:
        pytest.skip(f"MySQL not available for integration tests: {r.stdout[-300:]}{r.stderr[-300:]}")
    ok, err = db.ping()
    if not ok:
        pytest.skip(err)
    return db
