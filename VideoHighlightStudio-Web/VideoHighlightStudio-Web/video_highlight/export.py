from __future__ import annotations
import csv, json, subprocess
from pathlib import Path
from .utils import find_binary

def write_results(events: list[dict], output: str, fmt: str = "json") -> None:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fmt.lower() == "csv" or path.suffix.lower() == ".csv":
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["start", "end", "trigger", "confidence"])
            writer.writeheader()
            writer.writerows(events)
    else:
        path.write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding="utf-8")

def export_clips(video: str, events: list[dict], output_dir: str,
                 before: float = 2.0, after: float = 3.0, reencode: bool = False) -> list[str]:
    ffmpeg, out, outputs = find_binary("ffmpeg"), Path(output_dir), []
    out.mkdir(parents=True, exist_ok=True)
    for i, event in enumerate(events, 1):
        start = max(0.0, event["start"] - before)
        duration = max(0.1, event["end"] + after - start)
        target = out / f"clip_{i:03d}_{event['trigger']}.mp4"
        cmd = [ffmpeg, "-y", "-ss", f"{start:.3f}", "-i", video, "-t", f"{duration:.3f}"]
        cmd += (["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac"]
                if reencode else ["-c", "copy"])
        subprocess.run(cmd + [str(target)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        outputs.append(str(target))
    return outputs
