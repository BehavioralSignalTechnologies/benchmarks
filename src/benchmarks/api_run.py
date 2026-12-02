"""Sends clips to the Behavioral Signals API through the public SDK and writes one result per clip."""

import json
import threading
from typing import Any
from pathlib import Path
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from benchmarks.datasets import DATASETS, EMOTION_DIR, stem, clips


KEPT_TASKS = ("emotion", "positivity", "strength")


class Stopped(Exception):
    """An API error that every remaining clip would get too."""


def stops_the_run(error: Exception) -> bool:
    """Tells whether an SDK error is a rejected credential or an account without credits."""
    if getattr(error, "status_code", None) in (401, 403):
        return True
    # A job refused for lack of credits ends with the status message "Insufficient credits".
    return isinstance(error, RuntimeError) and "Insufficient credits" in str(error)


def make_client() -> Any:
    """Creates an SDK client from `BEHAVIORALSIGNALS_CID` and `BEHAVIORALSIGNALS_API_KEY`.

    Raises:
        ImportError: When the `api` extra is not installed.
        ValueError: When a credential is not set.
        Stopped: When the API rejects the credentials or cannot be reached.
    """
    import requests
    from behavioralsignals import Client, BehavioralSignalsError

    try:
        return Client()
    except (BehavioralSignalsError, requests.RequestException) as error:
        raise Stopped(str(error)) from error


def audio_files(audio_dir: Path) -> dict[str, Path]:
    """Finds every `.wav` file under a folder, by file name, as the corpora nest them in subfolders."""
    return {path.name: path for path in sorted(audio_dir.rglob("*.wav"))}


def keep(result: Any) -> dict:
    """Keeps the model version and the emotion, positivity and strength entries of an API result.

    The rest of the answer holds the transcript of the clip and the caller's account and job ids.
    """
    data = result if isinstance(result, dict) else result.model_dump()
    kept: dict = {}
    if data.get("modelVersion"):
        kept["modelVersion"] = data["modelVersion"]
    kept["results"] = [
        {key: value for key, value in entry.items() if key not in ("st", "et")}
        for entry in data.get("results") or []
        if entry.get("task") in KEPT_TASKS
    ]
    return kept


def run_api(
    audio_dir: Path,
    dataset_id: str,
    out_dir: Path,
    client: Any = None,
    attempts: int = 3,
    timeout: float = 600,
    names: list[str] | None = None,
    benchmark_dir: Path = EMOTION_DIR,
    log: Callable[[str], None] = print,
    in_flight: int = 1,
) -> dict:
    """Sends each clip to the API and writes `<out_dir>/<dataset id>/<clip>.json`.

    A clip whose file exists is skipped. A clip gets up to `attempts` attempts in all, and no file
    when every attempt fails. After a timeout or a network error the next attempt waits for the same
    job again, and after a job that ended without a result it uploads the clip again.

    Args:
        audio_dir: The folder that holds the clips, in any subfolder.
        dataset_id: The dataset whose clip list to walk.
        out_dir: The folder to write into.
        client: An SDK client. Created from the environment when not given.
        attempts: The attempts per clip.
        timeout: The seconds to wait for one result.
        names: The clips to send. Every clip of the list when not given.
        benchmark_dir: The folder that holds `clips/`.
        log: Receives one line per clip that fails or is missing.
        in_flight: The clips sent at the same time.

    Returns:
        The counts `written`, `skipped`, `failed` and `missing`.

    Raises:
        Stopped: When the API rejects the credentials or the account has no credits left.
    """
    if names is None:
        names = clips(DATASETS[dataset_id], benchmark_dir)
    if client is None:
        client = make_client()
    target = out_dir / dataset_id
    target.mkdir(parents=True, exist_ok=True)
    files = audio_files(audio_dir)
    counts = {"written": 0, "skipped": 0, "failed": 0, "missing": 0}
    stopped = threading.Event()

    def send(name: str) -> str | None:
        if stopped.is_set():
            return None
        path = target / f"{stem(name)}.json"
        if path.exists():
            return "skipped"
        audio = files.get(name if name.endswith(".wav") else f"{name}.wav")
        if audio is None:
            log(f"missing {name}: no such file under {audio_dir}")
            return "missing"
        result = None
        error: Exception | None = None
        pid = None
        for _ in range(attempts):
            try:
                if pid is None:
                    # The protocol scores each clip without diarization, in pieces of at most 15 s.
                    pid = client.behavioral.upload_audio(
                        file_path=str(audio), skip_diarization=True
                    ).pid
                result = client.behavioral.wait_for_result(pid=pid, timeout=timeout)
                break
            # The SDK raises TimeoutError, RuntimeError, its own API error and requests errors.
            except Exception as caught:
                if stops_the_run(caught):
                    stopped.set()
                    raise Stopped(f"stopped at {name}: {caught}") from caught
                error = caught
                # Only a RuntimeError means the job has ended; after any other error it may still run.
                if isinstance(caught, RuntimeError):
                    pid = None
        if result is None:
            log(f"failed {name} after {attempts} attempts: {error}")
            return "failed"
        path.write_text(json.dumps(keep(result), indent=2) + "\n", encoding="utf-8")
        return "written"

    with ThreadPoolExecutor(in_flight) as pool:
        for outcome in pool.map(send, names):
            if outcome:
                counts[outcome] += 1
    return counts
