"""Download offline Piper voices at image build time (ARCHITECTURE section 3, TTS chain).

Usage: python fetch_piper_voices.py <target_dir> <voice> [<voice> ...]
Example voice: ta_IN-google-medium  ->  ta/ta_IN/google/medium/ta_IN-google-medium.onnx(.json)

Files come from the public, ungated https://huggingface.co/rhasspy/piper-voices repo.
Best effort: a failed voice is skipped (and its partial files removed); the Dockerfile
also wraps this script in `|| true`, so a network problem never fails the build.
Standard library only, so it runs in a bare python:3.12-slim stage.
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

BASE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
TIMEOUT_S = 60
CHUNK = 1 << 20


def voice_urls(voice: str) -> list[str]:
    """Return the .onnx and .onnx.json URLs for a voice name like `ta_IN-google-medium`."""
    locale, speaker, quality = voice.split("-", 2)
    family = locale.split("_", 1)[0]
    stem = f"{BASE_URL}/{family}/{locale}/{speaker}/{quality}/{voice}"
    return [f"{stem}.onnx", f"{stem}.onnx.json"]


def download(url: str, dest: Path) -> int:
    part = dest.with_name(dest.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "opd-setu-build/1.0"})
    size = 0
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response, part.open("wb") as out:
        while True:
            block = response.read(CHUNK)
            if not block:
                break
            out.write(block)
            size += len(block)
    if size == 0:
        part.unlink(missing_ok=True)
        raise OSError(f"empty download: {url}")
    part.replace(dest)
    return size


def fetch_voice(voice: str, target: Path) -> bool:
    written: list[Path] = []
    try:
        for url in voice_urls(voice):
            dest = target / url.rsplit("/", 1)[1]
            size = download(url, dest)
            written.append(dest)
            print(f"[piper] {dest.name}: {size / 1e6:.1f} MB", flush=True)
        return True
    except Exception as exc:  # noqa: BLE001 - best effort, never fail the build
        print(f"[piper] skipping {voice}: {exc}", flush=True)
        for path in written:
            path.unlink(missing_ok=True)
        for leftover in target.glob(f"{voice}*.part"):
            leftover.unlink(missing_ok=True)
        return False


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: fetch_piper_voices.py <target_dir> <voice> [<voice> ...]")
        return 0
    target = Path(argv[1])
    target.mkdir(parents=True, exist_ok=True)
    voices = [v for v in argv[2:] if v.strip()]
    if not voices:
        print("[piper] no voices requested; skipping")
        return 0
    ok = [v for v in voices if fetch_voice(v, target)]
    print(f"[piper] fetched {len(ok)}/{len(voices)} voices into {target}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
