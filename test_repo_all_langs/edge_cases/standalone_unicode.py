# No imports at all, multiple classes and methods
class Greeter:
    def hello(self, name: str) -> str:
        return f"héllo {name} — café 🚀"

    def goodbye(self, name: str) -> str:
        return f"bye {name}"


class MathBox:
    def add(self, a: int, b: int) -> int:
        return a + b

    def multiply(self, a: int, b: int) -> int:
        return a * b
