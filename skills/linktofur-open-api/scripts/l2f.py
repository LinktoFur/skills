#!/usr/bin/env python3
"""Read-only client for the LinktoFur open API (stdlib only, Python 3.9+).

Reads the key from LINKTOFUR_API_KEY and the site from LINKTOFUR_BASE_URL
(default https://www.linktofur.net). Prints the JSON body on success; on an
error prints "HTTP <code>: <message>" to stderr and exits 1.
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE_URL = "https://www.linktofur.net"
API_PREFIX = "/api/v1"
USER_AGENT = "linktofur-open-api-skill/1.0"
TIMEOUT_SECONDS = 30
MAX_ATTEMPTS = 3
DEFAULT_RETRY_SECONDS = 1.0
MAX_RETRY_SECONDS = 30.0
RETRYABLE_STATUSES = {429, 502, 503, 504}


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.message = message


def retry_delay_seconds(error):
    header = error.headers.get("Retry-After") if error.headers else None
    try:
        seconds = float(header) if header else DEFAULT_RETRY_SECONDS
    except ValueError:
        seconds = DEFAULT_RETRY_SECONDS
    return min(max(seconds, 0.0), MAX_RETRY_SECONDS)


def error_message(error):
    try:
        body = json.loads(error.read().decode("utf-8"))
        if isinstance(body, dict) and body.get("message"):
            return str(body["message"])
    except (ValueError, UnicodeDecodeError):
        pass
    return error.reason or "request failed"


def request_json(path, query=None, needs_key=True):
    base_url = os.environ.get("LINKTOFUR_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    filled_query = {name: value for name, value in (query or {}).items() if value is not None}
    url = base_url + API_PREFIX + path
    if filled_query:
        url += "?" + urllib.parse.urlencode(filled_query)

    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    api_key = os.environ.get("LINKTOFUR_API_KEY", "").strip()
    if needs_key:
        if not api_key:
            raise ApiError(0, "LINKTOFUR_API_KEY is not set")
        headers["x-api-key"] = api_key

    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            with error:
                if error.code in RETRYABLE_STATUSES and attempt < MAX_ATTEMPTS:
                    delay_seconds = retry_delay_seconds(error)
                else:
                    raise ApiError(error.code, error_message(error)) from None
            time.sleep(delay_seconds)
            continue
        except urllib.error.URLError as error:
            if attempt < MAX_ATTEMPTS:
                time.sleep(DEFAULT_RETRY_SECONDS * attempt)
                continue
            raise ApiError(0, f"network error: {error.reason}") from None
    raise AssertionError("unreachable")


def group_path(group_id, suffix=""):
    return f"/groups/{group_id}{suffix}"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="l2f.py",
        description="Read-only client for the LinktoFur open API.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    search = commands.add_parser("search", help="search public groups (scope: search)")
    search.add_argument("content", help="keyword, 2-64 characters")
    search.add_argument("--type", choices=["SCHOOL", "REGION"], help="limit to one group type")
    search.add_argument("--mode", choices=["keyword"], help="force keyword search for --type REGION")

    commands.add_parser("me", help="the key owner's account (scope: account:read)")
    commands.add_parser("groups", help="groups the key owner manages (scope: groups:read)")

    members = commands.add_parser("members", help="a group's team (scope: groups:read)")
    members.add_argument("group_id", type=int)

    audit_logs = commands.add_parser("audit-logs", help="a group's audit log (scope: groups:read)")
    audit_logs.add_argument("group_id", type=int)
    audit_logs.add_argument("--page", type=int, default=1)
    audit_logs.add_argument("--page-size", type=int, default=50, help="1-50")

    applications = commands.add_parser(
        "applications", help="join applications from the last 30 days (scope: applications:read)"
    )
    applications.add_argument("--group", type=int, help="only this group id")

    submissions = commands.add_parser("submissions", help="pending review queue (scope: review:read)")
    submissions.add_argument("--page", type=int, default=1)
    submissions.add_argument("--highlight", type=int, help="jump to the page containing this group id")

    group = commands.add_parser("group", help="public group detail (no key needed)")
    group.add_argument("group_id", type=int)
    return parser


def run(arguments):
    command = arguments.command
    if command == "search":
        query = {"content": arguments.content, "type": arguments.type, "mode": arguments.mode}
        return request_json("/open/groups", query)
    if command == "me":
        return request_json("/users/me")
    if command == "groups":
        return request_json("/groups")
    if command == "members":
        return request_json(group_path(arguments.group_id, "/members"))
    if command == "audit-logs":
        query = {"page": arguments.page, "pageSize": arguments.page_size}
        return request_json(group_path(arguments.group_id, "/audit-logs"), query)
    if command == "applications":
        if arguments.group is not None:
            return request_json(group_path(arguments.group, "/applications"))
        return request_json("/group-applications")
    if command == "submissions":
        return request_json("/admin/submissions", {"page": arguments.page, "highlight": arguments.highlight})
    if command == "group":
        return request_json(group_path(arguments.group_id), needs_key=False)
    raise AssertionError(f"unknown command {command}")


def main(argv=None):
    arguments = build_parser().parse_args(argv)
    try:
        body = run(arguments)
    except ApiError as error:
        print(str(error) if error.status else error.message, file=sys.stderr)
        return 1
    json.dump(body, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
