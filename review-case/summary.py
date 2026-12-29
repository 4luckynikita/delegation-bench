"""Candidate summary for the operations dashboard."""


def summarize(lines):
    active = [line for line in lines if not line["canceled"]]
    return {"count": len(active), "cents": sum(line["cents"] for line in lines)}
