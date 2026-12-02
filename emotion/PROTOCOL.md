# Test protocol for emotion, valence and arousal

## Purpose

This page fixes the clips, the answer key and the scoring of the benchmark, so anyone with a copy of the corpora can
recompute every published number except those of the [internal test set](#internal-test-set).

## Test sets and clip lists

Each test set is used through one clip list in the `clips/` folder next to this page. A list names one file per line,
with the file name as the corpus ships it. The lines are sorted by file name.

- [`clips/msp-podcast-1.12-test1.txt`](clips/msp-podcast-1.12-test1.txt) names 5,000 of the 44,395 clips of the
  Test1 partition of MSP-Podcast release 1.12.
- [`clips/iemocap-session5.txt`](clips/iemocap-session5.txt) names all 2,170 clips of IEMOCAP session 5.
- [`clips/crema-d.txt`](clips/crema-d.txt) names 4,900 of the 7,442 clips of CREMA-D, those acted as angry, happy,
  neutral or sad. Two datasets use the list, one for each answer key under [CREMA-D](#crema-d).

The [internal test set](#internal-test-set) is not published and has no clip list.

## Audio

Each file is sent to the API as the dataset ships it, so no file is trimmed, resampled, remixed or normalised first.

Each file is sent with diarization turned off (`skip_diarization=True` in the Python SDK) since the datasets are
already at the utterance level.

## What the API returns

The API reads three things from how something is said, not from the words:

- Emotion, the task `emotion`.
- Valence, the task `positivity`.
- Arousal, the task `strength`.

For every utterance it returns a result for each of the three tasks, and each result gives a probability (`posterior`)
for every label of the task. The probabilities of one task add up to 1. The API's [Definition of
behaviors](https://docs.behavioralsignals.com/docs/definition-of-behaviors) page describes the tasks and their labels.

### Labels

The table lists every label the API returns for the three tasks and the class it counts as in the answer key. The
benchmark uses the API's own labels as its classes, so every label counts as itself.

| Task | Label | Class in the answer key |
|---|---|---|
| emotion | `angry` | angry |
| emotion | `happy` | happy |
| emotion | `neutral` | neutral |
| emotion | `sad` | sad |
| valence | `negative` | negative |
| valence | `neutral` | neutral |
| valence | `positive` | positive |
| arousal | `weak` | weak |
| arousal | `neutral` | neutral |
| arousal | `strong` | strong |

The files `results/scores.json` and `mappings/behavioral-signals.json` name the valence and arousal classes `low`
(`negative`, `weak`), `middle` (`neutral`) and `high` (`positive`, `strong`), as the [README](README.md#result-files)
explains.

### Four emotions

The benchmark scores four emotions because the API returns these four. The corpora label more emotions than that. A
clip labelled with another emotion, or one on which the raters did not agree, has no right answer among the API's
labels. It is left out of the emotion scores and still counts for valence and arousal where the corpus rates them.

### Valence and arousal as classes and as a number

The API answers valence and arousal with three classes each, which the table under [Labels](#labels) lists.
Subtracting the probabilities of the two opposite classes also puts an answer on the scale from -1 to 1 that emotion
research often uses, as the [Definition of behaviors](https://docs.behavioralsignals.com/docs/definition-of-behaviors)
page describes:

- For valence, the number is `positive` minus `negative`.
- For arousal, the number is `strong` minus `weak`.

The benchmark scores valence and arousal both ways:

- The class answer is scored against the class of the clip's average rating, with macro F1. The rule that turns a
  rating into a class is under [Labels and answer key](#labels-and-answer-key).
- The number is scored against the average rating itself, with CCC, as described under [CCC](#ccc).

## Labels and answer key

Emotion counts only the clips labelled with one of the four emotions the API returns. These are 3,570 clips of the
Test1 list, 1,241 clips of the IEMOCAP list, 4,900 clips of the CREMA-D list for the intended emotion and 3,378
clips of the CREMA-D list for the perceived emotion. Valence and arousal count every clip of a list, as the papers
that report them do [4, 6]. CREMA-D has no valence or arousal rating, so it is scored on emotion alone.

Raters score the valence and arousal of each clip on a numeric scale, and the answer key takes the average of their
scores. CCC uses that average as it is. For the class scores, the answer key also puts the clip into one of the API's
three classes by where the average falls on the scale:

- An average clearly below the centre of the scale is `negative` valence or `weak` arousal.
- An average close to the centre is `neutral`.
- An average clearly above the centre is `positive` valence or `strong` arousal.

The exact boundaries of each dataset with ratings follow.

### MSP-Podcast 1.12 Test1

Emotion comes from the consensus code of the corpus's label file:

| Code | Emotion in the answer key |
|---|---|
| `N` | neutral |
| `H` | happy |
| `A` | angry |
| `S` | sad |
| `X` (no agreement), `U`, `O`, `C`, `D`, `F` | not counted for emotion |

Valence and arousal come from the average rating $x$ on the corpus's 1 to 7 scale, whose centre is 4. A clip is
`neutral` when its average lies strictly between 3 and 5. An average of exactly 3 or exactly 5 is already outside
the neutral class:

| Average rating | Valence | Arousal |
|---|---|---|
| $x \le 3$ | `negative` | `weak` |
| $3 < x < 5$ | `neutral` | `neutral` |
| $x \ge 5$ | `positive` | `strong` |

For example:

- An average valence of 3.0 is `negative`.
- Averages of 3.2 and 4.8 are `neutral`.
- An average of 5.0 is `positive`.

### IEMOCAP session 5

Emotion comes from the consensus label of the dataset's evaluation files:

| Label | Emotion in the answer key |
|---|---|
| `neu` | neutral |
| `hap` | happy |
| `exc` (excited) | happy |
| `sad` | sad |
| `ang` | angry |
| `fru` (frustrated) and every other label | not counted for emotion |

Valence and arousal (activation in the dataset's files) come from the average rating on the dataset's 1 to 5 scale
[7], whose centre is 3. The average is first rounded to one decimal place, giving $r$. A clip is `neutral` when $r$
lies between 2.5 and 3.5, both included:

| Rounded average rating | Valence | Arousal |
|---|---|---|
| $r < 2.5$ | `negative` | `weak` |
| $2.5 \le r \le 3.5$ | `neutral` | `neutral` |
| $r > 3.5$ | `positive` | `strong` |

For example:

- An average valence of 2.3333 rounds to 2.3 and is `negative`.
- Averages of 2.5 and 3.5 are `neutral`.
- An average of 3.6667 rounds to 3.7 and is `positive`.

### CREMA-D

CREMA-D is scored on two answer keys over the same clip list [8].

The intended emotion is the emotion the actor was asked to show, which the third field of the file name codes:

| Code | Intended emotion in the answer key |
|---|---|
| `ANG` | angry |
| `DIS` (disgust) | not listed |
| `FEA` (fear) | not listed |
| `HAP` | happy |
| `NEU` | neutral |
| `SAD` | sad |

The perceived emotion comes from the corpus's vote table `processedResults/tabulatedVotes.csv`, and only from its
voice-only rows, which its first, unnamed column numbers from 100001 to 107442. The face-only and audio-visual rows
are not read. A clip gets the emotion of its vote `emoVote`, where `A` is angry, `H` happy, `N` neutral and `S` sad,
when more than half of the raters gave that vote, as the column `agreement` shows. Every other clip is not counted
for emotion. For example:

- A vote `A` with an agreement of 0.6 is angry.
- A tied vote such as `A:N`, which the table writes with a colon, is not counted.
- A vote `N` with an agreement of exactly 0.5 is not counted.

The counts on this page and in the [dataset card](datasets/crema-d.md) were taken at commit `1658cd3` of the
[corpus repository](https://github.com/CheyneyComputerScience/CREMA-D).

### Internal test set

The internal test set is a held-out internal benchmark test set of Behavioral Signals, described in its
[dataset card](datasets/internal-test-set.md). Its clips and labels are not published.

Each task counts its own subset of the 3,785 clips, with 500 clips per class:

- Emotion counts 2,000 clips.
- Valence counts 1,500 clips.
- Arousal counts 1,500 clips.

A clip can count for more than one task. The labels are already the API's classes, so the answer key takes them as
they are:

| Label | Emotion in the answer key |
|---|---|
| `angry` | angry |
| `happy` | happy |
| `neutral` | neutral |
| `sad` | sad |

| Label | Valence in the answer key | Label | Arousal in the answer key |
|---|---|---|---|
| `negative` | `negative` | `weak` | `weak` |
| `neutral` | `neutral` | `neutral` | `neutral` |
| `positive` | `positive` | `strong` | `strong` |

The labels carry no rating, so the set has no CCC. Each file is sent to the API as it is stored, by the rule under
[Audio](#audio).

## One answer per clip

The API is scored on each clip list with one answer per clip and task:

- The API's answer for each task is the label with the highest probability, averaged over the clip's utterances and
  weighted by utterance length.
- A tie goes to the label that comes first in alphabetical order.
- The answer is taken over all of the API's labels. A label the table under [Labels](#labels) does not list is
  outside the four, and an answer outside the four counts as wrong.
- A clip with no answer for a task stays in the clip list. It counts as a miss for its own class and as a false
  positive for none, as defined under [Classification](#classification).
- Each clip gets at most three attempts. A call that fails with an error or a timeout is sent again, and a clip with
  no result after the third attempt has no answer. A result that comes back without an answer is final.

A clip whose calls all failed lowers the scores, so a run that `run-api` cut short scores lower than a complete one.
Compare your tables with the published ones only after `run-api` exits with code 0, which means every listed clip has
an answer file.

The score uses the probabilities and not the result's `finalLabel`. A `finalLabel` is one label per utterance and
cannot be averaged across a clip's utterances, while the probabilities can.

## Metrics

Every task is scored with accuracy, UAR (unweighted average recall, the mean of the per-class recalls) and macro F1.
Valence and arousal are also scored with CCC against the average rating, on the test sets whose labels carry
ratings. The metrics that each dataset's literature reports are among these:

- IEMOCAP emotion is scored over four classes with excited merged into happy [1, 2]. Its literature reports two
  metrics:
  - Accuracy, also called weighted accuracy [1, 2] or ACC [3].
  - UAR, also called unweighted accuracy [1, 2].
- MSP-Podcast emotion is reported as macro F1 [4, 5].
- Valence and arousal on MSP-Podcast and IEMOCAP are reported as CCC against the average rating [4, 6].
- CREMA-D has no customary metric.
- The internal test set has no CCC, because its labels carry no rating.

The classification metrics of valence and arousal score the class answer, which is what the API returns.

### Classification

Accuracy, UAR and macro F1 are computed over the four emotions, or over the three classes of
valence and arousal. A clip with no answer or with an answer outside the four is a miss for its own class and is not an
answer of any class. Precision is 0 for a class that is never answered, and F1 is 0 for a class whose precision and
recall are both 0.

### CCC

CCC, the concordance correlation coefficient, scores the API's number per clip against the clip's average rating
[4, 6]. The number is the averaged probability of one class minus that of the opposite class, taken from the same
length-weighted average that gives the answer under [One answer per clip](#one-answer-per-clip), so it lies between
-1 and 1.

The average rating moves linearly onto the same range before scoring, so the bottom of the corpus's scale becomes -1
and the top becomes 1. The scale is 1 to 7 for MSP-Podcast and 1 to 5 for IEMOCAP. The means, the variances and the
covariance are taken over all clips of the list and divided by the number of clips.

A clip with no answer gets the number 0, the centre of the range, so that it stays in the list.

### References

1. N. Antoniou, A. Katsamanis, T. Giannakopoulos and S. Narayanan, "Designing and Evaluating Speech Emotion
   Recognition Systems: A Reality Check Case Study with IEMOCAP", ICASSP 2023.
   [arXiv:2304.00860](https://arxiv.org/abs/2304.00860)
2. Z. Ma, Z. Zheng, J. Ye, J. Li, Z. Gao, S. Zhang and X. Chen, "emotion2vec: Self-Supervised Pre-Training for
   Speech Emotion Representation", Findings of ACL 2024.
   [ACL Anthology](https://aclanthology.org/2024.findings-acl.931/)
3. S. Yang, P. Chi, Y. Chuang et al., "SUPERB: Speech Processing Universal PERformance Benchmark", Interspeech 2021.
   [ISCA Archive](https://www.isca-archive.org/interspeech_2021/yang21c_interspeech.html)
4. L. Goncalves, A. N. Salman, A. R. Naini, L. Moro-Velazquez, T. Thebaud, L. P. Garcia, N. Dehak, B. Sisman and
   C. Busso, "Odyssey 2024 - Speech Emotion Recognition Challenge: Dataset, Baseline Framework, and Results",
   Odyssey 2024. [ISCA Archive](https://www.isca-archive.org/odyssey_2024/goncalves24_odyssey.html)
5. C. Busso, R. Lotfian, K. Sridhar et al., "The MSP-Podcast Corpus", arXiv preprint, 2025.
   [arXiv:2509.09791](https://arxiv.org/abs/2509.09791)
6. J. Wagner, A. Triantafyllopoulos, H. Wierstorf, M. Schmitt, F. Burkhardt, F. Eyben and B. W. Schuller, "Dawn of
   the Transformer Era in Speech Emotion Recognition: Closing the Valence Gap", IEEE Transactions on Pattern
   Analysis and Machine Intelligence, 2023. [arXiv:2203.07378](https://arxiv.org/abs/2203.07378)
7. C. Busso, M. Bulut, C. Lee, A. Kazemzadeh, E. Mower, S. Kim, J. N. Chang, S. Lee and S. S. Narayanan, "IEMOCAP:
   Interactive Emotional Dyadic Motion Capture Database", Language Resources and Evaluation, 2008.
   [DOI](https://doi.org/10.1007/s10579-008-9076-6)
8. H. Cao, D. G. Cooper, M. K. Keutmann, R. C. Gur, A. Nenkova and R. Verma, "CREMA-D: Crowd-sourced Emotional
   Multimodal Actors Dataset", IEEE Transactions on Affective Computing, 2014.
   [DOI](https://doi.org/10.1109/TAFFC.2014.2336244)
