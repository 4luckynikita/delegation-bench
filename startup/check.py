"""Deterministic replay. Advance time only when a request is issued."""

import baseline
import candidate


class Client:
    def __init__(self, latency):
        self.latency = latency
        self.clock = 0
        self.ready = False
        self.requests = []

    def get(self, path):
        self.requests.append((self.clock, path))
        self.clock += 1
        if self.clock >= self.latency:
            self.ready = True

    def log(self, message):
        print("log", message)


for version in (baseline, candidate):
    for ticks in (1, 4):
        mock = Client(ticks)
        version.boot(mock)
        print(
            version.__name__,
            ticks,
            mock.requests,
            "PASS" if len(mock.requests) == 1 else "FAIL",
        )
