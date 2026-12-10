---
name: linktofur-open-api
description: Call the LinktoFur (兽迷互联, www.linktofur.net) open API with an API key. Use it when a task searches LinktoFur's public furry school/region groups, or reads the key owner's own account, managed groups, team members, audit logs, received join applications (入群申请) or the reviewer's pending-submission queue. Covers key setup, the read-only scopes, every endpoint's parameters and response shape, pagination, QPS limits and error handling, plus a stdlib Python CLI (scripts/l2f.py).
---

# LinktoFur open API

LinktoFur lists furry university clubs (`SCHOOL` groups, 院校群) and regional groups (`REGION`, 地区联合群). The open API lets a program search the public listing and, with the right scopes, read what the key owner can see after logging in to the web console.

**Every scope is read-only.** No API key can edit a group, manage team members, approve or reject submissions, transfer ownership, accept invites, create groups, upload avatars, or manage API keys. Those calls answer `401 未登入` even with a valid key. If the user asks for a write, tell them to do it in the web console at `https://www.linktofur.net/admin/dashboard`.

## Setup

1. The user applies at `https://www.linktofur.net/admin/dashboard/api-key` (purpose + contact). A site admin reviews it and sets the QPS limit (default 10 requests/second).
2. After approval the user creates up to 10 keys there. Each key has a name, a set of scopes and an expiry (7–365 days or never). The plaintext key (`l2f_` + 40 hex chars) is shown **once**.
3. Give the key to the program through the environment, never in code or a repository:

```sh
export LINKTOFUR_API_KEY=l2f_...
# optional, defaults to https://www.linktofur.net
export LINKTOFUR_BASE_URL=https://www.linktofur.net
```

Send it as `Authorization: Bearer l2f_...` or `x-api-key: l2f_...`. A `Bearer` value that does not start with `l2f_` is treated as a browser session id, not a key.

## Scopes

| Scope | Endpoints (prefix `/api/v1`) | Who can grant it |
|---|---|---|
| `search` | `GET /open/groups` | everyone |
| `account:read` | `GET /users/me` | everyone |
| `groups:read` | `GET /groups`, `GET /groups/{groupId}/members`, `GET /groups/{groupId}/audit-logs` | everyone |
| `applications:read` | `GET /group-applications`, `GET /groups/{groupId}/applications` | everyone |
| `review:read` | `GET /admin/submissions` | reviewers and site admins only; key must expire within 90 days |

A key that lacks the scope gets `403 API Key 没有 <scope> 权限`. The owner's *current* level and group permissions still apply on every call: a demoted reviewer's `review:read` key gets `403 权限不足`, and `groups:read` only returns groups where the owner is the group owner or a team member (site admins see every group).

`GET /groups/{groupId}` (public detail) needs no key at all.

## The CLI

`scripts/l2f.py` is a dependency-free Python 3.9+ client. It reads `LINKTOFUR_API_KEY` / `LINKTOFUR_BASE_URL`, prints the JSON body to stdout, prints `HTTP <code>: <message>` to stderr on failure and exits 1, and retries 429 responses (honouring `Retry-After`) up to 3 times.

```sh
python3 scripts/l2f.py search 广东 --type SCHOOL
python3 scripts/l2f.py me
python3 scripts/l2f.py groups
python3 scripts/l2f.py members 85
python3 scripts/l2f.py audit-logs 85 --page 1 --page-size 50
python3 scripts/l2f.py applications            # every group the owner receives applications for
python3 scripts/l2f.py applications --group 85
python3 scripts/l2f.py submissions --page 1
python3 scripts/l2f.py group 85                # public detail, no key needed
```

Pipe into `jq` for fields: `python3 scripts/l2f.py applications | jq '.applications[] | {groupName, applicantQq, statement}'`.

Plain curl works the same way:

```sh
curl -sS -H "Authorization: Bearer $LINKTOFUR_API_KEY" \
  "https://www.linktofur.net/api/v1/open/groups?content=广东&type=SCHOOL"
```

## Recipes

**Find groups for a school or region.** `search <keyword>`; `content` must be 2–64 characters after trimming. Omit `--type` to search both kinds. Each result's `url` is the public group page; give the user that link rather than inventing one. Results never include QQ numbers or invite links.

**Region coverage search.** `--type REGION` looks the keyword up in the region tree (省/市/区) and answers `mode: "coverage"` with `coverage.hitNode` and `coverage.groups` buckets: groups covering exactly that node first, then ones covering a parent region (nearest first), then ones covering a sub-region (nearest first), then a `level: "keyword"` bucket for groups that only match by name. `results` holds the same groups as a flat list. When the tree has no match, or the node has no groups, it falls back to a keyword search and sets `fallback` to `"no-match"` or `"no-groups"`. `--mode keyword` forces the keyword search. `SCHOOL` and untyped searches are always keyword searches.

**New join applications.** `applications` returns the last 30 days, newest first, for every group whose team receives application notifications (owner, or a member with the `RECEIVE_APPLICATION_NOTIFY` permission). To notice new ones, remember the largest `createdAt` you have seen and filter `applications[].createdAt` above it; there is no cursor or webhook. Poll gently (a minute or more), the data changes slowly.

**Who manages a group.** `members <groupId>` returns `owner`, `members[]` (`role` `ADMIN`/`MEMBER`, `permissions` bit flags) and `pendingInvites[]`. Invite tokens and invitee emails only appear when the key owner has `MANAGE_MEMBERS`.

**What changed in a group.** `audit-logs <groupId>` pages newest first; `before`/`after` hold the changed fields. At most the latest 200 entries are kept.

**Reviewer queue.** `submissions` lists groups waiting for review: `submissionType` `new` (a new group) or `edit` (pending changes to a public group, in `pendingChanges`). Reviewing itself happens in the web console.

Full field lists: [references/endpoints.md](references/endpoints.md). Every error message: [references/errors.md](references/errors.md).

## Limits and errors

- The QPS limit belongs to the application, not the key: all of a user's keys share one bucket, and requests rejected for a missing scope still count. On `429` wait for `Retry-After` seconds (also `retryAfterMs` in the body) before retrying; do not parallelise to go faster.
- Errors are always `{"code": <HTTP status>, "message": "..."}`. Show the `message` to the user verbatim; it is already human-readable Chinese.
- `401 缺少 API Key` no key sent · `401 无效的 API Key` unknown or deleted key · `401 API Key 已过期` expired · `403 API Key 未启用` application pending, rejected or revoked, or the owner is banned/unverified · `403 API Key 没有 <scope> 权限` scope missing · `429 请求过于频繁` 20 invalid keys per minute from one IP.
- Timestamps are Unix milliseconds. IDs: group ids are decimal integers; user ids are UUIDs.

## Rules

- Never print, log or commit the key. Never put it in browser or mini-program code: anyone who opens the page can copy it. If a key leaks, the user deletes it in the console and creates a new one.
- Ask for the smallest set of scopes the task needs; suggest a separate key per program so one can be deleted without breaking the others.
- Join applications contain applicants' QQ numbers and statements. Treat them as personal data: show them only to the key owner, do not forward them elsewhere.
- Do not scrape the HTML pages or `/groups/search` (the site's own search needs a browser captcha). The open API is the supported path.
