# How changes are made here

`master` always works. Every change happens on its own short branch, then goes into `master`.

## Branch names

```text
fix/002-reopened-chat-bar-2026-12-14
│   │   │                 └ date the branch was made, YYYY-MM-DD
│   │   └ title: lowercase words joined by dashes
│   └ number: 3 digits, one more than the last row of the Branch log
└ type
```

| Type | Use it for |
|---|---|
| `feature/` | something new people can see or use |
| `fix/` | a bug fix |
| `chore/` | docs, tests, setup, cleanup |

Branches made by tools are let through: `claude/`, `copilot/`, `dependabot/`, `revert-`, `gh-pages`.

## The flow, in simple words

```mermaid
flowchart TD
    A[The main copy always works] --> B{What are you doing?}
    B -->|adding something new| C[Make a feature branch]
    B -->|fixing a bug| D[Make a fix branch]
    B -->|tidying| E[Make a chore branch]
    C --> F[Write its row in the Branch log]
    D --> F
    E --> F
    F --> G[Do the work, run the tests]
    G --> H[Check: no keys, no chats, good name]
    H -->|problem| G
    H -->|ok| I[Send the branch to GitHub]
    I --> J{GitHub check}
    J -->|red| G
    J -->|green| K[Owner says yes]
    K --> L[Put it into the main copy]
    L --> M[Throw the branch away]
    M --> A
```

## The same flow, in git

```text
git switch -c fix/NNN-title-YYYY-MM-DD origin/master   first commit: the Branch log row, Result "open"
work, commit, run the tests
git push -u origin <branch>                            the repo-rules check must be green
owner says yes: set Result to "merged" in the last commit
git fetch && git rebase origin/master
git switch master && git merge --ff-only <branch> && git push origin master
git push origin --delete <branch> && git branch -d <branch>
release: git tag v1.0.1 && git push origin v1.0.1
```

Dropped a branch? Set its row to "dropped" on `master`, then delete the branch. A number is never used twice.

## Branch log

| Number | Branch | Date made | What it does | Result |
|---|---|---|---|---|
| 001 | chore/001-repo-standard-2026-12-14 | 2026-12-14 | Repo Standard: card, README, rules, branch log | merged |
