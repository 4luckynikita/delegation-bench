from summary import summarize

assert summarize([]) == {"count": 0, "cents": 0}
assert summarize([{"cents": 800, "canceled": False}]) == {"count": 1, "cents": 800}
print("passed")
