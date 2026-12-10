# Errors

Every error body is `{"code": <HTTP status>, "message": "<中文说明>"}`; `429` adds `retryAfterMs` and a `Retry-After` header (seconds). The HTTP status always equals `code`. Show `message` to the user as-is.

| Status | `message` | Cause | What to do |
|---|---|---|---|
| 400 | `请输入至少 2 个字` / `搜索内容过长` | Search `content` shorter than 2 or longer than 64 characters | Fix the keyword |
| 400 | `参数有问题` | Malformed parameter, e.g. a non-numeric `groupId` | Fix the request |
| 400 | `页码必须是正整数` | `page` on `/admin/submissions` is not a positive integer | Send `page>=1` |
| 401 | `缺少 API Key` | No `x-api-key` and no `Authorization: Bearer l2f_...` on a key-only endpoint | Send the key |
| 401 | `未登入` | No key on an endpoint that also accepts sessions, or the endpoint is web-only (all writes) | Send the key; if it is a write, it cannot be done with a key |
| 401 | `无效的 API Key` | Key unknown or deleted | Ask the user for a current key |
| 401 | `API Key 已过期` | Key past its expiry | The user creates a new key |
| 403 | `API Key 未启用` | Application pending, rejected or revoked, or the owner is banned or unverified | The user checks the API Key page |
| 403 | `API Key 没有 <scope> 权限` | Key lacks the scope this endpoint needs | The user creates a key with that scope |
| 403 | `权限不足` | Owner lacks the level (reviewer) or group permission | Not fixable with a different key |
| 404 | `群组不存在` / `群不存在` / `未找到` | Unknown group id or path | Check the id |
| 429 | `超出 QPS 限制 (n/s)` | All of the user's keys together exceeded the QPS limit | Wait `Retry-After` seconds, then retry; slow down |
| 429 | `请求过于频繁` | 20 invalid keys from one IP within a minute | Stop; fix the key before retrying |
| 500 | `服务器错误 ...` | Server bug | Retry later; report if it persists |
| 502 | — | Site restarting during a deploy (a few seconds) | Retry after a short wait |

Retry only `429`, `502` and network errors. Never retry `401`/`403` in a loop: invalid-key retries count toward the per-IP limit and lock the caller out for a minute.
