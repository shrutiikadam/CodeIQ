def add(a, b):
    """Add two numbers."""
    return a + b

def sum3(a, b, c):
    return add(add(a, b), c)

class Math:
    def mul(self, x, y):
        return x * y
    def square(self, z):
        return self.mul(z, z)

