"""Servidor da calculadora remota sobre sockets TCP."""

import argparse
import socketserver

from protocol import dispatch, encode_frame, read_frame


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(5)
        try:
            request = read_frame(self.rfile)
            response = dispatch(request)
            frame = encode_frame(response)
        except (UnicodeError, ValueError) as exc:
            frame = encode_frame({"error": str(exc)})
        except OSError:
            return

        try:
            self.wfile.write(frame)
        except OSError:
            return


class CalculatorServer(socketserver.TCPServer):
    allow_reuse_address = True
    request_queue_size = 256


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5678)
    args = parser.parse_args()
    with CalculatorServer((args.host, args.port), Handler) as server:
        print(f"Servidor em {server.server_address}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
