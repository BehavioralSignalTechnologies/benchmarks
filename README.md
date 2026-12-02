# Behavioral Signals benchmarks

This repository holds the test protocols, the clip lists and the code you need to check the published benchmarks of
the [Behavioral Signals API](https://docs.behavioralsignals.com/) for yourself. You can check the numbers three ways.

- `benchmark reproduce` scores the published API answers against the labels in your own corpus copies. It shows that
  the tables follow from the published answers, and you can rebuild them on your machine without an API key or audio.
- `benchmark sample-check` sends a random sample of clips to the live API and compares its answers with the published
  ones. It shows that the published answers are what the API returns, and the default sample fits the free processing
  time of a new account.
- `benchmark run-api` sends a full test set to the live API. You can then score your own answers with `reproduce`,
  which shows the whole result from your own run. You need enough paid credits for the audio you send.

Each benchmark has its own folder. The first covers [emotion, valence and arousal](#emotion-valence-and-arousal).
Other benchmarks, including deepfake detection, will follow.

## Setup

You need Python 3.10 or later and [uv](https://docs.astral.sh/uv/). On Linux or macOS, you can install uv with its
[installer](https://docs.astral.sh/uv/getting-started/installation/).

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

These commands clone the repository and install the scoring code.

```bash
git clone https://github.com/BehavioralSignalTechnologies/benchmarks.git
cd benchmarks
uv sync
```

You run each benchmark command from the root of the clone with `uv run benchmark`. If you want to call the API, the
`api` extra installs the
[Behavioral Signals Python SDK](https://github.com/BehavioralSignalTechnologies/behavioralsignals-python).

```bash
uv sync --extra api
```

## Example commands

[Reproduce the tables](emotion/README.md#reproduce-the-tables) explains where to get the labels and what each message
means.

```bash
uv run benchmark reproduce --msp-podcast /data/MSP-Podcast --iemocap /data/IEMOCAP_full_release \
  --crema-d /data/CREMA-D
git status --porcelain
```

[Check your corpus copies](emotion/README.md#check-your-corpus-copies) explains how to compare your copies with the
original releases once after you download them, before you trust a score.

[Check a sample against the live API](emotion/README.md#check-a-sample-against-the-live-api) explains how to set your
credentials and what the command prints.

```bash
uv run benchmark sample-check --audio /data/IEMOCAP_full_release/Session5/sentences/wav --dataset iemocap-session5
```

[Run a full test set](emotion/README.md#run-a-full-test-set) explains how to name the output folder and how to score
your answers.

```bash
uv run benchmark run-api --audio /data/MSP-Podcast/Audios --dataset msp-podcast-1.12-test1 \
  --out my-results/new-run
```

## Emotion, valence and arousal

The benchmark in [`emotion/`](emotion/) scores what the API hears in a voice. Its [README](emotion/README.md) explains
how to get the test sets and run each command, the [protocol](emotion/PROTOCOL.md) defines the clip lists, the answer
keys and the metrics, and the [results page](emotion/RESULTS.md) holds the tables.

The [internal test set](emotion/datasets/internal-test-set.md) is not published, so its row is the only one you cannot
recompute.

<!-- emotion headline: written by benchmark render, do not edit -->

The latest published run of the API, model version 7.9.2, gets these emotion scores, in percent.
Clips is the number of clips of each test set that count for emotion.

| Test set | Clips | Accuracy | UAR | Macro F1 |
| --- | --- | --- | --- | --- |
| Internal test set | 2000 | 84.5 | 84.5 | 84.6 |
| IEMOCAP session 5 | 1241 | 66.9 | 68.3 | 66.7 |
| MSP-Podcast 1.12 Test1 | 3570 | 66.6 | 65.6 | 63.4 |
| CREMA-D, perceived emotion | 3378 | 78.1 | 64.5 | 60.6 |
| CREMA-D, intended emotion | 4900 | 53.3 | 54.7 | 50.6 |

<!-- end of emotion headline -->

## Repository checks

- `src/benchmarks/` contains the `benchmark` command. Its scoring code uses only the Python standard library.
- `tests/` contains the tests, and `tests/data/example` holds a made-up example of every scoring input.
- GitHub Actions runs ruff, the tests and `benchmark render --check` on each pull request and each push to `main`.
  `render --check` fails when `emotion/RESULTS.md` or the headline above differs from what `scores.json` generates, or
  when a [scoring input](emotion/README.md#reproduce-the-tables) changed after `scores.json` was written.

## Licence

The [Apache License 2.0](LICENSE) covers the code, the protocols and the rest of the repository, except one file.
The CREMA-D clip list, `emotion/clips/crema-d.txt`, is derived from the
[CREMA-D corpus](https://github.com/CheyneyComputerScience/CREMA-D) and is made available under the
[Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Each dataset keeps its own licence.
