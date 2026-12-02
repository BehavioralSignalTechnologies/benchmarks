"""The test sets of the emotion benchmark and their clip lists."""

from pathlib import Path
from dataclasses import dataclass


ROOT = Path(__file__).resolve().parents[2]
EMOTION_DIR = ROOT / "emotion"


@dataclass(frozen=True)
class Dataset:
    id: str
    title: str
    clip_list: str
    # The top of the rating scale of valence and arousal, or None when the corpus has no ratings.
    scale: int | None
    tasks: tuple[str, ...] = ("emotion", "valence", "arousal")
    # The answer folder in the result files and the card under datasets/, both the id by default.
    answers: str = ""
    card: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "answers", self.answers or self.id)
        object.__setattr__(self, "card", self.card or self.id)


DATASETS = {
    "msp-podcast-1.12-test1": Dataset(
        id="msp-podcast-1.12-test1",
        title="MSP-Podcast 1.12 Test1",
        clip_list="clips/msp-podcast-1.12-test1.txt",
        scale=7,
    ),
    "iemocap-session5": Dataset(
        id="iemocap-session5",
        title="IEMOCAP session 5",
        clip_list="clips/iemocap-session5.txt",
        scale=5,
    ),
    "crema-d": Dataset(
        id="crema-d",
        title="CREMA-D, intended emotion",
        clip_list="clips/crema-d.txt",
        scale=None,
        tasks=("emotion",),
    ),
    "crema-d-perceived": Dataset(
        id="crema-d-perceived",
        title="CREMA-D, perceived emotion",
        clip_list="clips/crema-d.txt",
        scale=None,
        tasks=("emotion",),
        answers="crema-d",
        card="crema-d",
    ),
}


# Kept out of DATASETS: the set has no public clip list, so no command can send or score it.
INTERNAL_TEST_SET = "internal-test-set"
INTERNAL_TEST_SET_TITLE = "Internal test set"


def stem(name: str) -> str:
    """Returns a clip name without its `.wav` extension, the key every module uses for a clip."""
    return name.removesuffix(".wav")


def clips(dataset: Dataset, benchmark_dir: Path = EMOTION_DIR) -> list[str]:
    """Reads the clip list of a dataset.

    Args:
        dataset: The dataset.
        benchmark_dir: The folder that holds `clips/`.

    Returns:
        The file names of the list, in file order, with their extension.
    """
    text = (benchmark_dir / dataset.clip_list).read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip()]
