from starlette.responses import JSONResponse


MAX_REQUEST_BYTES = 1_048_576


class RequestSizeLimitMiddleware:
    """Reject oversized HTTP bodies, including chunked requests without a length header."""

    def __init__(self, app, max_bytes: int = MAX_REQUEST_BYTES):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        raw_length = headers.get(b"content-length")
        if raw_length:
            try:
                if int(raw_length) > self.max_bytes:
                    await self._reject(scope, receive, send, 413, "Request body exceeds the 1 MiB limit.")
                    return
            except ValueError:
                await self._reject(scope, receive, send, 400, "Invalid Content-Length header.")
                return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise _RequestTooLarge
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _RequestTooLarge:
            await self._reject(scope, receive, send, 413, "Request body exceeds the 1 MiB limit.")

    @staticmethod
    async def _reject(scope, receive, send, status_code: int, message: str):
        response = JSONResponse(
            status_code=status_code,
            content={"detail": message},
            headers={
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'self'",
            },
        )
        await response(scope, receive, send)


class _RequestTooLarge(Exception):
    pass
