import json

import pytest

from benchmarks.sources import (
    DownloadFailed,
    InvalidSources,
    ChecksumMismatch,
    fetch,
    sha256,
    load_sources,
)


def served(tmp_path, content=b"published"):
    path = tmp_path / "served" / "system-1.tar.gz"
    path.parent.mkdir()
    path.write_bytes(content)
    return {"url": path.as_uri(), "sha256": sha256(path)}


def test_bad_cached_file_is_deleted_and_downloaded_again(tmp_path):
    entry = served(tmp_path)
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "system-1.tar.gz").write_bytes(b"cut short")

    with pytest.raises(ChecksumMismatch):
        fetch(entry, cache)
    assert not (cache / "system-1.tar.gz").exists()

    assert fetch(entry, cache).read_bytes() == b"published"


def test_unreachable_url_is_a_download_failure(tmp_path):
    entry = {"url": (tmp_path / "gone.tar.gz").as_uri(), "sha256": "0" * 64}

    with pytest.raises(DownloadFailed, match=f"download failed: {entry['url']}: "):
        fetch(entry, tmp_path / "cache")

    assert list((tmp_path / "cache").iterdir()) == []


def test_entry_of_another_system_is_invalid(tmp_path):
    path = tmp_path / "results" / "sources.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"systems": [{"system": "other", "model_version": "1"}]}))

    with pytest.raises(InvalidSources) as error:
        load_sources(tmp_path)

    assert str(error.value).endswith(f"unknown system in {path}: other")
