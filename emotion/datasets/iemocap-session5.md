# IEMOCAP session 5

This card describes the clips of the [clip list](../clips/iemocap-session5.txt), which the
[protocol](../PROTOCOL.md) uses for every IEMOCAP number.

What this card says about how the corpus was made comes from the corpus paper, listed under
[References](#references).

## Size

- The list names all 2,170 clips of session 5 of IEMOCAP.
- The listed clips hold 2.64 hours of speech.
- A clip lasts from 0.78 to 34.14 seconds, and the median clip lasts 3.26 seconds.

The paper gives no clip counts or audio durations for a single session, so these numbers are measured on the
listed clips.

## Source

- The Speech Analysis and Interpretation Laboratory (SAIL) of the University of Southern California recorded the
  corpus.
- The corpus holds about twelve hours of audio, video and motion capture of ten actors, recorded in five sessions of
  two actors each.
- The dialogues were cut by hand into speaking turns, in which one actor speaks, and short listening sounds such as
  "mmhh" were not cut out as turns.
- The whole corpus has 10,039 turns, 5,255 of them scripted and 4,784 improvised, with an average length of 4.5
  seconds.

## Get the data

- The release form requires the lab's permission to share the data or anything derived from them.
- You can request a copy on the [IEMOCAP release page](https://sail.usc.edu/iemocap/iemocap_release.htm).
- The `--iemocap` option of `reproduce` takes the corpus root and reads `Session5/dialog/EmoEvaluation/*.txt` beneath
  it.
- The audio is usually in `Session5/sentences/wav/`, the folder you pass to `--audio`.

## Domain

- The speech is acted, by pairs of actors, from scripts and improvised scenarios.
- The actors performed three scripts chosen from plays, each with a female and a male role, and improvised scenarios
  designed to bring out happiness, anger, sadness, frustration and a neutral state.
- The improvised scenarios are everyday situations, such as being sent back from a long queue at the Department of
  Motor Vehicles, the death of a close friend, telling a friend about getting married or baggage lost by an
  airline.
- The actors are seven professional actors and three senior drama students of the University of Southern
  California, five women and five men, and each session pairs one actress with one actor.
- The actors sat about three metres apart, and two shotgun microphones, one aimed at each actor, recorded the audio
  at 48 kHz.
- One actor of each pair at a time wore motion-capture markers on the face, head and hands, and the actors reported
  that the markers did not stop them from speaking naturally.

## Languages

The speech is English, as heard in the listed clips. The paper does not name the language of the speech, and it
says that the raters were fluent English speakers.

## Sample rate

Every listed clip is a WAV file with one channel, a sample rate of 16 kHz and 16 bits per sample, as read from the
file headers. The paper gives 48 kHz as the rate at which the audio was recorded.

## Labels

- Six students of the University of Southern California who were fluent English speakers labelled the emotion of the
  turns, three of them for each turn.
- Each rater chose from anger, sadness, happiness, disgust, fear, surprise, frustration, excited and neutral, could
  choose more than one, and chose "other" when none fitted. A turn gets the emotion with the most votes when exactly
  one emotion has the most.
- The raters watched the video and rated the turns of a dialogue in order, so they saw the speaker and had heard the
  earlier turns.
- Two raters scored valence, activation (arousal) and dominance from 1 to 5 with self-assessment manikins.

## Class balance

The classes are those of the answer key in the [protocol](../PROTOCOL.md#labels-and-answer-key), counted on the
listed clips.

Emotion uses the consensus label of the corpus, with excited counted as happy. The protocol's section
[Four emotions](../PROTOCOL.md#four-emotions) explains why the clips of the last row are not counted for emotion.

| Class | Clips | Share |
|---|---|---|
| angry | 170 | 7.8% |
| happy | 442 | 20.4% |
| neutral | 384 | 17.7% |
| sad | 245 | 11.3% |
| Not counted for emotion | 929 | 42.8% |

Valence and arousal use the average rating, turned into the API's three classes by the cut points of
[IEMOCAP session 5](../PROTOCOL.md#iemocap-session-5) in the protocol.

| Valence | Clips | Share |
|---|---|---|
| negative | 799 | 36.8% |
| neutral | 883 | 40.7% |
| positive | 488 | 22.5% |

| Arousal | Clips | Share |
|---|---|---|
| weak | 258 | 11.9% |
| neutral | 1,503 | 69.3% |
| strong | 409 | 18.8% |

The speaker's gender comes from the files of the corpus.

| Speaker's gender | Clips | Share |
|---|---|---|
| Female | 1,033 | 47.6% |
| Male | 1,137 | 52.4% |

## References

1. C. Busso, M. Bulut, C.-C. Lee, A. Kazemzadeh, E. Mower, S. Kim, J. N. Chang, S. Lee and S. S. Narayanan, "IEMOCAP:
   Interactive Emotional Dyadic Motion Capture Database", Language Resources and Evaluation, 2008.
   [DOI](https://doi.org/10.1007/s10579-008-9076-6)
