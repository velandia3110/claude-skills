---
name: dev-architecture
description: Genera architecture.md con decisiones arquitectónicas (ADRs) a partir de planned.md, antes del diseño detallado. Úsala cuando haya que elegir stack, base de datos, patrón de despliegue, estrategia de autenticación, multi-tenancy, sincronización o cualquier decisión técnica con alternativas reales y consecuencias difíciles de revertir. Dispara también si el usuario pregunta "qué stack uso", "monolito o microservicios", "cómo estructuro esto", o si al diseñar aparece una decisión no registrada. Es la fase 2 del pipeline .dev/ (entre requisitos y diseño).
---

# dev-architecture — decisiones antes del diseño

Lee `../dev-flow/references/contrato.md` antes de escribir nada.

**Entrada:** `.dev/planned.md` (debe estar `approved`).
**Salida:** `.dev/architecture.md`.

Esta fase responde **"con qué y por qué"**. No dibuja módulos ni define
interfaces — eso es `designer.md`. Si te encuentras escribiendo nombres de
clases o endpoints, te pasaste de fase.

## Procedimiento

1. Lee `planned.md` completo. Extrae los requisitos **no funcionales** (carga,
   latencia, disponibilidad, offline, presupuesto, plazos, equipo) — son los que
   realmente deciden la arquitectura. Los funcionales rara vez lo hacen.
2. Identifica las **decisiones abiertas**. Una decisión merece ADR si cumple al
   menos dos de estas: tiene alternativas reales, es cara de revertir, afecta a
   varios módulos, o el usuario ya mostró duda sobre ella.
3. Para cada una, **pregunta antes de decidir** lo que no puedas inferir de
   `planned.md` (presupuesto de infraestructura, si va a haber más
   desarrolladores, si hay que integrarse con algo existente). Agrupa las
   preguntas y hazlas de una vez, no de a una.
4. Escribe un ADR por decisión.
5. Registra los `RISK-` que queden vivos.
6. Actualiza `flow.yml` (`counters.ADR`, `counters.RISK`) y deja el artefacto en
   `status: draft`.

## Formato de un ADR

```markdown
## ADR-003 — Persistencia de la comanda en el dispositivo

**Estado:** aceptada · **Fecha:** 2026-07-20
**Responde a:** REQ-008, REQ-011

**Contexto**
Los meseros pierden cobertura en la terraza. REQ-008 exige que se puedan tomar
pedidos sin conexión y sincronizarlos después.

**Alternativas**
| Opción | A favor | En contra |
|---|---|---|
| Sin offline, reintentos | Simple, cero código extra | Incumple REQ-008 |
| Cola local + sync al reconectar | Cubre el caso real | Conflictos de mesa |
| CRDT completo | Resuelve todo conflicto | Sobredimensionado |

**Decisión**
Cola local con resolución last-write-wins por mesa, más bloqueo optimista.

**Consecuencias**
- (+) Cubre REQ-008 con complejidad acotada.
- (−) Dos meseros en la misma mesa sin red pueden pisarse → RISK-002.
- (→) Obliga a que designer.md defina un identificador de comanda generado en
  cliente, no autoincremental.

**Revisar si:** más de un mesero por mesa se vuelve el caso normal.
```

`Consecuencias` es la sección más importante: las líneas `(→)` son
restricciones que `designer.md` está **obligado** a respetar. Enúncialas de
forma que se puedan verificar después.

## Formato de un riesgo

```markdown
## RISK-002 — Colisión de escritura en la misma mesa sin conexión
**Origen:** ADR-003 · **Probabilidad:** media · **Impacto:** alto
**Mitigación:** bloqueo optimista por mesa; aviso visible al reconectar.
**Disparador de revisión:** primer reporte de comanda sobrescrita.
```

## Reglas duras

- Máximo 7 ADRs por iteración. Si salen más, el proyecto necesita partirse.
- Nunca escribas un ADR sin al menos dos alternativas reales. Si solo hay una
  opción, no es una decisión: es una restricción → va en `planned.md`.
- Nada de "depende del caso". Decide, con nombre y versión concreta.
- Toda decisión debe rastrearse a un `REQ-`. Si no la justifica ningún
  requisito, es sobreingeniería: dilo y descártala.
- No modifiques `planned.md`. Si detectas un requisito faltante o contradictorio,
  repórtalo al usuario y deja que la fase 1 lo corrija.
- En `scope: micro` esta skill no debería estar corriendo. Si te invocan igual,
  escribe como máximo 2 ADRs y ninguna sección de riesgos.
