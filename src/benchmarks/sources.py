"""The published result files: where they are, their checksums and how to read them."""

import json
import shutil
import hashlib
import tarfile
import urllib.parse
import urllib.request
from pathlib import Path

from benchmarks.datasets import stem


class ChecksumMismatch(Exception):
    def __init__(self, name: str):
        super().__init__(f"checksum mismatch: {name}")
        self.name = name


class ResultFileNotFound(Exception):
    def __init__(self, name: str):
        super().__init__(f"result file not found: {name}")
        self.name = name


class DownloadFailed(Exception):
    def __init__(self, url: str, reason: object):
        super().__init__(f"download failed: {url}: {reason}")
        self.url = url


# A socket timeout, so it bounds each read of the download, not the whole download.
DOWNLOAD_TIMEOUT_SECONDS = 60


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class InvalidSources(Exception):
    pass


SYSTEM = "behavioral-signals"


def load_sources(benchmark_dir: Path) -> dict:
    """Reads `results/sources.json`.

    Raises:
        InvalidSources: When the file is not a JSON object with a `systems` list, or an entry's
            `system` is not the API's.
    """
    path = benchmark_dir / "results" / "sources.json"
    try:
        sources = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise InvalidSources(f"{path} is not valid JSON: {error}") from error
    if not isinstance(sources, dict) or not isinstance(sources.get("systems"), list):
        raise InvalidSources(f"{path} has no systems list")
    for entry in sources["systems"]:
        if entry.get("system") != SYSTEM:
            raise InvalidSources(f"unknown system in {path}: {entry.get('system')}")
    return sources


def result_name(entry: dict) -> str:
    """Returns `<system>-<model version>`, the name of a result file without `.tar.gz`."""
    return f"{entry['system']}-{entry['model_version']}"


def _verify(path: Path, entry: dict) -> Path:
    if sha256(path) != entry["sha256"]:
        raise ChecksumMismatch(path.name)
    return path


def fetch(entry: dict, cache_dir: Path) -> Path:
    """Downloads a result file into the cache, or reuses the cached copy.

    Args:
        entry: The `sources.json` entry, with `url` and `sha256`.
        cache_dir: The folder that keeps downloaded files.

    Returns:
        The path of the verified file.

    Raises:
        ChecksumMismatch: When the file's SHA-256 differs from the entry's. The cached copy is
            deleted, so the next call downloads it again.
        DownloadFailed: When the download fails or stalls.
    """
    url = entry["url"]
    name = Path(urllib.parse.urlparse(url).path).name
    path = cache_dir / name
    if not path.exists():
        cache_dir.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(name + ".part")
        try:
            with (
                urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response,
                partial.open("wb") as handle,
            ):
                shutil.copyfileobj(response, handle)
        except OSError as error:
            partial.unlink(missing_ok=True)
            raise DownloadFailed(url, getattr(error, "reason", error)) from error
        partial.replace(path)
    try:
        return _verify(path, entry)
    except ChecksumMismatch:
        path.unlink()
        raise


def locate(entry: dict, cache_dir: Path, results_dir: Path | None = None) -> Path:
    """Finds the result file of an entry on disk, or downloads it.

    In `results_dir`, a folder `<system>-<model version>` is read as it is, and a file
    `<system>-<model version>.tar.gz` is checked against the entry's SHA-256. An entry with neither
    is downloaded.

    Raises:
        ChecksumMismatch: When a result file's SHA-256 differs from the entry's.
        ResultFileNotFound: When the entry has no result on disk and no `url`.
        DownloadFailed: When the download fails or stalls.
    """
    name = result_name(entry)
    if results_dir is not None:
        if (results_dir / name).is_dir():
            return results_dir / name
        if (results_dir / f"{name}.tar.gz").is_file():
            return _verify(results_dir / f"{name}.tar.gz", entry)
    if not entry.get("url"):
        raise ResultFileNotFound(name)
    return fetch(entry, cache_dir)


def _clip_name(file_name: str) -> str:
    return stem(file_name.removesuffix(".json"))


def open_results(path: Path) -> dict[str, dict[str, dict]]:
    """Reads a result file, a `.tar.gz` or a folder with one `<dataset id>/<clip>.json` per clip.

    Returns:
        The answer of each clip, by dataset id and clip name without `.wav`.
    """
    results: dict[str, dict[str, dict]] = {}
    if path.is_dir():
        for file in sorted(path.glob("*/*.json")):
            results.setdefault(file.parent.name, {})[_clip_name(file.name)] = json.loads(
                file.read_text(encoding="utf-8")
            )
        return results
    with tarfile.open(path, "r:gz") as archive:
        for member in archive.getmembers():
            parts = Path(member.name).parts
            if not member.isfile() or len(parts) < 2 or not parts[-1].endswith(".json"):
                continue
            handle = archive.extractfile(member)
            assert handle is not None
            results.setdefault(parts[-2], {})[_clip_name(parts[-1])] = json.load(handle)
    return results
