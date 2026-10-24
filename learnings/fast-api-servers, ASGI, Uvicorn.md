# ASGI / FastAPI / Uvicorn

Topic: web framework runtime (ASGI) and dev tooling.
HTTP and WebSocket background
- HTTP is a request/response protocol: the client opens a TCP connection, sends a request, and receives a response; the connection may be reused but the model is still discrete requests.
- WebSockets start as an HTTP upgrade request; the server accepts and switches the connection to a bidirectional message stream.
- After upgrade, both sides can send messages at any time; this is a long-lived, stateful connection.
- ASGI models HTTP and WebSocket as different `scope["type"]` values with different event streams.
- Uvicorn translates raw network I/O into ASGI events for HTTP and WebSocket, and passes them to the app.

WSGI background
- WSGI (Web Server Gateway Interface) is the classic Python server/app interface for HTTP.
- A WSGI app is a callable: `app(environ, start_response)` that returns an iterable body.
- It is synchronous and request/response scoped, so no native WebSockets or streaming without server-specific extensions.
- Concurrency is process/thread based; blocking work consumes a worker.
- ASGI generalizes the interface to async and multiple protocol types while keeping the server/app separation idea.

ASGI fundamentals
- ASGI is the async successor to WSGI and defines how servers talk to Python apps.
- An ASGI app is a callable: `app(scope, receive, send)` where:
  - `scope` describes the connection (type, headers, path, client, etc.).
  - `receive` yields inbound events (HTTP request body chunks, WS messages).
  - `send` emits outbound events (HTTP response, WS frames).
- The ASGI server (Uvicorn) calls the app callable; your framework (FastAPI/Starlette) exposes it.
- Uvicorn creates a new task per connection and invokes the app with that connection’s scope.
- `receive`/`send` are async callables backed by the server’s networking layer; the app awaits `receive()` for inbound events and awaits `send(...)` to write outbound events.
- The call happens in the server worker process where the event loop is running; it is not called by user code directly.
- Connection flow (clear mental model):
  - Client connects to Uvicorn (TCP socket).
  - Uvicorn accepts the socket and parses the HTTP/WebSocket handshake.
  - Uvicorn builds the ASGI `scope` with connection details.
  - Uvicorn invokes the app: `await app(scope, receive, send)`.
  - The app reads events via `receive()` and writes via `send()`.
- ASGI supports long-lived connections (WebSockets) and background tasks naturally.
- Concurrency model is cooperative: a single event loop handles many tasks; blocking work must be offloaded or it stalls the loop.




FastAPI fundamentals
- FastAPI builds on Starlette (ASGI framework) and Pydantic for validation/serialization.
- Route handlers are normal Python functions (sync or async) that FastAPI adapts to ASGI.
- Dependencies are a first-class concept for cross-cutting concerns (auth, DB sessions).
- Lifespan hooks (`startup`/`shutdown`) are ASGI-native and run once per process.
- FastAPI is framework code; it does not open sockets or manage the event loop by itself.

Uvicorn fundamentals
- Uvicorn is an ASGI server: it owns the event loop, sockets, and network I/O.
- It loads your ASGI app (e.g., `app.main:app`) and drives it via ASGI calls.
- Each worker process has its own event loop and runs the app independently.
- Uvicorn can serve HTTP and WebSockets; it translates network frames into ASGI events.

Uvicorn reload behavior (dev)
- With `--reload`, there are two processes:
  - Reloader process: watches files and restarts the server when changes are detected.
  - Server process: runs the ASGI app and handles requests/WebSockets.
- Only the server process handles traffic; the reloader is control-plane only.
- Without `--reload`, only the server process runs.
- Reload is for development; in production you typically run multiple workers (e.g., `--workers`) or use Gunicorn with Uvicorn workers.

Operational notes for senior engineers
- One event loop per worker: scale with more workers if you need CPU parallelism.
- For CPU-heavy workloads, push work to separate processes or queues.
- For WebSockets, each connection is tied to a worker process; plan for sticky routing if stateful.
- Graceful shutdown matters: use lifespan hooks and signal handling to close sockets cleanly.
