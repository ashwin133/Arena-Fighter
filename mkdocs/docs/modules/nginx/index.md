# Nginx

Nginx acts as the reverse proxy and static file server for all Arena Fighter services.

## Routing Rules

```mermaid
graph LR
    Browser["Browser :8080"]

    subgraph "Nginx"
        API["/api/*"]
        WS["/ws"]
        Docs["/docs/"]
        Static["/ (static)"]
    end

    Backend["Backend :8000"]
    GameServer["Game Server :8001"]
    DocsService["MkDocs :8085"]
    Files["Compiled Vite assets"]

    Browser --> API --> Backend
    Browser --> WS --> GameServer
    Browser --> Docs --> DocsService
    Browser --> Static --> Files
```

| Route | Target | Method |
|-------|--------|--------|
| `/api/*` | `http://backend:8000` | `proxy_pass` |
| `/ws` | `http://game_server:8001/ws` | `proxy_pass` + WS upgrade |
| `/docs/` | `http://docs:8085/` | `proxy_pass` + WS upgrade (for live reload) |
| `/assets/` | Hashed Vite assets | immutable cache |
| `/client/` | Vite SPA compatibility path | `try_files` |
| `/` | Static files | `try_files` |

## WebSocket Proxy

The `/ws` location requires special headers for WebSocket upgrade:

```nginx
location /ws {
    proxy_pass http://game_server:8001/ws;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "Upgrade";
    proxy_set_header Host $host;
}
```

## Static File Serving

`nginx/Dockerfile` compiles the client in a Node build stage and copies `dist/`
into the final Nginx image. The HTML shell is served without caching, while hashed
`/assets/` files use a one-year immutable cache. `/client/` remains a compatibility
path with an SPA fallback.

## Configuration File

The active configuration is baked from `nginx/default.conf` during image build.

## Port

| Environment | Port |
|------------|------|
| Internal | 80 |
| External (Docker) | 8080 |

## Key Settings

- `absolute_redirect off` — Prevents nginx from including the port in redirect URLs
- `try_files $uri /index.html` — SPA-style fallback for the client
