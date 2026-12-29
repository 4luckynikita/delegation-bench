from service.ordering import position, visible


def page(rows, workspace, after, limit):
    ordered = sorted(rows, key=position)
    remaining = [r for r in ordered if after is None or r["revision"] > after[0]]
    return [r for r in remaining[:limit] if visible(r, workspace)]
