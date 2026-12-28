text = """api GET 200
db POST 500
api GET 200
cache GET 404
db GET 200"""
counts = {}
errors = []
for line in text.splitlines():
    service, method, status = line.split()
    counts[service] = counts.get(service, 0) + 1
    if int(status) >= 400:
        errors.append(f"{service}:{status}")
print(",".join(f"{k}={counts[k]}" for k in sorted(counts)))
print("|".join(errors))
