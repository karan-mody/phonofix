"""FastAPI server: a JSON API plus the static web UI.

Run with:  uvicorn phonofix.app:app --reload
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles

from . import dictionary
from .audio import prepare
from .coach import UnknownWordError, analyze
from .recognizer import get_recognizer

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # a few seconds of 16 kHz WAV is ~100 KB


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Loading the model takes seconds; do it once at startup, not on the
    # first request. Set PHONOFIX_LAZY=1 to skip (used by the tests).
    if not os.environ.get("PHONOFIX_LAZY"):
        get_recognizer()
    yield


app = FastAPI(title="PhonoFix", description="Accent-friendly pronunciation coach", lifespan=lifespan)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "backend": os.environ.get("PHONOFIX_BACKEND", "wav2vec2")}


@app.get("/api/word/{word}")
def word_info(word: str) -> dict:
    prons = dictionary.lookup(word)
    if not prons:
        raise HTTPException(404, f"“{word}” isn't in the dictionary. Try another word.")
    return {"word": word.lower(), "pronunciations": [dictionary.format_ipa(p) for p in prons]}


@app.post("/api/analyze")
async def analyze_recording(word: str = Form(...), audio: UploadFile = File(...)) -> dict:
    word = word.strip()
    if not word or " " in word:
        raise HTTPException(400, "Send exactly one word.")
    if not dictionary.lookup(word):
        raise HTTPException(404, f"“{word}” isn't in the dictionary. Try another word.")

    data = await audio.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Recording too long. Say just one word.")
    try:
        samples = prepare(data)
    except Exception:
        raise HTTPException(400, "Couldn't read that audio. Send a WAV file.")
    if len(samples) < 1600:
        raise HTTPException(400, "Recording is too short.")

    # Model inference is CPU-bound; run it off the event loop so the server
    # stays responsive while it works.
    recognizer = get_recognizer()
    phones = await run_in_threadpool(recognizer.recognize, samples)
    if not phones:
        raise HTTPException(422, "I couldn't hear any speech. Try again a bit closer to the mic.")
    try:
        result = analyze(word, phones)
    except UnknownWordError:
        raise HTTPException(404, f"“{word}” isn't in the dictionary.")
    out = result.to_dict()
    out["backend"] = recognizer.name
    return out


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
