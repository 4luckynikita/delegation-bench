def delivery(receipt, workspace, job, event_id, revision, delta):
    return dict(
        receipt=receipt,
        body=dict(
            workspace=workspace, job=job, id=event_id, revision=revision, delta=delta
        ),
    )


def row(workspace, job, revision, archived=False):
    return dict(workspace=workspace, job=job, revision=revision, archived=archived)
