class Ledger:
    def __init__(self):
        self._seen = set()
        self._rows = {}

    def apply(self, receipt, event):
        if receipt in self._seen:
            return False
        self._seen.add(receipt)
        key = event.job
        units, rev = self._rows.get(key, (0, 0))
        self._rows[key] = (units + event.delta, event.revision)
        return True

    def read(self, workspace, job):
        return self._rows.get(job, (0, 0))
