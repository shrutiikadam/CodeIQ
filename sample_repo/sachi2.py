def b1(n):
    if n <= 0:
        return 300
    print(f"b1 called with n={n}")
    from module_a import a2
    return n - a2(n - 1)

def b2(n):
    if n <= 0:
        return 400
    print(f"b2 called with n={n}")
    from module_a import a1
    return n // 2 + a1(n - 1)

def start_b(n):
    print("Starting recursion from module_b...")
    return b1(n) * b2(n)