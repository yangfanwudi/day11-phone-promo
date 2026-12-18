"""用生图模型出「手部剪影」，供 collage_hand.py 贴报纸纹理。

只负责取图，不做清理。Key 只从环境变量 IMG_API_KEY 读，不落盘、不打印。
用法：
    IMG_API_KEY=... python tools/gen_hand.py --pose press --n 2 --size 1024x1536
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output/d11-promo/gen"

BASE = os.environ.get("IMG_API_BASE", "https://keylinkclub.com/v1").rstrip("/")
MODEL = os.environ.get("IMG_MODEL", "gpt-image-2.6-sunburst")

BASE_PROMPT = (
    "solid black silhouette of a single right hand, palm facing the viewer, "
    "{fingers} pointing toward the upper left corner, the other fingers curled "
    "into a loose fist, thumb visible on the left side, bare wrist extending to "
    "the bottom right corner, five fingers, anatomically correct, hand fills most "
    "of the frame, flat pure black shape on a pure white background, no shading, "
    "no interior details, no cast shadow, no sleeve, no text, no objects, "
    "crisp vector-like edges, high contrast"
)

PROMPTS = {
    "press": BASE_PROMPT.format(fingers="index finger extended"),
    "drag": BASE_PROMPT.format(fingers="index and middle fingers extended together"),
}


def post_json(url: str, payload: dict, key: str, timeout=240):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


def fetch(url: str, key: str, timeout=120) -> bytes:
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def save_item(item: dict, dst: Path, key: str):
    if item.get("b64_json"):
        dst.write_bytes(base64.b64decode(item["b64_json"]))
        return "b64"
    if item.get("url"):
        dst.write_bytes(fetch(item["url"], key))
        return "url"
    raise RuntimeError("response item has neither b64_json nor url: " + repr(list(item)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pose", choices=sorted(PROMPTS), default="press")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--size", default="1024x1536")
    ap.add_argument("--tag", default="")
    ap.add_argument("--timeout", type=int, default=240)
    args = ap.parse_args()

    key = os.environ.get("IMG_API_KEY", "").strip()
    if not key:
        print("IMG_API_KEY missing", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)

    prompt = PROMPTS[args.pose]
    payload = {"model": MODEL, "prompt": prompt, "n": 1, "size": args.size}
    tag = args.tag or time.strftime("%m%d-%H%M%S")
    made = 0

    for i in range(args.n):
        dst = OUT / f"hand-raw-{tag}-{args.pose}-{i + 1:02d}.png"
        meta = {"model": MODEL, "pose": args.pose, "size": args.size,
                "prompt": prompt, "file": dst.name}
        try:
            status, data = post_json(BASE + "/images/generations", payload, key, args.timeout)
            items = data.get("data") or []
            if not items:
                raise RuntimeError("empty data: " + json.dumps(data, ensure_ascii=False)[:400])
            how = save_item(items[0], dst, key)
            meta.update({"http": status, "how": how, "bytes": dst.stat().st_size})
            print(f"[gen] {dst.name}  {dst.stat().st_size/1024:.0f} KB  ({how})")
            made += 1
        except urllib.error.HTTPError as e:
            body = e.read()[:800].decode("utf-8", "replace")
            print(f"[gen] HTTP {e.code}: {body}", file=sys.stderr)
            meta.update({"error": f"HTTP {e.code}", "body": body})
            if e.code in (400, 404):
                break
        except Exception as e:
            print(f"[gen] {type(e).__name__}: {str(e)[:400]}", file=sys.stderr)
            meta.update({"error": f"{type(e).__name__}: {str(e)[:400]}"})

        with (OUT / "manifest.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(meta, ensure_ascii=False) + "\n")

    print(f"[gen] {made} image(s) -> {OUT}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
