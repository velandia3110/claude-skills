---
name: git-account-switch
description: Verificación rápida de identidad git al clonar o iniciar un repositorio nuevo, para evitar commits con un autor equivocado. Usa este skill cuando el usuario clone un repo, haga `git init`, esté por hacer el primer commit o push en un proyecto nuevo, pregunte "qué cuenta de git tengo activa aquí", "por qué salió otro autor en el commit", o quiera corregir el autor de un commit ya hecho.
---

# Verificación de identidad git

Responde siempre en español, independientemente del idioma en que el usuario escriba.

## Contexto

Este usuario trabaja con una única identidad de git para todos sus proyectos:

- **Nombre:** `velandia3110`
- **Email:** `julianvelandia3110@gmail.com`

No hay múltiples cuentas configuradas automáticamente por carpeta (sin `includeIf` por path) — la verificación se hace **manualmente** en cada repo nuevo. El riesgo real no es "confundir cuenta A con cuenta B", sino que un repo termine con una identidad distinta a la esperada: config global ausente, un valor heredado de otro contexto (por ejemplo, si alguna vez se clona/edita algo en otra máquina o con otra herramienta que setea autor por su cuenta), o un simple typo en el email al configurar `user.email` local.

## Paso 1 — Verificar qué identidad está activa

Al entrar a un repo nuevo (recién clonado o `git init`), antes de tocar nada:

```bash
git config user.name
git config user.email
```

Si alguno de los dos sale vacío o distinto a la identidad de referencia (`velandia3110` / `julianvelandia3110@gmail.com`), el repo va a heredar lo que sea que tenga `--global`, o fallará el commit si no hay nada configurado en absoluto.

Para ver **de dónde** viene cada valor (útil si algo no cuadra y no se sabe si es local, global o del sistema):

```bash
git config --list --show-origin | grep user\\.
```

## Paso 2 — Fijar la identidad si hace falta

Si el repo no tiene la identidad correcta (o se quiere fijar explícitamente a nivel local, aunque coincida con el global, para que quede documentado en el propio repo):

```bash
git config user.name "velandia3110"
git config user.email "julianvelandia3110@gmail.com"
```

Esto la fija solo para este repo (`.git/config`), sin tocar el `--global`.

## Paso 3 — Checklist antes de hacer push

- [ ] `git remote -v` — confirmar que el remote apunta al repo esperado (no un fork o un remote de otro proyecto pegado por error al copiar comandos).
- [ ] `git log -1 --format='%an <%ae>'` — confirmar que el autor del último commit es `velandia3110 <julianvelandia3110@gmail.com>`.
- [ ] Si el repo es privado en GitHub (como todos los de los proyectos que se despliegan vía Coolify, ver skill `coolify-deploy`), confirmar que se está autenticado con la cuenta personal antes de hacer push, no con un token/SSH key de otro contexto.

## Corregir el autor de un commit ya hecho

**Si el error está solo en el último commit** (aún no se hizo push, o se puede forzar el push porque nadie más bajó ese commit):

```bash
git commit --amend --author="velandia3110 <julianvelandia3110@gmail.com>" --no-edit
```

Si ya se hizo push de ese commit, después del amend hace falta `git push --force-with-lease` — confirmar con el usuario antes de forzar un push, porque reescribe historia y puede pisar trabajo si alguien más ya bajó esos cambios.

**Si el error está en varios commits ya hechos** (no solo el último): esto requiere un rebase interactivo (`git rebase -i`) para reescribir el autor de cada commit afectado uno por uno. No lo ejecutes de forma automática — el rebase interactivo abre un editor y depende de que el usuario revise cada paso en su propia terminal. Explica el comando (`git rebase -i <commit-anterior-al-primero-a-corregir>`, marcar cada commit a corregir como `edit`, y en cada pausa correr `git commit --amend --author="..." --no-edit` seguido de `git rebase --continue`) y deja que lo corra él mismo.

## Nota para el futuro: si algún día se necesita una segunda identidad

Si en algún momento se agrega un segundo contexto (por ejemplo, un cliente o empleador que exige su propio nombre/email en los commits), el patrón estándar para no tener que acordarse manualmente es un `.gitconfig` con `includeIf` por carpeta:

```ini
# ~/.gitconfig
[user]
    name = velandia3110
    email = julianvelandia3110@gmail.com

[includeIf "gitdir:~/trabajo/"]
    path = ~/.gitconfig-trabajo
```

```ini
# ~/.gitconfig-trabajo
[user]
    name = Nombre Requerido
    email = email-del-otro-contexto@ejemplo.com
```

Esto no está en uso hoy (el usuario solo tiene la identidad personal y prefiere verificar manualmente), pero queda documentado aquí por si se vuelve necesario más adelante.
