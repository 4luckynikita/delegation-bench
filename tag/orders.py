"""The JSON body of POST /api/orders goes directly to accept."""


def accept(payload):
    job = {"order": payload["order"]}
    return receipt(job)


def receipt(job):
    return {"id": job["order"], "display": job.get("tag") or "untagged"}
