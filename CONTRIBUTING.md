# Contributing to WLAN Pi

This guide covers how to contribute code to WLAN Pi projects. For setting up your development environment, see [Getting Started](GETTING_STARTED.md).

> **New to Git?** Start with our [Git Workflow Guide](GIT_WORKFLOW.md) for fundamental concepts and basic commands.

## Prerequisites

- A GitHub account
- Basic familiarity with git (see [Git Workflow Guide](GIT_WORKFLOW.md) if needed)
- Access to a WLAN Pi device for testing your changes (technically optional but highly recommended)

## Workflow overview

1. **Fork** the repository on GitHub
2. **Clone** your fork locally
3. **Create a branch** from `main`
4. **Make your changes** with clear, focused commits
5. **Push** to your fork
6. **Open a Pull Request** to the `main` branch

## Branch structure

`main` is the only long-lived development branch. Create feature and fix
branches from `main`, and open pull requests against `main`. The exception is
`wlanpi-kernel`, which keeps one branch per kernel version.

**Debian suite branches** (`debian/bookworm`, `debian/bullseye`):
- Use these branches only for a hotfix to an old release.
- A hotfix uses that suite branch and that suite's Python. Bookworm is 3.11. Bullseye is 3.9.

See [Repository Reference](REPOS.md) for each repo's default branch.

## Branch naming

Use one of these patterns when creating branches:

```
feature/<description>            # Feature work
fix/<description>                # Bug fixes
chore/<description>              # Maintenance (deps, tooling, cleanup)
docs/<description>               # Documentation only
ci/<description>                 # CI/CD changes
hotfix/<description>             # Urgent fixes against main
```

Examples:
- `feature/add-wifi-scan`
- `fix/memory-leak-profiler`
- `chore/ruff-migration`
- `hotfix/cert-validation`

Do not push a fix for an undisclosed vulnerability to a public branch. Draft a
[repository security advisory](https://docs.github.com/en/code-security/security-advisories/working-with-repository-security-advisories/collaborating-in-a-temporary-private-fork-to-resolve-a-repository-security-vulnerability)
and fix it in the advisory's temporary private fork. CI does not run there, so
run the repository's checks locally. Merging the fix makes it public: cut the
release right after the merge, and publish the advisory once the package is on
`wlanpi/main`. Name every other branch for what it changes, not for a
vulnerability. The
[security policy](https://github.com/WLAN-Pi/.github/blob/main/docs/security.md)
asks for discretion until a patch is available.

Some repos also use `feat/<description>` and `test/<description>`; either is
fine. The important part is a short, descriptive suffix.

## Development workflow

### Feature development

Create feature branches from an up-to-date `main`:

```bash
git checkout main
git pull origin main
git checkout -b feature/descriptive-name
```

Open the pull request against `main`. Maintainers merge it with **Squash and
merge**, which collapses WIP commits into one commit on `main`. Squashing is
safe because the feature branch is temporary, and no other long-lived branch
shares its history.

### Keeping feature branches in sync

If you're working on a long-running feature branch and `main` has moved ahead with new commits or releases, merge `main` into your feature branch to stay current:

```bash
# First, update your local main to match remote
git checkout main
git pull origin main

# Then merge the updated main into your feature branch
git checkout your-feature-branch
git merge main --no-ff -m "Merge main to stay current"
git push origin your-feature-branch
```

**Why update main first?** This ensures your local `main` branch has the latest changes from the remote repository before merging. If you merge an outdated local `main`, you'll miss recent commits from other developers.

**Important:** Please avoid rebasing feature branches that have already been pushed to origin, especially if `main` has moved ahead with releases. Rebasing can cause Git to drop commits incorrectly. Tread carefully!

## Troubleshooting common scenarios

### A Fix Carries No Version

Do not edit `debian/changelog` or `__version__.py` on a fix branch or a feature branch. The branch has no version to bump when `main` releases. If you need commits that landed on `main`, merge `main` into your branch. The release steps are in [Land a Fix and Cut a Release](RELEASING.md).

### Branch divergence recovery

If your local branch diverges from its remote (e.g., after a problematic rebase):

1. **Check the actual difference:**
   ```bash
   git diff origin/your-branch..HEAD
   ```

2. **To reset your local branch to match the remote:**
   ```bash
   git checkout your-branch
   git reset --hard origin/your-branch
   ```

   This discards any local commits and makes your branch identical to the remote version.

## Commit guidelines

- **One logical change per commit** - Do not bundle unrelated changes. Related file changes that are part of the same logical change should be included in a single commit.

- **Clear commit messages** - Start with a verb, keep summary around 72 characters
  
  Good: `Add support for 802.11ax packet capture`
  
  Bad: `updates`

- **Conventional commits format** (recommended):
  ```
  feat: new feature
  feature: new feature
  fix: bug fix
  bugfix: bug fix
  docs: documentation changes
  refactor: code restructuring
  test: adding tests
  ```

  Using these prefixes in your PR title makes it easier for maintainers to triage and label incoming work at a glance.

- **The PR title and description become the commit.** We squash merge, so the PR title is the commit subject on `main` and the description is its message.

- **Do not edit `debian/changelog` or `__version__.py` on a fix.** The release pull request updates the changelog with `dch`. See [Land a Fix and Cut a Release](RELEASING.md) and [Debchange](style/DCH.md).

## Pull requests

### Opening a PR

1. Ensure your branch is up to date with `main`:
   ```bash
   git checkout main
   git pull origin main
   git checkout your-branch
   git merge main
   ```

2. Push your branch and open a PR against the `main` branch
   - Open each PR from a new branch made for that PR, never from your fork's
     `main`. Maintainers can push to a PR branch.
   - Without write access to the repository, open the PR from a personal fork.
     GitHub cannot allow maintainer edits on a PR from an organization-owned
     fork.
   - Leave "Allow edits from maintainers" on. GitHub turns the setting on by
     default, so do not turn the setting off or pass `--no-maintainer-edit` to
     `gh pr create`. A maintainer can then fix a typo or update your branch
     without a round trip, and can push only to that one PR branch.

3. In the PR description, reference any related issues:
   - Use keywords like `closes #42`, `fixes #66`, or `resolves #99`
   - This automatically links the PR to the issue

When possible, open an issue before opening a PR. This gives maintainers context for the change and prevents duplicate work. For small fixes, a brief issue is fine; just enough to describe the problem.

### PR best practices

- Aim to keep changes focused and reviewable
- Respond to review feedback
- Python repos include CodeQL scanning via `codeql-analysis.yml`. It runs on push, pull request, and on a weekly schedule. You do not need to configure it, but be aware that findings may be raised on your PR.
- Repos run the shared lint gate (`lint.yml`): `shellcheck` over tracked shell scripts and `actionlint` over `.github/workflows/`. Keep both clean.
- Create and link to related issues for history and context

### Ready for review

Open a draft PR whenever you want early feedback. Before you mark it ready for
review:

- Test your change, and make sure you can explain what it does. We expect this
  of every PR.
- Check that CI passes.
- Keep the diff to the change the PR describes.
- Resolve or reply to every review thread. Acting on a nit is up to you.
- Fill in the PR description as described in
  [Writing the description](#writing-the-description).

AI assistance is welcome, and saying you used it is up to you. You are the
author of what you submit: review and run the result yourself. Some repos carry
an `AGENTS.md` with repo-specific guidance; point your tool at it and at
[agents/AGENTS.md](agents/AGENTS.md).

### PR Size and Scope

Keep each PR to one independently reviewable outcome. Measure its size as
additions plus deletions against the target branch's merge base, including tests
and documentation. Small, focused PRs get reviewed and merged sooner.

- Up to 500 changed lines needs no size justification.
- Above 500 changed lines, add a `Review order` section to the PR description
  that explains why the change belongs together and what to read first.
- A PR above 1,000 changed lines is unlikely to be accepted. Split it into
  smaller, focused PRs. If you believe a change cannot be split, open an issue
  and talk to a maintainer before you start.

#### When to Split

Split along real seams: each resulting PR builds, passes tests, and makes
sense to merge on its own.

For a large effort, aim for a small number of PRs, typically two to four, and
list them in merge order in a tracking issue. If a change seems to need more
than that, the split is probably along the wrong lines; talk to a maintainer
before opening them.

#### Mechanical Changes

Put file moves, renames, formatting, and generated output in their own commits,
separate from behavioral changes, so reviewers can skim or skip them. They need
a separate PR only when they would dominate the diff. Identify generated files
(with the generator command) and imported content (with the upstream source and
revision) in the PR description. List binary and submodule changes separately
because line counts do not describe their review cost.

Tests stay with the behavior they verify and count toward the size.

#### Size Check

The shared `pr-size` workflow reports each PR's size in the job summary. It is advisory: it never blocks a
merge, and maintainers decide whether a change is genuinely cohesive.

| Changed lines | Without a `Review order` heading |
| --- | --- |
| Up to 500 | Passes |
| 501 through 1,000 | Passes with a warning |
| Above 1,000 | Fails, naming the missing heading as the reason |

To clear a warning or failure, add a `## Review order` heading to the PR
description and save it; the edit starts a new run. **Re-run jobs** does not
help, because a re-run uses the description from the original run. PRs from the
repository's own `dev` or `main` branch (branch synchronization) and from
Dependabot are skipped.

### Writing the description

Write the PR title and description in your own words. A short, plain account
of your change helps reviewers more than generated text. The
[PR template](https://github.com/WLAN-Pi/.github/blob/main/docs/pull_request_template.md)
has three headings:

- **What changed:** what behaves differently and why. Link the issue, for
  example `closes #42`.
- **How it was tested:** the commands, tests, or CI runs. For hardware, name
  the device and image version. Without a WLAN Pi, say so under the next
  heading and a maintainer can run the device check.
- **What I'm unsure about:** what you did not verify, risks, and follow-ups.
  "Nothing" is a fine answer.

### Code comments

A comment explains why the code is written the way it is. See
[Code Comments](style/COMMENTS.md) for which comments to keep.

### Breaking changes

If you're adding breaking changes, document them in your PR description:

```
1. Who is affected
2. What needs migrated
3. Why this breaking change
4. Severity
```

### Increasing acceptance likelihood

To increase the likelihood of your PR being accepted:

- Follow standards for style and code quality (see [Style Guide](style/README.md))
- Include documentation updates
- Add a test for a behavior change, or say in the PR why one is not practical
- Keep your change as focused as possible
- Write [good commit messages](http://tbaggery.com/2008/04/19/a-note-about-git-commit-messages.html)
- Reference the issue your PR closes (e.g., "closes #42")

### Merging for maintainers

When merging contributor PRs (feature or bugfix branches into `main`), use squash merge by default. This collapses noisy WIP commits into a single clean commit on `main`.

## Version control best practices

- **Feature branches**: `feature/short-description` - branch from `main`, merge back to `main`
- **Bugfix branches**: `fix/short-description` - branch from `main`, merge back to `main`
- **Hotfix branches**: `hotfix/short-description` - branch from `main`, merge back to `main`
- Never rewrite history on `main` or `debian/<codename>` branches
- Tag all releases on `main` with semantic versioning: `vX.Y.Z`

## Code Review

All code should go through review before merging. This helps:

- Catch bugs early
- Ensure consistency with project standards
- Share knowledge across the team
- Maintain code quality

## Issues

Found a bug? Have a feature idea? Create an issue first:

1. Check if an issue already exists
2. Use clear, descriptive titles
3. Include steps to reproduce for bugs, when you have them
4. Explain the use case for features

Even if you're already working on a fix, create an issue to document it.

### Good Bug Reports

The issue forms ask for what we need. Only "What happened?" is required; the
rest is optional, but hardware (`wlanpi-model`), version
(`cat /etc/wlanpi-release`), and log output help most. If you know where in the
code the problem is, mention it.

If we ask a question and don't hear back, we may close the issue. Comment any
time and we'll reopen it.

### Labels

Give every issue and pull request at least one type label:

| Label | Use for |
|-------|---------|
| `bug` | Something that does not work as documented |
| `enhancement` | New behavior. Do not use `feature`, which stays only for old issues. |
| `documentation` | Documentation only |
| `chore` | CI, build, refactoring, and tests |
| `hardening` | Lowers risk where no exploit is known |
| `dependencies` | Dependency updates. Dependabot adds it. |

Add `backlog` to an issue that is accepted but not scheduled. `untriaged`
marks a report that no maintainer has looked at yet.

## Security guidelines

### Running as root

Avoid running as root unless absolutely necessary:

- Use specific user accounts for services (e.g., `wlanpi` user)
- Drop privileges after initialization when possible
- Document why root is required if it must be used

### Systemd hardening

If your application runs as a systemd service, apply security options:

```ini
[Service]
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/log/your-app
```

Learn more:
- [Systemd Analyze](https://www.freedesktop.org/software/systemd/man/systemd-analyze.html)
- [Systemd Service Hardening](https://github.com/alegrey91/systemd-service-hardening)

## Questions?

- Dev [Slack](https://wlanpi.slack.com) (contact a team member for access)
- Open a discussion issue
- Reach out to maintainers

## See Also

- [Git Workflow Guide](GIT_WORKFLOW.md) - Git fundamentals for beginners
- [Getting Started](GETTING_STARTED.md) - Development environment setup
- [Release Process](RELEASE_PROCESS.md) - For core team release procedures
- [Style Guide](style/README.md) - Code style and packaging standards
