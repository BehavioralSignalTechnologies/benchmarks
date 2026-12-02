import json
import shutil
import tarfile
from pathlib import Path

import pytest

from benchmarks.cli import dumps, input_hashes
from benchmarks.sources import sha256, result_name


EXAMPLE = Path(__file__).parent / "data" / "example"


@pytest.fixture
def example(tmp_path, monkeypatch):
    """A copy of the made-up example whose result files are `.tar.gz` files behind `file://` URLs.

    `scores.json` records the hashes of the rewritten `sources.json`, as a run of `reproduce` would.
    """
    root = tmp_path / "example"
    shutil.copytree(EXAMPLE, root, ignore=shutil.ignore_patterns("answers"))
    served = tmp_path / "served"
    served.mkdir()
    sources_path = root / "results" / "sources.json"
    sources = json.loads(sources_path.read_text())
    for entry in sources["systems"]:
        name = result_name(entry)
        archive = served / f"{name}.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(EXAMPLE / "answers" / name, arcname=".")
        entry["url"] = archive.as_uri()
        entry["sha256"] = sha256(archive)
    sources_path.write_text(json.dumps(sources, indent=2) + "\n")
    scores_path = root / "results" / "scores.json"
    scores = json.loads(scores_path.read_text())
    scores["inputs"] = input_hashes(root)
    scores_path.write_text(dumps(scores))
    monkeypatch.setattr("benchmarks.cli.CACHE_DIR", tmp_path / "cache")
    return root
