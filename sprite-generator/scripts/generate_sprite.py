#!/usr/bin/env python3
"""
generate_sprite.py — call the free.ai pixel-art API and post-process the
result into a clean, engine-ready pixel-art PNG.

The free.ai web UI pixelates images client-side (JS canvas). The raw API
response is a normal anti-aliased diffusion image, so this script does that
pixelation step locally with Pillow: downscale to the target sprite
resolution, quantize the palette, and (optionally) strip the background.

It also tracks a local, best-effort daily token budget (the free tier is
30,000 tokens/day) so repeated runs don't silently blow through the quota,
and skips re-generating files that already exist so a crashed/interrupted
batch can be safely re-run without spending tokens twice.

Usage:
    python generate_sprite.py --prompt "armored slime with a crown" \
        --era snes --resolution 32 --palette 16 --transparent \
        --output ./Assets/Sprites --name slime_boss

    # Preview the built prompt and estimated token cost without spending
    # any quota:
    python generate_sprite.py --prompt "..." --output ./sprites --name x --dry-run

Requires: pip install requests pillow
Optional (better background removal): pip install rembg
"""

import argparse
import base64
import io
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

import requests
from PIL import Image

API_URL = "https://api.free.ai/v1/image/generate/"

ERA_CHOICES = [
    "nes", "gameboy", "snes", "genesis", "arcade", "isometric", "indie", "minecraft"
]
RESOLUTION_CHOICES = [16, 32, 64, 128]
PALETTE_CHOICES = [0, 4, 8, 16, 32]  # 0 = unlimited

# Approximate tokens spent per generation, by model. These are estimates
# (free.ai doesn't publish an authoritative price list) used only for the
# local soft-budget check below; the real counter is whatever free.ai
# reports back, and the actual token usage from the API response (when
# present) is what gets recorded to the usage file — these defaults are
# just the fallback when the response doesn't include a usage field.
MODEL_TOKEN_ESTIMATES = {
    "sdxl": 1000,
    "flux-schnell": 1000,
    "flux-dev": 4000,
    "seedream-4": 4000,
}
DEFAULT_DAILY_BUDGET = 30000
USAGE_FILE = Path.home() / ".sprite_generator_usage.json"


def parse_args():
    p = argparse.ArgumentParser(description="Generate a pixel-art sprite via free.ai")
    p.add_argument("--prompt", required=True, help="Visual description of the sprite")
    p.add_argument("--era", choices=ERA_CHOICES, default="snes", help="Style preset")
    p.add_argument("--resolution", type=int, choices=RESOLUTION_CHOICES, default=32,
                   help="Native sprite resolution in px (square)")
    p.add_argument("--palette", type=int, choices=PALETTE_CHOICES, default=16,
                   help="Max colors in final palette (0 = unlimited/no quantization)")
    p.add_argument("--transparent", action="store_true", default=True,
                   help="Strip background to transparency (default on)")
    p.add_argument("--no-transparent", dest="transparent", action="store_false")
    p.add_argument("--bg-tolerance", type=int, default=24,
                   help="Color-distance tolerance (0-441) for the naive background-strip "
                        "fallback used when rembg isn't installed. Higher = strips more.")
    p.add_argument("--model", default="sdxl",
                   help="free.ai model id. sdxl is the cheapest/default; flux-schnell is "
                        "similar cost; flux-dev/seedream-4 are premium and burn quota much "
                        "faster — only use those if the user has paid tokens and asks for it")
    p.add_argument("--variations", type=int, default=1, help="How many sprites to generate")
    p.add_argument("--output", required=True, help="Output folder for the sprite PNGs")
    p.add_argument("--name", required=True, help="Base filename (no extension)")
    p.add_argument("--overwrite", action="store_true",
                   help="Regenerate variations even if their output file already exists. "
                        "Default is to skip existing files so re-running a partially-failed "
                        "batch doesn't spend tokens on variations already produced.")
    p.add_argument("--preview-scale", type=int, default=8,
                   help="Upscale factor for the *_preview.png (nearest-neighbor)")
    p.add_argument("--budget", type=int, default=DEFAULT_DAILY_BUDGET,
                   help="Local soft daily token budget to warn/guard against (default: "
                        "30000, matching the free.ai free tier). Tracked in "
                        f"{USAGE_FILE}, reset daily. Best-effort only — the real limit is "
                        "enforced by free.ai's servers.")
    p.add_argument("--force", action="store_true",
                   help="Proceed even if the local usage tracker thinks this run would "
                        "exceed --budget")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the built prompt, estimated token cost, and remaining local "
                        "budget, then exit without calling the API or writing any files")
    p.add_argument("--max-retries", type=int, default=2,
                   help="Retries on transient errors (HTTP 429/5xx) with backoff before "
                        "giving up on a variation")
    p.add_argument("--debug", action="store_true", help="Print raw API response")
    return p.parse_args()


def build_prompt(user_prompt: str, era: str) -> str:
    era_suffix = {
        "nes": "NES 8-bit pixel art style, blocky, high contrast",
        "gameboy": "Game Boy 4-shade monochrome-green pixel art style",
        "snes": "SNES 16-bit pixel art style, clean shading",
        "genesis": "Sega Genesis 16-bit pixel art style, punchy contrast",
        "arcade": "arcade pixel art style, bold saturated colors",
        "isometric": "isometric pixel art style",
        "indie": "modern indie pixel art style, soft shading",
        "minecraft": "Minecraft-style blocky voxel pixel art",
    }[era]
    return f"{user_prompt}, {era_suffix}, game sprite, centered, single subject"


def load_usage() -> dict:
    today = date.today().isoformat()
    if USAGE_FILE.exists():
        try:
            data = json.loads(USAGE_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            data = {}
    else:
        data = {}
    if data.get("date") != today:
        data = {"date": today, "tokens_used": 0, "generations": 0}
    return data


def save_usage(usage: dict) -> None:
    try:
        USAGE_FILE.write_text(json.dumps(usage))
    except OSError:
        pass  # local tracking is best-effort; don't fail the run over it


def record_usage(usage: dict, tokens: int) -> dict:
    usage["tokens_used"] = usage.get("tokens_used", 0) + tokens
    usage["generations"] = usage.get("generations", 0) + 1
    save_usage(usage)
    return usage


def call_api(prompt: str, model: str, era: str, api_key: str, debug: bool,
             max_retries: int) -> tuple:
    """Returns (image_bytes, tokens_used_or_None)."""
    attempt = 0
    while True:
        try:
            resp = requests.post(
                API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "prompt": prompt,
                    "model": model,
                    "tool": "image-pixel-art",
                    "aspect_ratio": "1:1",
                    "style_preset": era,
                },
                timeout=60,
            )
        except requests.exceptions.RequestException as e:
            if attempt < max_retries:
                attempt += 1
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"Network error calling free.ai after {attempt} retries: {e}")

        if resp.status_code == 401:
            raise RuntimeError(
                "free.ai rejected the request (401 Unauthorized). Check that "
                "FREEAI_API_KEY is set to a valid key from "
                "https://free.ai/account/?tab=api"
            )
        if resp.status_code == 429:
            if attempt < max_retries:
                attempt += 1
                wait = 2 ** attempt
                print(f"  Rate limited (429), retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            raise RuntimeError(
                "free.ai rate-limited this request (429) and retries were exhausted. "
                "You may have hit the daily free-tier quota (30,000 tokens/day) — "
                "wait for it to reset or check https://free.ai/account/?tab=api"
            )
        if resp.status_code >= 500:
            if attempt < max_retries:
                attempt += 1
                wait = 2 ** attempt
                print(f"  Server error ({resp.status_code}), retrying in {wait}s...",
                      file=sys.stderr)
                time.sleep(wait)
                continue
            raise RuntimeError(f"free.ai returned {resp.status_code} after retries")

        resp.raise_for_status()
        data = resp.json()
        if debug:
            print("Raw API response keys:", list(data.keys()), file=sys.stderr)

        tokens_used = None
        usage_field = data.get("usage")
        if isinstance(usage_field, dict):
            tokens_used = usage_field.get("total_tokens") or usage_field.get("tokens")

        return _extract_image(data), tokens_used


def _extract_image(data: dict) -> bytes:
    """free.ai's exact response schema isn't publicly documented — this
    defensively handles the common shapes. Adjust here if the API changes."""
    # Common shape 1: top-level url
    for key in ("url", "image_url"):
        if key in data:
            r = requests.get(data[key], timeout=60)
            r.raise_for_status()
            return r.content
    # Common shape 2: base64 payload
    for key in ("b64_json", "image_base64", "data"):
        if key in data:
            val = data[key]
            if isinstance(val, list) and val:
                val = val[0].get("b64_json") or val[0].get("url")
                if isinstance(val, str) and val.startswith("http"):
                    r = requests.get(val, timeout=60)
                    r.raise_for_status()
                    return r.content
            if isinstance(val, str):
                return base64.b64decode(val)
    raise RuntimeError(
        f"Couldn't find image data in API response. Keys were: {list(data.keys())}. "
        "Re-run with --debug and inspect the raw response, then update _extract_image()."
    )


def pixelate(raw_bytes: bytes, resolution: int, palette: int, transparent: bool,
             bg_tolerance: int) -> Image.Image:
    img = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")

    # Downscale to native sprite resolution — this is what actually creates
    # the "pixel art" look. BOX filter averages cleanly before the hard snap.
    img = img.resize((resolution, resolution), Image.BOX)

    # Quantize palette for authentic retro look
    if palette and palette > 0:
        rgb = img.convert("RGB")
        quantized = rgb.quantize(colors=palette, method=Image.MEDIANCUT)
        img = quantized.convert("RGBA")

    if transparent:
        img = _strip_background(img, bg_tolerance)

    return img


def _strip_background(img: Image.Image, tolerance: int) -> Image.Image:
    """Best-effort background removal. Uses rembg if installed (much better
    quality); otherwise falls back to a corner-color flood removal with a
    color-distance tolerance so anti-aliased edge pixels near the background
    color get stripped too instead of leaving a halo."""
    try:
        from rembg import remove  # optional dependency
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        out = remove(buf.getvalue())
        return Image.open(io.BytesIO(out)).convert("RGBA")
    except ImportError:
        pass

    # Naive fallback: treat the corner pixel color as background and make
    # pixels within `tolerance` color distance of it transparent. Works OK
    # for flat-background generations, not great for busy scenes — install
    # rembg for real quality.
    img = img.convert("RGBA")
    bg_color = img.getpixel((0, 0))
    tolerance_sq = tolerance * tolerance
    datas = img.getdata()
    new_data = []
    for pixel in datas:
        dist_sq = sum((a - b) ** 2 for a, b in zip(pixel[:3], bg_color[:3]))
        if dist_sq <= tolerance_sq:
            new_data.append((pixel[0], pixel[1], pixel[2], 0))
        else:
            new_data.append(pixel)
    img.putdata(new_data)
    return img


def main():
    args = parse_args()
    api_key = os.environ.get("FREEAI_API_KEY")
    if not api_key and not args.dry_run:
        print(
            "ERROR: FREEAI_API_KEY not set. Sign up free at https://free.ai/signup/ "
            "(30,000 tokens/day, no card) then export FREEAI_API_KEY.",
            file=sys.stderr,
        )
        sys.exit(1)

    out_dir = Path(args.output)
    full_prompt = build_prompt(args.prompt, args.era)
    per_gen_estimate = MODEL_TOKEN_ESTIMATES.get(args.model, 1000)

    usage = load_usage()
    remaining = args.budget - usage.get("tokens_used", 0)

    # Figure out which variations actually need generating (resume-safety:
    # skip ones whose output file already exists unless --overwrite).
    to_generate = []
    for i in range(args.variations):
        suffix = "" if args.variations == 1 else f"_{i + 1}"
        sprite_path = out_dir / f"{args.name}{suffix}.png"
        if sprite_path.exists() and not args.overwrite:
            print(f"  Skipping '{sprite_path.name}' (already exists, use --overwrite to redo)")
            continue
        to_generate.append(suffix)

    total_estimate = per_gen_estimate * len(to_generate)

    if args.dry_run:
        print(f"[dry-run] Prompt: {full_prompt}")
        print(f"[dry-run] Model: {args.model}  Era: {args.era}  "
              f"Resolution: {args.resolution}px  Palette: {args.palette or 'unlimited'}")
        skipped = args.variations - len(to_generate)
        skip_note = f" ({skipped} already exist)" if skipped else ""
        print(f"[dry-run] Variations to generate: {len(to_generate)} of {args.variations}"
              f"{skip_note}")
        print(f"[dry-run] Estimated cost: ~{total_estimate} tokens "
              f"({per_gen_estimate}/generation)")
        print(f"[dry-run] Local usage today: {usage.get('tokens_used', 0)}/{args.budget} "
              f"tokens, ~{remaining} remaining before this run")
        return

    if not to_generate:
        print("Nothing to generate — all requested variations already exist.")
        return

    if total_estimate > remaining and not args.force:
        print(
            f"ERROR: this run is estimated to cost ~{total_estimate} tokens, but only "
            f"~{remaining} of the local {args.budget}-token daily budget remain "
            f"(tracked in {USAGE_FILE}). Re-run with --force to proceed anyway, lower "
            f"--variations, or wait for the daily reset.",
            file=sys.stderr,
        )
        sys.exit(1)

    out_dir.mkdir(parents=True, exist_ok=True)

    for suffix in to_generate:
        print(f"Generating '{args.name}{suffix}' ({args.era}, {args.resolution}px, "
              f"{args.palette or 'unlimited'} colors)...")

        try:
            raw, tokens_used = call_api(
                full_prompt, args.model, args.era, api_key, args.debug, args.max_retries
            )
        except RuntimeError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            sys.exit(1)

        sprite = pixelate(raw, args.resolution, args.palette, args.transparent,
                           args.bg_tolerance)

        sprite_path = out_dir / f"{args.name}{suffix}.png"
        sprite.save(sprite_path)

        preview = sprite.resize(
            (args.resolution * args.preview_scale, args.resolution * args.preview_scale),
            Image.NEAREST,
        )
        preview_path = out_dir / f"{args.name}{suffix}_preview.png"
        preview.save(preview_path)

        usage = record_usage(usage, tokens_used or per_gen_estimate)

        print(f"  -> {sprite_path}")
        print(f"  -> {preview_path} (preview, {args.preview_scale}x)")

    print(f"Local usage today: {usage['tokens_used']}/{args.budget} tokens "
          f"({usage['generations']} generations)")


if __name__ == "__main__":
    main()
