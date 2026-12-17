"""Small, single-operator demo access gate. Not a multi-tenant auth system."""
import base64
import binascii
import hmac
import os
import time
from collections import deque
from threading import Lock
from starlette.responses import JSONResponse

class DemoSecurity:
    def __init__(self, app):
        self.app = app
        self.calls = deque()
        self.lock = Lock()

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        path, method = scope['path'], scope['method']
        headers = dict(scope['headers'])
        async def reply(code, detail, extra=None):
            response = JSONResponse({'detail': detail}, status_code=code,
                headers={'Cache-Control':'no-store', **(extra or {})})
            await response(scope, receive, send)
        async def safe_send(message):
            if message['type'] == 'http.response.start':
                message['headers'] = [(k,v) for k,v in message.get('headers', []) if k.lower() != b'cache-control']
                message['headers'].extend([(b'cache-control', b'no-store'), (b'x-content-type-options', b'nosniff'), (b'x-frame-options', b'DENY'), (b'referrer-policy', b'no-referrer')])
            await send(message)
        if path == '/health' and method in ('GET','HEAD'):
            return await self.app(scope, receive, safe_send)
        user = os.getenv('AEGISOPS_DEMO_USER', '')
        password = os.getenv('AEGISOPS_DEMO_PASSWORD', '')
        required = (os.getenv('AEGISOPS_REQUIRE_AUTH','').lower() in ('1','true','yes')
                    or os.getenv('RENDER','').lower() == 'true' or bool(user or password))
        if required:
            if not user or ':' in user or len(password) < 24 or not user.isascii() or not password.isascii():
                return await reply(503, 'Demo access is not configured. Contact the operator.')
            try:
                scheme, encoded = headers.get(b'authorization', b'').split(None, 1)
                supplied = base64.b64decode(encoded, validate=True) if scheme.lower() == b'basic' else b''
            except (ValueError, binascii.Error):
                supplied = b''
            expected = (user + ':' + password).encode('ascii')
            if not hmac.compare_digest(supplied, expected):
                return await reply(401, 'Demo login required.', {'WWW-Authenticate':'Basic realm="AegisOps Demo", charset="UTF-8"'})
        if path.startswith('/api/') and method == 'POST':
            if headers.get(b'sec-fetch-site', b'') in (b'cross-site', b'same-site'):
                return await reply(403, 'Cross-origin API requests are not allowed.')
            if headers.get(b'content-type', b'').split(b';',1)[0].strip().lower() != b'application/json':
                return await reply(415, 'Use application/json.')
            if required:
                try:
                    limit = int(os.getenv('AEGISOPS_REQUESTS_PER_MINUTE','20'))
                    if not 1 <= limit <= 120: raise ValueError()
                except ValueError:
                    return await reply(503, 'Request limit is not configured correctly.')
                now = time.monotonic()
                with self.lock:
                    while self.calls and now - self.calls[0] >= 60:
                        self.calls.popleft()
                    blocked = len(self.calls) >= limit
                    if not blocked: self.calls.append(now)
                if blocked:
                    return await reply(429, 'Demo request limit reached.', {'Retry-After':'60'})
        return await self.app(scope, receive, safe_send)
