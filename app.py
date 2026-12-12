import json
import os

os.environ['GRADIO_SSR_MODE'] = 'false'

try:
    import spaces  # hanya ada di Hugging Face; harus diimpor sebelum gradio
except ImportError:
    spaces = None

from fastapi import Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from gradio import Server

from server import ROOT, act, con, init, state

if spaces:
    # ZeroGPU mewajibkan minimal satu fungsi GPU. Fungsi ini tidak pernah dipanggil.
    @spaces.GPU
    def _gpu_placeholder():
        return None

app = Server()
demo = app  # nama yang dicari mode hot reload di Spaces
app.add_middleware(
    CORSMiddleware,
    allow_origins=['https://qudn1m.github.io'],
    allow_methods=['GET', 'POST'],
    allow_headers=['Content-Type'],
)
app.mount('/assets', StaticFiles(directory=ROOT / 'assets'), name='assets')


@app.get('/')
def home():
    return FileResponse(ROOT / 'index.html')


@app.get('/api/state')
def api_state():
    c = con()
    try:
        return state(c)
    finally:
        c.close()


def run_action(name, data):
    c = con()
    try:
        with c:
            return act(c, name, data)
    finally:
        c.close()


@app.post('/api/{name}')
async def api_action(name: str, request: Request):
    try:
        data = json.loads(await request.body())
        return await run_in_threadpool(run_action, name, data)
    except Exception as e:
        return JSONResponse({'error': str(e)}, status_code=400)


if __name__ == '__main__':
    init()
    app.launch(show_error=True, ssr_mode=False)
