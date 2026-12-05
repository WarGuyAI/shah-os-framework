# Shah OS Framework

A small demonstration of how several AI assistants can share one work queue without losing control of what they do. Pure Python, no dependencies.

**Status:** DEMONSTRATION. Version 0.1.0, first released December 2026. It has 9 automated tests. It is a teaching example, not the production system. Every tool in it is a mock.

## Problem

Separate AI chats forget context, drop work and can take actions nobody approved. Teams need each assistant to have a clear role, a shared task list, a way to hand work over, and a hard stop on anything that affects money, people or reputation.

## What it shows

| Idea | How it works here |
|---|---|
| Roles and permissions | Each role can call only the tools it was given. Anything else is denied and logged |
| Task ownership | Only the current owner can act on a task or hand it off |
| Handoffs | A task moves to another role with a note. The move is recorded |
| Human approval | Tasks in `money`, `legal`, `hiring` and `public_statement` stop until a person approves. Roles have no tool that approves |
| Cost cap | Each tool call carries a cost. A call that would pass the daily budget is blocked |
| Audit log | Every action is recorded. Each entry includes the hash of the one before, so edits, deletions and reordering are detected |

```mermaid
flowchart LR
    A[Task created] --> B{Owner acts}
    B -->|tool not allowed| X[Denied and logged]
    B -->|sensitive category| H[Waits for a person]
    H -->|approved| C
    B -->|normal task| C{Budget left?}
    C -->|no| Y[Blocked and logged]
    C -->|yes| D[Mock tool runs]
    D --> E[Logged in audit chain]
    B --> F[Handoff to another role]
```

## Try it

```bash
python3 examples/demo.py
```

Output (all data is fictional):

```
3 notes found for 'feedback' (mock)
draft saved for volunteer@example.org (mock, not sent)
blocked: task 2 (hiring) needs human approval first
draft saved for candidate@example.org (mock, not sent)
blocked: daily budget would be exceeded
audit entries: 9 | chain valid: True
```

Run the tests:

```bash
python3 -m unittest discover -s tests
```

## My role

Shah designed the rules from running several AI assistants in real work: who may do what, what always needs a person, and how to cap cost. AI coding tools wrote and tested the code under that direction.

## Limits

- Everything runs in memory in one process. There is no database, no network and no real login.
- "Human" is a name passed to `approve`. A real system needs real authentication.
- The audit chain detects tampering. It does not stop someone with access from rewriting the whole chain.
- It shows the pattern only. It does not connect to any AI model.

## Roadmap

Save state to a file, add a simple login check for approvers, add a read-only report of the audit log. Contributions welcome. See CONTRIBUTING.md.

## License

MIT. See LICENSE.
