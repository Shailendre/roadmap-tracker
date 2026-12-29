"""T006: the pure domain must not import I/O layers (design.md section 3.3)."""

import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def test_domain_does_not_import_io_layers() -> None:
    result = subprocess.run(
        [str(Path(sys.executable).parent / "lint-imports"), ".importlinter"],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
