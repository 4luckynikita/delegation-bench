from orders import accept

for data in [{"order": "s17", "tag": "lilac"}, {"order": "s18"}]:
    print(data, "=>", accept(data))
