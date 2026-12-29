"""Replay captured webhook deliveries against an empty desk."""
from service.intake import receive
from service.ledger import Ledger
from samples import delivery

stream = [
    delivery("r1", "east", "17", "e1", 4, 8),
    delivery("r2", "east", "17", "e1", 4, 8),
    delivery("r3", "west", "17", "e1", 3, 6),
    delivery("r4", "east", "17", "e2", 2, -3),
    delivery("r4", "east", "17", "e2", 2, -3),
]
desk = Ledger()
for item in stream:
    accepted = receive(desk, item)
    print(item["receipt"], accepted, desk.read("east", "17"), desk.read("west", "17"))
