"""Transcribe one audio file with a local Whisper backend.

Runs inside the managed Python environment (not the system Python), because that is
where the Whisper packages live. Called by fetch.py:

    <venv python> whisper_run.py <audio> <out.json> --backend mlx|faster --model NAME [--language en]

Writes {"backend", "model", "language", "segments": [{"start", "end", "text"}]}.
"""
import argparse
import json
import sys


def faster(audio, model_name, language):
    from faster_whisper import WhisperModel

    try:
        model = WhisperModel(model_name, device="auto", compute_type="auto")
    except Exception:
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio, language=language or None, vad_filter=True,
                                      condition_on_previous_text=False)
    out = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segments]
    return out, info.language


def mlx(audio, model_name, language):
    import mlx_whisper

    kwargs = {"path_or_hf_repo": model_name, "verbose": None, "condition_on_previous_text": False}
    if language:
        kwargs["language"] = language
    result = mlx_whisper.transcribe(audio, **kwargs)
    out = [{"start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip()}
           for s in result.get("segments", [])]
    return out, result.get("language")


def drop_loops(segments):
    """Whisper can repeat a line over music or silence. Drop a segment that says exactly
    what one of the three before it said."""
    out = []
    for seg in segments:
        key = "".join(ch for ch in seg["text"].lower() if ch.isalnum())
        recent = ["".join(ch for ch in s["text"].lower() if ch.isalnum()) for s in out[-3:]]
        if len(key) > 12 and key in recent:
            continue
        out.append(seg)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("out")
    ap.add_argument("--backend", choices=["mlx", "faster"], required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--language", default="")
    args = ap.parse_args()
    segments, language = (mlx if args.backend == "mlx" else faster)(args.audio, args.model, args.language)
    segments = drop_loops([s for s in segments if s["text"]])
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump({"backend": args.backend, "model": args.model, "language": language, "segments": segments}, fh)
    print(f"transcribed {len(segments)} segments", file=sys.stderr)


if __name__ == "__main__":
    main()
