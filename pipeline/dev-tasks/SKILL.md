---
name: dev-tasks
description: Convierte designer.md (y planned.md) en tasks.md, un plan de implementación con tareas atómicas, ordenadas por dependencia y con criterios de aceptación verificables. Úsala cuando el diseño esté listo y toque "empezar a codear", cuando el usuario pregunte "por dónde arranco", "en qué orden hago esto", "divide esto en tareas", o cuando una sesión de implementación necesite retomar el hilo. Es la fase 4 del pipeline .dev/, justo antes de escribir código.
---

# dev-tasks — del diseño al plan ejecutable

Lee `../dev-flow/references/contrato.md` antes de escribir nada.

**Entrada:** `.dev/designer.md` (`approved`) + `.dev/planned.md`. Si existe
`architecture.md`, sus consecuencias `(→)` son restricciones vinculantes.
**Salida:** `.dev/tasks.md`.

Este artefacto es el único que se modifica durante la implementación. Es el
estado vivo del proyecto.

## Qué es una tarea atómica

Cumple las cuatro:

1. Cabe en una sesión de trabajo (orientativo: 30 min – 3 h).
2. Termina en un commit coherente que deja el repo funcionando.
3. Tiene un criterio de aceptación que se puede **comprobar**, no opinar.
4. Toca una sola capa o preocupación. "Implementar login" no es una tarea; son
   cuatro.

Si no puedes escribir el criterio de aceptación, la tarea está mal definida o
falta información en `designer.md`. Repórtalo, no la inventes.

## Formato

```markdown
### TASK-042 — Endpoint POST /comandas
`⬜ pendiente` · **origen:** MOD-007 ← REQ-014 · **estimación:** M
**depende de:** TASK-038, TASK-040 · **bloquea:** TASK-045

Crear el endpoint de alta de comanda con validación del cuerpo y persistencia
transaccional. Sin lógica de sincronización (eso es TASK-051).

**Criterio de aceptación**
- [ ] POST con cuerpo válido → 201 y el id generado en cliente se respeta (ADR-003)
- [ ] Cuerpo inválido → 422 con detalle por campo
- [ ] Mesa inexistente → 404
- [ ] Test de integración cubre los tres casos

**Notas**
Usar el esquema de validación ya definido en MOD-005, no duplicarlo.
```

Estados: `⬜ pendiente` · `🟡 en curso` · `✅ hecha` · `🚫 bloqueada` · `~~descartada~~`.
Estimaciones: `S` / `M` / `L`. Nada de horas — envejecen mal y nunca aciertan.

## Estructura de tasks.md

1. **Frontmatter** según el contrato.
2. **Tablero** — tabla resumen de todas las tareas con estado, para leer de un
   vistazo sin cargar el archivo entero.
3. **Hitos** — grupos de tareas que juntas entregan valor verificable
   (`H1 — Comandas se crean y se listan`). Cada hito debe poder demostrarse.
4. **Tareas**, agrupadas por hito y en orden topológico.
5. **Backlog** — lo aplazado, con el motivo.

## Procedimiento

1. Lee `designer.md` y saca la lista de `MOD-`.
2. Descompón cada módulo en tareas. Añade explícitamente las tareas de
   infraestructura que el diseño nunca menciona: configuración de proyecto,
   migraciones, seeds, CI, variables de entorno, despliegue.
3. Construye el grafo de dependencias. **Verifica que no haya ciclos** antes de
   escribir. Si los hay, el diseño tiene acoplamiento circular: repórtalo.
4. Ordena topológicamente y agrupa en hitos. Cada hito debe dejar algo
   demostrable, no "la mitad del backend".
5. Verifica la cobertura: todo `REQ-` activo debe tocar al menos un `TASK-`.
   Lista al final los `REQ-` sin cobertura como hallazgo, no los escondas.
6. Actualiza `counters.TASK` en `flow.yml`.

## Durante la implementación

Cuando el usuario esté codificando, esta skill también:

- marca tareas como `🟡` / `✅` a medida que avanzan;
- si el trabajo real se desvía del criterio de aceptación, **actualiza la tarea
  y anota la desviación** — el drift silencioso es lo que arruina el pipeline;
- si aparece trabajo nuevo, crea `TASK-` con ID nuevo y su origen; si no tiene
  origen en ningún `REQ-`, márcalo `origen: ninguno ⚠️` para que `dev-review`
  lo levante.

## Reglas duras

- Nunca renumeres. Nunca reutilices un ID de tarea descartada.
- Nada de tareas comodín ("pulir detalles", "arreglar bugs", "refactorizar").
- No escribas código en esta fase. Ni siquiera de ejemplo.
- Si `designer.md` está `stale`, para y avisa a `dev-flow`.
- En `scope: micro`: lista plana sin hitos ni grafo, máximo 10 tareas.
