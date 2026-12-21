# Tests async def, nested functions, and class methods in ast_parser.py
from . import empty


async def fetch_async(url: str) -> str:
    def inner_helper(x: str) -> str:
        return x.strip()
    return inner_helper(url)


class OuterClass:
    def method_one(self):
        return 1

    async def method_two(self):
        return 2
