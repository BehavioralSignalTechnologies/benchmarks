# CREMA-D

This card describes the clips of the [clip list](../clips/crema-d.txt), which the [protocol](../PROTOCOL.md) uses for
every CREMA-D number. The protocol scores the list twice, once on the emotion the actors were asked to show and once
on the emotion the raters heard.

What this card says about how the corpus was made comes from the corpus paper, listed under
[References](#references).

## Size

- The list names 4,900 of the 7,442 clips of CREMA-D, the clips acted as angry, happy, neutral or sad.
- The listed clips hold 3.39 hours of speech.
- A clip lasts from 1.33 to 5.01 seconds, and the median clip lasts 2.44 seconds.
- The corpus README says that `1076_MTI_SAD_XX.wav` has no audio. The file lasts 2.57 seconds, and all 41,108 of its
  samples are zero, so it holds only digital silence. The list keeps it, as the corpus ships it.

The paper gives no durations, so these numbers are measured on the listed clips.

## Source

- H. Cao, D. G. Cooper and their colleagues published the corpus in 2014. Its repository holds the clips, the raters'
  responses and the vote table built from them.
- The actors were filmed against a green screen in a sound-attenuated room, with a directional microphone for the
  audio.
- The corpus keeps 7,442 of the 7,462 planned clips, because 20 were lost when the clips were cut from the
  recordings.
- Each clip was rated three times: on the voice alone, on the face alone and on both together.

## Get the data

- The corpus is under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/), and its
  contents are under the Database Contents License 1.0, as its `LICENSE.txt` states. The
  [Licence](../../README.md#licence) section of the README covers the clip list. The class counts on this card contain
  information from CREMA-D, which is made available under the Open Database License 1.0.
- You can clone the [CREMA-D repository](https://github.com/CheyneyComputerScience/CREMA-D). A clone without git-lfs,
  made with `GIT_LFS_SKIP_SMUDGE=1`, holds the label files and no audio, and that is enough for `reproduce`.
- The `--crema-d` option of `reproduce` takes the root of the clone and reads `processedResults/tabulatedVotes.csv`
  beneath it. The intended emotion comes from the file names.
- The audio is in `AudioWAV/`, the folder you pass to `--audio`, and a clone gets it only with git-lfs.

## Domain

- The speech is acted. 91 actors each spoke 12 short sentences, such as "Don't forget a jacket" and "It's eleven
  o'clock", which an earlier study had rated as emotionally neutral.
- Each sentence was spoken with anger, disgust, fear, happiness, sadness and no emotion. Directors described a
  scenario for each emotion, and the actor repeated the sentence until the director accepted it.
- The first sentence, "It's eleven o'clock", was spoken at a low, a medium and a high intensity. The other eleven
  have no intensity set, which the file name codes as `XX`.
- The actors are 48 men and 43 women, aged 20 to 74, and the paper describes them as professional actors working
  under professional theatre directors.

## Languages

The 12 sentences are English, as the corpus README lists them. The paper does not say whether the actors are native
speakers.

## Sample rate

Every listed clip is a WAV file with one channel, a sample rate of 16 kHz and 16 bits per sample, as read from the
file headers. The paper gives 48 kHz for the audio of the recorded video, from which the WAV files were converted.

## Labels

- 2,443 raters, recruited through an online survey panel, rated the clips. Each rater first passed a sound test.
- Each rater chose one of anger, disgust, fear, happy, sad and "No Emotion", which the vote table codes as `N`, and
  set the intensity on a scale from 0 to 100.
- A clip has 4 to 12 ratings in each of the three ways of rating it, and more than 95% of the clips have at least 8.
- The vote table gives, for each clip and way of rating, the emotion with the most votes and the share of the raters
  who chose it. The corpus README says that repeated and practice responses were removed before the votes were
  counted.

## Class balance

The classes are those of the answer keys in the [protocol](../PROTOCOL.md#crema-d), counted on the listed clips.

The intended emotion is the third field of the file name.

| Intended emotion | Clips | Share |
|---|---|---|
| angry | 1,271 | 25.9% |
| happy | 1,271 | 25.9% |
| neutral | 1,087 | 22.2% |
| sad | 1,271 | 25.9% |

The perceived emotion is the vote of the raters who heard the voice alone, counted at commit `1658cd3` of the corpus
repository. The protocol's section [Four emotions](../PROTOCOL.md#four-emotions) explains why the clips of the last
row are not counted for emotion.

| Perceived emotion | Clips | Share |
|---|---|---|
| angry | 704 | 14.4% |
| happy | 251 | 5.1% |
| neutral | 2,280 | 46.5% |
| sad | 143 | 2.9% |
| Not counted for emotion | 1,522 | 31.1% |

The speaker's sex comes from the file `VideoDemographics.csv` of the corpus.

| Speaker's sex | Clips | Share |
|---|---|---|
| Female | 2,312 | 47.2% |
| Male | 2,588 | 52.8% |

## References

1. H. Cao, D. G. Cooper, M. K. Keutmann, R. C. Gur, A. Nenkova and R. Verma, "CREMA-D: Crowd-sourced Emotional
   Multimodal Actors Dataset", IEEE Transactions on Affective Computing, 2014.
   [DOI](https://doi.org/10.1109/TAFFC.2014.2336244)
