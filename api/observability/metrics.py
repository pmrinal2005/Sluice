from collections import Counter

stats = Counter()


def render():
    return "".join(f"sluice_{name} {v}\n" for name, v in stats.items())
