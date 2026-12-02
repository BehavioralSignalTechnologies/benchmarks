# Emotion, valence and arousal results

Every number on this page except those of the internal test set can be recomputed from the published answers of
the API with the steps in the [README](README.md). The clips, the answer key and the metrics are defined in [PROTOCOL.md](PROTOCOL.md).

This page is generated from [`results/scores.json`](results/scores.json) by `benchmark render`. Do not edit it by
hand.

The scores come from the Behavioral Signals API, model version 7.9.2, run on 2026-12-01.

## Emotion

| Test set | Clips | Accuracy | UAR | Macro F1 |
| --- | --- | --- | --- | --- |
| Internal test set | 2000 | 84.5 | 84.5 | 84.6 |
| IEMOCAP session 5 | 1241 | 66.9 | 68.3 | 66.7 |
| MSP-Podcast 1.12 Test1 | 3570 | 66.6 | 65.6 | 63.4 |
| CREMA-D, perceived emotion | 3378 | 78.1 | 64.5 | 60.6 |
| CREMA-D, intended emotion | 4900 | 53.3 | 54.7 | 50.6 |

## Valence

| Test set | Clips | CCC | Accuracy | UAR | Macro F1 |
| --- | --- | --- | --- | --- | --- |
| Internal test set | 1500 |  | 85.3 | 85.3 | 85.4 |
| MSP-Podcast 1.12 Test1 | 5000 | 0.604 | 66.5 | 65.8 | 64.5 |
| IEMOCAP session 5 | 2170 | 0.614 | 59.1 | 59.2 | 59.4 |

## Arousal

| Test set | Clips | CCC | Accuracy | UAR | Macro F1 |
| --- | --- | --- | --- | --- | --- |
| Internal test set | 1500 |  | 82.6 | 82.6 | 83.0 |
| MSP-Podcast 1.12 Test1 | 5000 | 0.649 | 68.3 | 62.7 | 62.6 |
| IEMOCAP session 5 | 2170 | 0.712 | 73.4 | 62.0 | 62.6 |

## Internal test set

The benchmark reports the scores of its rows but does not reproduce them.
Its rows are generated from [`results/internal-test-set.json`](results/internal-test-set.json).
Its labels carry no rating, so its valence and arousal are scored as classes and its CCC cells are empty.
Every class of a task holds the same number of clips, so always giving one class scores
an accuracy of 25.0 on emotion and 33.3 on valence and arousal.
The [dataset card](datasets/internal-test-set.md) describes the set.
