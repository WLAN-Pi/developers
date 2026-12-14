# Guidance for coding agents

This repository states the standard for WLAN Pi work: how and why a thing is
done, and what the result should be. It is not an inventory of what each
repository currently is. When a repository differs, that is drift to fix in
that repository, or a deliberate change to the standard here. It is not a
documentation error.

This file is local guidance for editing the `developers` repository.
Org-wide guidance for any WLAN Pi repo is in [agents/AGENTS.md](agents/AGENTS.md).

This repository is documentation only. There is no application code here.

## Every change

- Comments explain why, not what. Keep a comment only for what the code
  cannot show: an outside constraint with a source, a `TODO` with an issue
  link, or a `ponytail:` note. Do not add commented-out code, banners, change
  narration, or issue or PR numbers outside a `TODO`.
  `python3 .github/scripts/comment_lint.py` fails on every added comment line
  by default. Allowed exceptions are shebangs, license headers, tool
  directives, `ponytail:` notes, `TODO` lines with an issue link, and
  `comment-ok: <reason>` with at least three words and no issue or PR numbers.
- Prove it works: nothing is done until it is verified. Fill in the
  "How it was verified" section of the PR template with the commands you
  ran, what they showed, and what you did not run.
- Subtract before you add: remove first, then build. Delete the dead code,
  unused dependencies and stale docs that a change makes obsolete before
  adding new ones.
- Document architectural decisions that are consequential or difficult to
  infer from the code. Explain why they were made, what constraints they
  impose and when relevant, their trade-offs. Remove obsolete decisions.

## Ground rules

- Do not invent behavior. Verify every technical claim against the actual
  repository before writing it. If you cannot verify it, say so or omit it.
- Write the standard, not a census of what repos do today. A difference in
  another repo is drift to fix there, or a deliberate change to the standard
  in this repo.
- Keep docs as the single source of truth. Do not duplicate the same guidance
  across files; link instead.
- Prefer editing an existing file over adding a new one.

## Writing

- All docs are Markdown with the `.md` extension, lowercase.
- Follow [style/README_STANDARDS.md](style/README_STANDARDS.md): sentence case
  headings, fenced code blocks with a language hint, neutral tone.
- Use relative links for files in this repo and full URLs for everything else.
  When you rename a file, update every link to it (grep for the old name).
- Keep the tables in [README.md](README.md), [workflow/README.md](workflow/README.md),
  and [style/README.md](style/README.md) in sync with the files on disk.

## CI and lint

- `shellcheck` covers tracked shell scripts (`install.sh`).
- `actionlint` covers `.github/workflows/`.
- Run both before committing; see [style/WORKFLOW.md](style/WORKFLOW.md).
- The `comment lint` job runs `python3 -m unittest discover -s .github/scripts -v`
  and `.github/scripts/comment_lint.py` on the lines a pull request adds.
  Added comment lines fail by default outside the allowlist. Other WLAN Pi
  repositories fetch the script at a pinned commit and checksum, so a change
  here reaches those repositories only when maintainers update the pin.

## Git

- PRs target `main`.
- Keep each PR to one independently reviewable outcome. Size is a soft target:
  above 500 changed lines, add a `Review order` section to the description;
  above 1,000 is fine when the change is cohesive. Split only at real seams,
  never to hit a number. Full policy:
  [CONTRIBUTING.md](CONTRIBUTING.md#pr-size-and-scope).
- Put moves, formatting, and generated output in separate commits from
  behavioral changes.
- Use conventional commit subjects (`docs:`, `ci:`, `fix:`, `chore:`).

## Keeping REPOS.md current

`REPOS.md` says what each repository should be. When the standard for a
repository changes, update the matching row.

Do not record changelog versions, which jobs a repo calls today, Dependabot
status, or per-repo gaps. Current versions live in each repo's
`debian/changelog` and on its GitHub Releases page.
