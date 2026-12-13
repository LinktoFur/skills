# Endpoint reference

Base URL `https://www.linktofur.net/api/v1`. All responses are JSON. Timestamps are Unix milliseconds. Fields marked `?` may be absent or `null`.

## `GET /open/groups` — scope `search`

Query parameters:

| Name | Required | Notes |
|---|---|---|
| `content` | yes | Keyword, 2–64 characters after trimming (`400 请输入至少 2 个字` / `400 搜索内容过长`) |
| `type` | no | `SCHOOL` or `REGION`. Omitted or unknown searches both kinds |
| `mode` | no | `keyword` forces keyword search for `type=REGION` |

```json
{
  "total": 2,
  "mode": "keyword",
  "fallback": null,
  "results": [
    {
      "url": "https://www.linktofur.net/group/85",
      "schoolOrRegionName": "广东工业大学",
      "name": "广工兽研社",
      "region": "广州",
      "scale": "中型组织"
    }
  ],
  "coverage": null
}
```

- `results[]`: `url`, `name`, `scale` always; `schoolOrRegionName` and `region` for `SCHOOL`; `subtitle` (「XX地区联合群」) for `REGION`.
- `mode`: `keyword` or `coverage`. `fallback?`: `no-match` (keyword not in the region tree) or `no-groups` (node found, no group covers it).
- `coverage?` (only for `type=REGION`): `hitNode?` `{slug, label, path: [{slug, label}]}`, `groups: [{level, distance, slug, label, items: [result]}]`. `level` is `exact`, `ancestor`, `descendant` or `keyword`; `distance` counts tree steps from the hit node.
- `scale` is a size band, from groups' number of menbers (e.g. 0-30人，小型组织 /30-70人，中型组织 /70人+， 大型组织), never an exact member count.

## `GET /users/me` — scope `account:read`

```json
{
  "id": "uuid",
  "name": "昵称",
  "email": "user@example.com",
  "level": "NORMAL",
  "banned": false,
  "verified": true,
  "createdAt": 1700000000000,
  "canManageIndexable": false
}
```

`level`: `NORMAL`, `REVIEWER` or `ADMIN`.

## `GET /groups` — scope `groups:read`

Groups where the key owner is the owner or a team member (site admins: every group).

```json
{ "total": 1, "groups": [ { "id": 85, "type": "SCHOOL", "...": "..." } ] }
```

`groups[]` fields:

| Field | Notes |
|---|---|
| `id`, `type`, `schoolOrRegionName`, `name`, `region`, `description` | `description` is BBCode source |
| `contact` | Empty string when hidden from the viewer |
| `qqGroupNumber` | QQ group number |
| `qqInviteUrl?`, `qqMemberCount?`, `qqMemberCountUpdatedAt?`, `qqMemberCountError?` | Only for viewers who can manage the group |
| `scale`, `refreshQuotaUsed`, `refreshQuotaLimit` | Member-count refresh quota for today |
| `canManage` | Whether the viewer may edit the group in the web console |
| `viewerRole` | `owner`, `team` or `admin` |
| `isPendingReview` | New group not yet approved |
| `hasPendingChanges`, `pendingChanges` | Edits waiting for review, keyed by field name |
| `pendingAvatarUrl`, `avatarHash?`, `avatarUrl` | Avatar URLs (`pendingAvatarUrl` may be a data URL) |
| `isContactPublic`, `isAcceptingApplications`, `isIndexable` | Flags |
| `createdAt`, `ownerUserId?` | createdAt: Timestamp. Should be converted to the time in user's timezone. 下文同。 |
| `ownerName?`, `coverageTags?` | Site admins only |

## `GET /groups/{groupId}` — no key

Public detail; pending groups answer `404`.

`id`, `type`, `schoolOrRegionName`, `name`, `isContactPublic`, `isAcceptingApplications`, `isIndexable`, `avatarUrl` (empty when none), `description` (BBCode), `scale`, `contact?` (only when public), `region?` (`SCHOOL` only).

## `GET /groups/{groupId}/members` — scope `groups:read`

Owner or team member of that group, or a site admin (`403` otherwise, `404` unknown group).

```json
{
  "groupId": 85,
  "groupName": "广工兽研社",
  "schoolOrRegionName": "广东工业大学",
  "owner": { "userId": "uuid", "name": "群主", "email": "owner@example.com" },
  "members": [
    { "userId": "uuid", "name": "管理", "email": "a@example.com", "role": "ADMIN", "permissions": 9, "joinedAt": 1700000000000 }
  ],
  "pendingInvites": [
    { "token": "...", "inviteeUserId": "uuid", "inviteeName": "...", "inviteeEmail": "...", "inviterUserId": "uuid", "inviterName": "...", "createdAt": 0, "expiresAt": 0 }
  ],
  "myPermissions": 15,
  "isOwner": true,
  "isSiteAdmin": false
}
```

`permissions` / `myPermissions` are bit flags: `1` EDIT_INFO (edit group info), `2` MANAGE_MEMBERS, `4` GRANT_ADMIN, `8` RECEIVE_APPLICATION_NOTIFY. The owner always has `15`. `pendingInvites[].token` and `inviteeEmail` are omitted unless the viewer has MANAGE_MEMBERS.

## `GET /groups/{groupId}/audit-logs` — scope `groups:read`

Query: `page` (default 1, clamped to `1..totalPages`), `pageSize` (default 6, max 50). Newest first; only the latest 200 entries are kept.

```json
{
  "items": [
    {
      "id": "...",
      "createdAt": 1700000000000,
      "actorUserId": "uuid",
      "actorName": "...",
      "actorEmail": "...",
      "action": "group_edit_direct",
      "targetUserId": null,
      "targetName": null,
      "targetEmail": null,
      "before": { "name": "旧名" },
      "after": { "name": "新名" },
      "reason": null,
      "isBySiteAdmin": false
    }
  ],
  "total": 12,
  "page": 1,
  "pageSize": 6,
  "totalPages": 2
}
```

`before` / `after` are keyed by group field name; values are arbitrary JSON. `action` values: `invite`, `invite_accept`, `invite_decline`, `leave`, `kick`, `grant_admin`, `revoke_admin`, `update_perms`, `transfer_owner`, `group_edit_direct`, `group_edit_submit`, `group_edit_approved`, `group_edit_rejected`, `group_approved`, `group_set_region_tags`. Treat unknown values as opaque; new ones may appear.

## `GET /group-applications` — scope `applications:read`

Applications from the last 30 days, newest first, for every group where the key owner receives application notifications (group owner, or a member with permission bit `8`).

## `GET /groups/{groupId}/applications` — scope `applications:read`

Same, for one group. `403` when the key owner does not receive that group's applications, `404` unknown group.

```json
{
  "total": 1,
  "applications": [
    {
      "id": "...",
      "groupId": 85,
      "groupName": "广工兽研社",
      "schoolOrRegionName": "广东工业大学",
      "applicantQq": "123456",
      "statement": "自我介绍",
      "otherContact": "",
      "createdAt": 1700000000000
    }
  ]
}
```

`groupName` may be empty if the group was deleted. These are personal data; show them only to the key owner.

## `GET /admin/submissions` — scope `review:read`, reviewer level

Query: `page` (default 1, positive integer, else `400 页码必须是正整数`), `highlight` (a group id; the response jumps to the page that contains it). 12 items per page.

```json
{ "items": [ { "id": 85, "submissionType": "new", "...": "..." } ], "total": 3, "page": 1, "pageSize": 12, "totalPages": 1 }
```

`items[]`: `id`, `qqGroupNumber`, `schoolOrRegionName`, `name`, `region`, `type`, `contact`, `description`, `qqMemberCount?`, `qqMemberCountUpdatedAt?`, `scale`, `hasQqInviteUrl`, `qqInviteUrl` (site admins only, else empty), `isContactPublic`, `isAcceptingApplications`, `createdAt`, `ownerUserId`, `ownerName`, `submissionType` (`new` = a new group, `edit` = pending changes to a public group), `avatarHash`, `avatarUrl`, `coverageTags`, `pendingChanges?` (field → new value, `edit` only), `pendingAvatarUrl?`.

Reviewers (non-admins) do not see groups they own or edits they submitted themselves. Approving and rejecting is only possible in the web console.
