# Emotion, valence and arousal

This benchmark scores the API's emotion, valence and arousal answers with the metrics that researchers report for each
corpus. The [protocol](PROTOCOL.md) defines the clip lists, the answer keys and the metrics, and the
[results page](RESULTS.md) holds the tables. The [repository README](../README.md) covers setup. You run every command
below from the root of your clone.

## Test sets

The repository lists the test clips and holds no label file, so you get the labels from the corpus owners. Each
test set links its dataset card.

| Test set | Clips | Minutes of audio | Scored on | Option of `reproduce` |
|---|---|---|---|---|
| [MSP-Podcast 1.12 Test1](datasets/msp-podcast-1.12-test1.md) | 5,000 | 468.7 | emotion, valence, arousal | `--msp-podcast` |
| [IEMOCAP session 5](datasets/iemocap-session5.md) | 2,170 | 158.4 | emotion, valence, arousal | `--iemocap` |
| [CREMA-D](datasets/crema-d.md) | 4,900 | 203.3 | emotion, on two answer keys | `--crema-d` |
| [Internal test set](datasets/internal-test-set.md) | 3,785 | 401.1 | emotion, valence, arousal | none |

Only `sample-check` and `run-api` need audio. Both find WAV files by name in any subfolder of the folder you pass to
`--audio`.

## Check your corpus copies

A copy of a corpus from another website can carry re-saved label files or converted audio, and its scores then differ
from the published ones. Run `check-corpus` once after you download a corpus, before you run `reproduce`. It compares
your copy with values taken from the original release.

```bash
uv run benchmark check-corpus --msp-podcast /data/MSP-Podcast --iemocap /data/IEMOCAP_full_release \
  --crema-d /data/CREMA-D
```

To check only one test set, you add `--dataset` with the name of that test set:

- `msp-podcast-1.12-test1` for MSP-Podcast 1.12 Test1
- `iemocap-session5` for IEMOCAP session 5
- `crema-d` for CREMA-D

The command compares four things for each corpus you give:

- It compares the SHA-256 of each label file that `reproduce` reads with the hash of the file in the original release.
- It writes the emotion and the ratings of every listed clip as text in a fixed format and compares the SHA-256 of
  that text with the original release. For CREMA-D it writes the perceived emotion only, because the benchmark uses no
  rating of that corpus.
- It counts the classes of the listed clips and compares them with the tables under "Class balance" of the dataset
  card. For CREMA-D it counts the perceived emotion, because the intended emotion comes from the clip list.
- It reads the WAV header of each listed clip and compares the sample rate, the channel count and the total duration
  of the listed clips with the original files. It finds the clips by name in any subfolder of the corpus folder.

The expected values are in [`emotion/corpus-checks.json`](corpus-checks.json). They are whole-file hashes, one hash over
the labels of all listed clips, the class counts of the cards and three audio values per corpus, so the repository
publishes nothing about a single clip.

Each line of the output starts with the name of the test set. The last line for a test set is the verdict,
`matches the original release` or `differs from the original release`, and the lines before it say what matched and
what differs. Two of those lines need explaining:

- `note: label file differs from the original release: <path>` does not fail the check. The file has other bytes, for
  example other line endings, the byte order mark that a spreadsheet program adds when it saves a CSV file, or `2.30`
  written as `2.3`, but every listed clip has the emotion and the ratings of the original release.
- `<n> clips cannot be read as WAV files` on CREMA-D usually means a clone of the CREMA-D repository made without
  [Git LFS](https://git-lfs.com/), which holds small text files in place of the audio. You check such a clone with
  `--labels-only`.

The command exits with code 0 when every test set you checked matches, with code 1 when one differs, and with code 2
when it was called without a corpus folder or without the folder that `--dataset` needs.

### What a match tells you

- A label file that matches is byte for byte the file of the original release.
- Every listed clip has the emotion and the ratings of the original release.
- Every listed clip is there as a WAV file with the sample rate and channel count of the original.
- The listed clips together last as long as the originals, within one second.

### What a match does not tell you

- The check reads the WAV headers and never the audio samples.
- Audio that was resampled to a lower rate and back, passed through MP3 or changed in volume keeps its headers, so it
  passes.
- Two clips of the same length that were swapped pass as well.

## Reproduce the tables

You check the published tables with your own corpus copies.

```bash
uv run benchmark reproduce --msp-podcast /data/MSP-Podcast --iemocap /data/IEMOCAP_full_release \
  --crema-d /data/CREMA-D
git status --porcelain
```

1. `reproduce` builds an answer key for each listed clip from your labels.
2. It downloads each archive listed in [`emotion/results/sources.json`](results/sources.json) into `.cache/` or
   reuses its cached copy. It checks the archive's SHA-256 against `sources.json`.
3. It scores the answers and writes `emotion/results/scores.json` and `emotion/RESULTS.md`, and it updates the
   headline in the [repository README](../README.md#emotion-valence-and-arousal). An empty Git status after a
   successful run from a clean clone means the files match the committed versions.

For each test set whose corpus you did not pass, the command prints `skipped <dataset>: no corpus folder given`. It
keeps that dataset's saved scores if the clip lists, the mapping file and `sources.json` still match the checksums
recorded in `scores.json`.

With `--results-dir <folder>`, the command first looks there for a `behavioral-signals-<model version>` folder or a
matching `.tar.gz` archive. It checks local archives against the listed checksum and reads a folder as it is. For any
other entry, it uses the cache or downloads the archive.

These errors end the run with exit code 2 before it writes either score file.

- `label file not found: <path>` tells you which label file or folder the command needs.
- `checksum mismatch: <file>` means the archive differs from the published copy. The command deletes a bad cached
  copy so the next run can download it again.
- `download failed: <url>: <reason>` reports a failed download, including one that receives no data for 60 seconds.
- `the inputs changed since scores.json was written; give <option> too` means the command needs the named corpus to
  recompute its saved scores.

## Check a sample against the live API

Both live checks use credentials from the [Behavioral Signals portal](https://portal.behavioralsignals.com/).
Once you have an account and an API key, you can set them in your shell.

```bash
export BEHAVIORALSIGNALS_CID="your_cid"
export BEHAVIORALSIGNALS_API_KEY="your_api_key"
```

This command compares a sample from IEMOCAP with a published run.

```bash
uv run benchmark sample-check --audio /data/IEMOCAP_full_release/Session5/sentences/wav --dataset iemocap-session5
```

- The command prints `seed: <n>` and uses that seed to shuffle the clip list. It takes available clips in order
  until the next one would exceed 25 minutes of audio. You can change the limit with `--minutes`.
- Each run picks a fresh random seed unless you pass `--seed`, so nobody can know the sample in advance. With the same
  audio and time limit, the printed seed selects the same sample. The command reuses answers it has saved in
  `.cache/sample-check/<seed>`.
- The SDK that the `api` extra installs returns the model version of each answer. The command compares with the
  published run of that model version. If no published run has it, the command compares with the latest published
  run and first prints `the API now runs model version <x>; the published results are from <y>`.

For each task, the check averages label probabilities across utterances and weights each utterance by its duration.
A task matches when both answers have the same labels and each probability differs by at most 0.01. You can change
this limit with `--tolerance`. The API's probabilities vary by up to about 0.001 between calls, so two labels that
are almost tied can swap places at the top. Such a swap stays within the limit and counts as a match.

- If every selected clip matches on every task, the command prints `N of N clips match the published results` and
  exits with code 0.
- If a clip differs, the command prints a line for each differing task or identifies a missing published answer.
  It then prints `K of N clips differ from the published results` and exits with code 1. `N` counts compared clips.
- If only some clips return answers, the command prints `M clips got no answer from the API and were not compared`
  before the summary and exits with code 1 even if all compared clips match. If no clip can be compared, it prints
  `no clip was compared` and exits with code 2.

## Run a full test set

`run-api` sends each listed clip through the SDK and writes one JSON file per answer. This example runs MSP-Podcast
into the folder `my-results/new-run`. You learn the model version only from the answers, so the folder gets its final
name after the run.

```bash
uv run benchmark run-api --audio /data/MSP-Podcast/Audios --dataset msp-podcast-1.12-test1 \
  --out my-results/new-run
```

- The command sends each clip with diarization turned off, as the protocol's [Audio](PROTOCOL.md#audio) section
  requires. `sample-check` does the same.
- The command skips answers it has already saved, so you can resume an interrupted run.
- Each clip gets up to three attempts. After a timeout, the command waits for the same job again, so a slow clip is
  not processed twice.
- A clip with no WAV file under `--audio`, or one that fails every attempt, gets no file and makes the command exit
  with code 1. When scoring that dataset, `reproduce` counts a missing clip answer as unanswered.
- If the API rejects the credentials or the account runs out of credits, the command stops at once with exit code 2.

The command prints nothing for a clip that succeeds, so you follow a run by counting the answer files in its output
folder.

```bash
ls my-results/new-run/msp-podcast-1.12-test1 | wc -l
```

`run-api` sends one test set per run. To reproduce every test set from your own answers, you run it once for each
test set, with that set's `--dataset` and audio folder and the same output folder. An answer file holds the
`modelVersion` that answered it when the API returns one, and this command prints each version found in the folder.

```bash
grep -r -h '"modelVersion"' my-results/new-run | sort -u
```

You then rename the folder to `behavioral-signals-<model version>`, for example `behavioral-signals-1.0.0` when the
command prints `"modelVersion": "1.0.0",`. If it prints more than one version, the API changed its model during your
run, and the folder does not hold the answers of one model version. When the new name matches an entry of
`sources.json`, these commands score your answers in place of that entry's published archive and show where your
tables differ from the published ones.
The repository ignores `my-results/`, so `git status` lists only the files that `reproduce` rewrites.

```bash
mv my-results/new-run "my-results/behavioral-signals-<model version>"
uv run benchmark reproduce --results-dir my-results \
  --msp-podcast /data/MSP-Podcast --iemocap /data/IEMOCAP_full_release --crema-d /data/CREMA-D
git diff emotion/RESULTS.md
```

## Result files

The API's answers are published as files of the GitHub release
[`emotion-results-v1`](https://github.com/BehavioralSignalTechnologies/benchmarks/releases/tag/emotion-results-v1).

- Each model version has one archive named `behavioral-signals-<model version>.tar.gz`. Each answer has the path
  `<list>/<clip>.json`, where `<list>` is the name of the clip list without `.txt` and `<clip>` is the file name
  without `.wav`. A live run uses the same paths under `--out`.
- Each answer keeps `modelVersion` when the API supplies it and the entries for `emotion`, `positivity` and `strength`.
  It omits the transcript and all other tasks.
- Each entry in `emotion/results/sources.json` identifies the archive by URL and SHA-256. It records the model
  version and the run date.
- `emotion/clips/` holds one clip list per public test set. `emotion/mappings/` holds the protocol's label table as
  JSON, and a test checks that the mapping file agrees with the table in the protocol. The mapping and `scores.json`
  use the keys `low`, `middle` and `high` for the three labels of valence and of arousal, in the order of the
  protocol's table.
- `emotion/results/internal-test-set.json` holds the scores on the internal test set as totals, one entry per model
  version. No answer file of this set is published. `benchmark render` copies the totals into the results page, and
  `reproduce` leaves the file as it is. Each entry holds these numbers for each task:
  - The accuracy, the UAR and the macro F1.
  - The number of clips with no answer.
  - For emotion, the number of answers outside the four.
