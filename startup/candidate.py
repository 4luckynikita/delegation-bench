def boot(client):
    client.get("/startup")
    if not client.ready:
        client.get("/startup")
    client.log("startup scheduled")
