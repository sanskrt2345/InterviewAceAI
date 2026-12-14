"""Turns voice and camera measurements from the browser into plain summaries.
They are observations only and never change the score."""


def percent(part: int, whole: int) -> int | None:
    return round(100 * part / whole) if whole else None


def voice_summary(v: dict) -> dict:
    wpm = round(v["spoken_words"] / v["duration_seconds"] * 60)
    notes = []
    if wpm < 100:
        notes.append("Your speaking pace was slow.")
    elif wpm > 170:
        notes.append("Your speaking pace was fast.")
    if v["long_pauses"] >= 3:
        notes.append("You paused for over 2 seconds several times.")
    return {**v, "words_per_minute": wpm, "observations": notes}


def vision_summary(v: dict) -> dict:
    return {
        **v,
        "face_visible_percent": percent(v["face_frames"], v["frames"]),
        "forward_percent": percent(v["forward_frames"], v["face_frames"]),
        "shoulders_aligned_percent": percent(v["aligned_frames"], v["shoulder_frames"]),
    }
