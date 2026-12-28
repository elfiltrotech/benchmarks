import json

raw = '[{"name":"a","price":12,"active":true},{"name":"b","price":7,"active":false},{"name":"c","price":20,"active":true}]'
items = json.loads(raw)
active = [item for item in items if item["active"]]
active.sort(key=lambda item: item["price"], reverse=True)
result = {
    "names": [item["name"].upper() for item in active],
    "total": sum(item["price"] for item in active),
    "count": len(active),
}
print(json.dumps(result, sort_keys=True))
