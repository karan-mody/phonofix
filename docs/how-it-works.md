# How PhonoFix works, step by step

The project was built in eight steps, one commit each (`git log --oneline`
shows them). This page explains what each step does and why it was built that
way. It doubles as interview prep: the questions at the end are the ones a
reviewer is likely to ask.

## Step 1: Expected pronunciation (`dictionary.py`)

We look the word up in the **CMU Pronouncing Dictionary** (about 134k American
English words). CMUdict uses **ARPAbet**, an ASCII phone set: `THINK → TH IH1 NG K`.
We map each symbol to IPA (`/θɪŋk/`) so it can be compared with the speech model,
which outputs IPA.

- **Stress decides one vowel.** ARPAbet uses `AH` for both the schwa in
  "**a**bout" (`AH0`, unstressed) and the vowel in "c**u**t" (`AH1`, stressed). We
  map `AH0 → ə` and `AH1/AH2 → ʌ`.
- **Stress marks go before the syllable**, not the vowel: `/əˈbaʊt/`. To find
  where a syllable starts we use the *maximal onset principle*: take as many
  consonants before the vowel as can legally begin an English syllable
  (`str` can, `kstr` can't).
- **Several correct pronunciations.** `either` has two entries. We keep all of
  them and grade against the closest one.

## Step 2: Normalization (`ipa.py`)

The model and the dictionary spell the same sound differently: `t͡ʃ` vs `tʃ`,
`iː` vs `i`, ASCII `g` vs IPA `ɡ`. We strip stress, length and aspiration marks
and other diacritics, then merge diphthongs and affricates into single **units**
(`a`+`ɪ` → `aɪ`), because an English speaker counts them as one sound.

This is also where "accent-friendly" is defined. In phonetics, a **phonemic**
difference changes the word (ship /ɪ/ vs. sheep /i/). A **phonetic** difference
doesn't: [ɹ] vs. trilled [r] in "red" is the same word in a different accent.
`ACCENT_GROUPS` lists sounds that English listeners treat as the same phoneme.
Swaps inside a group are labelled `accent`, shown in blue, and don't lower the score.

## Step 3: Alignment (`align.py`)

Expected `θ ɪ ŋ k`, heard `t ɪ ŋ`. Which heard sound goes with which expected
one? This is **edit distance** solved with **dynamic programming**:
`dp[i][j]` is the cheapest way to turn the first `i` expected units into the
first `j` heard units, using three moves:

| move | meaning | cost |
| --- | --- | --- |
| substitute | expected sound pronounced as another one | 0 if equal, 0.1 if accent variant, else 0.3 + 0.7 × feature distance |
| delete | expected sound skipped | 0.6 |
| insert | extra sound added | 0.6 |

The **feature distance** compares the two sounds' phonological features from
PanPhon (voicing, place, manner, height, rounding... 24 features), so θ→t (one
feature apart) is cheap and θ→m is expensive. That makes the alignment pair sounds
up the way a phonetician would. Because a substitution costs at most 1.0 and a
delete plus an insert cost 1.2, the aligner prefers pairing sounds up over
calling everything missing and extra.

Back-pointers recorded during the DP let us walk back from `dp[n][m]` to
recover the actual sequence of moves. Time and memory are O(n·m), which is tiny
for one word.

## Step 4: Speech to phonemes (`audio.py`, `recognizer.py`)

**Why phonemes and not words:** a word-level speech-to-text model is trained to
output real words, so "tink" comes back as "think" and the mistake disappears.

**The model:** `facebook/wav2vec2-lv-60-espeak-cv-ft`. wav2vec 2.0 learns speech
representations from 60k hours of unlabelled audio (self-supervised), then gets
fine-tuned on Common Voice in many languages to output IPA phones. Because it was
trained on many languages, it can report sounds that English doesn't have, which
is useful for learners.

**CTC decoding:** the model outputs a probability for each symbol every 20 ms.
A word becomes something like `_ _ θ θ _ ɪ ɪ ŋ _ k _`, where `_` is a special
*blank*. Greedy CTC decoding takes the best symbol per frame, merges repeats and
drops blanks, giving `θ ɪ ŋ k`. The blank exists so that a real double sound
(`k _ k`) survives the merge. See `ctc_greedy_decode`.

**Audio cleanup:** trim leading and trailing silence (less room noise for the
model to misread as sounds), normalize volume, then add 250 ms of digital silence
to both ends. The padding came from testing: sounds at the very edge of a clip were
often dropped, because the model uses context on both sides of each frame.

**Pluggable backends:** `Wav2Vec2Recognizer` and `AllosaurusRecognizer` both
implement `recognize(samples) -> list[str]`. The rest of the code doesn't know
which one is running. The tests use a third one, a fake.

## Step 5: Scoring and feedback (`coach.py`, `feedback.py`)

- **Score** = sounds right ÷ sounds expected, with accent variants counted as
  right and each extra sound costing half a sound. A simple score is easy to trust:
  "3 of 4 sounds right = 75."
- **Explanation**: for consonants we compare voicing, place and manner; for vowels,
  height, backness and rounding (the IPA chart axes). For example, /v/→/b/ gives
  "made with your bottom lip and top teeth, not both lips" and "a fricative, but you
  made a stop."
- **Tips**: hand-written mouth instructions for the sounds English learners find
  hardest (θ ð ɹ l v w z ʒ ŋ ɪ i æ ʌ ʊ u eɪ oʊ ɚ h).

## Step 6: Web API (`app.py`)

FastAPI with three endpoints. Design points:

- The model is loaded **once at startup** (`lifespan`), not on each request.
- Inference is CPU-heavy, so it runs in a thread pool (`run_in_threadpool`) and
  doesn't block the async event loop.
- Input is validated: one word, known to the dictionary, at most 5 MB, readable
  audio, not too short. Each failure returns a clear error message the UI shows.
- FastAPI generates interactive API docs at `/docs` for free.

## Step 7: Web UI (`static/`)

Plain HTML, CSS and JavaScript with no framework and no build step.

- **Hold to record** (mouse, touch or space bar) with `MediaRecorder`, auto-stops
  after 4 s.
- The browser **decodes and resamples to 16 kHz mono** with an
  `OfflineAudioContext`, then writes a WAV header by hand (`encodeWav`). That means
  the server never deals with webm/opus or mp4/aac and doesn't need ffmpeg.
- Results are colour-coded chips (green correct, blue accent variant, red wrong or
  skipped, orange extra). Clicking a red chip jumps to its explanation. You can play
  back your recording and hear the word with the browser's speech synthesis.
- Dark mode via `prefers-color-scheme`.

## Step 8: Tests, packaging, docs

- `pytest` covers each layer: dictionary, normalization, alignment, scoring,
  CTC decoding and the HTTP API (with a fake recognizer so no model is downloaded).
- `pyproject.toml` with optional extras (`[wav2vec2]`, `[allosaurus]`, `[dev]`), so
  people install only what they need.
- GitHub Actions runs the tests on every push.

## Questions you should be ready to answer

1. *Why not use Whisper?* Whisper outputs words and is trained to produce fluent
   text, so it hides mispronunciations. We need phone-level output.
2. *How do you decide which sound was wrong when the lengths differ?* Weighted edit
   distance (Step 3). Explain the DP table and why the substitution cost uses
   articulatory features.
3. *What is CTC and why is there a blank?* Step 4.
4. *How do you avoid punishing accents?* Phonemic vs. phonetic differences, the
   accent groups (Step 2).
5. *What are the failure modes?* Recognizer errors (noise, short clips, model
   bias), a dictionary limited to American English, and greedy decoding hides
   uncertainty.
6. *How would you scale this to sentences?* Forced alignment (e.g. CTC
   segmentation) to find word boundaries, then run the same comparison per word.
7. *How would you measure accuracy?* Use a labelled corpus of non-native speech
   such as L2-ARCTIC or speechocean762, which mark mispronounced phones, and report
   precision and recall for detecting mispronunciations.
