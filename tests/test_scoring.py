import pytest

from benchmarks.labels import Key
from benchmarks.scoring import ccc, score_system, classification
from benchmarks.systems import Answer
from benchmarks.datasets import DATASETS


EMOTIONS = ["angry", "happy", "neutral", "sad"]
MSP_PODCAST = DATASETS["msp-podcast-1.12-test1"]
IEMOCAP = DATASETS["iemocap-session5"]


def test_classification_matches_the_hand_computed_example():
    gold = ["angry"] * 3 + ["happy"] * 3 + ["neutral"] * 4 + ["sad"] * 2
    answers = [
        *["angry", "angry", "happy"],
        *["happy", "happy", None],
        *["neutral", "neutral", "neutral", "sad"],
        *["sad", "outside"],
    ]

    result = classification(gold, answers, EMOTIONS)

    # Hits 2, 2, 3, 1 of 3, 3, 4, 2 clips: accuracy 8 / 12.
    # Answered 2, 3, 3, 2: precision 1, 2/3, 1, 1/2.
    # Recall 2/3, 2/3, 3/4, 1/2, whose mean is 31/48.
    # F1 4/5, 2/3, 6/7, 1/2, whose mean is (4/5 + 2/3 + 6/7 + 1/2) / 4 = 0.7059523...
    assert result["n"] == 12
    assert result["accuracy"] == pytest.approx(0.666667, abs=1e-9)
    assert result["mean_recall"] == pytest.approx(0.645833, abs=1e-9)
    assert result["macro_f1"] == pytest.approx(0.705952, abs=1e-9)
    assert result["recall"] == {"angry": 0.666667, "happy": 0.666667, "neutral": 0.75, "sad": 0.5}
    assert result["f1"] == {"angry": 0.8, "happy": 0.666667, "neutral": 0.857143, "sad": 0.5}
    assert result["confusion"]["sad"] == {
        "angry": 0,
        "happy": 0,
        "neutral": 0,
        "sad": 1,
        "outside": 1,
        "no_answer": 0,
    }


def test_score_system_counts_no_answer_and_outside():
    gold = ["angry"] * 3 + ["happy"] * 3 + ["neutral"] * 4 + ["sad"] * 2
    given = [
        *["angry", "angry", "happy"],
        *["happy", "happy", None],
        *["neutral", "neutral", "neutral", "sad"],
        *["sad", "outside"],
    ]
    keys = {f"c{i:02d}": Key(g, "middle", "middle", 3.0, 3.0) for i, g in enumerate(gold)}
    keys["c99"] = Key(None, "low", "low", 1.0, 1.0)
    answers = {f"c{i:02d}": Answer(emotion=a) for i, a in enumerate(given) if a is not None}

    result = score_system(keys, answers, MSP_PODCAST)

    assert result["emotion"]["macro_f1"] == pytest.approx(0.705952, abs=1e-9)
    assert result["emotion"]["no_answer"] == 1
    assert result["emotion"]["outside_four"] == 1


def test_ccc_of_identical_lists_is_one():
    assert ccc([0.1, -0.4, 0.9], [0.1, -0.4, 0.9]) == pytest.approx(1.0)


def test_missing_answer_enters_ccc_as_zero():
    # x' = -1, 0, 1 and v = -0.5, 0, 0.5: covariance 1/3, variances 2/3 and 1/6, CCC 0.8.
    keys = {
        "a": Key("sad", "low", "low", 1.0, 1.0),
        "b": Key("sad", "middle", "middle", 3.0, 3.0),
        "c": Key("sad", "high", "high", 5.0, 5.0),
    }
    answers = {
        "a": Answer("sad", "low", "low", -0.5, -0.5),
        "c": Answer("sad", "high", "high", 0.5, 0.5),
    }

    result = score_system(keys, answers, IEMOCAP)

    assert result["valence"]["ccc"] == pytest.approx(0.8, abs=1e-9)
    assert result["valence"]["no_answer"] == 1
    # F1 1, 0 and 1 for weak, neutral and strong.
    assert result["arousal"]["macro_f1"] == pytest.approx(0.666667, abs=1e-9)


@pytest.mark.parametrize("dataset", [MSP_PODCAST, IEMOCAP])
def test_every_metric_the_key_allows_is_published(dataset):
    keys = {
        "a": Key("sad", "low", "high", 1.0, 5.0),
        "b": Key("angry", "middle", "low", 3.0, 1.0),
    }
    answers = {"a": Answer("sad", "low", "high", -0.5, 0.5)}

    scored = score_system(keys, answers, dataset)

    classes = {"accuracy", "mean_recall", "macro_f1"}
    assert set(scored["emotion"]) == classes | {"no_answer", "outside_four"}
    assert set(scored["valence"]) == set(scored["arousal"]) == classes | {"ccc", "no_answer"}


@pytest.mark.parametrize("dataset_id", ["crema-d", "crema-d-perceived"])
def test_emotion_only_dataset_gets_an_emotion_block_alone(dataset_id):
    keys = {"a": Key("sad"), "b": Key("angry"), "c": Key("sad"), "d": Key(None)}
    answers = {"a": Answer(emotion="sad"), "b": Answer(emotion="sad")}

    scored = score_system(keys, answers, DATASETS[dataset_id])

    metrics = {"accuracy", "mean_recall", "macro_f1"}
    assert set(scored) == {"emotion"}
    assert set(scored["emotion"]) == metrics | {"no_answer", "outside_four"}
    # Hits 1 of 3 counted clips; recall 0 for angry and 1/2 for sad.
    assert scored["emotion"]["accuracy"] == pytest.approx(0.333333, abs=1e-9)
    assert scored["emotion"]["mean_recall"] == pytest.approx(0.125, abs=1e-9)
    assert scored["emotion"]["no_answer"] == 1
