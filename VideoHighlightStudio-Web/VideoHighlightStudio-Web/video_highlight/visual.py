from __future__ import annotations

def scene_events(video_path: str, threshold: float = 27.0) -> list[dict]:
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("Для визуального режима установите opencv-python-headless.") from exc
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Не удалось открыть видео: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    prev, frame_no, events = None, 0, []
    sample_every = max(1, int(fps / 2))
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if frame_no % sample_every == 0:
            small = cv2.resize(frame, (160, 90))
            hist = cv2.calcHist([small], [0, 1, 2], None, [8, 8, 8],
                                [0, 256, 0, 256, 0, 256])
            cv2.normalize(hist, hist)
            if prev is not None:
                diff = cv2.compareHist(prev, hist, cv2.HISTCMP_BHATTACHARYYA) * 100
                if diff >= threshold:
                    t = frame_no / fps
                    events.append({"start": max(0.0, t - 0.25), "end": t + 0.25,
                                   "trigger": "scene_change", "confidence": min(1.0, diff / 100)})
            prev = hist
        frame_no += 1
    cap.release()
    return events
