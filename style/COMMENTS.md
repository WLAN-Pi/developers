# Code comments

Code shows what it does through names, types, and tests. A comment carries
what the code cannot show: why it is written this way. Keep a comment when it
fits a category below, and delete the rest.

## Comments to keep

- **Why.** One line on why a non-obvious choice was made.
- **External constraint.** A spec section, driver bug, or upstream issue that
  forces the code's shape, with a link.
- **Tool directive.** A scoped suppression such as `# noqa: E722`,
  `# type: ignore[attr-defined]`, or `# shellcheck disable=SC2086`, one rule
  each, with the reason on the same line or the line above.
- **Published docstring.** A docstring that becomes user-facing text: CLI
  help, an OpenAPI description, or an MCP tool description.
- **Deliberate shortcut.** A `ponytail:` comment that names the limit and the
  upgrade path. See
  [agents/AGENTS.md](../agents/AGENTS.md#how-to-work).
- **Missing work.** A `TODO:` with a link to its issue.

## Main describes the code as it is

Everything that lands on `main` describes the current code: source, comments,
tests, docs, and the pull request title and description, which become the
squash commit. Git history records how the code got there, including any code
you delete. Keep session notes, summaries, and scratch files in your own
workspace, outside the repository.

## Touching old code

Fix comments in the lines you change. A sweep over comments elsewhere gets its
own pull request.

## Check before review

Read the comment lines your branch adds:

```bash
git diff main... | grep -E '^\+.*(#|//)'
```

Keep each one that fits a category under [Comments to keep](#comments-to-keep).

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

A workaround keeps its reason and link:

```python
# The driver reports a 20 MHz width until the first scan completes.
# https://bugzilla.kernel.org/show_bug.cgi?id=<id>
iface.scan()
```
