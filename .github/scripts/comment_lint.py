"""Fail when a change adds an unjustified comment line.

Checks only lines added since a base commit, compared with the working tree.
Every added comment line fails by default unless a rule below allows the line:

  shebang          #!...
  license header   copyright, SPDX, or license line (and a top-of-file license block)
  tool directive   noqa, type: ignore, shellcheck, pragma, ruff, mypy, eslint, @ts-*
  ponytail         ponytail: <note> (no issue or PR numbers)
  TODO with link   TODO, FIXME, XXX or HACK with an issue number or URL
  comment-ok       comment-ok: <reason> (three or more words, no issue or PR numbers)

Contiguous whole-line continuations of a valid ponytail, TODO-with-link, or
comment-ok block pass unless a line fails a specific rule below:

  commented-out-code   a whole-line comment that holds code
  banner               a rule line such as `# -----`, or a title between rules
  narration            a comment that narrates the change ("added", "per review")
  todo-no-link         a TODO, FIXME, XXX or HACK with no issue number or URL
  bad-comment-ok       a comment-ok: marker with fewer than three words of reason
  issue-number         an issue or PR number (#123, repo#123) outside a TODO
  unjustified-comment  any other added comment line

Usage: comment_lint.py [BASE]   (default BASE: origin/HEAD)
"""

from __future__ import annotations

import ast
import io
import re
import subprocess
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

SLASH_SUFFIXES = {".js", ".mjs", ".ts"}
MIN_ESCAPE_WORDS = 3

HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
ESCAPE = re.compile(r"\bcomment-ok:\s*(.*)", re.IGNORECASE)
WORD = re.compile(r"[A-Za-z0-9]")
PONYTAIL = re.compile(r"\bponytail:\s*\S", re.IGNORECASE)
DIRECTIVE = re.compile(
    r"\bnoqa\b|\btype:\s*ignore\b|\bpragma\b|\bshellcheck\s+(?:disable|enable|source|shell)="
    r"|\b(?:pylint|mypy|pyright|ruff|isort|fmt):|\bnosec\b|-\*-|\bcoding[:=]|\bvim?:"
    r"|\beslint-(?:disable|enable)|\bprettier-ignore\b|\bistanbul\b"
    r"|@ts-(?:ignore|expect-error|nocheck|check)\b",
    re.IGNORECASE,
)
LICENSE_HEADER = re.compile(
    r"^(?:copyright\b|\(c\)|spdx-license-identifier:|licen[cs]e[ds]?\b|maintainer\s*:"
    r"|author\s*:|all rights reserved)",
    re.IGNORECASE,
)
BANNER_RULE = re.compile(r"^[-=#*~_+/<>]{3,}|[-=#*~_+/<>]{3,}$")
NARRATION_OPENER = re.compile(
    r"^(?:added|removed|renamed|replaced|refactored|changed|previously)\s+\w",
    re.IGNORECASE,
)
NARRATION = re.compile(
    r"\bpreviously[,:]|\(previously\b"
    r"|\b(?:was|were|had been)\s+previously\b"
    r"|\bper (?:the |code |pr )?review\b|\breview(?:er)? (?:asked|requested|feedback)\b"
    r"|\bthis (?:fix|patch|pr|commit)\b"
    r"|\b(?:before|after|until) (?:this|the) (?:fix|change|patch)\b"
    r"|\b(?:i|we) (?:added|changed|removed|fixed|moved|replaced|renamed)\b"
    r"|\bfixed (?:a |the )?(?:bug|issue|regression)\b",
    re.IGNORECASE,
)
TODO = re.compile(r"\b(?:TODO|FIXME|XXX|HACK)\b")
ISSUE_LINK = re.compile(r"#\d+|https?://|\b[\w.-]+/[\w.-]+#\d+")
ISSUE_NUMBER = re.compile(r"#[1-9]\d*\b")
PYTHON_CLAUSE = re.compile(r"^(?:else|try|finally)\s*:$|^(?:elif|except)\b.*:$")
PYTHON_KEYWORD = re.compile(
    r"^(?:import|from|def|class|return|raise|del|assert|await|yield|if|while|for|with)\s"
)
CODE_SIGNAL = re.compile(r"[()\[\]{}=]|\w\.\w|,$")
CLOSING_ONLY = re.compile(r"^[)\]}]+[,;]?$")
SHELL_COMMAND = (
    r"(?:sudo|echo|printf|cd|export|local|source|apt|apt-get|pip3?|python3?|rm|cp|mv"
    r"|mkdir|chmod|chown|systemctl|curl|wget|git|exit|set|install|ln|sed|grep)"
)
SHELL_CODE = re.compile(
    rf"^{SHELL_COMMAND}\s+(?:[-/$\"'.~]|{SHELL_COMMAND}\s)|^{SHELL_COMMAND}$"
    r"|^[A-Za-z_]\w*=(?:\"[^\"]*\"|'[^']*'|\S+)$|^(?:if|while|until)\s+\[|^(?:fi|done|then|else|esac|do)$"
    r"|\s(?:\|\||&&)\s+\w|\$\("
)
SHELL_EXAMPLE = re.compile(r"^#\s{2,}\S")
SHELL_OPEN_QUOTED_VALUE = re.compile(
    r"^(?:(?:export|local|readonly|declare)\s+)?[A-Za-z_]\w*='[^']*$"
)
YAML_CODE = re.compile(r"^-?\s*[a-z][\w-]*:(?:\s+[^\s#]+)?$|^-\s+(?:name|uses|run):")
INI_CODE = re.compile(r"^\[[\w.\-\" ]+\]$|^[\w.-]+\s*=\s*\S")
JS_CODE = re.compile(
    r"^(?:const|let|var|function|return|import|export|if|for|while)\b.*[;{(=]"
    r"|^[\w.$]+\s*\(.*\)\s*;?$|^[\w.$\[\]]+\s*=\s*\S.*;$|^[})\]]+[;,)]*$"
)


@dataclass(frozen=True)
class Comment:
    line: int
    text: str
    whole_line: bool


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    text: str


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
    )
    return result.stdout


def added_lines(base: str) -> dict[str, set[int]]:
    diff = git(
        "-c",
        "core.quotepath=off",
        "diff",
        "--no-color",
        "--no-ext-diff",
        "--unified=0",
        "--diff-filter=ACMR",
        "-M",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        base,
        "--",
    )
    lines_by_path: dict[str, set[int]] = {}
    path = ""
    for diff_line in diff.splitlines():
        if diff_line.startswith("+++ "):
            path = diff_line[6:].rstrip("\t") if diff_line.startswith("+++ b/") else ""
            continue
        header = HUNK_HEADER.match(diff_line)
        if header is None or path == "":
            continue
        start = int(header.group(1))
        count = 1 if header.group(2) is None else int(header.group(2))
        lines_by_path.setdefault(path, set()).update(range(start, start + count))
    return lines_by_path


def language(path: Path, first_line: str) -> str:
    suffix = path.suffix.lower()
    if suffix == ".py":
        return "python"
    if suffix in {".sh", ".bash"}:
        return "shell"
    if suffix in {".yml", ".yaml"}:
        return "yaml"
    if suffix in {".toml", ".ini", ".cfg"}:
        return "ini"
    if suffix in SLASH_SUFFIXES:
        return "js"
    if suffix == "" and first_line.startswith("#!"):
        if "python" in first_line:
            return "python"
        if re.search(r"\b(?:ba|z|da)?sh\b", first_line):
            return "shell"
    return ""


def python_comments(source: str) -> list[Comment] | None:
    comments: list[Comment] = []
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, SyntaxError):
        return None
    for token in tokens:
        if token.type != tokenize.COMMENT:
            continue
        before = token.line[: token.start[1]]
        comments.append(Comment(token.start[0], token.string, before.strip() == ""))
    return comments


def whole_line_comments(lines: list[str], marker: str) -> list[Comment]:
    comments: list[Comment] = []
    for number, text in enumerate(lines, start=1):
        stripped = text.strip()
        if stripped.startswith(marker):
            comments.append(Comment(number, stripped, True))
    return comments


def shell_comments(lines: list[str]) -> list[Comment]:
    comments: list[Comment] = []
    in_quoted_value = False
    for number, text in enumerate(lines, start=1):
        if in_quoted_value:
            in_quoted_value = "'" not in text
            continue
        stripped = text.strip()
        if stripped.startswith("#"):
            comments.append(Comment(number, stripped, True))
            continue
        in_quoted_value = SHELL_OPEN_QUOTED_VALUE.match(stripped) is not None
    return comments


def find_js_comment_start(line: str) -> tuple[int, str] | None:
    quote = ""
    escaped = False
    index = 0
    length = len(line)
    while index < length:
        ch = line[index]
        if quote != "":
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = ""
            index += 1
            continue
        if ch in {"'", '"', "`"}:
            quote = ch
            index += 1
            continue
        if ch == "\\":
            index += 2
            continue
        if ch == "/" and index + 1 < length:
            nxt = line[index + 1]
            if nxt == "/":
                return (index, "//")
            if nxt == "*":
                return (index, "/*")
        index += 1
    return None


def js_comments(lines: list[str]) -> list[Comment]:
    comments: list[Comment] = []
    in_block = False
    for number, text in enumerate(lines, start=1):
        stripped = text.strip()
        if in_block:
            end = stripped.find("*/")
            if end != -1:
                comments.append(Comment(number, stripped[: end + 2], True))
                in_block = False
            else:
                comments.append(Comment(number, stripped, True))
            continue
        found = find_js_comment_start(text)
        if found is None:
            continue
        start, marker = found
        whole_line = text[:start].strip() == ""
        segment = text[start:].strip()
        if marker == "//":
            comments.append(Comment(number, segment, whole_line))
            continue
        end = segment.find("*/", 2)
        if end != -1:
            comments.append(Comment(number, segment[: end + 2], whole_line))
        else:
            comments.append(Comment(number, segment, whole_line))
            in_block = True
    return comments


def comment_body(raw: str) -> str:
    if raw.startswith("//"):
        body = raw[2:]
    elif raw.startswith("#"):
        body = raw[1:]
    else:
        body = raw
        if body.startswith("/*"):
            body = body[2:]
        if body.endswith("*/"):
            body = body[:-2]
        if body == "*" or (body.startswith("*") and not body.startswith("**")):
            body = body[1:]
    if body.startswith(":"):
        body = body[1:]
    return body.strip()


def is_banner_rule(raw: str) -> bool:
    return BANNER_RULE.search(comment_body(raw)) is not None


def has_real_reason(reason: str) -> bool:
    words = [token for token in reason.split() if WORD.search(token) is not None]
    return len(words) >= MIN_ESCAPE_WORDS


def python_parses_as_code(body: str) -> bool:
    if PYTHON_CLAUSE.match(body) is not None or CLOSING_ONLY.match(body) is not None:
        return True
    if CODE_SIGNAL.search(body) is None and PYTHON_KEYWORD.match(body) is None:
        return False
    for candidate in (body, body + ")", body + "]", body + "}", body + " pass"):
        try:
            tree = ast.parse(candidate)
        except (SyntaxError, ValueError):
            continue
        return any(is_code_node(node) for node in tree.body)
    return False


def is_code_node(node: ast.stmt) -> bool:
    if isinstance(node, ast.AnnAssign):
        return node.value is not None
    if not isinstance(node, ast.Expr):
        return True
    value = node.value
    if isinstance(value, ast.Name | ast.Constant | ast.Attribute):
        return False
    if isinstance(value, ast.Tuple):
        return not all(isinstance(element, ast.Name) for element in value.elts)
    return True


def looks_like_code(body: str, lang: str) -> bool:
    if lang == "python":
        return python_parses_as_code(body)
    if lang == "shell":
        return SHELL_CODE.search(body) is not None
    if lang == "yaml":
        return YAML_CODE.match(body) is not None
    if lang == "ini":
        return INI_CODE.match(body) is not None
    if lang == "js":
        return JS_CODE.match(body) is not None
    return False


def section_titles(comments: list[Comment]) -> set[int]:
    whole = {comment.line: comment for comment in comments if comment.whole_line}
    rules = {
        number for number, comment in whole.items() if is_banner_rule(comment.text)
    }
    titles: set[int] = set()
    for number in whole:
        if number in rules:
            continue
        if number - 1 in rules and number + 1 in rules:
            titles.add(number)
    return titles


def block_starts(comments: list[Comment]) -> set[int]:
    whole = {comment.line: comment for comment in comments if comment.whole_line}
    starts: set[int] = set()
    for number in whole:
        previous = whole.get(number - 1)
        if previous is None or ends_sentence(previous.text):
            starts.add(number)
    return starts


def ends_sentence(raw: str) -> bool:
    return is_banner_rule(raw) or raw.rstrip().endswith((".", "!", "?", ":"))


def is_narration(body: str, starts_block: bool) -> bool:
    if NARRATION.search(body) is not None:
        return True
    return starts_block and NARRATION_OPENER.match(body) is not None


def is_example(raw: str, lang: str) -> bool:
    return lang == "shell" and SHELL_EXAMPLE.match(raw) is not None


def license_block_lines(lines: list[str], comments: list[Comment]) -> set[int]:
    whole = {comment.line: comment for comment in comments if comment.whole_line}
    first_code_line = len(lines) + 1
    for number, text in enumerate(lines, start=1):
        if text.strip() != "" and number not in whole:
            first_code_line = number
            break
    header_numbers = sorted(n for n in whole if n < first_code_line)
    licensed: set[int] = set()
    block: list[int] = []
    for number in header_numbers:
        if len(block) > 0 and number != block[-1] + 1:
            if any(LICENSE_HEADER.match(comment_body(whole[n].text)) for n in block):
                licensed.update(block)
            block = []
        block.append(number)
    if len(block) > 0 and any(
        LICENSE_HEADER.match(comment_body(whole[n].text)) for n in block
    ):
        licensed.update(block)
    return licensed


def block_starter_kind(body: str) -> str:
    if TODO.search(body) and ISSUE_LINK.search(body) is not None:
        return "todo"
    escape = ESCAPE.search(body)
    if escape is not None:
        if ISSUE_NUMBER.search(body) is None and has_real_reason(escape.group(1)):
            return "escape"
        return ""
    if PONYTAIL.search(body) and ISSUE_NUMBER.search(body) is None:
        return "ponytail"
    return ""


def allowed_continuations(comments: list[Comment]) -> dict[int, str]:
    whole = {comment.line: comment for comment in comments if comment.whole_line}
    kinds: dict[int, str] = {}
    for number in sorted(whole):
        raw = whole[number].text
        body = comment_body(raw)
        starter = block_starter_kind(body)
        if starter != "":
            kinds[number] = starter
            continue
        if (
            body == ""
            or is_banner_rule(raw)
            or TODO.search(body) is not None
            or ESCAPE.search(body) is not None
        ):
            continue
        previous_kind = kinds.get(number - 1, "")
        if previous_kind != "":
            kinds[number] = previous_kind
    return kinds


def problem(
    comment: Comment,
    lang: str,
    titles: set[int],
    starts: set[int],
    license_lines: set[int],
    continuations: dict[int, str],
) -> str:
    raw = comment.text
    body = comment_body(raw)
    if raw.startswith("#!") or body == "":
        return ""
    if LICENSE_HEADER.match(body) or comment.line in license_lines:
        return ""
    if DIRECTIVE.search(body):
        return ""
    if TODO.search(body):
        if ISSUE_LINK.search(body) is not None:
            return ""
        return "todo-no-link"
    escape = ESCAPE.search(body)
    if escape is not None:
        if ISSUE_NUMBER.search(body) is not None:
            return "issue-number"
        if has_real_reason(escape.group(1)):
            return ""
        return "bad-comment-ok"
    if PONYTAIL.search(body):
        if ISSUE_NUMBER.search(body) is not None:
            return "issue-number"
        return ""
    if is_narration(body, comment.line in starts):
        return "narration"
    if comment.whole_line and (is_banner_rule(raw) or comment.line in titles):
        return "banner"
    if comment.whole_line and not is_example(raw, lang) and looks_like_code(body, lang):
        return "commented-out-code"
    continuation = continuations.get(comment.line, "")
    if continuation != "todo" and ISSUE_NUMBER.search(body) is not None:
        return "issue-number"
    if continuation != "":
        return ""
    return "unjustified-comment"


def check_file(path: str, wanted: set[int]) -> list[Finding]:
    file_path = Path(path)
    if not file_path.is_file():
        return []
    try:
        source = file_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    lines = source.splitlines()
    first_line = lines[0] if len(lines) > 0 else ""
    lang = language(file_path, first_line)
    if lang == "":
        return []
    if lang == "python":
        comments = python_comments(source)
        if comments is None:
            comments = whole_line_comments(lines, "#")
    elif lang == "js":
        comments = js_comments(lines)
    elif lang == "shell":
        comments = shell_comments(lines)
    else:
        comments = whole_line_comments(lines, "#")
    titles = section_titles(comments)
    starts = block_starts(comments)
    license_lines = license_block_lines(lines, comments)
    continuations = allowed_continuations(comments)
    findings: list[Finding] = []
    for comment in comments:
        if comment.line not in wanted:
            continue
        kind = problem(comment, lang, titles, starts, license_lines, continuations)
        if kind != "":
            findings.append(Finding(path, comment.line, kind, comment.text.strip()))
    return findings


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(errors="backslashreplace")
    base = argv[1] if len(argv) > 1 else "origin/HEAD"
    top = git("rev-parse", "--show-toplevel").strip()
    findings: list[Finding] = []
    for path, wanted in sorted(added_lines(base).items()):
        findings.extend(check_file(str(Path(top) / path), wanted))
    for finding in findings:
        shown = Path(finding.path).relative_to(top)
        print(f"{shown}:{finding.line}: {finding.kind}: {finding.text}")
    if len(findings) == 0:
        return 0
    print(
        f"comment_lint: {len(findings)} comment line(s) failed. Remove the comment,"
        " simplify the code, or mark a real external constraint with"
        " `comment-ok: <reason>` (three or more words, no issue or PR numbers).",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
