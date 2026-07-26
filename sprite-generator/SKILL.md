---
name: sprite-generator
description: Generate pixel-art game sprites (characters, enemies, items, tiles, icons) from a text description using the free.ai pixel-art API, then post-process them into clean, engine-ready PNGs. Use this skill whenever the user asks for a sprite, pixel art, a game asset, an icon for a game, a character/enemy/item image, or mentions needing art for Unity, Godot, or any 2D game project — even if they don't say "generate an image" explicitly. Also use it when the user wants to batch-generate multiple sprites or build out an asset set for a project.
compatibility: Requires Python 3.9+, the `requests` and `Pillow` packages (see requirements.txt), a free.ai API key (env var FREEAI_API_KEY), and optionally `rembg` for higher-quality background removal.
---

# Sprite Generator (free.ai backend)

Generates pixel-art sprites on demand and drops them into the right folder for the user's game engine, with correct pixel-perfect post-processing (the API's own pixelation step is browser-only, so this skill reproduces it locally).

## When to use this

Trigger this skill any time the user needs a raster game asset: a character, enemy, NPC, item, tile, UI icon, portrait, or similar — for Unity, Godot, GameMaker, or a generic project. Don't wait for the user to say "sprite" literally; "necesito un ícono para el inventario" or "genera al jefe final" both qualify.

Do NOT use this for vector/SVG icons, logos, or illustrations meant for a web app — those should be generated directly as SVG code, no API call needed.

## Before generating: gather these parameters

Ask only for what's missing (don't re-ask what the user already specified or what's inferable from the project context):

1. **Prompt/subject** — short visual description (e.g. "armored slime with a crown", "pixel forest tile"). Keep prompts under ~30 words; simpler prompts work better at low resolution.
2. **Era/style preset** — one of: `nes`, `gameboy`, `snes`, `genesis`, `arcade`, `isometric`, `indie`, `minecraft`. Default to `snes` for general RPG/platformer work unless the project has an established style (check the project's memory/context first).
3. **Resolution** — `16`, `32`, `64`, or `128` px. Default `32` (standard sprite) unless the user is doing tiny icons (`16`) or hero portraits (`128`).
4. **Palette size** — `4`, `8`, `16`, `32`, or `0` (unlimited). Default `16`.
5. **Transparent background** — default `true` for sprites; `false` for full scene/tile backgrounds.
6. **Target engine/output folder** — where the file should land. If unclear, ask once. Common conventions:
   - Unity: `Assets/Sprites/`
   - Godot: `sprites/` (referenced in-engine as `res://sprites/`)
   - Otherwise: ask for a path or default to `./sprites/`
7. **Variations** — how many versions to generate (1–4). Default `1`.

If the user is generating several related sprites (e.g. a full enemy set), collect the shared parameters (era, resolution, palette, engine) once, then just ask for each individual prompt.

## Generating a sprite

1. Confirm `FREEAI_API_KEY` is set. On the Bash tool: `echo $FREEAI_API_KEY`. On native PowerShell: `echo $env:FREEAI_API_KEY`. If not, tell the user to sign up free at https://free.ai/signup/ (30,000 tokens/day, no card required) and get their key from https://free.ai/account/?tab=api, then export it (`export FREEAI_API_KEY=...` in bash/zsh, or `$env:FREEAI_API_KEY = "..."` in PowerShell — add it to their profile so it persists).
2. **For an ambiguous, unusual, or first-time prompt, run with `--dry-run` first.** This prints the fully-built prompt (with the era suffix appended) and the estimated token cost without calling the API or spending any quota — use it to sanity-check wording before committing tokens, especially for batches:

```bash
python scripts/generate_sprite.py \
  --prompt "armored slime with a crown" --era snes --resolution 32 \
  --output ./Assets/Sprites --name slime_boss --dry-run
```

3. Run the real generation:

```bash
python scripts/generate_sprite.py \
  --prompt "armored slime with a crown" \
  --era snes \
  --resolution 32 \
  --palette 16 \
  --transparent \
  --output ./Assets/Sprites \
  --name slime_boss
```

4. The script downloads the raw model output, pixelates it locally (downscale to native resolution + nearest-neighbor, then palette quantization), strips the background if `--transparent` is set, and saves:
   - `<name>.png` — the native-resolution sprite, ready to import into the engine
   - `<name>_preview.png` — an 8x upscaled nearest-neighbor version, just for the user to preview without squinting
5. Show the user the preview file path. If they're in an environment where images render inline, display it.
6. If the user wants iterations ("make it darker", "bigger crown"), re-run with an adjusted prompt — don't try to edit the PNG directly, the model has no true edit/inpaint mode in this flow. Use a new `--name` (or `--overwrite`) so the resume-safety skip logic (see below) doesn't just no-op the re-run.

## Free-tier efficiency (read before batch jobs)

The free tier is a shared 30,000-token/day pool (~30 generations at ~1,000 tokens each on the default `sdxl` model). The script now tracks usage locally to avoid wasting it:

- **Local budget guard**: every run reads/writes `~/.sprite_generator_usage.json` (resets daily) and refuses to proceed if the estimated cost would exceed `--budget` (default 30000), unless `--force` is passed. If the script errors out with a budget warning, tell the user their options: wait for the daily reset, lower `--variations`, or pass `--force` if they know better (e.g. they've topped up paid tokens).
- **Resume-safety**: if an output file for a given name/variation already exists, the script skips regenerating it (no API call, no tokens spent) unless `--overwrite` is passed. This means re-running a batch that crashed partway through is safe and cheap — don't manually delete files before retrying.
- **Model choice matters**: default to `--model sdxl` (cheapest, ~1000 tokens). Only use `flux-dev` or `seedream-4` if the user explicitly asks for higher quality and understands those are premium/paid-token models that burn quota much faster (see `references/params.md`).
- **Batch generation**: for a full asset set, gather all prompts first, `--dry-run` the whole list to show the user the total estimated cost, then generate. Warn explicitly if the total would exceed ~20 sprites (~20,000+ tokens) in one session, since that's most of the daily pool.

## Parameter reference

For the full era → prompt-suffix mapping, resolution guidance, and palette guidance, see `references/params.md`. Read it if you're unsure which era/resolution fits the user's engine or genre (e.g. Metroidvania vs top-down RPG vs fighting game).

## Known limitations (tell the user if relevant)

- No true character-sheet consistency: generating "idle", "walk", "attack" frames separately will NOT produce a perfectly consistent character across frames. For real animation, use this for concept art, then hand-trace/animate in Aseprite or a sprite editor.
- Free tier is rate-limited (30,000 tokens/day, shared pool) — see "Free-tier efficiency" above for how the script guards against exhausting it.
- Avoid prompts referencing trademarked characters (Mario, Pokémon, Zelda, etc.) for anything commercial — flag this if the user's prompt looks like it's naming existing IP.
- free.ai's exact API response schema and per-model token costs aren't fully documented publicly — the local budget numbers are estimates. If `--debug` shows a `usage` field in the response, the script records the real figure instead of the estimate, so tracking self-corrects over time.
