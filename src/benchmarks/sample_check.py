"""Compares fresh API answers for a random sample of clips with the published result file."""

import wave
import random
from pathlib import Path

from benchmarks.api_run import KEPT_TASKS, audio_files
from benchmarks.systems import top_label, averaged_probabilities


def duration(path: Path) -> float:
    """Returns the length of a WAV file in seconds, read from its header."""
    try:
        with wave.open(str(path), "rb") as audio:
            return audio.getnframes() / audio.getframerate()
    except (wave.Error, EOFError) as error:
        raise ValueError(f"cannot read the duration of {path}") from error


def pick(names: list[str], audio_dir: Path, minutes: float, seed: int) -> list[str]:
    """Picks a random sample of clips that together last at most `minutes`.

    The names are sorted and shuffled with the seed, then taken in that order until the next clip
    would pass the limit. Clips with no file under `audio_dir` are passed over.

    Raises:
        ValueError: When a clip's file is not a WAV file.
    """
    order = sorted(names)
    random.Random(seed).shuffle(order)
    files = audio_files(audio_dir)
    picked = []
    total = 0.0
    for name in order:
        path = files.get(name)
        if path is None:
            continue
        length = duration(path)
        if total + length > minutes * 60:
            break
        picked.append(name)
        total += length
    return picked


def _describe(probabilities: dict[str, float], label: str | None) -> str:
    if label is None:
        return "no answer"
    return f"{label} {probabilities[label]:.4f}"


def compare(clip: str, published: dict | None, fresh: dict | None, tolerance: float) -> list[str]:
    """Compares one clip's fresh API answer with the published one.

    A task differs when its label sets differ or a probability moved by more than `tolerance`.

    Returns:
        One line per differing task, or one line when the clip has no published answer.
    """
    if fresh is None:
        return []
    if published is None:
        return [f"{clip}: no published answer"]
    lines = []
    for task in KEPT_TASKS:
        old = averaged_probabilities(published, task)
        new = averaged_probabilities(fresh, task)
        if set(old) != set(new):
            label_old = top_label(old) if old else None
            label_new = top_label(new) if new else None
        elif not old:
            continue
        else:
            # The top labels may swap within the tolerance: the API's probabilities vary slightly
            # between calls, which flips near-ties.
            moved = max(old, key=lambda label: abs(old[label] - new[label]))
            # The small margin keeps a move of exactly `tolerance` within it despite float rounding.
            if abs(old[moved] - new[moved]) <= tolerance + 1e-9:
                continue
            label_old = label_new = moved
        lines.append(
            f"{clip}: {task}: published {_describe(old, label_old)}, API {_describe(new, label_new)}"
        )
    return lines


def choose(entries: list[dict], model_version: str | None) -> dict:
    """Picks the published entry of the same model version, else the one with the latest run date."""
    for entry in entries:
        if model_version is not None and entry["model_version"] == model_version:
            return entry
    return max(entries, key=lambda entry: entry["run_date"])
