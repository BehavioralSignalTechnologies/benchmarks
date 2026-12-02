# Emotion, valence and arousal results

This page is generated from [`results/scores.json`](results/scores.json) by `benchmark render`. Do not edit it by
hand.

The scores come from the Behavioral Signals API, model version example-1, run on 2026-01-01.

## Emotion

| Test set | Clips | Accuracy | UAR | Macro F1 |
| --- | --- | --- | --- | --- |
| IEMOCAP session 5 | 10 | 90.0 | 87.5 | 91.7 |
| CREMA-D, intended emotion | 10 | 70.0 | 75.0 | 74.2 |
| MSP-Podcast 1.12 Test1 | 10 | 70.0 | 68.8 | 72.9 |
| CREMA-D, perceived emotion | 7 | 71.4 | 75.0 | 71.4 |
| Internal test set | 2000 | 71.3 | 71.3 | 70.3 |

## Valence

| Test set | Clips | CCC | Accuracy | UAR | Macro F1 |
| --- | --- | --- | --- | --- | --- |
| Internal test set | 1500 |  | 65.4 | 65.4 | 64.9 |
| IEMOCAP session 5 | 12 | 0.820 | 58.3 | 62.2 | 56.8 |
| MSP-Podcast 1.12 Test1 | 12 | 0.844 | 41.7 | 63.1 | 41.7 |

## Arousal

| Test set | Clips | CCC | Accuracy | UAR | Macro F1 |
| --- | --- | --- | --- | --- | --- |
| Internal test set | 1500 |  | 68.1 | 68.1 | 67.0 |
| IEMOCAP session 5 | 12 | 0.889 | 58.3 | 61.1 | 46.8 |
| MSP-Podcast 1.12 Test1 | 12 | 0.903 | 41.7 | 70.8 | 46.3 |

## Internal test set

The benchmark reports the scores of its rows but does not reproduce them.
Its rows are generated from [`results/internal-test-set.json`](results/internal-test-set.json).
Its labels carry no rating, so its valence and arousal are scored as classes and its CCC cells are empty.
Every class of a task holds the same number of clips, so always giving one class scores
an accuracy of 25.0 on emotion and 33.3 on valence and arousal.
