from service.events import parse


def receive(ledger, envelope):
    receipt = envelope["receipt"]
    event = parse(envelope["body"])
    return ledger.apply(receipt, event)


def replay(ledger, envelopes):
    return sum(receive(ledger, envelope) for envelope in envelopes)
