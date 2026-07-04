import argparse
from agent.core import run_to_string


def main():
    parser = argparse.ArgumentParser(description="GitHub PR Intelligence Agent")
    parser.add_argument("owner", help="GitHub repo owner (e.g. torvalds)")
    parser.add_argument("repo", help="GitHub repo name (e.g. linux)")
    parser.add_argument("goal", help='What you want to know (e.g. "Show all open PRs")')
    args = parser.parse_args()

    print(run_to_string(goal=args.goal, owner=args.owner, repo=args.repo))


if __name__ == "__main__":
    main()
