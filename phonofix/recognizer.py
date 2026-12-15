"""Speech -> phonemes.

Unlike normal speech recognition (audio -> words), we want audio -> *sounds*.
If we transcribed to words, a model would "autocorrect" your pronunciation
into the nearest real word and we would never see the mistake.

Two interchangeable backends share one tiny interface (``recognize``):

* ``wav2vec2`` (default): Meta's wav2vec 2.0, fine-tuned to output IPA phones
  (espeak symbol set). Most accurate; ~1.2 GB download from Hugging Face.
* ``allosaurus``: a smaller universal phone recognizer (~50 MB). Less
  accurate, but quick to install and handy on slow machines.
"""

from __future__ import annotations

import os
import tempfile
from functools import lru_cache
from typing import Protocol

import numpy as np

from .audio import TARGET_SR

DEFAULT_WAV2VEC2_MODEL = "facebook/wav2vec2-lv-60-espeak-cv-ft"


class Recognizer(Protocol):
    name: str

    def recognize(self, samples: np.ndarray) -> list[str]:
        """16 kHz mono float32 audio -> list of IPA phones."""
        ...


def ctc_greedy_decode(logits: np.ndarray, id_to_token: dict[int, str], blank_id: int) -> list[str]:
    """Turn per-frame predictions into a phone sequence.

    wav2vec2 predicts one symbol every 20 ms, so a 0.5 s word gives 25
    predictions like ``_ _ θ θ _ ɪ ɪ ɪ ŋ _ k _`` (``_`` = "blank", nothing new).
    CTC decoding = take the best symbol per frame, merge repeats, drop blanks
    -> ``θ ɪ ŋ k``. The blank lets the model output a genuinely doubled sound
    (``k _ k``) without it being merged.
    """
    best = logits.argmax(axis=-1)
    phones, prev = [], None
    for idx in best:
        idx = int(idx)
        if idx != prev and idx != blank_id:
            tok = id_to_token.get(idx, "")
            if tok and not tok.startswith("<") and tok not in {"|", " "}:
                phones.append(tok)
        prev = idx
    return phones


class Wav2Vec2Recognizer:
    name = "wav2vec2"

    def __init__(self, model_id: str = DEFAULT_WAV2VEC2_MODEL, model=None, vocab: dict[str, int] | None = None):
        import torch  # noqa: F401  (imported lazily so the allosaurus path doesn't need it loaded)
        from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForCTC

        self.model_id = model_id
        self.model = model or Wav2Vec2ForCTC.from_pretrained(model_id)
        self.model.eval()
        self.feature_extractor = Wav2Vec2FeatureExtractor(
            feature_size=1, sampling_rate=TARGET_SR, padding_value=0.0,
            do_normalize=True, return_attention_mask=False,
        )
        if vocab is None:
            # Read vocab.json directly instead of loading the phoneme tokenizer,
            # which would pull in `phonemizer` + espeak just to *encode* text,
            # something we never do.
            import json
            from huggingface_hub import hf_hub_download

            with open(hf_hub_download(model_id, "vocab.json"), encoding="utf-8") as f:
                vocab = json.load(f)
        self.id_to_token = {i: t for t, i in vocab.items()}
        self.blank_id = vocab.get("<pad>", self.model.config.pad_token_id)

    def recognize(self, samples: np.ndarray) -> list[str]:
        import torch

        inputs = self.feature_extractor(samples, sampling_rate=TARGET_SR, return_tensors="pt")
        with torch.inference_mode():
            logits = self.model(inputs.input_values).logits[0].numpy()
        return ctc_greedy_decode(logits, self.id_to_token, self.blank_id)


class AllosaurusRecognizer:
    name = "allosaurus"

    def __init__(self, lang: str = "eng"):
        from allosaurus.app import read_recognizer

        self.lang = lang  # restricts output to the English phone inventory
        self.model = read_recognizer()

    def recognize(self, samples: np.ndarray) -> list[str]:
        import soundfile as sf

        # Allosaurus only accepts a file path.
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            sf.write(path, samples, TARGET_SR, subtype="PCM_16")
            return self.model.recognize(path, lang_id=self.lang).split()
        finally:
            os.remove(path)


@lru_cache(maxsize=2)
def get_recognizer(backend: str | None = None) -> Recognizer:
    """Load (once) the backend picked by argument or $PHONOFIX_BACKEND."""
    backend = (backend or os.environ.get("PHONOFIX_BACKEND", "wav2vec2")).lower()
    if backend == "wav2vec2":
        return Wav2Vec2Recognizer(os.environ.get("PHONOFIX_MODEL", DEFAULT_WAV2VEC2_MODEL))
    if backend == "allosaurus":
        return AllosaurusRecognizer()
    raise ValueError(f"Unknown backend {backend!r}; use 'wav2vec2' or 'allosaurus'")
