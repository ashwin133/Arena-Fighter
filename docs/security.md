# Security Notes

Secrets & env
- Keep `JWT_SECRET` and `SERVICE_SECRET` out of the repository. Use a `.env` for local dev (not committed) or a secrets manager in production.

Auth patterns
- Use JWTs for API auth (access_token) and short-lived game tokens for WebSocket auth.
- Validate tokens locally on the game server using the same `JWT_SECRET`.

Service authentication
- Use `X-SERVICE-SECRET` header to authenticate game server → backend run completion requests. Backend must validate this header value against `SERVICE_SECRET`.

Input validation
- Always clamp numeric values and reject NaN/Inf values.
- Rate-limit client messages (e.g., ignore >120 INPUT msgs/sec) to mitigate abuse.

Transport
- Use TLS / `wss://` in production. For local dev, `ws://` is acceptable.
- TODO: implement HTTPS/TLS termination (nginx or load balancer) and `wss://` for production deployments.
