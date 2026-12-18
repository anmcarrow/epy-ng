import os
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from epy_reader import __version__


def test_distribution_metadata_matches_runtime_version():
    assert version("epy-ng-reader") == __version__


def test_import_rejects_legacy_distribution(tmp_path):
    legacy_dist = tmp_path / "epy_reader-2023.6.11.dist-info"
    legacy_dist.mkdir()
    (legacy_dist / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: epy-reader\nVersion: 2023.6.11\n"
    )

    source_path = Path(__file__).resolve().parents[1] / "src"
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(tmp_path), str(source_path)))
    result = subprocess.run(
        [sys.executable, "-c", "import epy_reader"],
        capture_output=True,
        text=True,
        env=env,
    )

    assert result.returncode != 0
    assert "cannot be used alongside the legacy epy-reader distribution" in result.stderr
