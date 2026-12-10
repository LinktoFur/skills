# LinktoFur skills

Agent skills for [LinktoFur 兽迷互联](https://www.linktofur.net), the directory of furry university clubs and regional groups.

给 AI 助手（Claude Code、OMP 等）用的 LinktoFur 开放接口技能：装上之后，助手会用你的 API Key 搜索群组、读取你管理的群组、团队成员和收到的入群申请。

| Skill | What it covers |
|---|---|
| [`linktofur-open-api`](skills/linktofur-open-api/SKILL.md) | API key setup, the read-only scopes, every open-API endpoint with its response shape, pagination, QPS limits and errors, and a stdlib Python CLI. |

## Get an API key

1. Log in at <https://www.linktofur.net/admin/dashboard/api-key> and apply with a short purpose.
2. After a site admin approves it, create a key on the same page and tick only the scopes you need. The key is shown once.
3. Export it where the agent runs; never commit it:

```sh
export LINKTOFUR_API_KEY=l2f_...
```

All scopes are read-only. Editing groups, managing members and reviewing submissions stay in the web console.

## Install

The skill is one directory with a `SKILL.md`; any agent that loads skills from a directory can use it.

Claude Code:

```
/plugin marketplace add LinktoFur/skills
/plugin install linktofur-open-api@linktofur
```

Or copy `skills/linktofur-open-api/` into `<project>/.claude/skills/` (project scope) or `~/.claude/skills/` (user scope).

OMP: the repository has `.omp/skills/linktofur-open-api` pointing at the skill, so running `omp` here loads it. For every project:

```sh
mkdir -p ~/.omp/agent/skills
ln -s "$PWD/skills/linktofur-open-api" ~/.omp/agent/skills/linktofur-open-api
```

## The CLI on its own

`skills/linktofur-open-api/scripts/l2f.py` needs only Python 3.9+:

```sh
python3 skills/linktofur-open-api/scripts/l2f.py search 广东 --type SCHOOL
python3 skills/linktofur-open-api/scripts/l2f.py applications
python3 skills/linktofur-open-api/scripts/l2f.py --help
```

## Checks

```sh
python3 skills/linktofur-open-api/evals/test_l2f.py
```

runs the CLI against a local stub of the API (no network, no key). CI runs it on every push.

API reference for humans: <https://www.linktofur.net/open-api>.

## License

MIT
