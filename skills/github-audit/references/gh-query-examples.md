# GitHub audit-log and Actions query examples

Read-only templates. Replace `<org>`, `<enterprise>`, `<owner>/<repo>`.
`--paginate --jq` applies the filter to **every** page. Do not pipe `--paginate`
output to `jq '.[]'` (that keeps page 1 only).

## Auth check

```bash
gh auth status
```

## Audit log (organization)

Use concrete `action:` names. GitHub phrase search does not treat `*.delete` as a wildcard.

### Deletions (repo, hook, org secret, member)

```bash
gh api --method GET "/orgs/<org>/audit-log" \
  -f include=all \
  -f per_page=100 \
  -f phrase='action:repo.destroy OR action:hook.destroy OR action:org.remove_member OR action:org.remove_outside_collaborator' \
  --paginate \
  --jq '.[] | [(.["@timestamp"] // .timestamp), .action, .actor, (.repo // ""), (.user // "")] | @tsv'
```

### One repository, time window

```bash
gh api --method GET "/orgs/<org>/audit-log" \
  -f include=all \
  -f per_page=100 \
  -f created='>=2026-01-01' \
  -f phrase='repo:<owner>/<repo>' \
  --paginate \
  --jq '.[] | {timestamp: (.["@timestamp"] // .timestamp), action, actor, repo, user}'
```

### Actor or action

```bash
gh api --method GET "/orgs/<org>/audit-log" \
  -f include=all \
  -f per_page=100 \
  -f phrase='actor:<login> action:repo.destroy' \
  --paginate \
  --jq '.[] | {timestamp: (.["@timestamp"] // .timestamp), action, actor, repo, org, user, ip}'
```

## Audit log (enterprise)

```bash
gh api --method GET "/enterprises/<enterprise>/audit-log" \
  -f include=all \
  -f per_page=100 \
  -f phrase='<custom-query>' \
  --paginate \
  --jq '.[] | [(.["@timestamp"] // .timestamp), .action, .actor, (.org // ""), (.repo // "")] | @tsv'
```

## Lean Actions logs

```bash
gh run list --repo <owner>/<repo> --status failure --limit 10

gh run view <run-id> --repo <owner>/<repo> --json jobs \
  --jq '.jobs[] | select(.conclusion == "failure") | {name, conclusion, steps: [.steps[] | select(.conclusion == "failure") | {number, name, conclusion}]}'

gh run view <run-id> --repo <owner>/<repo> --log-failed
```
