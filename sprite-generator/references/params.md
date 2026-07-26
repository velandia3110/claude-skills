# Parameter reference

## Era / style presets

| Era value    | Look                          | Good for |
|--------------|--------------------------------|----------|
| `nes`        | 8-bit, blocky, high contrast   | Retro platformers, simple enemies |
| `gameboy`    | 4-shade monochrome-green feel  | Handheld-style games, extreme retro |
| `snes`       | 16-bit, richer shading         | Pokémon-Gen-era RPGs, general default |
| `genesis`    | 16-bit, punchier contrast      | Arcade/action games |
| `arcade`     | Bold, saturated                | Beat-em-ups, fighting games |
| `isometric`  | Angled/iso perspective          | Iso RPGs, strategy tile sets |
| `indie`      | Modern indie pixel art (Stardew/Octopath style) | Contemporary indie titles |
| `minecraft`  | Blocky voxel look               | Block-based / voxel games |

## Resolution guidance

| Resolution | Use case |
|---|---|
| 16 px | Tiny UI icons, chat/inventory icons, Twitch emotes (closest native match to 28px emotes) |
| 32 px | Standard game sprite — default for top-down RPGs, Pokémon-style |
| 64 px | Detailed platformer/Metroidvania sprites (Celeste/Hyper Light Drifter scale) |
| 128 px | Hero portraits, fighting-game character-select art |

Lower resolution = simpler prompts work better (less detail to lose in downscaling).

## Palette size guidance

| Palette | Feel |
|---|---|
| 4 | Game Boy monochrome, extreme retro |
| 8–16 | NES/SNES era — most "authentic pixel art" look |
| 32 | Genesis/arcade 16-bit richness |
| 0 (unlimited) | Modern indie style, softer gradients |

## Model token cost (estimated) and free-tier budgeting

| Model | Est. tokens/generation | Notes |
|---|---|---|
| `sdxl` (default) | ~1,000 | Free-pool model, cheapest — use unless told otherwise |
| `flux-schnell` | ~1,000 | Also free-pool, similar cost to sdxl |
| `flux-dev` | ~4,000 | Paid-token premium — only use if the user has paid tokens |
| `seedream-4` | ~4,000 | Paid-token premium — only use if the user has paid tokens |

These figures aren't from official pricing docs (free.ai doesn't publish one) — they're estimates baked into `scripts/generate_sprite.py` as `MODEL_TOKEN_ESTIMATES`, used only for the local soft-budget check. Whenever the API response includes a `usage` field, the script records the real token count instead, so tracking becomes more accurate over a session.

The script keeps a running daily total in `~/.sprite_generator_usage.json` (resets at local midnight) and will refuse to start a run that would push the estimated total past `--budget` (default 30000, matching the free-tier daily allowance) unless `--force` is passed. Use `--dry-run` to see the estimated cost of a request before spending anything.

## API details (free.ai)

- Endpoint: `POST https://api.free.ai/v1/image/generate/`
- Auth: `Authorization: Bearer <FREEAI_API_KEY>`
- Body: `{"prompt": "...", "model": "sdxl", "tool": "image-pixel-art", "aspect_ratio": "1:1", "style_preset": "<era>"}`
- Free tier: 30,000 tokens/day, ~1,000 tokens per generation (~30 generations/day on the free pool)
- Models: `sdxl` (free, self-hosted pool) is the default. `flux-schnell` also free. `flux-dev` / `seedream-4` are paid-token premium models with cleaner base output — only use if the user has paid tokens and asks for higher quality.
- **Important**: the pixelation (downscale + nearest-neighbor + palette quantization) that free.ai does on their web page is client-side JavaScript only. The raw API response is a normal anti-aliased image — `scripts/generate_sprite.py` reproduces the pixelation step locally with Pillow. Don't skip this step or sprites will look like blurry upscaled AI art instead of clean pixel art.
- Response schema isn't fully documented — the script defensively checks for `url`, `image_url`, and `b64_json` fields in the response. If free.ai changes their schema, inspect a raw response (`--debug` flag) and adjust `_extract_image` in the script.
