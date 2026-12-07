"""Evidence-only GET server while CLI owns supervisors. No job writes/recovery."""
from contextlib import asynccontextmanager

import uvicorn
from fastapi.responses import JSONResponse
from wave_twin.api import create_app

app = create_app()
# Reported by /api/app/status so the UI can disable job controls explicitly.
app.state.read_only = True


@asynccontextmanager
async def readonly(_app):
    yield


app.router.lifespan_context = readonly


@app.middleware('http')
async def get_only(request, call_next):
    if request.method not in ('GET', 'HEAD', 'OPTIONS'):
        return JSONResponse({'detail':'Read-only evidence server; run the normal API for jobs'},405)
    return await call_next(request)


if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=8017)
