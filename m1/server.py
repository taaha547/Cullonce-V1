"""Private hosting boundary for the unchanged Facet ASGI application."""
import argparse

from api import create_app
from api.auth import decode_access_token
from starlette.responses import JSONResponse


def application():
    app = create_app()

    @app.middleware('http')
    async def private_gate(request, call_next):
        # Some upstream read endpoints intentionally allow anonymous browsing.
        # This desktop adapter requires a valid human token for every such read.
        if request.method == 'POST' and request.url.path in ('/api/auth/login', '/api/auth/edition/login'):
            return await call_next(request)
        authorization = request.headers.get('authorization', '')
        token = authorization[7:] if authorization.startswith('Bearer ') else ''
        payload = decode_access_token(token) if token else None
        if not payload or payload.get('purpose') or payload.get('role') == 'share_client':
            return JSONResponse({'detail': 'Private runtime authentication required'}, status_code=401)
        if request.method not in ('GET', 'HEAD') and (request.method, request.url.path) not in {
            ('POST', '/api/scan/start'), ('POST', '/api/scan/cancel'), ('POST', '/api/culling/plan'),
            ('POST', '/api/comparison/submit'), ('POST', '/api/photos/keeper_hints'),
            ('POST', '/api/photos/capture_date/preview'), ('POST', '/api/photos/capture_date/apply')
        }:
            return JSONResponse({'detail': 'Operation outside approved adapter scope'}, status_code=403)
        return await call_next(request)

    return app


if __name__ == '__main__':
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, required=True)
    args = parser.parse_args()
    uvicorn.run(application(), host='127.0.0.1', port=args.port,
                access_log=False, timeout_graceful_shutdown=5)
