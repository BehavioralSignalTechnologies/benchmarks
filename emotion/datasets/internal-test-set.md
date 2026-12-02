# Internal test set

This card describes a held-out internal benchmark test set of Behavioral Signals, which the
[protocol](../PROTOCOL.md#internal-test-set) defines. The benchmark reports its scores but does not reproduce them,
and each table of the [results page](../RESULTS.md) gives them in a row of their own.

## Size

- The set holds 3,785 clips.
- The clips hold 6.68 hours of speech, or 401.1 minutes.
- A clip lasts from 2.5 to 12.0 seconds, and the median clip lasts 5.5 seconds.

## Source

- The clips come from audio data that Behavioral Signals holds and labels for its own work.
- The repository holds no audio file, clip name or label of the set.

## Domain

The clips come from eight kinds of material:

- telephone calls
- TV series
- everyday recordings
- interviews and talk shows
- films
- games
- podcasts
- talks

## Languages

The speech is English.

## Sample rate

Every clip is a WAV file with one channel, a sample rate of 8 kHz and 16 bits per sample.

## Labels

- Several human annotators labelled each clip.
- A task counts a clip with the class the annotators gave it for that task. The classes are the API's own labels,
  which the table under [Labels](../PROTOCOL.md#labels) in the protocol lists.
- The labels are classes and carry no rating on a scale, so the protocol scores no CCC on this set.

## Class balance

Each task counts its own subset of the clips, with 500 clips for each class. The clips of each task were picked
separately:

- A clip could be picked for a task only when the annotators' confidence in its label for that task was at least
  0.6. The confidence is the share of the annotators who chose that label.
- The picking went round-robin across the kinds of material under [Domain](#domain), until each class held 500
  clips.

A clip can count for more than one task, so the three tables add up to 5,000 clips although the set holds 3,785.

| Class | Clips | Share |
|---|---|---|
| angry | 500 | 25.0% |
| happy | 500 | 25.0% |
| neutral | 500 | 25.0% |
| sad | 500 | 25.0% |

| Valence | Clips | Share |
|---|---|---|
| negative | 500 | 33.3% |
| neutral | 500 | 33.3% |
| positive | 500 | 33.3% |

| Arousal | Clips | Share |
|---|---|---|
| weak | 500 | 33.3% |
| neutral | 500 | 33.3% |
| strong | 500 | 33.3% |
