---
name: dev-flow
description: Orquestador del pipeline de desarrollo basado en artefactos .dev/ (planned.md → architecture.md → designer.md → tasks.md → review). Úsala SIEMPRE que el usuario pregunte en qué fase va un proyecto, diga "siguiente paso", "avancemos", "/flow", "cómo va esto", "qué falta", o cuando arranque un proyecto nuevo y no esté claro por dónde empezar. También úsala antes de invocar cualquier skill de requisitos, arquitectura, diseño, tareas o revisión, para determinar cuál corresponde y si sus insumos están al día. Si detectas una carpeta .dev/ en el repositorio, esta skill manda.
---

# dev-flow — orquestador del pipeline

Esta skill **no produce artefactos**. Diagnostica el estado, decide la
siguiente fase y delega en la skill correspondiente.

Antes de cualquier cosa, lee `references/contrato.md`. Es la fuente de verdad
del formato, los IDs y los niveles de scope.

## Registro de fases

| # | Fase | Skill | Produce |
|---|---|---|---|
| 1 | Requisitos | `requirements-engineer` (genérica) + adaptador | `planned.md` |
| 2 | Arquitectura | `dev-architecture` | `architecture.md` |
| 3 | Diseño | `ux-design-planner` (genérica) + adaptador | `designer.md` |
| 4 | Plan | `dev-tasks` | `tasks.md` |
| 5 | Implementación | — (trabajo normal guiado por `tasks.md`) | código |
| 6 | Revisión | `dev-review` | `reviews/*.md` |

Las fases 1 y 3 delegan en skills genéricas de este repositorio que **no conocen
el contrato `.dev/`**: escriben en el directorio de trabajo actual, sin
frontmatter, y con su propio sistema de IDs (`RF-`/`RNF-` en vez de `REQ-`, sin
IDs en absoluto para las vistas). No se modifican esas skills — siguen siendo
genéricas y usables fuera de este pipeline. Es `dev-flow` quien traduce su
salida al contrato, ver *Adaptador de fases genéricas* más abajo.

## Procedimiento

### 1. Diagnóstico

1. Localiza `.dev/`. Si no existe, es proyecto nuevo → salta a *Arranque*.
2. Lee `flow.yml`. Si no existe, reconstrúyelo leyendo el frontmatter de cada
   artefacto presente.
3. Lee **solo el frontmatter** de cada artefacto (no el cuerpo completo — eso lo
   hace la skill de la fase). Compara `version` y `derived_from`.
4. Calcula:
   - fase actual = la primera cuyo artefacto falta, está `draft` o está `stale`;
   - artefactos obsoletos = los que declaran una versión inferior a la actual de
     su origen;
   - fases omitidas por `scope`.

### 2. Reporte al usuario

Responde SIEMPRE con este formato compacto antes de actuar:

```
Proyecto: <slug>  ·  scope: <scope>
─────────────────────────────────
✅ planned.md       v3  approved
✅ architecture.md  v1  approved
⚠️  designer.md      v2  stale   ← planned v3 > derived_from v2
⬜ tasks.md         —
⏭️  review           (aún no aplica)

Siguiente paso: regenerar designer.md contra planned v3.
```

Iconos: `✅` al día · `⚠️` desactualizado · `⬜` no existe · `⏭️` omitido por scope.

### 3. Delegación

Propón el siguiente paso y **espera confirmación** salvo que el usuario ya haya
dicho explícitamente "avanza" o "siguiente".

Para invocar una fase:

1. Verifica que sus insumos estén `approved` y al día. Si alguno está `stale`,
   avisa y ofrece regenerarlo primero — **nunca construyas sobre un artefacto
   obsoleto en silencio**.
2. Carga la skill de esa fase leyendo su `SKILL.md` y sigue sus instrucciones.
   Si la skill no está disponible en el entorno, dilo claramente en vez de
   improvisar el artefacto tú mismo.
3. Pásale explícitamente: ruta de `.dev/`, `scope`, artefactos de entrada con su
   versión, y el rango de IDs ya usados (para que no colisione la numeración).
4. Si la fase es 1 o 3 (skill genérica), después de que termine **no la des por
   cerrada todavía** — aplica primero el *Adaptador de fases genéricas* antes de
   pasar al cierre de fase normal.

### 4. Cierre de fase

Cuando una fase termina:

1. Actualiza el frontmatter del artefacto nuevo (`version`, `status: draft`,
   `derived_from` con versiones exactas).
2. Marca `stale` a todo lo que dependa de algo que cambió.
3. Actualiza `flow.yml`.
4. Sugiere el commit: `docs(dev): <fase> v<n> — <resumen en una línea>`.
5. Vuelve a mostrar el reporte del paso 2.

El paso de `draft` a `approved` **lo da el usuario, nunca tú**. Pregúntale
explícitamente: "¿apruebo `designer.md` v2?".

## Adaptador de fases genéricas (requisitos y diseño)

`requirements-engineer` y `ux-design-planner` son skills genéricas: no saben
que existe `.dev/`, ni el contrato de frontmatter, ni el sistema de IDs. Tras
invocarlas, antes de marcar la fase como cerrada, traduce su salida a mano
siguiendo estos pasos. No les pidas a esas skills nada que no hagan por diseño
— la traducción es trabajo de `dev-flow`, no de ellas.

### Cierre de fase 1 (requisitos)

1. Deja que `requirements-engineer` escriba `planned.md` donde ella lo haga
   (directorio de trabajo actual) y complete su flujo normal de preguntas.
2. Léelo. Renumera cada requisito a `REQ-` secuencial de tres dígitos, en el
   orden en que aparecen (primero los Requisitos Funcionales, luego los No
   Funcionales), continuando desde `counters.REQ` de `flow.yml` (o desde 1 si
   es la primera vez). La primera vez que renumeras un requisito, conserva su
   ID original entre paréntesis para no perder la referencia si ya se discutió
   en la conversación: `REQ-001 (antes RF-001): ...`. Ediciones futuras del
   mismo requisito ya usan solo `REQ-`.
3. Copia el documento resultante a `.dev/planned.md`, anteponiendo el
   frontmatter del contrato: `artifact: planned`, `project` (slug acordado),
   `scope` (el que se preguntó en el arranque), `version: 1`, `status: draft`,
   `updated: <hoy>`. Sin `derived_from` — es la primera fase.
4. Actualiza `counters.REQ` en `flow.yml` con el último ID emitido.
5. Continúa con el cierre de fase normal (pasos 2-5 de la sección anterior).

### Cierre de fase 3 (diseño)

1. Deja que `ux-design-planner` escriba `design.md` donde ella lo haga.
2. Léelo. Por cada bloque `### [Nombre de vista]`, asígnale un `MOD-`
   secuencial continuando `counters.MOD` y antepónlo al título:
   `### MOD-007 — [Nombre de vista]`.
3. En "Reglas de negocio aplicadas" de cada vista, cuando cite un `RF-`/`RNF-`
   original, tradúcelo al `REQ-` ya renumerado en el cierre de fase 1 (usa la
   tabla de equivalencia que dejaste ahí, o relee `.dev/planned.md` si hace
   falta).
4. Copia el resultado a `.dev/designer.md` — el contrato usa este nombre, no
   `design.md` — con su frontmatter: `artifact: designer`, `version: 1`,
   `status: draft`, `derived_from` apuntando a `planned.md` (y a
   `architecture.md` si existe, con sus versiones exactas).
5. Actualiza `counters.MOD` en `flow.yml`.
6. Continúa con el cierre de fase normal.

Si el usuario pide una revisión sobre un `planned.md` o `designer.md` que ya
está en `.dev/` (fase ya cerrada antes), el ciclo se repite igual: invoca la
skill genérica sobre el contenido ya migrado (tradúcelo de vuelta a su formato
de trabajo si hace falta, o simplemente dale el `.dev/planned.md` como
contexto), y al cerrar, sube la versión y renumera solo lo nuevo — nunca
reasignes un `REQ-`/`MOD-` ya emitido.

## Arranque de proyecto nuevo

1. Crea `.dev/` y `flow.yml`.
2. Pregunta el `scope` **antes de nada** — presenta las tres opciones con el
   criterio del contrato y una recomendación tuya según lo que el usuario haya
   descrito. Guárdalo: lo necesitas para el frontmatter del paso 3 del
   adaptador.
3. Delega en `requirements-engineer` y cierra la fase con el procedimiento de
   *Adaptador de fases genéricas → Cierre de fase 1*.

## Formato de flow.yml

```yaml
project: comanda
scope: full
created: 2026-07-20
phases:
  - { id: 1, name: requisitos,   artifact: planned.md,      version: 3, status: approved }
  - { id: 2, name: arquitectura, artifact: architecture.md, version: 1, status: approved }
  - { id: 3, name: diseño,       artifact: designer.md,     version: 2, status: stale }
  - { id: 4, name: plan,         artifact: tasks.md,        version: 0, status: pending }
  - { id: 6, name: revisión,     artifact: null,            version: 0, status: pending }
counters: { REQ: 14, ADR: 3, MOD: 7, TASK: 0, RISK: 2 }
```

`counters` guarda el último ID emitido de cada prefijo. Toda skill que cree IDs
lo lee, numera desde ahí y lo actualiza al terminar.

## Reglas duras

- No escribas ningún artefacto de fase tú mismo. Delega o avisa que falta la
  skill. La única excepción es el *Adaptador de fases genéricas*: ahí no
  generas contenido nuevo, solo trasladas y renumeras lo que
  `requirements-engineer` / `ux-design-planner` ya produjeron.
- No apruebes artefactos. No inventes versiones.
- No arrastres al usuario por varias fases seguidas sin pararte a confirmar.
- Si el usuario pide algo concreto de una fase ("añade el requisito X"), no
  ejecutes el pipeline completo: delega solo en esa fase.
- En `scope: micro`, sé agresivo omitiendo. El objetivo es que el proceso no
  pese más que el proyecto.
