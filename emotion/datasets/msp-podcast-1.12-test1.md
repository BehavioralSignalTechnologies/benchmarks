# MSP-Podcast 1.12 Test1

This card describes the clips of the [clip list](../clips/msp-podcast-1.12-test1.txt), which the
[protocol](../PROTOCOL.md) uses for every MSP-Podcast number.

What this card says about how the corpus was made comes from the corpus paper, listed under
[References](#references).

## Size

- The list names 5,000 of the 44,395 clips in the Test1 partition of MSP-Podcast release 1.12, a random subset of the
  partition. The count of 44,395 comes from the partition file of the release.
- The listed clips hold 7.81 hours of speech.
- A clip lasts from 1.92 to 11.01 seconds, and the median clip lasts 5.12 seconds.

These numbers are measured on the listed clips.

## Source

The paper describes release 2.0, the final release of the corpus. The benchmark uses release 1.12 of June 2024,
so this card takes only the collection and rating method from the paper.

- C. Busso and his colleagues built the corpus over about ten years and published versions from 1.0 in November 2017
  to 1.12 in June 2024, before the final release 2.0.
- The audio comes from podcasts on audio-sharing websites, mostly under Public Domain or Creative Commons licences
  that allow the authors to distribute it.
- The podcasts were split into speaking turns, first by hand and then with automatic diarization tools, and a turn
  with more than one speaker was left out.
- Most turns are expected to be neutral, so emotion recognition models ranked the turns and the authors chose those
  likely to carry emotion. A person listened to each chosen turn before it was rated.

## Get the data

- The lab releases the labels only to people who sign its licence agreement.
- You can request a copy on the [MSP-Podcast page](https://www.lab-msp.com/MSP/MSP-Podcast.html).
- The `--msp-podcast` option of `reproduce` takes the corpus root and reads `Labels/labels_consensus.csv` beneath it.
- The audio is usually in `Audios/`, the folder you pass to `--audio`.

## Domain

- The speech is natural talk from podcasts, talk shows and lectures, with no scripts and no actors.
- The topics include sports, popular media, politics, personal struggles, societal issues, public health, crime,
  technology and daily life.
- The authors looked for podcasts with English speech, clean audio and speakers from diverse demographics.
- The authors used a gender prediction model to keep the chosen turns balanced between female and male speakers.
- The audio comes from many different podcasts, and the paper names the variety of their recording environments as
  a feature of the corpus.
- A turn with music over more than half its length or with an estimated signal-to-noise ratio below 15 dB was left
  out.

## Languages

The speech is English. English speech was one of the criteria for choosing podcasts, and the person who listened to
each chosen turn removed turns in another language.

## Sample rate

Every listed clip is a WAV file with one channel, a sample rate of 16 kHz and 16 bits per sample, as read from the
file headers. The paper gives the same format for the whole corpus.

## Labels

- At least five raters rated each turn: crowdsourced workers at first, and later student workers of the University
  of Texas at Dallas who had passed a screening test.
- Each rater picked one primary emotion from anger, sadness, happiness, surprise, fear, disgust, contempt and
  neutral, or picked "other" and wrote their own label.
- The consensus emotion of a turn follows the plurality rule, and a turn on which the raters did not agree gets the
  class "no agreement".
- Raters scored valence, arousal and dominance on a scale from 1 to 7 with self-assessment manikins, and the
  consensus score of a turn is the average over its raters.

## Class balance

The classes are those of the answer key in the [protocol](../PROTOCOL.md#labels-and-answer-key), counted on the
listed clips.

Emotion uses the consensus emotion of the corpus. The protocol's section [Four emotions](../PROTOCOL.md#four-emotions)
explains why the clips of the last row are not counted for emotion.

| Class | Clips | Share |
|---|---|---|
| angry | 682 | 13.6% |
| happy | 1,217 | 24.3% |
| neutral | 1,371 | 27.4% |
| sad | 300 | 6.0% |
| Not counted for emotion | 1,430 | 28.6% |

Valence and arousal use the average rating, turned into the API's three classes by the cut points of
[MSP-Podcast 1.12 Test1](../PROTOCOL.md#msp-podcast-112-test1) in the protocol.

| Valence | Clips | Share |
|---|---|---|
| negative | 1,281 | 25.6% |
| neutral | 2,904 | 58.1% |
| positive | 815 | 16.3% |

| Arousal | Clips | Share |
|---|---|---|
| weak | 456 | 9.1% |
| neutral | 2,923 | 58.5% |
| strong | 1,621 | 32.4% |

The speaker's gender comes from the label file of the corpus.

| Speaker's gender | Clips | Share |
|---|---|---|
| Female | 2,579 | 51.6% |
| Male | 2,421 | 48.4% |

## References

1. C. Busso, R. Lotfian, K. Sridhar et al., "The MSP-Podcast Corpus", arXiv preprint, 2025.
   [arXiv:2509.09791](https://arxiv.org/abs/2509.09791)
