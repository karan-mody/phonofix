"""Loading and cleaning up a short recording of one word."""

from __future__ import annotations

import io

import numpy as np
import soundfile as sf

TARGET_SR = 16_000  # every speech model here was trained on 16 kHz audio


def load_audio(data: bytes) -> np.ndarray:
    """Decode WAV/FLAC/OGG bytes into mono float32 at 16 kHz."""
    samples, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
    samples = samples.mean(axis=1)  # stereo -> mono
    if sr != TARGET_SR:
        samples = resample(samples, sr, TARGET_SR)
    return samples


def resample(samples: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    """Linear-interpolation resampling.

    Good enough for speech recognition input (the browser already sends 16 kHz
    in the normal case). A production system would use a proper polyphase
    filter, e.g. ``scipy.signal.resample_poly``.
    """
    duration = len(samples) / src_sr
    n_out = int(round(duration * dst_sr))
    t_src = np.linspace(0, duration, num=len(samples), endpoint=False)
    t_dst = np.linspace(0, duration, num=n_out, endpoint=False)
    return np.interp(t_dst, t_src, samples).astype(np.float32)


def trim_silence(samples: np.ndarray, sr: int = TARGET_SR, frame_ms: int = 20,
                 threshold_db: float = -35.0, pad_ms: int = 150) -> np.ndarray:
    """Cut leading/trailing silence using frame energy.

    Long stretches of silence or room noise before the word make the model
    more likely to hallucinate extra sounds.
    """
    frame = int(sr * frame_ms / 1000)
    if len(samples) < frame:
        return samples
    n_frames = len(samples) // frame
    frames = samples[: n_frames * frame].reshape(n_frames, frame)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms / (rms.max() + 1e-12))
    voiced = np.where(db > threshold_db)[0]
    if len(voiced) == 0:
        return samples
    pad = int(sr * pad_ms / 1000)
    start = max(0, voiced[0] * frame - pad)
    end = min(len(samples), (voiced[-1] + 1) * frame + pad)
    return samples[start:end]


def normalize_volume(samples: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = np.abs(samples).max()
    return samples if m < 1e-6 else (samples / m * peak).astype(np.float32)


def pad_silence(samples: np.ndarray, sr: int = TARGET_SR, pad_ms: int = 250) -> np.ndarray:
    """Add clean silence on both ends.

    Recognizers look at a window of context around each frame; a sound right
    at the edge of the clip is often missed. A quarter second of digital
    silence fixed dropped first consonants in our tests.
    """
    z = np.zeros(int(sr * pad_ms / 1000), dtype=np.float32)
    return np.concatenate([z, samples, z])


def prepare(data: bytes) -> np.ndarray:
    """Bytes from the browser -> clean 16 kHz clip ready for the model."""
    return pad_silence(normalize_volume(trim_silence(load_audio(data))))
