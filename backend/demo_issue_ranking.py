"""
backend/demo_issue_ranking.py

Demonstrates file ranking when given a repository path/URL and an issue description.
"""

from ranking.ranking_engine import rank_repository_hybrid


def main():
    repo_path = "."
    issue = "Where is password reset and user authentication handled?"

    print("==================================================")
    print("OPENSOURCE NAVIGATOR — ISSUE-BASED REPOSITORY FILE RANKING")
    print("==================================================")
    print(f"Repository: '{repo_path}'")
    print(f"Issue Query: '{issue}'")
    print("==================================================\n")

    results = rank_repository_hybrid(repo_path, query=issue, top_k=5)

    print(f"Found {len(results)} Ranked File Matches:\n")
    for idx, res in enumerate(results, 1):
        print(f"Rank #{idx}: {res.get('file')}")
        print(f"   Symbol: {res.get('symbol')} ({res.get('type')})")
        print(f"   Final Hybrid Score: {res.get('final_score')}")
        bd = res.get('score_breakdown', {})
        print(f"   Score Breakdown: 0.6 * Semantic({bd.get('semantic_score')}) + 0.2 * AST({bd.get('existing_score')}) + 0.2 * Graph({bd.get('graph_relevance')})")
        ctx = res.get('graph_context', {})
        print(f"   Connected Imports: {ctx.get('imports', [])}")
        print(f"   Connected Calls: {ctx.get('calls', [])}\n")


if __name__ == "__main__":
    main()
