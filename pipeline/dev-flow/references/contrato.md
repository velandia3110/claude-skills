# Contrato de artefactos `.dev/`

Documento de referencia compartido por todas las skills del flujo.
Cualquier skill del pipeline DEBE leer este archivo antes de escribir.

## Estructura en el repositorio

```
<repo>/
└── .dev/
    ├── flow.yml          # estado del pipeline (lo mantiene dev-flow)
    ├── planned.md        # requisitos          (skill de requisitos)
    ├── architecture.md   # decisiones / ADRs   (dev-architecture)
    ├── designer.md       # diseño técnico      (skill de diseño)
    ├── tasks.md          # plan ejecutable     (dev-tasks)
    └── reviews/
        └── YYYY-MM-DD-review.md   # informes de drift (dev-review)
```

`.dev/` se versiona en git. Nunca se escribe fuera de `.dev/`.

## Frontmatter obligatorio

Todo artefacto empieza con este bloque YAML:

```yaml
---
artifact: planned | architecture | designer | tasks | review
project: <slug-del-proyecto>
scope: micro | normal | full
version: <entero, +1 en cada revisión>
status: draft | review | approved | stale
updated: YYYY-MM-DD
derived_from:
  - { artifact: planned, version: 3 }
---
```

Reglas:

- `derived_from` lista los artefactos aguas arriba **con la versión exacta** que
  se consumió al generarlo.
- Si un artefacto aguas arriba sube de versión, todos los que lo declaran en
  `derived_from` con una versión inferior pasan automáticamente a `status: stale`.
  Marcarlos es responsabilidad de la skill que hizo el cambio.
- Ninguna skill consume un artefacto con `status: draft` o `stale` sin avisar
  primero al usuario.

## Sistema de IDs

| Prefijo | Artefacto | Ejemplo |
|---|---|---|
| `REQ-` | planned.md | `REQ-014` |
| `ADR-` | architecture.md | `ADR-003` |
| `MOD-` | designer.md | `MOD-007` |
| `TASK-` | tasks.md | `TASK-042` |
| `RISK-` | cualquiera | `RISK-002` |

- Numeración de tres dígitos, secuencial, **nunca se reutiliza ni se renumera**.
  Si un elemento muere, se marca `~~REQ-014~~ (descartado: motivo)`.
- Todo elemento derivado declara su origen: `TASK-042 ← MOD-007 ← REQ-014`.
- Trazabilidad completa obligatoria: cada `REQ` activo debe terminar en al menos
  un `TASK`, y cada `TASK` debe apuntar a un `REQ`. Los huérfanos en cualquiera
  de las dos direcciones son un hallazgo de `dev-review`.

## Niveles de scope

`scope` se fija en planned.md y gobierna qué fases corren:

| scope | requisitos | architecture | designer | tasks | review |
|---|---|---|---|---|---|
| `micro` | ✅ ligero | ⏭️ omitir | ⏭️ omitir | ✅ lista plana | ⏭️ bajo demanda |
| `normal` | ✅ | ⏭️ solo si hay decisión abierta | ✅ | ✅ | ✅ |
| `full` | ✅ | ✅ | ✅ | ✅ | ✅ por hito |

Criterio orientativo: `micro` = menos de ~3 entidades y sin decisión de stack
pendiente. `full` = multi-tenant, integraciones externas, o algo que va a
producción con clientes.

Las fases omitidas se registran igual en `flow.yml` con `status: skipped` y el
motivo, para que el histórico quede completo.
