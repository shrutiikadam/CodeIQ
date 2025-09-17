def a1(n):
    if n <= 0:
        return 100
    print(f"a1 called with n={n}")
    # delayed import to avoid circular import issues
    from module_b import b1
    return n + b1(n - 1)

def a2(n):
    if n <= 0:
        return 200
    print(f"a2 called with n={n}")
    from module_b import b2
    return n * b2(n - 1)

def start_a(n):
    print("Starting recursion from module_a...")
    return a1(n) + a2(n)
