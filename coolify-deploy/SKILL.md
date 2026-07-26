---
name: coolify-deploy
description: Guía para desplegar un proyecto nuevo en Coolify (self-hosted, detrás de Cloudflare Tunnel, dominio velandinidev.com). Usa este skill cada vez que el usuario vaya a desplegar un proyecto nuevo en su servidor, mencione "desplegar", "deploy", "coolify", "subir a producción", "nuevo proyecto en el servidor", "subdominio", o pida ayuda escribiendo/revisando un Dockerfile antes de subirlo. Cubre plantillas de Dockerfile multi-stage por stack (Angular/nginx, Node.js, Astro), checklist de variables de entorno, convención de subdominios, verificación de Traefik, y comandos de logs/rollback si el deploy falla.
---

# Despliegue en Coolify

Responde siempre en español, independientemente del idioma en que el usuario escriba.

## Contexto de esta infraestructura

- Coolify corre self-hosted en el propio servidor del usuario.
- Todos los sitios viven bajo el dominio **velandinidev.com**, con **Cloudflare Tunnel** (`cloudflared`) haciendo de frontera — ya existe una ruta wildcard `*.velandinidev.com` apuntando al túnel, así que **no hace falta tocar Cloudflare por cada proyecto nuevo**, solo configurar el dominio en Coolify.
- Convención de subdominio: `{nombre-del-proyecto}.velandinidev.com` (ej. un proyecto "ejemplo" se despliega en `https://ejemplo.velandinidev.com`).
- Los repos de los proyectos son **privados** en GitHub. Coolify ya tiene configurado el recurso de despliegue con GitHub App para repos privados de la cuenta personal — no hay que reconfigurar el acceso cada vez, solo seleccionar el repo correcto al crear la aplicación.

## Paso 1 — Elegir la plantilla de Dockerfile según el stack

Usa un build multi-stage siempre: una etapa que instala dependencias y compila, y una etapa final mínima que solo sirve el resultado. Esto mantiene la imagen final liviana y evita exponer `node_modules`/código fuente innecesario en producción.

### Angular (servido con nginx)

```dockerfile
# --- Etapa 1: build ---
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# --- Etapa 2: nginx ---
FROM nginx:alpine
COPY --from=build /app/dist/<nombre-del-proyecto>/browser /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

> Ajusta la ruta `dist/<nombre-del-proyecto>/browser` al nombre real del output de `ng build` (varía entre versiones de Angular — revisa `angular.json` -> `outputPath` si no coincide). Si el proyecto usa SSR (Angular Universal), la imagen final necesita Node en vez de nginx puro; pregunta si aplica antes de usar esta plantilla.

`nginx.conf` mínimo para SPA (evita 404 al refrescar rutas del router):
```nginx
server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

### Node.js (backend / API)

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY package*.json ./
RUN npm ci --omit=dev
COPY --from=build /app/dist ./dist
EXPOSE 3000
CMD ["node", "dist/main.js"]
```

> Ajusta `dist/main.js` al entry point real (`main.js`, `index.js`, `server.js`...) y el puerto al que la app realmente escucha.

### Astro

Si el proyecto es estático (sin adaptador SSR):
```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

Si el proyecto usa el adaptador de Node (SSR):
```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine
WORKDIR /app
ENV HOST=0.0.0.0
ENV PORT=4321
COPY --from=build /app/dist ./dist
COPY --from=build /app/node_modules ./node_modules
EXPOSE 4321
CMD ["node", "./dist/server/entry.mjs"]
```

## Paso 2 — Checklist de variables de entorno en Coolify

Antes de darle "Deploy", revisa en la pestaña de Environment Variables de la aplicación:

- [ ] Todas las variables que el proyecto necesita en runtime están cargadas (revisa `.env.example` del repo si existe — es la fuente de verdad de qué variables espera la app).
- [ ] Las variables sensibles (API keys, secrets, connection strings) están marcadas como **Build Variable** solo si de verdad se usan en build time (Angular/Astro estático las necesita en build porque se compilan al bundle; un backend Node normalmente las necesita solo en runtime).
- [ ] Si la app es un frontend que consume una API, la URL de la API apunta al subdominio correcto (`https://api-proyecto.velandinidev.com`, no `localhost`).
- [ ] Ninguna variable quedó con el valor de placeholder/ejemplo por error.

## Paso 3 — Dominio del proyecto

En la pestaña de dominio de la aplicación en Coolify:

1. Escribe el dominio completo **con el esquema explícito**: `https://{proyecto}.velandinidev.com`.
2. **No uses `http://` en este campo aunque el contenedor escuche en el puerto 80 internamente** — usar `http://` aquí es la causa conocida del loop de redirección SSL (ver skill `docker-debug`, sección de incidentes conocidos). Cloudflare Tunnel + Traefik ya manejan la terminación TLS; el campo de dominio en Coolify define cómo Traefik debe *anunciar* el servicio, no el protocolo interno del contenedor.
3. Como el wildcard `*.velandinidev.com` ya está enrutado en el túnel, no necesitas crear ni editar ningún registro DNS ni ingress rule de Cloudflare para un proyecto nuevo — si el subdominio no resuelve, el problema está en Coolify/Traefik, no en Cloudflare.

## Paso 4 — Verificar Traefik antes de dar por bueno el deploy

Coolify genera las labels de Traefik automáticamente a partir de la config de la app, pero conviene confirmar:

- [ ] El puerto que expone el `EXPOSE` del Dockerfile coincide con el puerto configurado en Coolify (campo "Port" de la app). Si no coinciden, Traefik enruta al puerto equivocado y da 502.
- [ ] La app aparece en `docker ps` con estado `Up` (no `Restarting`) tras el deploy.
- [ ] `docker inspect <container> --format '{{json .Config.Labels}}'` incluye las labels `traefik.enable=true` y una regla de `Host` con el subdominio esperado.
- [ ] El contenedor está en la misma red Docker que Traefik (`docker network inspect <red-de-coolify>` y confirmar que el nuevo contenedor aparece listado).

Si algo de esto falla, pasa al skill `docker-debug` para el árbol de diagnóstico completo.

## Paso 5 — Logs y rollback si el deploy falla

- Ver logs del build/deploy: en la UI de Coolify, pestaña "Deployments" del proyecto -> abrir el deployment fallido -> ver el log completo del build.
- Ver logs del contenedor en vivo por CLI: `docker logs -f --tail 100 <container>`.
- Rollback rápido: en Coolify, pestaña "Deployments" -> elegir un deployment anterior exitoso -> "Redeploy". Esto reconstruye la imagen desde ese commit sin tocar la configuración actual de variables/dominio.
- Si el rollback por UI no está disponible o falla, hacer `git revert`/`git checkout` al commit bueno en el repo y forzar un nuevo deploy manual desde Coolify.
