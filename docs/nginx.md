# Nginx / Reverse Proxy

Purpose
- Fronts the services in dev/prod and routes traffic to appropriate services.

Routing rules (MVP)
- `/api/` -> backend (FastAPI)
- `/ws` -> game_server (WebSocket path). Nginx must forward `Upgrade` and `Connection` headers.
- `/` -> serve frontend static files (Vite build output) if present.

Key config notes
- Ensure `proxy_http_version 1.1;` and set `proxy_set_header Upgrade $http_upgrade;` and `proxy_set_header Connection "Upgrade";` for WebSockets.

Ports
- Public port (dev): 8080
