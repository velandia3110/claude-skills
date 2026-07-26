---
name: dev-review
description: Contrasta el código realmente implementado contra planned.md, architecture.md, designer.md y tasks.md, y reporta el drift (lo que se desvió, lo que falta, lo que sobra). Úsala al cerrar un hito, antes de un merge o release, cuando el usuario pregunte "¿esto está completo?", "¿cumple los requisitos?", "revisa lo que llevo", o cuando retome un proyecto después de tiempo sin tocarlo y no sepa en qué estado quedó. Es la fase 6 del pipeline .dev/ y la que mantiene honestos a los demás artefactos.
---

# dev-review — verificación contra los artefactos

Lee `../dev-flow/references/contrato.md` antes de escribir nada.

**Entrada:** todos los artefactos de `.dev/` + el código del repositorio.
**Salida:** `.dev/reviews/YYYY-MM-DD-review.md`.

Esta skill **no arregla nada**. Diagnostica. Arreglar es decisión del usuario y
trabajo de la fase que corresponda.

## Los cuatro ejes

Revisa en este orden y no los mezcles:

1. **Cobertura** — ¿todo `REQ-` activo tiene código que lo satisface?
2. **Fidelidad** — ¿el código hace lo que dice `designer.md`, con las
   restricciones `(→)` de los ADRs respetadas?
3. **Exceso** — ¿hay código sin `REQ-` que lo justifique? (funcionalidad no
   pedida, abstracciones especulativas, dependencias huérfanas)
4. **Sincronía documental** — ¿los artefactos reflejan la realidad, o el código
   se movió y nadie actualizó `tasks.md`?

El eje 3 es el que casi nadie mira y el que más deuda genera. No lo saltes.

## Procedimiento

1. Reconstruye la matriz de trazabilidad: `REQ → MOD → TASK → archivo:símbolo`.
2. Recorre el código buscando evidencia de cada `TASK-` marcada `✅`. Si está
   marcada hecha y no encuentras el código, es un hallazgo grave.
3. Verifica cada criterio de aceptación contra la implementación real. Cuando
   exista test que lo cubra, cítalo; si no hay test, dilo — "parece correcto" no
   es verificación.
4. Busca en el código lo que no aparece en ningún artefacto.
5. Clasifica cada hallazgo y escribe el informe.

## Severidad

| Nivel | Significado | Ejemplo |
|---|---|---|
| 🔴 crítico | Requisito incumplido o ADR violado | ADR-003 exige id de cliente; el código usa autoincremental |
| 🟠 drift | El código se desvió sin registrarlo | El endpoint devuelve 400 donde TASK-042 pide 422 |
| 🟡 hueco | Falta algo previsto y nadie lo marcó | TASK-045 en `✅` pero sin tests |
| 🔵 exceso | Código sin requisito que lo justifique | Módulo de reportes que nadie pidió |
| ⚪ documental | El artefacto está desfasado, el código bien | `tasks.md` no refleja tres tareas ya terminadas |

## Formato del informe

```markdown
# Revisión — 2026-07-20 · Hito H2

## Veredicto
🔴 2 críticos · 🟠 4 drift · 🟡 1 hueco · 🔵 1 exceso · ⚪ 3 documentales
**H2 no se puede cerrar** hasta resolver los críticos.

## Cobertura
| REQ | Estado | Evidencia |
|---|---|---|
| REQ-008 | ✅ cubierto | `src/sync/queue.ts`, test `sync.spec.ts:41` |
| REQ-011 | 🔴 sin cubrir | ninguna |

## Hallazgos
### 🔴 H-01 — ADR-003 violado: id de comanda autoincremental
**Dónde:** `src/comandas/repo.ts:28`
**Esperado:** id generado en cliente (ADR-003 → consecuencia).
**Real:** autoincremental de base de datos.
**Rompe:** REQ-008 (offline). Las comandas creadas sin red chocarán al sincronizar.
**Acción sugerida:** corregir el código (no el ADR) → nueva TASK.

## Artefactos a actualizar
- `tasks.md`: TASK-051 y TASK-052 están hechas y siguen en ⬜.
```

## Reglas duras

- Cada hallazgo lleva ruta y línea, o no es un hallazgo — es una sospecha.
- Nunca modifiques código ni artefactos desde aquí. Solo propón acciones.
- Cuando el código contradice un artefacto, **no asumas quién tiene razón**:
  presenta ambos y deja que el usuario elija (`corregir código` vs `actualizar
  artefacto`, que dispara una nueva versión de la fase correspondiente).
- Prohibido el informe complaciente. Cero hallazgos solo si de verdad los
  buscaste en los cuatro ejes; si el alcance de tu revisión fue parcial, dilo.
- No repitas hallazgos ya aceptados como deuda consciente: si un review anterior
  los registró y el usuario los aceptó, agrúpalos en "deuda vigente".
