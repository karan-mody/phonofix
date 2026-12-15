import io
import os

import numpy as np
import pytest
import soundfile as sf

os.environ["PHONOFIX_LAZY"] = "1"  # don't load a real model at startup

from fastapi.testclient import TestClient  # noqa: E402

from phonofix import app as app_module  # noqa: E402


class FakeRecognizer:
    name = "fake"

    def __init__(self, phones):
        self.phones = phones

    def recognize(self, samples):
        return self.phones


def wav_bytes(seconds=0.6, sr=16000):
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    buf = io.BytesIO()
    sf.write(buf, 0.3 * np.sin(2 * np.pi * 220 * t), sr, format="WAV")
    return buf.getvalue()


@pytest.fixture
def client(monkeypatch):
    def use(phones):
        monkeypatch.setattr(app_module, "get_recognizer", lambda: FakeRecognizer(phones))
    with TestClient(app_module.app) as c:
        c.use = use
        yield c


def test_word_lookup(client):
    r = client.get("/api/word/think")
    assert r.status_code == 200 and r.json()["pronunciations"] == ["/θɪŋk/"]
    assert client.get("/api/word/qwzxv").status_code == 404


def test_analyze(client):
    client.use(["t", "ɪ", "ŋ", "k"])
    r = client.post("/api/analyze", data={"word": "think"},
                    files={"audio": ("a.wav", wav_bytes(), "audio/wav")})
    body = r.json()
    assert r.status_code == 200
    assert body["score"] == 75
    assert body["alignment"][0]["status"] == "substitution"
    assert body["backend"] == "fake"


def test_resamples_other_rates(client):
    client.use(["θ", "ɪ", "ŋ", "k"])
    r = client.post("/api/analyze", data={"word": "think"},
                    files={"audio": ("a.wav", wav_bytes(sr=44100), "audio/wav")})
    assert r.status_code == 200 and r.json()["score"] == 100


def test_rejects_bad_input(client):
    client.use(["a"])
    files = {"audio": ("a.wav", wav_bytes(), "audio/wav")}
    assert client.post("/api/analyze", data={"word": "two words"}, files=files).status_code == 400
    assert client.post("/api/analyze", data={"word": "think"},
                       files={"audio": ("a.wav", b"not audio", "audio/wav")}).status_code == 400


def test_serves_ui(client):
    assert "PhonoFix" in client.get("/").text
