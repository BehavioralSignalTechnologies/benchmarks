"""Compares the reader's corpus copies with values taken from the original releases."""

import csv
import json
import wave
import hashlib
from pathlib import Path
from collections import Counter
from collections.abc import Callable

from benchmarks.labels import (
    CREMA_D_VOTE_FILE,
    MSP_PODCAST_LABEL_FILE,
    Key,
    MissingClips,
    LabelFileNotFound,
    load_iemocap,
    load_msp_podcast,
    iemocap_label_files,
    load_crema_d_perceived,
)
from benchmarks.api_run import audio_files
from benchmarks.sources import sha256


CHECKS_FILE = "corpus-checks.json"

DURATION_TOLERANCE_SECONDS = 1.0


LABEL_FILES: dict[str, Callable[[Path], list[Path]]] = {
    "msp-podcast-1.12-test1": lambda corpus_dir: [corpus_dir / MSP_PODCAST_LABEL_FILE],
    "iemocap-session5": iemocap_label_files,
    "crema-d": lambda corpus_dir: [corpus_dir / CREMA_D_VOTE_FILE],
}

# CREMA-D is checked on its perceived key: the intended one comes from the clip list, which no corpus
# copy can change.
KEY_LOADERS: dict[str, Callable[[Path, list[str]], dict[str, Key]]] = {
    "msp-podcast-1.12-test1": load_msp_podcast,
    "iemocap-session5": load_iemocap,
    "crema-d": load_crema_d_perceived,
}


def load_checks(benchmark_dir: Path) -> dict:
    """Reads the expected values of `<benchmark_dir>/corpus-checks.json`.

    Returns:
        The expected values by check id, or an empty dict when the file does not exist.
    """
    path = benchmark_dir / CHECKS_FILE
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def class_counts(keys: dict[str, Key]) -> dict[str, dict[str, int]]:
    """Counts the classes of each task over an answer key.

    Returns:
        The number of clips per class, by task. A clip without an emotion counts as `not counted`.
        A task for which no clip has a value is left out.
    """
    counts = {"emotion": Counter(key.emotion or "not counted" for key in keys.values())}
    for task in ("valence", "arousal"):
        values = [getattr(key, task) for key in keys.values() if getattr(key, task) is not None]
        if values:
            counts[task] = Counter(values)
    return {task: dict(counter) for task, counter in counts.items()}


def label_values_hash(keys: dict[str, Key]) -> str:
    """Hashes the labels of the listed clips, independent of how the label files are written.

    The text hashed has one line per clip, sorted by clip name: the clip name, the emotion and the
    valence and arousal ratings, separated by tabs and ended by a line feed. A missing value is an
    empty field, and a rating is written with six decimals, so `2.3` and `2.30` give the same line.

    Args:
        keys: The answer key of the listed clips, by clip name without `.wav`.

    Returns:
        The SHA-256 of that text in UTF-8, as 64 hex characters.
    """

    def rating(value: float | None) -> str:
        return "" if value is None else f"{value:.6f}"

    lines = [
        f"{name}\t{key.emotion or ''}\t{rating(key.valence_rating)}\t{rating(key.arousal_rating)}\n"
        for name, key in sorted(keys.items())
    ]
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


def _count_differences(found: dict, expected: dict) -> list[str]:
    lines = []
    for task in dict.fromkeys([*expected, *found]):
        classes = dict.fromkeys([*expected.get(task, {}), *found.get(task, {})])
        for name in classes:
            count = found.get(task, {}).get(name, 0)
            wanted = expected.get(task, {}).get(name, 0)
            if count != wanted:
                lines.append(f"class counts differ: {task} {name} {count:,}, expected {wanted:,}")
    return lines


def check_labels(
    check_id: str, corpus_dir: Path, names: list[str], expected: dict
) -> tuple[list[str], bool]:
    """Compares the labels, the class counts and the label files of the listed clips with the
    expected values.

    The hash of the labels decides. A label file with another hash is only a note when the labels
    match, and the class counts say what differs.

    Args:
        check_id: A key of `LABEL_FILES`.
        corpus_dir: The root folder of the reader's corpus copy.
        names: The listed clips.
        expected: The entry of the check in `corpus-checks.json`.

    Returns:
        The lines to print, and whether any of them is a difference.
    """
    try:
        keys = KEY_LOADERS[check_id](corpus_dir, names)
    except LabelFileNotFound as error:
        return [f"label file not found: {error.path}"], True
    except MissingClips as error:
        label_lines, labels_match = [str(error)], False
    except (KeyError, TypeError, ValueError, csv.Error):
        files = LABEL_FILES[check_id](corpus_dir)
        where = files[0] if len(files) == 1 else files[0].parent
        label_lines, labels_match = [f"label file cannot be read: {where}"], False
    else:
        values_match = label_values_hash(keys) == expected["label_values"]
        count_lines = _count_differences(class_counts(keys), expected["classes"])
        label_lines = [
            "label values match"
            if values_match
            else "label values differ from the original release",
            *(count_lines or ["class counts match"]),
        ]
        labels_match = values_match and not count_lines

    hashes = {
        path.relative_to(corpus_dir).as_posix(): sha256(path)
        for path in LABEL_FILES[check_id](corpus_dir)
        if path.is_file()
    }
    file_lines = [
        f"label file not found: {corpus_dir / name}"
        for name in expected["label_files"]
        if name not in hashes
    ]
    prefix = "note: " if labels_match else ""
    file_lines += [
        f"{prefix}label file differs from the original release: {corpus_dir / name}"
        for name, digest in hashes.items()
        if expected["label_files"].get(name) != digest
    ]
    missing_file = any(line.startswith("label file not found") for line in file_lines)
    return [*(file_lines or ["label files match"]), *label_lines], missing_file or not labels_match


def check_audio(audio_dir: Path, names: list[str], expected: dict) -> tuple[list[str], bool]:
    """Compares the WAV headers of the listed clips with the expected audio values.

    Only the headers are read, never the samples.

    Args:
        audio_dir: The folder searched for the clips, in any subfolder.
        names: The listed clips, as file names with `.wav`.
        expected: The `audio` entry of the check in `corpus-checks.json`.

    Returns:
        The lines to print, and whether any of them is a difference.
    """
    files = audio_files(audio_dir)
    rate, channels = expected["sample_rate"], expected["channels"]
    missing, unreadable, other_rate, other_channels = [], [], [], []
    seconds = 0.0
    for name in names:
        path = files.get(name)
        if path is None:
            missing.append(name)
            continue
        try:
            with wave.open(str(path), "rb") as audio:
                found_rate, found_channels = audio.getframerate(), audio.getnchannels()
                frames = audio.getnframes()
        except (wave.Error, EOFError):
            unreadable.append(name)
            continue
        # `wave` accepts a header with a sample rate of 0.
        if found_rate == 0:
            unreadable.append(name)
            continue
        seconds += frames / found_rate
        if found_rate != rate:
            other_rate.append((name, found_rate))
        if found_channels != channels:
            other_channels.append((name, found_channels))

    unit = "channel" if channels == 1 else "channels"
    lines = []
    if missing:
        lines.append(
            f"{len(missing):,} listed clips have no WAV file under {audio_dir}, "
            f"the first is {missing[0]}"
        )
    if unreadable:
        lines.append(
            f"{len(unreadable):,} clips cannot be read as WAV files, the first is {unreadable[0]}"
        )
    if other_rate:
        name, found = other_rate[0]
        lines.append(
            f"sample rate differs: {len(other_rate):,} clips are not {rate} Hz, "
            f"the first is {name} at {found} Hz"
        )
    if other_channels:
        name, found = other_channels[0]
        lines.append(
            f"channels differ: {len(other_channels):,} clips do not have {channels} {unit}, "
            f"the first is {name} with {found}"
        )
    # A total over part of the clips says nothing more than the lines above.
    complete = not missing and not unreadable
    if complete and abs(seconds - expected["seconds"]) > DURATION_TOLERANCE_SECONDS:
        lines.append(f"duration differs: {seconds:.3f} seconds, expected {expected['seconds']}")
    if lines:
        return lines, True
    summary = (
        f"audio headers match: {len(names):,} clips, {rate} Hz, {channels} {unit}, "
        f"{seconds / 60:.1f} minutes"
    )
    return [summary], False
