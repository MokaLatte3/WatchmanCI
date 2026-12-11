import argparse
import sys
from datetime import datetime

import config
import github_client
import history
import notifier
import webex_client


def build_parser():
    parser = argparse.ArgumentParser(
        prog="watchman-ci",
        description="Post a Jenkins build result to Webex.",
    )
    parser.add_argument("--status", required=True, choices=["SUCCESS", "FAILURE"])
    parser.add_argument("--job", required=True)
    parser.add_argument("--build", required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--duration-ms", required=True, type=int)
    parser.add_argument("--url", required=True)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    # Jenkins gives the branch as origin/main, we only want main
    branch = args.branch
    if branch.startswith("origin/"):
        branch = branch[len("origin/"):]

    repo = config.get_setting("GITHUB_REPO", "N/A")
    commit = github_client.get_commit_info(repo, args.sha)
    duration_s = round(args.duration_ms / 1000, 1)

    text = notifier.format_build_message(
        args.status, args.job, args.build, branch, commit, duration_s, args.url
    )
    sent = webex_client.send_message(text)

    # save the build even if the Webex message failed
    history.record_build({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "job": args.job,
        "build": args.build,
        "status": args.status,
        "branch": branch,
        "sha": commit.get("sha", args.sha[:7]),
        "author": commit.get("author", "N/A"),
        "message": commit.get("message", "N/A"),
        "duration_s": duration_s,
    })

    if sent:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())