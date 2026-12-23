"""Run the installed shop with its existing per-user data and a single local service."""
import ctypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import http.client
import json
import os
import socket
import sys
import webbrowser

PRACTICE = '--practice' in sys.argv
PORT = 8745 if PRACTICE else 8741
URL = f'http://127.0.0.1:{PORT}'
QUIET = '--quiet' in sys.argv


def message(text):
    if os.getenv('SHOP_TEST'):
        raise RuntimeError(text)
    if not QUIET:
        ctypes.windll.user32.MessageBoxW(None, text, 'Saurabh Stationery 0.6.1', 48)


def previous_service():
    client = http.client.HTTPConnection('127.0.0.1', PORT, timeout=5)
    try:
        client.request('GET', '/version')
        reply = client.getresponse()
        if reply.status != 200:
            return False
        info = json.loads(reply.read(1024))
        if info != {'version':'0.6.1', 'installed':True, 'practice':PRACTICE}:
            return False
        if '--stop' in sys.argv:
            client.request('POST', '/stopDesktop', b'{}', {'X-Shop':'local','Origin':URL})
            return client.getresponse().status == 200
        if not QUIET and not os.getenv('SHOP_TEST'):
            webbrowser.open(URL)
        return True
    except (OSError, ValueError, http.client.HTTPException):
        return False
    finally:
        client.close()


class ShopServer(ThreadingHTTPServer):
    # Windows allows two HTTPServer instances to bind the same port with SO_REUSEADDR.
    allow_reuse_address = False
    allow_reuse_port = False

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def start():
    if '--stop' in sys.argv:
        previous_service()
        return
    # Claim the service port before shop initialization can touch an existing ledger.
    try:
        server = ShopServer(('127.0.0.1', PORT), BaseHTTPRequestHandler)
    except OSError:
        if not previous_service():
            message("An earlier version or another program is using port " + str(PORT) +
                    ". Use the old Start menu shortcut to stop its background service, then reopen 0.6.1. "
                    "If it starts automatically, disable its old sign-in shortcut.")
        return
    sys.argv.append('--installed')
    import shop
    server.RequestHandlerClass = shop.Handler
    shop.serve(server)


if __name__ == '__main__':
    try:
        start()
    except Exception as exc:
        if os.getenv('SHOP_TEST'):
            raise
        message("Couldn't open the shop. " + str(exc)[:240])
