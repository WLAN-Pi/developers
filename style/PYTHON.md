# Python Style Guide

## Packaging

See the official [Python packaging projects guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/) to get started.

New projects must use `pyproject.toml` for project metadata. Do not use `setup.py` for new packages.

If you cannot run your Python project directly as a module `python -m app`, it is not packaged correctly.

If you rely on data outside of your package, you must handle considerations for when that data is not present when your package is run. Do not rely on hard coding paths, make them configurable.

## Arguments

Do not roll your own options parser. Use [argparse](https://docs.python.org/3/library/argparse.html) from the stdlib.

## Python conventions

In general the rules of thumb are:

- Class names should use `UpperCamelCase`
- Constant names should be `CAPITALIZED_WITH_UNDERSCORES`
- Other names should use `lowercase_separated_by_underscores`
- Private variables/methods should start with an underscore: `_myvar`
- Some special class methods are surrounded by two underscores: `__init__`

In some cases, we break the rules.

## CamelCase

When using abbreviations with `CamelCase`, capitalize all the letters of the abbreviation. For example, `Dot11FT` is desired rather than `Dot11Ft`.

## Python version guidelines

Plan and test on [Python 3.13](https://docs.python.org/3.13/), the system
`python3` in Debian Trixie. Declare `requires-python = ">=3.13"`. Do not pin
`==3.13`. Do not target Python 3.14 or 3.15. Do not select a production
interpreter with pyenv, conda, or uv.

Suite defaults are Python 3.9 on Bullseye, Python 3.11 on Bookworm, and Python
3.13 on Trixie. All new work targets 3.13. `debian/bookworm` and
`debian/bullseye` exist only for a hotfix to an old release. That hotfix uses
the suite branch and that suite's Python. New work never targets those
branches.

Existing repos may still carry `py39` or `py311` in `tox.ini` or
`pyproject.toml`. Include `py313` when the repo is next actively worked on,
unless the change is a hotfix on that old suite branch.

When this policy changes, update this section and
[agents/AGENTS.md](../agents/AGENTS.md) in the same change.

## Lint, format, and types

Use [ruff](https://docs.astral.sh/ruff/) for linting and formatting, and
[mypy](https://mypy.readthedocs.io/) for type checking. Existing repos on the
older toolchain move to ruff as described in
[Developer Workflow](WORKFLOW.md#linting-and-formatting).

Configure ruff in `pyproject.toml`:

```toml
[tool.ruff]
target-version = "py313"
line-length = 88

[tool.ruff.lint]
select = ["E", "W", "F", "I", "B", "BLE", "C4", "UP", "RUF"]
# ruff format owns line length.
ignore = ["E501"]
```

Configure mypy in `mypy.ini` or `[tool.mypy]`:

```ini
[mypy]
python_version = 3.13
warn_redundant_casts = True
warn_unused_ignores = True
disallow_any_generics = True
check_untyped_defs = True
disallow_untyped_defs = True
```

Silence one rule at a time with a reason, for example
`# type: ignore[attr-defined]` or `# noqa: E722`. See
[Code Comments](COMMENTS.md).

## Docstrings

Give public modules, classes, and functions a docstring in the
[Google style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings).
When a docstring becomes user-facing text, such as CLI help, an OpenAPI
description, or an MCP tool description, enable ruff's `D` rules with
`convention = "google"` so a missing or malformed docstring fails lint.
[wlanpi-core/pyproject.toml](https://github.com/WLAN-Pi/wlanpi-core/blob/main/pyproject.toml)
is an example.

## Tests

Use [pytest](https://docs.pytest.org/).

- A behavior change comes with a test that fails without the change. When a
  test is not practical, say why in the pull request.
- Unit tests run offline. Mock the network and WLAN Pi hardware.
- Behavior that only a device shows gets an on-device check, described in the
  pull request.

## Tox for standardized testing, linting, and formatting

To familiarize yourself with tox, read the [tox documentation here](https://tox.wiki/en/latest/).

Install tox:

```bash
python3 -m pip install tox
```

You can now invoke tox in the directory where `tox.ini` resides.

These are some things you should do before submitting a PR:

To initiate testing:

```bash
tox
```

See [wlanpi-profiler/tox.ini](https://github.com/WLAN-Pi/wlanpi-profiler/blob/main/tox.ini) for an example `tox.ini`.

Lint and type check your code:

```bash
tox -e lint
```

Check formatting without changing files:

```bash
tox -e formatcheck
```

Format your code:

```bash
tox -e format
```

In `tox.ini`, `lint` runs `ruff check` and `mypy`, `formatcheck` runs
`ruff format --check`, and `format` runs `ruff format`. CI calls the same
environments. Day-to-day workflow, including shell and workflow linting, is in
[Developer Workflow](WORKFLOW.md).
