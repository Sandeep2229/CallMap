# CallMap

Catch a Python API change before it breaks a caller. Compare two source trees or generate a [linked API reference](API_MAP.md) without importing the application.

## What breaks a caller?

| Before | After | Result |
| --- | --- | --- |
| `send(text)` | `send(text, retry=False)` | Optional addition |
| `send(text, retry=False)` | `send(text, retry)` | Existing calls can fail |
| `send(text)` | `async send(text)` | Callers must handle a coroutine |

[Inspect the comparison logic](callmap.py) · [Read the regression tests](test_callmap.py)

## Try a breaking change

Run from the repository root with Python 3.11 or newer. No packages or keys are needed.

```sh
demo=$(mktemp -d)
mkdir "$demo/old" "$demo/new"
echo 'def send(message, *, retry=False): pass' > "$demo/old/mail.py"
echo 'def send(message, *, retry): pass' > "$demo/new/mail.py"
python3 callmap.py "$demo/new" --against "$demo/old"
```

```text
RISK    mail.py:send  retry now required
```

The old version accepts `send("Hello")`. The new one requires a retry policy. CallMap exits with status 1 for this risk so CI can flag it before merge.

## Commands

| Command | Result |
| --- | --- |
| `python3 callmap.py .` | Preview Markdown |
| `python3 callmap.py . --json` | Export call contracts |
| `python3 callmap.py . --write` | Refresh API_MAP.md, preserving unmarked files |
| `python3 -m unittest -v` | Run regression tests |

## How review works

Python's syntax tree provides argument names, positional and keyword boundaries, required arguments and async declarations. The comparison matches by relative file path and qualified name. It flags removals, parameter reordering, required additions and sync/async changes. It hides default values and does not evaluate expressions.

Pull requests run read-only tests and comparisons against the base revision. A separate daily GitHub Actions job updates the reference on main only when the generated content differs. Bot commits are limited to API_MAP.md.

## Limits

This is a conservative source-level check. Moving a function can look like removal. It skips conventional test files, treats the last repeated definition as authoritative and cannot resolve runtime decorators, re-exports, type compatibility or changes to default values. An unchanged signature cannot guarantee unchanged behavior.

The automated review idea was inspired by [Alibaba's open-code-review](https://github.com/alibaba/open-code-review). CallMap is an independent Python implementation with a narrower focus.

## Architecture at a glance

```mermaid
flowchart TD
    A["Parse two Python snapshots"] --> B["Compare API signatures"] --> C["Report compatibility changes"]
```
