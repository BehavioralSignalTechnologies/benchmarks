import pytest

from benchmarks.labels import (
    Key,
    MissingClips,
    LabelFileNotFound,
    load_iemocap,
    load_msp_podcast,
    load_crema_d_intended,
    load_crema_d_perceived,
)


def write_msp_podcast(root, rows):
    (root / "Labels").mkdir(parents=True)
    lines = ["FileName,EmoClass,EmoAct,EmoVal,EmoDom,SpkrID,Gender,Split_Set"]
    lines += [f"{name},{code},{act},{val},4.0,1,Female,Test1" for name, code, act, val in rows]
    (root / "Labels" / "labels_consensus.csv").write_text("\n".join(lines) + "\n")


def write_iemocap(root, rows):
    folder = root / "Session5" / "dialog" / "EmoEvaluation"
    folder.mkdir(parents=True)
    lines = ["% [START_TIME - END_TIME] TURN_NAME EMOTION [V, A, D]", ""]
    for name, label, val, act in rows:
        lines += [
            f"[1.0000 - 2.5000]\t{name}\t{label}\t[{val}, {act}, 3.0000]",
            f"C-E1:\t{label};\t()",
            "",
        ]
    (folder / "Ses05F_example01.txt").write_text("\n".join(lines))


def write_crema_d(root, rows):
    (root / "processedResults").mkdir(parents=True)
    lines = ['"","fileName","agreement","emoVote"']
    lines += [f'"{number}","{name}",{agreement},"{vote}"' for number, name, agreement, vote in rows]
    (root / "processedResults" / "tabulatedVotes.csv").write_text("\n".join(lines) + "\n")


def test_msp_podcast_groups_and_codes(tmp_path):
    write_msp_podcast(
        tmp_path,
        [
            ("EXAMPLE_0001.wav", "A", "3.0", "3.0"),
            ("EXAMPLE_0002.wav", "H", "3.1", "3.1"),
            ("EXAMPLE_0003.wav", "S", "4.9", "4.9"),
            ("EXAMPLE_0004.wav", "X", "5.0", "5.0"),
        ],
    )
    names = ["EXAMPLE_0001.wav", "EXAMPLE_0002", "EXAMPLE_0003.wav", "EXAMPLE_0004.wav"]

    keys = load_msp_podcast(tmp_path, names)

    assert [keys[f"EXAMPLE_000{i}"].valence for i in range(1, 5)] == [
        "low",
        "middle",
        "middle",
        "high",
    ]
    assert keys["EXAMPLE_0001"] == Key("angry", "low", "low", 3.0, 3.0)
    assert keys["EXAMPLE_0004"].emotion is None
    assert keys["EXAMPLE_0004"].arousal_rating == pytest.approx(5.0, abs=1e-9)


def test_iemocap_groups_round_to_one_decimal(tmp_path):
    write_iemocap(
        tmp_path,
        [
            ("Ses05F_example01_F000", "neu", "2.4000", "2.4000"),
            ("Ses05F_example01_F001", "hap", "2.5000", "2.5000"),
            ("Ses05F_example01_F002", "exc", "3.5000", "3.5000"),
            ("Ses05F_example01_F003", "sad", "3.6000", "3.6000"),
            ("Ses05F_example01_F004", "fru", "2.4667", "2.4667"),
        ],
    )
    names = [f"Ses05F_example01_F00{i}.wav" for i in range(5)]

    keys = load_iemocap(tmp_path, names)

    assert [keys[f"Ses05F_example01_F00{i}"].valence for i in range(5)] == [
        "low",
        "middle",
        "middle",
        "high",
        "middle",
    ]
    assert keys["Ses05F_example01_F002"].emotion == "happy"
    assert keys["Ses05F_example01_F004"].emotion is None
    assert keys["Ses05F_example01_F004"].valence_rating == pytest.approx(2.4667, abs=1e-9)


def test_missing_label_file_names_the_expected_path(tmp_path):
    with pytest.raises(LabelFileNotFound) as msp:
        load_msp_podcast(tmp_path, ["EXAMPLE_0001.wav"])
    with pytest.raises(LabelFileNotFound) as iemocap:
        load_iemocap(tmp_path, ["Ses05F_example01_F000.wav"])

    assert msp.value.path == tmp_path / "Labels" / "labels_consensus.csv"
    assert iemocap.value.path == tmp_path / "Session5" / "dialog" / "EmoEvaluation"


def test_listed_clip_without_label_line(tmp_path):
    write_msp_podcast(tmp_path, [("EXAMPLE_0001.wav", "A", "3.0", "3.0")])

    with pytest.raises(MissingClips) as error:
        load_msp_podcast(tmp_path, ["EXAMPLE_0001.wav", "EXAMPLE_0002.wav"])

    assert error.value.names == ["EXAMPLE_0002.wav"]


def test_crema_d_intended_emotion_is_the_third_name_field(tmp_path):
    names = ["9001_DFA_ANG_XX.wav", "9001_DFA_HAP_LO.wav", "9001_IEO_NEU_XX", "9002_TIE_SAD_HI.wav"]

    keys = load_crema_d_intended(tmp_path, names)

    assert keys == {
        "9001_DFA_ANG_XX": Key("angry"),
        "9001_DFA_HAP_LO": Key("happy"),
        "9001_IEO_NEU_XX": Key("neutral"),
        "9002_TIE_SAD_HI": Key("sad"),
    }
    assert keys["9001_DFA_ANG_XX"].valence is None
    assert keys["9001_DFA_ANG_XX"].arousal_rating is None


def test_crema_d_perceived_counts_a_clear_voice_only_vote(tmp_path):
    write_crema_d(
        tmp_path,
        [
            (100001, "9001_DFA_ANG_XX", "0.8", "A"),
            (100002, "9001_DFA_HAP_XX", "0.75", "A:H"),
            (100003, "9001_DFA_NEU_XX", "0.5", "N"),
            (100004, "9001_DFA_SAD_XX", "0.9", "D"),
            (100005, "9002_DFA_ANG_XX", "0.6", "S"),
            (200005, "9002_DFA_ANG_XX", "1", "A"),
            (300005, "9002_DFA_ANG_XX", "1", "A"),
        ],
    )
    names = [
        "9001_DFA_ANG_XX.wav",
        "9001_DFA_HAP_XX.wav",
        "9001_DFA_NEU_XX.wav",
        "9001_DFA_SAD_XX.wav",
        "9002_DFA_ANG_XX.wav",
    ]

    keys = load_crema_d_perceived(tmp_path, names)

    assert {name: key.emotion for name, key in keys.items()} == {
        "9001_DFA_ANG_XX": "angry",
        "9001_DFA_HAP_XX": None,
        "9001_DFA_NEU_XX": None,
        "9001_DFA_SAD_XX": None,
        "9002_DFA_ANG_XX": "sad",
    }
    assert keys["9002_DFA_ANG_XX"].valence is None


def test_crema_d_perceived_needs_the_vote_table_and_a_voice_only_row(tmp_path):
    with pytest.raises(LabelFileNotFound) as missing_file:
        load_crema_d_perceived(tmp_path, ["9001_DFA_ANG_XX.wav"])
    write_crema_d(
        tmp_path,
        [(100001, "9001_DFA_ANG_XX", "0.8", "A"), (200002, "9001_DFA_HAP_XX", "0.8", "H")],
    )

    with pytest.raises(MissingClips) as missing_row:
        load_crema_d_perceived(tmp_path, ["9001_DFA_ANG_XX.wav", "9001_DFA_HAP_XX.wav"])

    assert missing_file.value.path == tmp_path / "processedResults" / "tabulatedVotes.csv"
    assert missing_row.value.names == ["9001_DFA_HAP_XX.wav"]
    assert (
        str(missing_row.value)
        == "1 listed clips have no label line, the first is 9001_DFA_HAP_XX.wav"
    )
