#!/usr/bin/env python3
"""Patient edge-tts prefetch: fill voice_build.py's --workdir cache with generous pacing.

The Bing speech endpoint currently rejects a large share of requests with NoAudioReceived;
retries after ~10 s succeed. voice_build.py's own backoff (3*attempt s) is too short, so this
script warms the cache first (same key = sha1(voice|rate|text)[:16], same file formats), then
voice_build.py runs entirely from cache. Usage:

  python3 prefetch_voice.py --transcript T --slides 1-5 --lang en --voice V --rate=-4% \
      [--repo R] --workdir .cache/voice [--gap 5] [--tries 15]
"""
import argparse, asyncio, hashlib, inspect, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lessonlib import parse_range, slide_sentences  # noqa: E402

TICKS = 10_000_000


async def synth(text, voice, rate, out, timeout):
    import edge_tts
    params = inspect.signature(edge_tts.Communicate.__init__).parameters
    kw = {"rate": rate}
    if "boundary" in params:
        kw["boundary"] = "WordBoundary"
    if "receive_timeout" in params:
        kw["receive_timeout"] = int(timeout)
    if "connect_timeout" in params:
        kw["connect_timeout"] = 15
    com = edge_tts.Communicate(text, voice, **kw)
    words, audio = [], bytearray()

    async def run():
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({"w": chunk["text"], "t": chunk["offset"] / TICKS, "d": chunk["duration"] / TICKS})

    await asyncio.wait_for(run(), timeout=timeout + 15)
    if not audio:
        raise RuntimeError("no audio received")
    if not words:
        raise RuntimeError("no word boundaries received")
    out.write_bytes(bytes(audio))
    return words


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--transcript", required=True, type=Path)
    ap.add_argument("--slides", required=True)
    ap.add_argument("--lang", required=True)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--rate", default="-4%")
    ap.add_argument("--repo", type=Path, default=None)
    ap.add_argument("--workdir", type=Path, default=Path(".cache/voice"))
    ap.add_argument("--gap", type=float, default=5.0, help="seconds between sentences")
    ap.add_argument("--tries", type=int, default=15)
    ap.add_argument("--timeout", type=float, default=40)
    a = ap.parse_args()

    first, last = parse_range(a.slides)
    sents = slide_sentences(a.transcript, first, last, a.repo)
    a.workdir.mkdir(parents=True, exist_ok=True)
    import json
    todo = 0
    for i, s in enumerate(sents, 1):
        key = hashlib.sha1(f"{a.voice}|{a.rate}|{s['text']}".encode()).hexdigest()[:16]
        mp3, meta = a.workdir / f"{key}.mp3", a.workdir / f"{key}.json"
        if mp3.is_file() and meta.is_file():
            print(f"[{i:2d}/{len(sents)}] cached   {s['text'][:56]}", flush=True)
            continue
        todo += 1
        ok = False
        for attempt in range(1, a.tries + 1):
            t0 = time.time()
            try:
                words = await synth(s["text"], a.voice, a.rate, mp3, a.timeout)
                meta.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
                print(f"[{i:2d}/{len(sents)}] {time.time()-t0:5.1f}s try{attempt} OK ({len(words)} words) {s['text'][:44]}", flush=True)
                ok = True
                break
            except Exception as exc:
                print(f"[{i:2d}/{len(sents)}] try{attempt} FAIL {type(exc).__name__} {s['text'][:44]}", flush=True)
                mp3.unlink(missing_ok=True)
                if attempt < a.tries:
                    await asyncio.sleep(min(5.0 * attempt, 25.0))
        if not ok:
            print(f"[{i:2d}/{len(sents)}] GAVE UP: {s['text']}", flush=True)
        await asyncio.sleep(a.gap)
    print(f"done: {todo} sentence(s) were missing", flush=True)

asyncio.run(main())
