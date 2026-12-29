from typing import NamedTuple


class Event(NamedTuple):
    workspace: str
    job: str
    event_id: str
    revision: int
    delta: int


def parse(body):
    return Event(
        body["workspace"],
        body["job"],
        body["id"],
        int(body["revision"]),
        int(body["delta"]),
    )
