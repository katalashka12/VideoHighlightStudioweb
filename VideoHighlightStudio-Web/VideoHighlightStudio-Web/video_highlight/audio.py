from __future__ import annotations
import subprocess, logging
from pathlib import Path
import numpy as np
import soundfile as sf
from .utils import find_binary

log = logging.getLogger(__name__)

def extract_audio(video: str, wav_path: str, sample_rate: int = 16000) -> None:
    subprocess.run([find_binary("ffmpeg"), "-y", "-i", video, "-vn", "-ac", "1",
                    "-ar", str(sample_rate), "-f", "wav", wav_path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def rms_events(wav_path: str, sensitivity: float = 0.65,
               window_sec: float = 0.5, merge_gap: float = 0.8) -> list[dict]:
    audio, sr = sf.read(wav_path, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if len(audio) == 0:
        return []
    hop = max(1, int(sr * window_sec))
    values, times = [], []
    for start in range(0, len(audio), hop):
        chunk = audio[start:start + hop]
        values.append(float(np.sqrt(np.mean(chunk * chunk) + 1e-12)))
        times.append(start / sr)
    vals = np.asarray(values)
    floor, peak = float(np.percentile(vals, 50)), float(np.percentile(vals, 98))
    threshold = floor + (peak - floor) * max(0.1, min(0.99, sensitivity))
    indexes = np.flatnonzero(vals >= max(threshold, 0.012))
    if not len(indexes):
        return []
    groups = [[int(indexes[0])]]
    for idx in indexes[1:]:
        if times[int(idx)] - times[groups[-1][-1]] <= merge_gap + window_sec:
            groups[-1].append(int(idx))
        else:
            groups.append([int(idx)])
    events = []
    for group in groups:
        conf = float(np.clip((np.max(vals[group]) - floor) / (peak - floor + 1e-9), 0, 1))
        events.append({"start": times[group[0]], "end": times[group[-1]] + window_sec,
                       "trigger": "volume_spike", "confidence": conf})
    return events

def classify_events(wav_path: str, model_dir: str, sensitivity: float = 0.5) -> list[dict]:
    try:
        import torch
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError("Для ML-режима установите requirements-exe-ml.txt.") from exc
    if not Path(model_dir).exists() or not any(Path(model_dir).iterdir()):
        raise RuntimeError(f"Веса модели не найдены: {model_dir}")
    device = 0 if torch.cuda.is_available() else -1
    classifier = pipeline("audio-classification", model=model_dir, device=device)
    audio, sr = sf.read(wav_path, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    labels = {"screaming": "scream", "laughter": "laugh", "clapping": "applause",
              "cheering": "cheering", "music": "music", "squeal": "squeal"}
    window = 5 * sr
    events = []
    for start in range(0, len(audio), window):
        chunk = audio[start:start + window]
        if len(chunk) < int(sr * 0.5):
            continue
        for item in classifier({"raw": chunk, "sampling_rate": sr}, top_k=8):
            label, score = str(item.get("label", "")).lower(), float(item.get("score", 0))
            matched = next((v for k, v in labels.items() if k in label), None)
            if matched and score >= sensitivity:
                events.append({"start": start / sr, "end": (start + len(chunk)) / sr,
                               "trigger": matched, "confidence": score})
                break
    return events
