from __future__ import annotations

def merge_events(events: list[dict], merge_gap: float = 1.0,
                 min_duration: float = 0.25, min_confidence: float = 0.0) -> list[dict]:
    valid = []
    for e in events:
        start, end = float(e["start"]), float(e["end"])
        confidence = float(e.get("confidence", 0))
        if end > start and end - start >= min_duration and confidence >= min_confidence:
            valid.append({"start": start, "end": end, "trigger": str(e["trigger"]),
                          "confidence": confidence})
    valid.sort(key=lambda x: (x["trigger"], x["start"]))
    merged = []
    for event in valid:
        if merged and merged[-1]["trigger"] == event["trigger"] and event["start"] <= merged[-1]["end"] + merge_gap:
            merged[-1]["end"] = max(merged[-1]["end"], event["end"])
            merged[-1]["confidence"] = max(merged[-1]["confidence"], event["confidence"])
        else:
            merged.append(event.copy())
    merged.sort(key=lambda x: (x["start"], -x["confidence"]))
    result = []
    for event in merged:
        overlaps = [i for i, old in enumerate(result)
                    if event["start"] < old["end"] and event["end"] > old["start"]]
        if not overlaps:
            result.append(event)
        else:
            best = max(overlaps, key=lambda i: result[i]["confidence"])
            if event["confidence"] > result[best]["confidence"]:
                result[best] = event
    return sorted(result, key=lambda x: x["start"])
