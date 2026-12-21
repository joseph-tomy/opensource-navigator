# Tests converter.py str.rstrip('.py') bug: 'edge_cases/copy.py' -> 'edge_cases.co'!
class Copier:
    def clone(self):
        return self


def copy_item(item):
    return item
