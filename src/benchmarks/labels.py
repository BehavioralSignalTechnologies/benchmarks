"""Answer keys built from the label files of the reader's own corpus copies."""

import re
import csv
from pathlib import Path
from dataclasses import dataclass

from benchmarks.datasets import stem


@dataclass(frozen=True)
class Key:
    emotion: str | None
    valence: str | None = None
    arousal: str | None = None
    valence_rating: float | None = None
    arousal_rating: float | None = None


class LabelFileNotFound(Exception):
    def __init__(self, path: Path):
        super().__init__(f"label file not found: {path}")
        self.path = path


class MissingClips(Exception):
    def __init__(self, names: list[str]):
        super().__init__(f"{len(names)} listed clips have no label line, the first is {names[0]}")
        self.names = names


# Spreadsheet programs add a UTF-8 byte order mark when they save a CSV, which would hide the first
# column name.
CSV_ENCODING = "utf-8-sig"

MSP_PODCAST_LABEL_FILE = Path("Labels") / "labels_consensus.csv"
MSP_PODCAST_EMOTIONS = {"A": "angry", "H": "happy", "N": "neutral", "S": "sad"}

IEMOCAP_LABEL_DIR = Path("Session5") / "dialog" / "EmoEvaluation"
IEMOCAP_EMOTIONS = {"ang": "angry", "hap": "happy", "exc": "happy", "neu": "neutral", "sad": "sad"}
IEMOCAP_LINE = re.compile(r"^\[\S+ - \S+\]\t(\S+)\t(\S+)\t\[([^\]]+)\]")

CREMA_D_INTENDED = {"ANG": "angry", "HAP": "happy", "NEU": "neutral", "SAD": "sad"}
CREMA_D_VOTE_FILE = Path("processedResults") / "tabulatedVotes.csv"
CREMA_D_VOTES = {"A": "angry", "H": "happy", "N": "neutral", "S": "sad"}
# The first, unnamed column of the vote table numbers the voice-only rows from 100001 to 107442;
# the face-only rows start with 2 and the audio-visual rows with 3.
CREMA_D_VOICE_ONLY = range(100001, 107443)


def msp_podcast_group(rating: float) -> str:
    if rating <= 3:
        return "low"
    if rating >= 5:
        return "high"
    return "middle"


def iemocap_group(rating: float) -> str:
    rounded = round(rating, 1)
    if rounded < 2.5:
        return "low"
    if rounded > 3.5:
        return "high"
    return "middle"


def _keep_listed(found: dict[str, Key], names: list[str]) -> dict[str, Key]:
    missing = [name for name in names if stem(name) not in found]
    if missing:
        raise MissingClips(missing)
    return {stem(name): found[stem(name)] for name in names}


def load_msp_podcast(corpus_dir: Path, names: list[str]) -> dict[str, Key]:
    """Builds the answer key of MSP-Podcast clips from the corpus's consensus label file.

    Args:
        corpus_dir: The root folder of the reader's MSP-Podcast copy.
        names: The clips to keep, with or without `.wav`.

    Returns:
        The key of each listed clip, by clip name without `.wav`.

    Raises:
        LabelFileNotFound: When `Labels/labels_consensus.csv` is missing.
        MissingClips: When a listed clip has no row in the file.
    """
    path = corpus_dir / MSP_PODCAST_LABEL_FILE
    if not path.is_file():
        raise LabelFileNotFound(path)
    found = {}
    with path.open(newline="", encoding=CSV_ENCODING) as handle:
        for row in csv.DictReader(handle):
            valence = float(row["EmoVal"])
            arousal = float(row["EmoAct"])
            found[stem(row["FileName"])] = Key(
                emotion=MSP_PODCAST_EMOTIONS.get(row["EmoClass"]),
                valence=msp_podcast_group(valence),
                arousal=msp_podcast_group(arousal),
                valence_rating=valence,
                arousal_rating=arousal,
            )
    return _keep_listed(found, names)


def iemocap_label_files(corpus_dir: Path) -> list[Path]:
    """Lists the evaluation files of IEMOCAP session 5.

    Args:
        corpus_dir: The root folder of the reader's IEMOCAP copy, the one that holds `Session5/`.

    Returns:
        The `.txt` files of `Session5/dialog/EmoEvaluation` in name order, or an empty list when the
        folder is missing.
    """
    folder = corpus_dir / IEMOCAP_LABEL_DIR
    if not folder.is_dir():
        return []
    # macOS companion files start with "._" and are not part of the label set.
    return sorted(path for path in folder.glob("*.txt") if not path.name.startswith("._"))


def load_iemocap(corpus_dir: Path, names: list[str]) -> dict[str, Key]:
    """Builds the answer key of IEMOCAP session 5 clips from the dataset's evaluation files.

    Args:
        corpus_dir: The root folder of the reader's IEMOCAP copy, the one that holds `Session5/`.
        names: The clips to keep, with or without `.wav`.

    Returns:
        The key of each listed clip, by clip name without `.wav`.

    Raises:
        LabelFileNotFound: When `Session5/dialog/EmoEvaluation` is missing or holds no `.txt` file.
        MissingClips: When a listed clip has no label line.
    """
    files = iemocap_label_files(corpus_dir)
    if not files:
        raise LabelFileNotFound(corpus_dir / IEMOCAP_LABEL_DIR)
    found = {}
    for path in files:
        for line in path.read_text(encoding="utf-8").splitlines():
            match = IEMOCAP_LINE.match(line)
            if not match:
                continue
            name, label, ratings = match.groups()
            valence, arousal, _dominance = (float(x) for x in ratings.split(","))
            found[stem(name)] = Key(
                emotion=IEMOCAP_EMOTIONS.get(label),
                valence=iemocap_group(valence),
                arousal=iemocap_group(arousal),
                valence_rating=valence,
                arousal_rating=arousal,
            )
    return _keep_listed(found, names)


def load_crema_d_intended(corpus_dir: Path, names: list[str]) -> dict[str, Key]:
    """Builds the answer key of CREMA-D clips from the emotion the actor was asked to show.

    The emotion is the third field of the file name, so no file of the corpus is read.

    Args:
        corpus_dir: The root folder of the reader's CREMA-D copy. It is not read.
        names: The clips to keep, with or without `.wav`.

    Returns:
        The key of each listed clip, by clip name without `.wav`, with emotion only.
    """
    return {stem(name): Key(emotion=CREMA_D_INTENDED.get(name.split("_")[2])) for name in names}


def load_crema_d_perceived(corpus_dir: Path, names: list[str]) -> dict[str, Key]:
    """Builds the answer key of CREMA-D clips from the raters' votes on the voice alone.

    A clip gets the emotion of its vote when the vote is one of the four and more than half of the
    raters gave it. A tied vote, a vote for disgust or fear, or an agreement of 0.5 or less gives no
    emotion.

    Args:
        corpus_dir: The root folder of the reader's CREMA-D copy.
        names: The clips to keep, with or without `.wav`.

    Returns:
        The key of each listed clip, by clip name without `.wav`, with emotion only.

    Raises:
        LabelFileNotFound: When `processedResults/tabulatedVotes.csv` is missing.
        MissingClips: When a listed clip has no voice-only row in the file.
    """
    path = corpus_dir / CREMA_D_VOTE_FILE
    if not path.is_file():
        raise LabelFileNotFound(path)
    found = {}
    with path.open(newline="", encoding=CSV_ENCODING) as handle:
        for row in csv.DictReader(handle):
            if int(row[""]) not in CREMA_D_VOICE_ONLY:
                continue
            emotion = CREMA_D_VOTES.get(row["emoVote"]) if float(row["agreement"]) > 0.5 else None
            found[stem(row["fileName"])] = Key(emotion=emotion)
    return _keep_listed(found, names)
