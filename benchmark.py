"""Compara três configurações usando a mesma calculadora e a mesma carga."""

import argparse
from concurrent.futures import Future
import csv
import random
import socketserver
from statistics import median
from threading import Thread
from time import perf_counter, sleep

from client import call
from protocol import calculate
from server import CalculatorServer, Handler


class ThreadedServer(socketserver.ThreadingMixIn, CalculatorServer):
    pass


def generate_load(count):
    randomizer = random.Random(344)
    operations = ["add", "subtract", "multiply", "divide"]
    return [
        {
            "op": randomizer.choice(operations),
            "a": randomizer.randint(1, 1000),
            "b": randomizer.randint(1, 1000),
        }
        for _ in range(count)
    ]


def start_call(fn, item):
    result = Future()

    def invoke():
        try:
            result.set_result(fn(item))
        except Exception as exc:
            result.set_exception(exc)

    thread = Thread(target=invoke)
    thread.start()
    return thread, result


def submit(fn, load, threaded_client, batch_size, expected):
    if not threaded_client:
        assert [fn(item) for item in load] == expected
        return

    for start in range(0, len(load), batch_size):
        pending = [start_call(fn, item) for item in load[start:start + batch_size]]
        for thread, _ in pending:
            thread.join()
        actual = [result.result() for _, result in pending]
        assert actual == expected[start:start + batch_size]


def measure(load, expected, threaded_client, threaded_server, batch_size, delay):
    class MeasuredHandler(Handler):
        def handle(self):
            # Emula o tempo fixo de espera por I/O em cada requisição.
            if delay:
                sleep(delay)
            super().handle()

    server_type = ThreadedServer if threaded_server else CalculatorServer
    with server_type(("127.0.0.1", 0), MeasuredHandler) as server:
        server_thread = Thread(target=server.serve_forever)
        server_thread.start()

        def query(item):
            return call(*server.server_address, [item])["results"][0]

        try:
            # Aquecimento e validação fora da janela cronometrada.
            submit(query, load[:32], threaded_client, batch_size, expected[:32])
            start = perf_counter()
            submit(query, load, threaded_client, batch_size, expected)
            return perf_counter() - start
        finally:
            server.shutdown()
            server_thread.join()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--delay-ms", type=float, default=0)
    parser.add_argument("--output", default="resultados.csv")
    args = parser.parse_args()
    if min(args.count, args.repeat, args.batch) <= 0 or not 0 <= args.delay_ms <= 1000:
        parser.error("use contagens positivas e atraso entre 0 e 1000 ms")

    load = generate_load(args.count)
    expected = [calculate(item) for item in load]
    modes = [
        ("sequencial", False, False),
        ("threads-no-servidor", False, True),
        ("threads-nos-dois", True, True),
    ]
    timings = {label: [] for label, _, _ in modes}
    with open(args.output, "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["modo", "repeticao", "requisicoes", "atraso_ms", "segundos", "req_s"])
        for run in range(args.repeat):
            rotation = run % len(modes)
            for label, client_threads, server_threads in modes[rotation:] + modes[:rotation]:
                elapsed = measure(
                    load, expected, client_threads, server_threads, args.batch, args.delay_ms / 1000
                )
                timings[label].append(elapsed)
                writer.writerow([label, run + 1, args.count, args.delay_ms, elapsed, args.count / elapsed])

    for name, durations in timings.items():
        elapsed = median(durations)
        print(f"{name}: mediana {elapsed:.4f} s; {args.count / elapsed:.1f} req/s")


if __name__ == "__main__":
    main()
