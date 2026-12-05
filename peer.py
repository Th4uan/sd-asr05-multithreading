"""Cliente e servidor com uma thread para cada requisição."""

import argparse
from concurrent.futures import Future
from threading import Thread

from benchmark import ThreadedServer, generate_load
from client import call
from server import Handler


def parallel_requests(destinations, count):
    pending = []
    for index, item in enumerate(generate_load(count)):
        host, port = destinations[index % len(destinations)]
        result = Future()

        def invoke(host=host, port=port, item=item, result=result):
            try:
                result.set_result(call(host, port, [item])["results"][0])
            except Exception as exc:
                result.set_exception(exc)

        worker = Thread(target=invoke)
        pending.append((host, port, item, result, worker))
        worker.start()

    for host, port, item, result, worker in pending:
        worker.join()
        print(f"{host}:{port} {item} -> {result.result()}")


def endpoint(value):
    try:
        host, port = value.rsplit(":", 1)
        port = int(port)
        if not host or not 1 <= port <= 65535:
            raise ValueError
        return host, port
    except ValueError:
        raise argparse.ArgumentTypeError("use host:porta") from None


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="mode", required=True)
    server_cli = commands.add_parser("server")
    server_cli.add_argument("--bind", type=endpoint, default=("127.0.0.1", 5678))
    client_cli = commands.add_parser("client")
    client_cli.add_argument("destinations", nargs="+", type=endpoint)
    client_cli.add_argument("--count", type=int, default=12, choices=range(1, 101), metavar="1..100")
    args = parser.parse_args()

    if args.mode == "server":
        with ThreadedServer(args.bind, Handler) as server:
            print(f"Servidor com threads em {server.server_address}", flush=True)
            server.serve_forever()
    else:
        parallel_requests(args.destinations, args.count)


if __name__ == "__main__":
    main()
