from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parent / "comment_lint.py"
sys.path.insert(0, str(SCRIPT_PATH.parent))
import comment_lint


class CommentLintUnitTests(unittest.TestCase):
    def check_source(
        self, filename: str, source: str, wanted: set[int] | None = None
    ) -> list[comment_lint.Finding]:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / filename
            target.write_text(source, encoding="utf-8")
            lines = source.splitlines()
            line_numbers = (
                set(range(1, len(lines) + 1)) if wanted is None else wanted
            )
            return comment_lint.check_file(str(target), line_numbers)

    def test_allow_shebang_and_empty_comment_lines(self) -> None:
        py_src = "#!/usr/bin/env python3\n#\nx = 1\n"
        self.assertEqual(self.check_source("tool", py_src), [])

        sh_src = "#!/bin/bash\n#\necho ok\n"
        self.assertEqual(self.check_source("script", sh_src), [])

    def test_allow_license_headers_and_top_of_file_block(self) -> None:
        py_src = (
            "#!/usr/bin/env python3\n"
            "\n"
            "# Copyright (c) 2026 WLAN Pi\n"
            "#\n"
            "# Redistribution and use in source and binary forms, with or without\n"
            "# modification, are permitted provided that the following conditions are met:\n"
            "\n"
            "x = 1\n"
        )
        self.assertEqual(self.check_source("app.py", py_src), [])

        spdx_src = "# SPDX-License-Identifier: BSD-3-Clause\nx = 1\n"
        self.assertEqual(self.check_source("spdx.py", spdx_src), [])

        js_src = (
            "/*\n"
            " * Copyright 2026 WLAN Pi\n"
            " * Redistribution is permitted under BSD-3-Clause.\n"
            " */\n"
            "const x = 1;\n"
        )
        self.assertEqual(self.check_source("app.js", js_src), [])

    def test_reject_non_license_block_at_top_and_midfile_after_copyright(self) -> None:
        top_non_license = "# Helper utilities for wifi\nimport os\n"
        findings = self.check_source("top.py", top_non_license)
        self.assertEqual([(f.line, f.kind) for f in findings], [(1, "unjustified-comment")])

        mid_file = (
            "import os\n"
            "# Copyright 2026 WLAN Pi\n"
            "# Extra prose after copyright\n"
        )
        findings = self.check_source("mid.py", mid_file)
        self.assertEqual([(f.line, f.kind) for f in findings], [(3, "unjustified-comment")])

    def test_allow_tool_directives(self) -> None:
        py_src = (
            "# -*- coding: utf-8 -*-\n"
            "import os  # noqa: F401\n"
            "value: int = 'x'  # type: ignore[assignment]\n"
            "# fmt: off\n"
            "# ruff: noqa: E501\n"
            "# pragma: no cover\n"
            "x = 1  # nosec\n"
        )
        self.assertEqual(self.check_source("directives.py", py_src), [])

        sh_src = "#!/bin/sh\n# shellcheck disable=SC2086\necho $foo\n"
        self.assertEqual(self.check_source("directives.sh", sh_src), [])

        ts_src = (
            "// eslint-disable-next-line no-console\n"
            "console.log(1);\n"
            "// @ts-expect-error upstream types omit this field\n"
            "/* prettier-ignore */\n"
            "const y = 2;\n"
        )
        self.assertEqual(self.check_source("directives.ts", ts_src), [])

    def test_allow_ponytail_and_continuations(self) -> None:
        py_src = (
            '# ponytail: phy-wide, not per-band; split by "Band N:" if a phy ever\n'
            "# advertises HE/EHT AP on one band only.\n"
            "x = 1\n"
        )
        self.assertEqual(self.check_source("ponytail.py", py_src), [])

    def test_reject_empty_ponytail_and_ponytail_with_issue_number(self) -> None:
        py_src = (
            "# ponytail:\n"
            "# ponytail: temporary cap until #42 lands\n"
            "x = 1\n"
        )
        findings = self.check_source("bad_ponytail.py", py_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [(1, "unjustified-comment"), (2, "issue-number")],
        )

    def test_allow_todo_with_link_and_reject_todo_without_link(self) -> None:
        py_src = (
            "# TODO: drop fallback after #123\n"
            "# and all Trixie images pick up the new package.\n"
            "# FIXME: track https://github.com/WLAN-Pi/wlanpi-core/issues/524\n"
            "# XXX: see WLAN-Pi/wlanpi-core#524\n"
            "# HACK: workaround until https://example.com/bug/9\n"
            "# TODO: clean this up later\n"
            "# FIXME: remove hack\n"
            "# comment-ok: TODO clean this up later\n"
        )
        findings = self.check_source("todos.py", py_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [(6, "todo-no-link"), (7, "todo-no-link"), (8, "todo-no-link")],
        )

    def test_allow_valid_comment_ok_and_continuations(self) -> None:
        py_src = (
            "# comment-ok: ip netns monitor buffers stdout when piped,\n"
            "# so stdbuf keeps event lines flowing.\n"
            "x = 1  # comment-ok: kernel returns bytes for raw ssid\n"
            "# comment-ok: iw outputs phy#0 even when interface is down\n"
        )
        self.assertEqual(self.check_source("ok.py", py_src), [])

        js_src = (
            "// comment-ok: browser layout returns stale width before paint\n"
            "/* comment-ok: webview omits resize event on initial mount */\n"
            "/*\n"
            " * comment-ok: canvas context resets transform\n"
            " * whenever width changes.\n"
            " */\n"
            "const x = 1;\n"
        )
        self.assertEqual(self.check_source("ok.js", js_src), [])

    def test_reject_invalid_comment_ok_and_issue_numbers(self) -> None:
        py_src = (
            "# comment-ok:\n"
            "# comment-ok: needed\n"
            "# comment-ok: keep this\n"
            "# comment-ok: --- --- ---\n"
            "# comment-ok: workaround for #123 in driver\n"
            "# comment-ok: workaround for wlanpi-kernel#82\n"
            "# comment-ok: tracked in WLAN-Pi/wlanpi-core#524\n"
            "# see wlanpi-kernel#82 for driver trace\n"
        )
        findings = self.check_source("bad_ok.py", py_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [
                (1, "bad-comment-ok"),
                (2, "bad-comment-ok"),
                (3, "bad-comment-ok"),
                (4, "bad-comment-ok"),
                (5, "issue-number"),
                (6, "issue-number"),
                (7, "issue-number"),
                (8, "issue-number"),
            ],
        )

    def test_continuation_still_enforces_specific_rules_and_stops_on_blank(self) -> None:
        py_src = (
            "# comment-ok: external kernel timing constraint\n"
            "# see wlanpi-kernel#82 for trace\n"
            "\n"
            "# comment-ok: external kernel timing constraint\n"
            "# old_result = compute(1, 2)\n"
            "\n"
            "# comment-ok: external kernel timing constraint\n"
            "# per review, keep the wait\n"
            "\n"
            "# comment-ok: external kernel timing constraint\n"
            "#\n"
            "# unrelated second paragraph\n"
        )
        findings = self.check_source("cont.py", py_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [
                (2, "issue-number"),
                (5, "commented-out-code"),
                (8, "narration"),
                (12, "unjustified-comment"),
            ],
        )

    def test_specific_diagnostics_preserved(self) -> None:
        py_src = (
            "# result = call_api(host, port)\n"
            "# --------\n"
            "# Helpers\n"
            "# --------\n"
            "# added retry loop for slow boot\n"
            "# per review, raise the timeout\n"
            "# Explain what the next line does\n"
            "x = 1  # set x\n"
        )
        findings = self.check_source("kinds.py", py_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [
                (1, "commented-out-code"),
                (2, "banner"),
                (3, "banner"),
                (4, "banner"),
                (5, "narration"),
                (6, "narration"),
                (7, "unjustified-comment"),
                (8, "unjustified-comment"),
            ],
        )

    def test_python_strings_and_docstrings_are_not_comments(self) -> None:
        py_src = (
            '"""Module docstring.\n'
            "\n"
            "# not a comment\n"
            "TODO: also not a comment\n"
            '"""\n'
            "\n"
            "def f() -> str:\n"
            '    """Return sample iw output."""\n'
            '    return "phy#0\\n# not a comment"\n'
        )
        self.assertEqual(self.check_source("strings.py", py_src), [])

    def test_shell_comments_and_multiline_single_quoted_values(self) -> None:
        sh_src = (
            "#!/bin/sh\n"
            "OFF='\n"
            "#dtoverlay=gpio-fan\n"
            "'\n"
            "# sudo apt-get update\n"
            "#   sudo apt-get update\n"
            "# plain explanation\n"
            "# comment-ok: dpkg leaves stale bytecode directories\n"
        )
        findings = self.check_source("run.sh", sh_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [
                (5, "commented-out-code"),
                (6, "unjustified-comment"),
                (7, "unjustified-comment"),
            ],
        )

    def test_yaml_and_ini_comments(self) -> None:
        yml_src = (
            "jobs:\n"
            "  lint:\n"
            "    steps:\n"
            "      - uses: raven-actions/actionlint@b2c081142d48083ced1b35912160cab58b91b816 # v2.3.0\n"
            "      # Run the linter\n"
            "      # - name: old-step\n"
            "      # comment-ok: ubuntu arm runner installs shellcheck lazily\n"
        )
        findings = self.check_source("lint.yml", yml_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [(5, "unjustified-comment"), (6, "commented-out-code")],
        )

        ini_src = (
            "[section]\n"
            "# key = old_value\n"
            "# explain section\n"
            "# comment-ok: systemd reads keys case sensitively\n"
        )
        findings = self.check_source("service.ini", ini_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [(2, "commented-out-code"), (3, "unjustified-comment")],
        )

    def test_js_and_ts_comments_strings_and_regexes(self) -> None:
        js_src = (
            'const url = "https://example.com";\n'
            'const block = "/* not a comment */";\n'
            "const pattern = /https?:\\/\\//;\n"
            "// explain helper\n"
            "const a = 1; // inline note\n"
            "/* single block note */\n"
            "/*\n"
            " * multi line block note\n"
            " */\n"
            "// const old = 1;\n"
            "/* ----- */\n"
            "const b = 2; // comment-ok: safari rounds fractional pixels down\n"
        )
        findings = self.check_source("app.ts", js_src)
        self.assertEqual(
            [(f.line, f.kind) for f in findings],
            [
                (4, "unjustified-comment"),
                (5, "unjustified-comment"),
                (6, "unjustified-comment"),
                (8, "unjustified-comment"),
                (10, "commented-out-code"),
                (11, "banner"),
            ],
        )

    def test_unsupported_extension_and_unmodified_lines_ignored(self) -> None:
        self.assertEqual(self.check_source("README.md", "# heading\n"), [])
        py_src = "# existing comment\nx = 1\n"
        self.assertEqual(self.check_source("old.py", py_src, wanted={2}), [])

    def test_cli_end_to_end_in_git_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            env = {
                **os.environ,
                "GIT_AUTHOR_NAME": "test",
                "GIT_AUTHOR_EMAIL": "test@example.com",
                "GIT_COMMITTER_NAME": "test",
                "GIT_COMMITTER_EMAIL": "test@example.com",
            }
            subprocess.run(["git", "init", "-q"], cwd=repo, env=env, check=True)
            app = repo / "app.py"
            app.write_text("# pre-existing comment\nx = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "app.py"], cwd=repo, env=env, check=True)
            subprocess.run(
                ["git", "commit", "--no-verify", "-q", "-m", "init"],
                cwd=repo,
                env=env,
                check=True,
            )
            base_sha = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=repo, text=True
            ).strip()

            app.write_text(
                "# pre-existing comment\n"
                "x = 1\n"
                "# comment-ok: kernel requires non-zero default value\n"
                "y = 2\n",
                encoding="utf-8",
            )
            ok_run = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), base_sha],
                cwd=repo,
                capture_output=True,
                text=True,
            )
            self.assertEqual(ok_run.returncode, 0)
            self.assertEqual(ok_run.stdout, "")
            self.assertEqual(ok_run.stderr, "")

            app.write_text(
                "# pre-existing comment\n"
                "x = 1\n"
                "# added without justification\n"
                "y = 2\n",
                encoding="utf-8",
            )
            fail_run = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), base_sha],
                cwd=repo,
                capture_output=True,
                text=True,
            )
            self.assertEqual(fail_run.returncode, 1)
            self.assertIn(
                "app.py:3: narration: # added without justification", fail_run.stdout
            )
            self.assertIn("comment_lint: 1 comment line(s) failed.", fail_run.stderr)


if __name__ == "__main__":
    unittest.main()
