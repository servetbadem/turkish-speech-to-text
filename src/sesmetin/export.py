import json


def stamp(seconds, fmt):
    mins, ms = divmod(round(seconds * 1000), 60000)
    hours, minutes = divmod(mins, 60)
    sep = "," if fmt == "srt" else "."
    return f"{hours:02}:{minutes:02}:{ms // 1000:02}{sep}{ms % 1000:03}"


def render(data, fmt):
    if fmt == "json":
        return json.dumps(data, ensure_ascii=False, indent=2)
    if fmt == "txt":
        return data["text"]
    if fmt not in ("srt", "vtt"):
        raise ValueError(fmt)
    lines = ["WEBVTT", ""] if fmt == "vtt" else []
    for i, s in enumerate(data["segments"], 1):
        if fmt == "srt":
            lines.append(str(i))
        lines.extend(
            [
                stamp(s["start"], fmt)
                + " --> "
                + stamp(max(s["end"], s["start"] + 0.001), fmt),
                " ".join(s["text"].split()),
                "",
            ]
        )
    return "\n".join(lines) + "\n"
