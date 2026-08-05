# Nginx / Reverse Proxy

Purpose
- Fronts the services in dev/prod and routes traffic to appropriate services.

Routing rules (MVP)
- `/api/` -> backend (FastAPI)
- `/ws` -> game_server (WebSocket path). Nginx must forward `Upgrade` and `Connection` headers.
- `/` -> serve the compiled Vite application from the Nginx image.
- `/assets/` -> serve hashed Vite assets with immutable caching.
- `/client/` -> SPA fallback to the same application for backwards compatibility.

Config file
- `nginx/default.conf` is the active config used by docker-compose.
- `nginx/Dockerfile` builds the React client and copies only `client/dist/` into
  the runtime image.

Key config notes
- Ensure `proxy_http_version 1.1;` and set `proxy_set_header Upgrade $http_upgrade;` and `proxy_set_header Connection "Upgrade";` for WebSockets.

Ports
- Public port (dev): 8080
