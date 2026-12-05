"""Cliente de uma ou mais operações por requisição."""

import argparse
import json
import socket

from protocol import OPERATIONS, encode_frame, read_frame


def call(host, port, operations):
    with socket.create_connection((host, port), timeout=5) as connection:
        connection.sendall(encode_frame({"operations": operations}))
        with connection.makefile("rb") as response_stream:
            return read_frame(response_stream)


def parse_operation(value):
    try:
        name, left, right = value.split(":")
        if name not in OPERATIONS:
            raise ValueError
        return {"op": name, "a": float(left), "b": float(right)}
    except ValueError:
        raise argparse.ArgumentTypeError("use operacao:a:b, por exemplo add:2:3") from None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5678)
    parser.add_argument("operations", nargs="+", type=parse_operation)
    args = parser.parse_args()
    print(json.dumps(call(args.host, args.port, args.operations), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
