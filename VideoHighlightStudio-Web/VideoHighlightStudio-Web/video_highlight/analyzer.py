from __future__ import annotations
import tempfile
from pathlib import Path
from .audio import extract_audio, rms_events, classify_events
from .visual import scene_events
from .postprocess import merge_events

def analyze(video: str, triggers: list[str], sensitivity: float = 0.65,
            merge_gap: float = 1.0, min_duration: float = 0.25,
            min_confidence: float = 0.0, model_dir: str = "models/ast-audioset") -> list[dict]:
    if not Path(video).is_file():
        raise FileNotFoundError(video)
    events = []
    with tempfile.TemporaryDirectory(prefix="vhs_") as tmp:
        wav = str(Path(tmp) / "audio.wav")
        audio_needed = any(t in triggers for t in
                           ("volume", "audio", "scream", "laugh", "applause", "music", "squeal"))
        if audio_needed:
            extract_audio(video, wav)
        if "volume" in triggers or "audio" in triggers:
            events.extend(rms_events(wav, sensitivity=sensitivity, merge_gap=merge_gap))
        ml = [t for t in triggers if t in {"scream", "laugh", "applause", "music", "squeal"}]
        if ml:
            ml_events = classify_events(wav, model_dir=model_dir, sensitivity=sensitivity)
            events.extend(e for e in ml_events if e["trigger"] in ml)
        if "scene" in triggers:
            events.extend(scene_events(video))
    return merge_events(events, merge_gap=merge_gap, min_duration=min_duration,
                        min_confidence=min_confidence)
