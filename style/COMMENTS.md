# Code comments

Write zero comments by default. Code shows what happens through names, types,
and tests. When code looks unclear, rename a symbol, extract a helper, or
simplify the logic instead of adding a comment.

CI enforces a default-deny rule through `.github/scripts/comment_lint.py`.
Every added comment line fails unless the line matches the allowlist below.

## Allowed comments

- Shebang: `#!...` on the first line of an executable script.
- License header: a copyright line, `SPDX-License-Identifier:` line, or
  top-of-file license block.
- Scoped tool directive: a targeted suppression such as `# noqa: E722`,
  `# type: ignore[attr-defined]`, `# shellcheck disable=SC2086`, `pragma`,
  `ruff`, `mypy`, `eslint`, or `@ts-*`, one rule per suppression.
- Deliberate shortcut: a `ponytail: <note>` comment that names the limit and
  the upgrade path, with no issue or PR numbers. See
  [agents/AGENTS.md](../agents/AGENTS.md#how-to-work).
- Missing work: `TODO`, `FIXME`, `XXX`, or `HACK` with an issue number or URL.
- External constraint: `comment-ok: <reason>` with three or more words and no
  issue or PR numbers. Use `comment-ok:` for a spec section, driver bug, or
  upstream constraint the code cannot express, with an upstream URL when one
  exists.

Contiguous whole-line continuations of a valid `ponytail:`, `TODO`-with-link,
or `comment-ok:` block pass unless a line breaks one of the rules below.

## What never belongs in code comments

- Issue or PR numbers (`#123`, `repo#123`) outside a `TODO`, `FIXME`, `XXX`,
  or `HACK` line.
- Change history or narration (`added`, `previously`, `per review`,
  `fixed a bug`).
- Commented-out code.
- Section banners such as `# -----`.

## Published docstrings

Keep docstrings that become user-facing text: CLI help, OpenAPI descriptions,
and Model Context Protocol (MCP) tool descriptions. Docstrings are string
literals, not line comments, and do not carry change history or issue numbers.

## Main describes the code as it is

Everything that lands on `main` describes the current code: source, comments,
tests, docs, and the pull request title and description, which become the
squash commit. Git history records how the code got there, including deleted
code. Keep session notes, summaries, and scratch files in your own workspace,
outside the repository.

## Touching old code

Fix comments in the lines you change. A sweep over comments elsewhere gets a
separate pull request.

## Check before review

Run the comment linter against `origin/main` before opening or updating a pull
request:

```bash
python3 .github/scripts/comment_lint.py origin/main
```

In a repository that fetches `comment_lint.py` in CI without a local copy,
inspect every comment line your branch adds:

```bash
git diff origin/main... | grep -E '^\+.*(#|//)'
```

Remove every added comment line that does not match
[Allowed comments](#allowed-comments).

## Examples

A comment that narrates the code goes away:

```python
# Before
# Loop over the interfaces and bring each one up
for iface in interfaces:
    iface.up()

# After
for iface in interfaces:
    iface.up()
```

A magic number becomes a named constant:

```python
# Before
time.sleep(3)  # wait for the driver

# After
DRIVER_SETTLE_SECONDS = 3
time.sleep(DRIVER_SETTLE_SECONDS)
```

A real external constraint uses `comment-ok:` with a reason and an upstream
URL:

```python
# comment-ok: driver reports 20 MHz width until first scan completes
# https://bugzilla.kernel.org/show_bug.cgi?id=<id>
iface.scan()
```
