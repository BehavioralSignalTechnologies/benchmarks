import re
import json

import pytest
from fakes import write_wav
from test_dataset_cards import EMOTION_TABLES, card, tables, sections

from benchmarks.cli import main
from benchmarks.labels import IEMOCAP_LABEL_DIR
from benchmarks.tables import CLASS_NAMES
from benchmarks.datasets import DATASETS, EMOTION_DIR, stem, clips
from benchmarks.corpus_check import CHECKS_FILE, LABEL_FILES


FOLDERS = {
    "msp-podcast-1.12-test1": ("msp-podcast", "--msp-podcast"),
    "iemocap-session5": ("iemocap", "--iemocap"),
    "crema-d": ("crema-d", "--crema-d"),
}

POINTER = (
    "version https://git-lfs.github.com/spec/v1\n"
    "oid sha256:0000000000000000000000000000000000000000000000000000000000000000\n"
    "size 1000\n"
)


def corpus(example, check_id):
    return example / "corpora" / FOLDERS[check_id][0]


def names(example, check_id):
    return clips(DATASETS[check_id], example)


def add_audio(example, check_id, **kwargs):
    for name in names(example, check_id):
        write_wav(corpus(example, check_id) / "audio" / name, **kwargs)


def options(example, *check_ids):
    found = []
    for check_id in check_ids or FOLDERS:
        found += [FOLDERS[check_id][1], str(corpus(example, check_id))]
    return found


def check(example, capsys, *args):
    code = main(["--benchmark-dir", str(example), "check-corpus", *args])
    out, err = capsys.readouterr()
    return code, out.splitlines(), err


def edit(path, old, new):
    text = path.read_bytes().decode("utf-8")
    assert old in text
    path.write_bytes(text.replace(old, new, 1).encode("utf-8"))


def test_matching_copies_exit_0(example, capsys):
    for check_id in FOLDERS:
        add_audio(example, check_id)

    code, out, _ = check(example, capsys, *options(example))

    assert code == 0
    for check_id in FOLDERS:
        assert f"{check_id}: label files match" in out
        assert f"{check_id}: label values match" in out
        assert f"{check_id}: class counts match" in out
        assert f"{check_id}: matches the original release" in out
    assert "crema-d: audio headers match: 10 clips, 16000 Hz, 1 channel, 0.2 minutes" in out


def test_resaved_label_file_is_a_note(example, capsys):
    add_audio(example, "msp-podcast-1.12-test1")
    path = corpus(example, "msp-podcast-1.12-test1") / "Labels" / "labels_consensus.csv"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))

    code, out, _ = check(example, capsys, *options(example, "msp-podcast-1.12-test1"))

    assert code == 0
    assert out[:3] == [
        f"msp-podcast-1.12-test1: note: label file differs from the original release: {path}",
        "msp-podcast-1.12-test1: label values match",
        "msp-podcast-1.12-test1: class counts match",
    ]
    assert out[-1] == "msp-podcast-1.12-test1: matches the original release"


@pytest.mark.parametrize(
    ("check_id", "label_file"),
    [
        ("msp-podcast-1.12-test1", "Labels/labels_consensus.csv"),
        ("crema-d", "processedResults/tabulatedVotes.csv"),
    ],
)
def test_label_file_saved_with_a_byte_order_mark_is_a_note(example, capsys, check_id, label_file):
    path = corpus(example, check_id) / label_file
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())

    code, out, _ = check(example, capsys, "--labels-only", *options(example, check_id))

    assert code == 0
    assert out[:3] == [
        f"{check_id}: note: label file differs from the original release: {path}",
        f"{check_id}: label values match",
        f"{check_id}: class counts match",
    ]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("FileName,", "Name,"),
        ("EXAMPLE_0001.wav,A,2.3,", "EXAMPLE_0001.wav,A,high,"),
        ("EXAMPLE_0001.wav,A,", "EXAMPLE_0001.wav,\udcff,"),
        ("EXAMPLE_0001.wav,A,2.3,", "EXAMPLE_0001.wav,A,2\x003,"),
        ("EXAMPLE_0001.wav,A,2.3,3.1,4.0,1,Female,Test1", "EXAMPLE_0001.wav,A"),
    ],
    ids=["column renamed", "rating not a number", "not UTF-8", "NUL byte", "row cut short"],
)
def test_label_file_that_cannot_be_read_is_a_difference(example, capsys, old, new):
    path = corpus(example, "msp-podcast-1.12-test1") / "Labels" / "labels_consensus.csv"
    text = path.read_bytes().decode("utf-8")
    path.write_bytes(text.replace(old, new, 1).encode("utf-8", "surrogateescape"))

    code, out, _ = check(
        example, capsys, "--labels-only", *options(example, "msp-podcast-1.12-test1")
    )

    assert code == 1
    assert out == [
        f"msp-podcast-1.12-test1: label file differs from the original release: {path}",
        f"msp-podcast-1.12-test1: label file cannot be read: {path}",
        "msp-podcast-1.12-test1: audio not checked",
        "msp-podcast-1.12-test1: differs from the original release",
    ]


def test_iemocap_label_file_that_cannot_be_read_names_the_folder(example, capsys):
    folder = corpus(example, "iemocap-session5") / "Session5" / "dialog" / "EmoEvaluation"
    (folder / "Ses05F_example02.txt").write_bytes(b"\xff")

    code, out, _ = check(example, capsys, "--labels-only", *options(example, "iemocap-session5"))

    assert code == 1
    assert f"iemocap-session5: label file cannot be read: {folder}" in out


def test_changed_emotion_is_named(example, capsys):
    path = corpus(example, "msp-podcast-1.12-test1") / "Labels" / "labels_consensus.csv"
    edit(path, "EXAMPLE_0001.wav,A,", "EXAMPLE_0001.wav,H,")

    code, out, _ = check(example, capsys, "--labels-only", *options(example))

    assert code == 1
    assert [line for line in out if line.startswith("msp-podcast-1.12-test1")] == [
        f"msp-podcast-1.12-test1: label file differs from the original release: {path}",
        "msp-podcast-1.12-test1: label values differ from the original release",
        "msp-podcast-1.12-test1: class counts differ: emotion angry 1, expected 2",
        "msp-podcast-1.12-test1: class counts differ: emotion happy 3, expected 2",
        "msp-podcast-1.12-test1: audio not checked",
        "msp-podcast-1.12-test1: differs from the original release",
    ]
    assert "iemocap-session5: matches the original release" in out


def test_changed_rating_differs(example, capsys):
    path = corpus(example, "msp-podcast-1.12-test1") / "Labels" / "labels_consensus.csv"
    edit(path, "EXAMPLE_0001.wav,A,2.3,", "EXAMPLE_0001.wav,A,2.9,")

    code, out, _ = check(
        example, capsys, "--labels-only", *options(example, "msp-podcast-1.12-test1")
    )

    assert code == 1
    assert out == [
        f"msp-podcast-1.12-test1: label file differs from the original release: {path}",
        "msp-podcast-1.12-test1: label values differ from the original release",
        "msp-podcast-1.12-test1: class counts match",
        "msp-podcast-1.12-test1: audio not checked",
        "msp-podcast-1.12-test1: differs from the original release",
    ]


def test_changed_ratings_and_swapped_labels_differ(example, capsys):
    path = corpus(example, "msp-podcast-1.12-test1") / "Labels" / "labels_consensus.csv"
    rows = [line.split(",") for line in path.read_text(encoding="utf-8").splitlines()]
    for row in rows[1:]:
        # 0.05 lower keeps every rating on its side of the cut points 3 and 5.
        row[2], row[3] = (f"{float(value) - 0.05:.2f}" for value in row[2:4])
    assert (rows[1][:2], rows[2][:2]) == (["EXAMPLE_0001.wav", "A"], ["EXAMPLE_0002.wav", "H"])
    rows[1][1], rows[2][1] = "H", "A"
    path.write_text("".join(",".join(row) + "\n" for row in rows), encoding="utf-8")

    code, out, _ = check(
        example, capsys, "--labels-only", *options(example, "msp-podcast-1.12-test1")
    )

    assert code == 1
    assert "msp-podcast-1.12-test1: label values differ from the original release" in out
    assert "msp-podcast-1.12-test1: class counts match" in out
    assert out[-1] == "msp-podcast-1.12-test1: differs from the original release"


@pytest.mark.parametrize(
    ("check_id", "label_file", "old", "new"),
    [
        (
            "msp-podcast-1.12-test1",
            "Labels/labels_consensus.csv",
            "EXAMPLE_0001.wav,A,2.3,3.1,",
            "EXAMPLE_0001.wav,A,2.30,3.100,",
        ),
        (
            "iemocap-session5",
            "Session5/dialog/EmoEvaluation/Ses05F_example01.txt",
            "neu\t[2.0000, 2.0000,",
            "neu\t[2, 2.0,",
        ),
    ],
    ids=["msp-podcast", "iemocap"],
)
def test_ratings_written_with_other_digits_are_a_note(
    example, capsys, check_id, label_file, old, new
):
    path = corpus(example, check_id) / label_file
    edit(path, old, new)

    code, out, _ = check(example, capsys, "--labels-only", *options(example, check_id))

    assert code == 0
    assert out[:3] == [
        f"{check_id}: note: label file differs from the original release: {path}",
        f"{check_id}: label values match",
        f"{check_id}: class counts match",
    ]


def test_rating_moved_across_a_cut_point_is_named(example, capsys):
    folder = corpus(example, "iemocap-session5") / "Session5" / "dialog" / "EmoEvaluation"
    edit(folder / "Ses05F_example01.txt", "neu\t[2.0000, 2.0000,", "neu\t[3.0000, 2.0000,")

    code, out, _ = check(example, capsys, "--labels-only", *options(example, "iemocap-session5"))

    assert code == 1
    assert "iemocap-session5: class counts differ: valence low 3, expected 4" in out
    assert "iemocap-session5: class counts differ: valence middle 6, expected 5" in out


def test_changed_voice_only_vote_is_named(example, capsys):
    path = corpus(example, "crema-d") / "processedResults" / "tabulatedVotes.csv"
    edit(path, '"100001","9001_DFA_ANG_XX",0.8,"A"', '"100001","9001_DFA_ANG_XX",0.8,"N"')

    code, out, _ = check(example, capsys, "--labels-only", *options(example, "crema-d"))

    assert code == 1
    assert "crema-d: class counts differ: emotion angry 0, expected 1" in out
    assert "crema-d: class counts differ: emotion neutral 4, expected 3" in out


def test_changed_face_only_vote_is_only_a_note(example, capsys):
    path = corpus(example, "crema-d") / "processedResults" / "tabulatedVotes.csv"
    edit(path, '"200009","9002_DFA_NEU_XX",1,"A"', '"200009","9002_DFA_NEU_XX",1,"S"')

    code, out, _ = check(example, capsys, "--labels-only", *options(example, "crema-d"))

    assert code == 0
    assert f"crema-d: note: label file differs from the original release: {path}" in out
    assert "crema-d: label values match" in out
    assert "crema-d: class counts match" in out


def test_git_lfs_pointer_files_cannot_be_read(example, capsys):
    for name in names(example, "crema-d"):
        (corpus(example, "crema-d") / "AudioWAV").mkdir(exist_ok=True)
        (corpus(example, "crema-d") / "AudioWAV" / name).write_text(POINTER)

    code, out, _ = check(example, capsys, *options(example, "crema-d"))
    labels_only, _, _ = check(example, capsys, "--labels-only", *options(example, "crema-d"))

    assert code == 1
    assert "crema-d: 10 clips cannot be read as WAV files, the first is 9001_DFA_ANG_XX.wav" in out
    assert labels_only == 0


def test_other_sample_rate_is_named(example, capsys):
    add_audio(example, "msp-podcast-1.12-test1", rate=8000)

    code, out, _ = check(example, capsys, *options(example, "msp-podcast-1.12-test1"))

    assert code == 1
    assert (
        "msp-podcast-1.12-test1: sample rate differs: 12 clips are not 16000 Hz, "
        "the first is EXAMPLE_0001.wav at 8000 Hz"
    ) in out


def test_stereo_clip_is_named(example, capsys):
    add_audio(example, "msp-podcast-1.12-test1")
    write_wav(corpus(example, "msp-podcast-1.12-test1") / "audio" / "EXAMPLE_0003.wav", channels=2)

    code, out, _ = check(example, capsys, *options(example, "msp-podcast-1.12-test1"))

    assert code == 1
    assert (
        "msp-podcast-1.12-test1: channels differ: 1 clips do not have 1 channel, "
        "the first is EXAMPLE_0003.wav with 2"
    ) in out


@pytest.mark.parametrize(
    ("short", "line"),
    [
        (2.0, "msp-podcast-1.12-test1: duration differs: 10.000 seconds, expected 12.0"),
        (0.5, None),
    ],
)
def test_total_duration_has_a_one_second_tolerance(example, capsys, short, line):
    add_audio(example, "msp-podcast-1.12-test1")
    folder = corpus(example, "msp-podcast-1.12-test1") / "audio"
    write_wav(folder / "EXAMPLE_0001.wav", seconds=1 - short / 2)
    write_wav(folder / "EXAMPLE_0002.wav", seconds=1 - short / 2)

    code, out, _ = check(example, capsys, *options(example, "msp-podcast-1.12-test1"))

    duration_lines = [entry for entry in out if "duration differs" in entry]
    assert duration_lines == ([line] if line else [])
    assert code == (1 if line else 0)


def test_missing_clip_is_named(example, capsys):
    add_audio(example, "msp-podcast-1.12-test1")
    folder = corpus(example, "msp-podcast-1.12-test1")
    (folder / "audio" / "EXAMPLE_0005.wav").unlink()

    code, out, _ = check(example, capsys, *options(example, "msp-podcast-1.12-test1"))

    assert code == 1
    assert out[3:] == [
        (
            f"msp-podcast-1.12-test1: 1 listed clips have no WAV file under {folder}, "
            "the first is EXAMPLE_0005.wav"
        ),
        "msp-podcast-1.12-test1: differs from the original release",
    ]


def test_file_that_is_not_a_wav_file_is_named(example, capsys):
    add_audio(example, "msp-podcast-1.12-test1")
    (corpus(example, "msp-podcast-1.12-test1") / "audio" / "EXAMPLE_0007.wav").write_bytes(b"ID3")

    code, out, _ = check(example, capsys, *options(example, "msp-podcast-1.12-test1"))

    assert code == 1
    assert (
        "msp-podcast-1.12-test1: 1 clips cannot be read as WAV files, the first is EXAMPLE_0007.wav"
    ) in out


def test_header_with_sample_rate_0_is_named(example, capsys):
    add_audio(example, "msp-podcast-1.12-test1")
    path = corpus(example, "msp-podcast-1.12-test1") / "audio" / "EXAMPLE_0004.wav"
    header = bytearray(path.read_bytes())
    # The sample rate is the little-endian 32-bit field at byte 24 of a canonical WAV header.
    header[24:28] = bytes(4)
    path.write_bytes(header)

    code, out, _ = check(example, capsys, *options(example, "msp-podcast-1.12-test1"))

    assert code == 1
    assert out[3:] == [
        "msp-podcast-1.12-test1: 1 clips cannot be read as WAV files, the first is EXAMPLE_0004.wav",
        "msp-podcast-1.12-test1: differs from the original release",
    ]


def test_labels_only_skips_the_audio(example, capsys):
    code, out, _ = check(example, capsys, "--labels-only", *options(example, "iemocap-session5"))
    without, _, _ = check(example, capsys, *options(example, "iemocap-session5"))

    assert code == 0
    assert "iemocap-session5: audio not checked" in out
    assert without == 1


def test_missing_label_file_is_a_difference_and_the_audio_is_still_checked(example, capsys):
    add_audio(example, "msp-podcast-1.12-test1")
    path = corpus(example, "msp-podcast-1.12-test1") / "Labels" / "labels_consensus.csv"
    path.unlink()

    code, out, _ = check(example, capsys, *options(example, "msp-podcast-1.12-test1"))

    assert code == 1
    assert out == [
        f"msp-podcast-1.12-test1: label file not found: {path}",
        "msp-podcast-1.12-test1: audio headers match: 12 clips, 16000 Hz, 1 channel, 0.2 minutes",
        "msp-podcast-1.12-test1: differs from the original release",
    ]


def test_macos_companion_files_are_not_label_files(example, capsys):
    folder = corpus(example, "iemocap-session5") / "Session5" / "dialog" / "EmoEvaluation"
    (folder / "._Ses05F_example01.txt").write_bytes(b"\x00\x05\x16\x07\x00\x02\x00\x00\xff\xfe")

    code, out, _ = check(example, capsys, "--labels-only", *options(example, "iemocap-session5"))

    assert code == 0
    assert out[:3] == [
        "iemocap-session5: label files match",
        "iemocap-session5: label values match",
        "iemocap-session5: class counts match",
    ]


def test_no_corpus_folder_prints_the_usage(example, capsys):
    code, out, err = check(example, capsys)

    assert code == 2
    assert out == []
    assert err.startswith("usage: benchmark check-corpus")
    assert "give at least one corpus folder" in err


def test_dataset_limits_the_check(example, capsys):
    code, out, _ = check(
        example, capsys, "--labels-only", "--dataset", "iemocap-session5", *options(example)
    )

    assert code == 0
    assert out and all(line.startswith("iemocap-session5: ") for line in out)


def test_dataset_without_its_folder_fails(example, capsys):
    code, out, err = check(
        example, capsys, "--dataset", "iemocap-session5", *options(example, "crema-d")
    )

    assert code == 2
    assert out == []
    assert err == "give --iemocap for iemocap-session5\n"


def test_dataset_without_expected_values_fails(example, capsys):
    path = example / CHECKS_FILE
    checks = json.loads(path.read_text())
    del checks["crema-d"]
    path.write_text(json.dumps(checks))

    code, out, err = check(example, capsys, "--labels-only", *options(example))

    assert code == 2
    assert out == []
    assert err == "no expected values for crema-d\n"


@pytest.mark.parametrize(
    "path",
    [EMOTION_DIR / CHECKS_FILE, EMOTION_DIR.parent / "tests" / "data" / "example" / CHECKS_FILE],
)
def test_expected_values_have_the_schema(path):
    checks = json.loads(path.read_text(encoding="utf-8"))

    assert list(checks) == list(LABEL_FILES)
    for entry in checks.values():
        assert list(entry) == ["label_files", "label_values", "classes", "audio"]
        assert list(entry["audio"]) == ["sample_rate", "channels", "seconds"]
        assert entry["label_files"]
        for name, digest in entry["label_files"].items():
            assert re.fullmatch(r"[0-9a-f]{64}", digest), name
        assert re.fullmatch(r"[0-9a-f]{64}", entry["label_values"])


@pytest.mark.parametrize(
    "benchmark_dir", [EMOTION_DIR, EMOTION_DIR.parent / "tests" / "data" / "example"]
)
def test_iemocap_has_one_label_file_per_dialog(benchmark_dir):
    checks = json.loads((benchmark_dir / CHECKS_FILE).read_text(encoding="utf-8"))
    # IEMOCAP has one evaluation file per dialog, and a clip name is the dialog name plus speaker and turn.
    dialogs = {
        stem(name).rsplit("_", 1)[0] for name in clips(DATASETS["iemocap-session5"], benchmark_dir)
    }

    assert set(checks["iemocap-session5"]["label_files"]) == {
        (IEMOCAP_LABEL_DIR / f"{dialog}.txt").as_posix() for dialog in dialogs
    }


def strings(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from strings(item)
    elif isinstance(value, str):
        yield value


def test_expected_values_name_no_clip():
    checks = json.loads((EMOTION_DIR / CHECKS_FILE).read_text(encoding="utf-8"))
    stems = {stem(name) for check_id in LABEL_FILES for name in clips(DATASETS[check_id])}

    for text in strings(checks):
        assert not any(name in text for name in stems), text


def card_counts(check_id):
    dataset_id = "crema-d-perceived" if check_id == "crema-d" else check_id
    first_cells = {EMOTION_TABLES.get(dataset_id, "Class"): "emotion"}
    first_cells.update({"Valence": "valence", "Arousal": "arousal"})
    found = {}
    for header, rows in tables(sections(card(DATASETS[dataset_id].card))["Class balance"]):
        if header[0] not in first_cells:
            continue
        task = first_cells[header[0]]
        groups = {shown: group for group, shown in CLASS_NAMES[task].items()}
        groups["Not counted for emotion"] = "not counted"
        found[task] = {groups[row[0]]: int(row[1].replace(",", "")) for row in rows}
    return found


@pytest.mark.parametrize("check_id", LABEL_FILES)
def test_expected_class_counts_are_those_of_the_card(check_id):
    checks = json.loads((EMOTION_DIR / CHECKS_FILE).read_text(encoding="utf-8"))

    assert checks[check_id]["classes"] == card_counts(check_id)
