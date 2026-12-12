import os
from http.server import ThreadingHTTPServer
from server import init, S

if __name__ == '__main__':
    init()
    port = int(os.environ.get('PORT') or os.environ.get('GRADIO_SERVER_PORT') or 7860)
    print(f'Smailo aktif di port {port}')
    ThreadingHTTPServer(('0.0.0.0', port), S).serve_forever()
