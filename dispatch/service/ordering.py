def position(row):
    return row["revision"], row["job"]


def visible(row, workspace):
    return row["workspace"] == workspace and not row["archived"]
