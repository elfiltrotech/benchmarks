def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a

values = [fib(i) for i in range(30)]
squares = sum(v * v for v in values)
print(values[-1], squares, sum(values))
