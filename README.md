# PhonoFix: an accent-friendly pronunciation coach

Say one English word into your mic. PhonoFix listens at the level of individual
**sounds** (phonemes), compares them with the dictionary pronunciation, and shows
exactly which sound was off, what your mouth did differently, and how to fix it.

It is *accent-friendly*: differences that don't change the word (a rolled r, the
American "butter" flap, dropping the final r like British speakers) are shown as
accent variants, not mistakes. Only differences that change the word, like
*ship* vs. *sheep*, count against you.

<!-- Add a screenshot or GIF of yourself using it: docs/demo.gif -->

```
Expected  /θɪŋk/        You said  [tɪŋk]        Score 75/100

 θ   ɪ   ŋ   k
 t
 ▲ Expected /θ/ (as in “think”), but it sounded like /t/ (as in “top”).
   • It's made with your tongue between your teeth, not your tongue tip on the gum ridge.
   • It's a fricative, but you made a stop.
   Try: Put the tip of your tongue lightly between your teeth and blow air out.
```

## How it works

```
 mic ──► browser: record, resample to 16 kHz mono, encode WAV
            │
            ▼  POST /api/analyze
 ┌──────────────────────────── FastAPI server ────────────────────────────┐
 │ 1. audio cleanup      trim silence, normalize volume, pad              │
 │ 2. speech → phonemes  wav2vec2 (CTC, IPA output)        [t ɪ ŋ k]      │
 │ 3. dictionary         CMUdict ARPAbet → IPA             /θ ɪ ŋ k/      │
 │ 4. normalize          strip diacritics, merge diphthongs / affricates  │
 │ 5. align              feature-weighted edit distance   θ→t ✗ ɪ ✓ ŋ ✓ k ✓│
 │ 6. explain            voicing / place / manner diff + coaching tip     │
 └────────────────────────────────────────────────────────────────────────┘
            │  JSON
            ▼
 browser: colour-coded sound chips, score, feedback cards
```

A longer walkthrough of each step, with the reasoning behind it, is in
[docs/how-it-works.md](docs/how-it-works.md).

## Quick start

You need **Python 3.10+** and a browser with a microphone (Chrome, Edge, Firefox or Safari).

```bash
git clone https://github.com/thekaranmody/phonofix.git
cd phonofix
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[wav2vec2]"
uvicorn phonofix.app:app
```

Open <http://localhost:8000>, type a word, hold the button, and say it.

The first start downloads the wav2vec2 model from Hugging Face (about 1.2 GB,
cached in `~/.cache/huggingface`), so it takes a few minutes once. After that the
server starts in a few seconds and each word takes around a second to analyse on a
laptop CPU. No GPU is needed.

### Lighter option

If the download is too big or your machine is slow, use the Allosaurus backend
(about 50 MB, less accurate):

```bash
pip install -e ".[allosaurus]"
PHONOFIX_BACKEND=allosaurus uvicorn phonofix.app:app
# Windows PowerShell: $env:PHONOFIX_BACKEND="allosaurus"; uvicorn phonofix.app:app
```

### Command line

```bash
phonofix think recording.wav
phonofix very recording.wav --backend allosaurus
```

### Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `PHONOFIX_BACKEND` | `wav2vec2` | `wav2vec2` or `allosaurus` |
| `PHONOFIX_MODEL` | `facebook/wav2vec2-lv-60-espeak-cv-ft` | any wav2vec2 CTC phoneme model on Hugging Face |

## API

Interactive docs are at <http://localhost:8000/docs> while the server runs.

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/word/{word}` | Dictionary pronunciations in IPA |
| `POST` | `/api/analyze` | Form fields `word` and `audio` (WAV). Returns the alignment, score and feedback |
| `GET` | `/api/health` | Which recognizer is active |

## Tests

```bash
pip install -e ".[dev]"
pytest
```

The tests swap in a fake recognizer, so they run in about a second and never
download a model. GitHub Actions runs them on every push.

## Design decisions

- **Phonemes, not words.** A normal speech-to-text model would autocorrect a
  mispronounced word into the nearest real word and hide the mistake. A phoneme
  recognizer reports the sounds you actually made.
- **Phonemic vs. phonetic differences.** Only sound changes that can change a word
  are flagged. Allophones and regional variants are grouped in
  [`ipa.py`](phonofix/ipa.py) and shown in blue as "accent variant".
- **Alignment weighted by articulatory features.** Edit distance decides which heard
  sound corresponds to which expected sound. Substitution cost comes from
  phonological features ([PanPhon](https://github.com/dmort27/panphon)), so θ→t is a
  cheap, likely confusion and θ→m an expensive one.
- **Best match across dictionary variants.** Words like *either* have several
  correct pronunciations. You are graded against the one you were closest to.
- **Audio converted in the browser.** The browser decodes whatever it recorded
  and sends 16 kHz WAV, so the server doesn't need ffmpeg.
- **Pluggable recognizer.** Both backends implement one method,
  `recognize(samples) -> list[str]`, so a new model is a small class.
- **No front-end framework.** One HTML file, one CSS file and one JS file. Nothing
  to build, easy to read.

## Limitations and next steps

- Expected pronunciations are General American (CMUdict). Other reference accents
  would need another dictionary.
- One word at a time. Sentences would need forced alignment to split the audio by word.
- Greedy CTC decoding gives one best guess per sound. Using the model's
  probabilities (a "goodness of pronunciation" score) would show *how confident* it
  is that a sound was wrong.
- The recognizer has its own biases and makes mistakes, especially with noisy rooms
  or very short recordings.
- Ideas: practice history per sound, minimal-pair drills (ship/sheep), stress
  detection, deployment to a free host such as Hugging Face Spaces.

## Project structure

```
phonofix/
  dictionary.py   CMUdict lookup, ARPAbet → IPA, stress marks
  ipa.py          normalization into comparable units, accent-variant groups
  align.py        feature-weighted edit-distance alignment
  audio.py        decode, resample, trim, pad
  recognizer.py   wav2vec2 and Allosaurus backends, CTC decoding
  feedback.py     articulatory explanations and coaching tips
  coach.py        ties the pipeline together and scores it
  app.py          FastAPI server
  cli.py          command-line interface
  static/         web UI (HTML/CSS/JS)
tests/            pytest suite (no model download needed)
docs/             walkthrough of the design
```

## License

MIT
