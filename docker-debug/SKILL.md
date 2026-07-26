---
name: docker-debug
description: Diagnóstico rápido cuando un servicio desplegado con Coolify/Docker/Traefik en velandinidev.com se cae o falla. Usa este skill cuando el usuario reporte "se cayó tal subdominio", "502 en producción", "el contenedor no responde", "el deploy falló y no sé por qué", o pida revisar logs/estado de un servicio en su servidor. Incluye un árbol de decisión paso a paso, comandos rápidos de Docker (logs, inspect, network), y los incidentes ya conocidos de este servidor (loop de redirección SSL por esquema mal configurado en Coolify).
---

# Diagnóstico de Docker / Traefik

Responde siempre en español, independientemente del idioma en que el usuario escriba.

## Árbol de decisión

Sigue este orden — cada pregunta descarta una capa completa antes de bajar a la siguiente:

```
1. ¿El contenedor está corriendo?
   docker ps -a | grep <nombre-del-proyecto>
   ├─ No aparece / está "Exited" o en loop de "Restarting"
   │  → El problema es el contenedor mismo. Ver logs (sección "Comandos rápidos").
   │    Causas típicas: falta una variable de entorno, el comando de arranque
   │    falla, healthcheck mal configurado, puerto interno equivocado.
   │
   └─ Está "Up"
      ↓
2. ¿Responde en su puerto interno?
   docker exec -it <container> wget -qO- http://localhost:<PUERTO> (o curl si está disponible)
   ├─ No responde / conexión rechazada
   │  → La app "está corriendo" pero el proceso no escucha en el puerto esperado.
   │    Revisar que el puerto del EXPOSE del Dockerfile y el que configuraste
   │    en Coolify sean el mismo, y que la app escuche en 0.0.0.0, no en 127.0.0.1.
   │
   └─ Responde bien internamente
      ↓
3. ¿Traefik lo ve?
   docker inspect <container> --format '{{json .Config.Labels}}'
   docker network inspect <red-de-coolify>   (confirmar que el contenedor está listado)
   ├─ Sin labels de Traefik / contenedor no está en la red de Traefik
   │  → Coolify no generó las labels correctamente o el contenedor quedó en
   │    otra red. Revisar la config de dominio/puerto en Coolify y redeploy.
   │
   └─ Labels correctas y en la red correcta
      ↓
4. ¿El dominio resuelve y llega hasta Traefik?
   curl -I https://<subdominio>.velandinidev.com
   → Si da 502: Traefik ve el servicio pero no puede conectarse a él (volver
     al paso 2, probablemente el puerto configurado en Coolify no es el real).
   → Si da error de SSL/certificado o loop de redirección: ver "Incidentes
     conocidos" abajo.
   → Si ni siquiera conecta: revisar el estado del túnel de Cloudflare
     (cloudflared) en el servidor, no es un problema de Docker.
```

## Comandos rápidos

| Qué necesitas | Comando |
|---|---|
| Ver todos los contenedores (incluidos caídos) | `docker ps -a` |
| Logs en vivo, últimas 100 líneas | `docker logs -f --tail 100 <container>` |
| Logs de un momento específico (deploy anterior) | `docker logs --since 30m <container>` |
| Inspeccionar config completa (puertos, labels, red, env) | `docker inspect <container>` |
| Ver solo las labels de Traefik | `docker inspect <container> --format '{{json .Config.Labels}}'` |
| Listar redes Docker | `docker network ls` |
| Ver qué contenedores están en una red | `docker network inspect <red>` |
| Entrar al contenedor a probar algo desde adentro | `docker exec -it <container> sh` |
| Ver uso de recursos (¿se quedó sin memoria?) | `docker stats --no-stream` |

## 502 en Traefik — causas más comunes

Un 502 significa "Traefik encontró la ruta pero el backend no respondió como esperaba". Casi siempre es una de estas cuatro cosas, en orden de frecuencia:

1. El contenedor está reiniciándose en loop (ver paso 1 del árbol).
2. El puerto configurado en Coolify no es el puerto real en el que escucha la app (paso 2).
3. La app tarda mucho en arrancar (cold start) y Traefik la consulta antes de que esté lista — revisar si hay healthcheck configurado y si el `start_period` es muy corto.
4. El contenedor quedó fuera de la red Docker que usa Traefik, normalmente por un cambio manual de configuración de red en Coolify (paso 3).

## Incidentes conocidos de este servidor

### Loop de redirección SSL

**Causa:** al configurar el dominio de un proyecto en Coolify se dejó con esquema `http://` (o sin esquema) en vez de `https://`, mientras el contenedor —como es típico en un Dockerfile con nginx o un build estático— expone el puerto 80 internamente. Traefik y Cloudflare Tunnel terminan compitiendo por decidir quién fuerza el redirect a HTTPS, y el navegador entra en loop.

**Fix:** en Coolify, el campo de dominio siempre debe llevar el esquema `https://{proyecto}.velandinidev.com` explícito, sin importar que el contenedor escuche en el puerto 80/3000/etc. internamente — ese puerto es solo el destino interno al que Traefik conecta; el esquema del dominio es lo que le dice a Traefik cómo debe presentarse hacia afuera. Ver skill `coolify-deploy`, Paso 3, para el detalle al desplegar un proyecto nuevo y evitar que esto vuelva a pasar.

### Suspensión por tapa cerrada (lid-suspend) — resuelto, histórico

En algún momento el servidor corría en un laptop que se suspendía al cerrar la tapa, causando caídas. **Ya no aplica** — el servidor actual corre 24/7 sin este problema. Se deja como referencia por si en el futuro se vuelve a usar un laptop como servidor: el fix estándar es poner `HandleLidSwitch=ignore` (y `HandleLidSwitchExternalPower=ignore` si aplica) en `/etc/systemd/logind.conf` y reiniciar `systemd-logind`.
