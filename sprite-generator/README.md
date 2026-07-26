# sprite-generator (Claude skill)

Genera sprites de pixel art bajo demanda usando la API gratuita de free.ai,
con post-procesamiento local (pixelado + cuantización de paleta + fondo
transparente) para que el resultado sea un PNG limpio y listo para importar
en Unity/Godot — no el output "borroso" típico de un modelo de difusión.

## Instalación en Claude Code

1. Copia esta carpeta a tu directorio de skills:
   - Skill de proyecto (solo para este repo): `<tu-proyecto>/.claude/skills/sprite-generator/`
   - Skill global (todos tus proyectos): `~/.claude/skills/sprite-generator/`
2. Instala dependencias de Python:
   ```bash
   pip install -r requirements.txt
   pip install rembg   # opcional, mejor remoción de fondo
   ```
3. Crea tu cuenta gratis en https://free.ai/signup/ (30,000 tokens/día, sin tarjeta)
   y obtén tu API key en https://free.ai/account/?tab=api
4. Exporta la key en tu entorno:
   - bash/zsh (agrégalo a tu `.bashrc`/`.zshrc` para que persista):
     ```bash
     export FREEAI_API_KEY="sk-free-..."
     ```
   - PowerShell (agrégalo a tu `$PROFILE` para que persista):
     ```powershell
     $env:FREEAI_API_KEY = "sk-free-..."
     ```
5. Reinicia Claude Code (o abre una nueva sesión) para que detecte la skill.

## Uso

Simplemente pide un sprite en la conversación normal:

> "Genera un sprite del jefe final, un slime blindado con corona, estilo SNES, 32px"

Claude detectará que aplica esta skill, te preguntará cualquier parámetro
faltante (carpeta destino, paleta, etc.) y ejecutará el script por ti.

## Uso manual del script

```bash
python scripts/generate_sprite.py \
  --prompt "armored slime with a crown" \
  --era snes --resolution 32 --palette 16 --transparent \
  --output ./Assets/Sprites --name slime_boss
```

Genera `slime_boss.png` (nativo, para importar) y `slime_boss_preview.png`
(8x, solo para verlo cómodamente).

## Aprovechar el free tier (30,000 tokens/día)

El script trackea el uso localmente para no desperdiciar cuota:

- `--dry-run` — muestra el prompt final y el costo estimado en tokens sin
  llamar a la API ni gastar cuota. Útil para revisar el prompt antes de pagar
  tokens por él.
- Presupuesto local diario en `~/.sprite_generator_usage.json` (se resetea
  cada día). Si una corrida excedería el `--budget` (default 30000), el
  script se detiene con un aviso; usa `--force` para saltarlo si sabes lo
  que haces.
- Si un archivo de salida ya existe, el script lo salta (no gasta tokens)
  salvo que pases `--overwrite` — así una corrida por lotes que falló a
  medias se puede re-ejecutar sin regenerar lo que ya se generó.
- Usa el modelo default `sdxl` (el más barato). `flux-dev`/`seedream-4` son
  premium y consumen la cuota mucho más rápido.

```bash
python scripts/generate_sprite.py \
  --prompt "armored slime with a crown" --era snes --resolution 32 \
  --output ./Assets/Sprites --name slime_boss --dry-run
```

## Archivos

- `SKILL.md` — definición de la skill (triggers, workflow, parámetros)
- `scripts/generate_sprite.py` — script que llama a la API, trackea cuota y pixela el resultado
- `references/params.md` — tablas de referencia (eras, resoluciones, paletas, detalles de la API)
- `requirements.txt` — dependencias de Python

## Limitaciones conocidas

- El endpoint exacto de respuesta de free.ai no está 100% documentado
  públicamente; el script intenta varios formatos comunes (`url`, `b64_json`, etc.).
  Si falla, corre con `--debug` para ver la respuesta cruda y ajustar `_extract_image()`.
- Los costos en tokens por modelo (`MODEL_TOKEN_ESTIMATES` en el script) son
  estimados — si la respuesta de la API trae un campo `usage`, el script usa
  ese valor real en vez de la estimación.
- Sin consistencia real entre frames de animación (idle/walk/attack) — úsalo
  para arte conceptual, no para spritesheets animados perfectos.
- Tier gratis: ~30 generaciones/día (30,000 tokens ÷ ~1,000 tokens por imagen).
