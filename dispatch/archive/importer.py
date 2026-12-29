"""Retired overnight import. Snapshot quantities replace earlier values."""


def apply(rows):
    latest = {}
    for row in rows:
        key = row["job"]
        if row["revision"] > latest.get(key, {}).get("revision", 0):
            latest[key] = dict(row)
    return latest
