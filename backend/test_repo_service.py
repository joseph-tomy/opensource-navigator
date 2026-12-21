from services.repo_service import analyze_repository
from pprint import pprint

if __name__ == "__main__":
    report = analyze_repository(".")
    pprint(report)