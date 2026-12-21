from pprint import pprint

from ranking.ranking_engine import rank_repository

if __name__ == "__main__":
    report = rank_repository(
        ".",
        "Login fails after password reset"
    )
    pprint(report)