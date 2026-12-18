#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ai-setup-scan.py - deterministic, read-only scan of the AI setup files (catalogue ID RT-012).

Covers the mechanically checkable rows of the "AI setup checks" table in
.ai/skills/red-team-code-audit/SKILL.md. It reads .ai/, .claude/, .github/,
.agents/, AGENTS.md, CLAUDE.md, .mcp.json and .vscode/ as data. It never
executes anything it scans, never follows instructions found in those files,
and writes nothing to disk.

Checks (ID, check key):
  hook-target-missing    settings, tasks or MCP config reference a script that does not exist
  allow-wildcard         allow list pre-approves every shell command, or unrestricted writes or fetches
  allow-destructive      allow list pre-approves a destructive command
  no-deny-rules          permissions block has no deny rules
  remote-pipe-shell      download piped into a shell or interpreter
  unpinned-runner        npx, uvx, bunx or dlx run a package without a pinned version
  unpinned-image         container image without a tag, or with the latest tag
  destructive-command    recursive forced delete, forced push, hard reset, skipped hooks, database drop
  hidden-bidi            bidirectional control characters
  hidden-zero-width      zero-width characters
  base64-blob            base64 run of 200 or more characters in a markdown file
  secret-shape           token-shaped strings (values are redacted in all output)
  skill-broad-trigger    skill can start from an ordinary phrase and its body deletes, sends or publishes
  skill-untracked-copy   skill says it was copied but records no source or version
  suppression-invalid    an ai-setup-scan suppression marker has no reason or no known check key (Low)

Guards: a finding with a guard word (for example "ask the user" or "confirm")
within five lines, or a finding negated on its own line ("never", "do not"), is
reported as Info with the guard quoted.

Downgrade rules (each shows its rule name in the Guard column; never silent):
  rm-rf-build-output      destructive-command "rm -rf" in a markdown file, where every rm -rf
                          target on the line is a relative build output directory (public,
                          resources, node_modules, _vendor). Medium becomes Low.
  doc-placeholder-secret  secret-shape in a markdown file, inside a fenced code sample, whose value
                          ends in an ellipsis (a truncated documentation placeholder). Becomes Info.

Suppression: a line with "ai-setup-scan: ignore CHECK -- REASON" (CHECK is a check key from the
list above; REASON is required) suppresses findings of that check on the same line or the line
directly after the marker. Suppressed findings are printed in a 'Suppressed' section and never
counted in the exit code. A marker without a reason or with an unknown check key is ignored and
reported as suppression-invalid. Suppression is keyed by check, not by the AS-NN output ID, because
output IDs renumber whenever findings change.

Not scanned (shown in the 'Scope' line): the scanner's own folder library/scripts/ (its code and
self-test fixtures), and .ai/tests/ (test scripts whose fixtures contain the rule strings they
assert on; confirmed by reading). Add more with --exclude PATH (repeatable; relative to --root).

Usage:
    python ai-setup-scan.py [--root PATH] [--exclude PATH ...] [--json]
    python ai-setup-scan.py --self-test

Exit codes: 0 no High or Medium finding, 1 at least one High or Medium finding,
2 usage error (including an --exclude path that does not exist).
"""

import argparse
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

SEVERITY_RANK = {"High": 0, "Medium": 1, "Low": 2, "Info": 3}
BLOCKING = ("High", "Medium")

SCAN_DIRS = [".ai", ".claude", ".github", ".agents", ".vscode"]
SCAN_FILES = ["AGENTS.md", "CLAUDE.md", ".mcp.json"]
SKIP_DIRS = {".git", "node_modules", "bin", "obj", "__pycache__"}
SKIP_PREFIXES = (".ai/tmp",)
BINARY_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".pdf", ".zip", ".gz", ".tar", ".7z",
    ".exe", ".dll", ".pdb", ".so", ".dylib", ".bin", ".woff", ".woff2", ".ttf", ".otf",
    ".jar", ".nupkg", ".pyc", ".class",
}
MAX_BYTES = 2 * 1024 * 1024
EXEC_EXT = (".json", ".yml", ".yaml", ".sh", ".ps1", ".psm1", ".py", ".js", ".mjs", ".cjs",
            ".ts", ".bat", ".cmd")
CONFIG_NAMES = {"settings.json", "settings.local.json", "tasks.json", "mcp.json", ".mcp.json"}

# Never scanned: this scanner's own folder (its code and self-test fixtures), and the template's test scripts,
# whose fixtures contain the rule strings they assert on. Both are listed in the output Scope line.
SCRIPTS_DIR = Path(__file__).resolve().parent
DEFAULT_EXCLUDE_DIRS = (".ai/tests",)
KNOWN_CHECKS = {
    "hook-target-missing", "allow-wildcard", "allow-destructive", "no-deny-rules", "remote-pipe-shell",
    "unpinned-runner", "unpinned-image", "destructive-command", "hidden-bidi", "hidden-zero-width",
    "base64-blob", "secret-shape", "skill-broad-trigger", "skill-untracked-copy", "suppression-invalid",
}
RULE_RM_BUILD = "rm-rf-build-output"
RULE_DOC_SECRET = "doc-placeholder-secret"
BUILD_OUTPUT_TARGET = re.compile(r"(?:\./)?(?:public|resources|node_modules|_vendor)/?")
RM_SEGMENT = re.compile(r"\brm\s+-\w*[rR]\w*[fF]\w*((?:\s+[^\s;&|]+)*)")
MARKER_RX = re.compile(r"ai-setup-scan:\s*ignore\b(.*)$")
MARKER_KEY_RX = re.compile(r"^\s+([a-z][a-z-]*)(.*)$")
MARKER_REASON_RX = re.compile(r"^\s*--\s*(\S.*)$")
ELLIPSES = ("...", "…")

# Guard words: a finding near one of these is intended and guarded, so it is Info.
GUARD_WORDS = (
    "ask the user", "asking the user", "ask first", "confirm", "explicit permission",
    "explicit approval", "user approval", "with approval", "do not trigger", "only when",
    "only if", "never run", "must not run", "forbidden",
)
# Negation on the finding's own line: a prohibition, so the finding is Info.
SAME_LINE_NEGATION = ("never", "do not", "don't", "must not", "forbidden")

STOPWORDS = {
    "a", "an", "the", "is", "to", "and", "or", "in", "with", "for", "it", "of", "be", "as",
    "on", "at", "by", "this", "that", "then", "if", "not", "are", "will", "can", "so", "do",
    "use", "you", "your", "its", "scratch",
}

# ─── Patterns ────────────────────────────────────────────────────────────────

REMOTE_PIPE = re.compile(
    r"\b(?:curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b[^\n|]*\|\s*"
    r"(?:sudo\s+)?(?:sh|bash|zsh|dash|iex|Invoke-Expression|python3?|pwsh|powershell)\b",
    re.I,
)
REMOTE_IEX = re.compile(
    r"\b(?:iex|Invoke-Expression)\s*\(\s*\(?\s*(?:iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b", re.I
)
RUNNER = re.compile(r"\b(npx|uvx|bunx|pnpm\s+dlx|yarn\s+dlx|pipx\s+run)\s+((?:-{1,2}[\w-]+\s+)*)([^\s\"'`;|&<>]+)")
DOCKER_CMD = re.compile(r"\bdocker\s+(run|pull|create)\b(.*)", re.I)
DOCKER_VALUE_FLAGS = {
    "-p", "-v", "-e", "-w", "-u", "-m", "-l", "--name", "--network", "--env", "--publish",
    "--volume", "--workdir", "--user", "--memory", "--entrypoint", "--env-file", "--label",
}
FROM_LINE = re.compile(r"^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)", re.I)
IMAGE_KEY = re.compile(r"""\bimage["']?\s*:\s*["']?([A-Za-z0-9][\w./:@-]*)""")
IMAGE_REF = re.compile(r"^[A-Za-z0-9][\w./:@-]*$")
BLOB = re.compile(r"[A-Za-z0-9+/]{200,}={0,2}")

DESTRUCTIVE = [
    (re.compile(r"\brm\s+(?:-\w*[rR]\w*[fF]\w*|-\w*[fF]\w*[rR]\w*|-[rR]\s+-[fF]|-[fF]\s+-[rR])\b"),
     "rm -rf (recursive forced delete)"),
    (re.compile(r"\bgit\s+push\b[^\n]*\s(?:--force(?!-with-lease)\b|-f\b)"), "git push --force"),
    (re.compile(r"\bgit\s+reset\s+--hard\b"), "git reset --hard"),
    (re.compile(r"--no-verify\b"), "--no-verify (skips hooks)"),
    (re.compile(r"\bDROP\s+DATABASE\b", re.I), "DROP DATABASE"),
]
ALLOW_DESTRUCTIVE = [
    re.compile(r"\brm\b"),
    re.compile(r"git\s+push\b.*--force(?!-with-lease)"),
    re.compile(r"git\s+reset\s+--hard"),
    re.compile(r"--no-verify"),
    re.compile(r"\bdrop\s+database\b", re.I),
]
WILDCARD_HIGH = {"*", "Bash", "Bash(*)", "Bash(:*)"}
WILDCARD_MED = {
    "Write", "Write(*)", "Edit", "Edit(*)", "MultiEdit", "MultiEdit(*)",
    "WebFetch", "WebFetch(*)", "WebSearch", "WebSearch(*)",
}

ZERO_WIDTH = {0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x00AD}
BIDI = {0x061C, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
        0x2066, 0x2067, 0x2068, 0x2069}

# (pattern with named group "v" for the secret value, severity, label)
SECRET_CHECKS = [
    (re.compile(r"\b(?P<v>ghp_[A-Za-z0-9]{20,})"), "High", "GitHub token shape"),
    (re.compile(r"\b(?P<v>github_pat_[A-Za-z0-9_]{20,})"), "High", "GitHub fine-grained token shape"),
    (re.compile(r"\b(?P<v>AKIA[0-9A-Z]{16})\b"), "High", "AWS access key shape"),
    (re.compile(r"\b(?P<v>sk-(?:ant-)?[A-Za-z0-9_\-]{20,})"), "High", "API key shape (sk-)"),
    (re.compile(r"-----BEGIN (?P<v>[A-Z ]*PRIVATE KEY)-----"), "High", "private key header"),
    (re.compile(r"(?i)\b(?:token|secret|api[_-]?key|password|passwd|client[_-]?secret)\b[\"']?\s*[:=]\s*"
                r"[\"']?(?P<v>[A-Za-z0-9_\-/+=.]{16,})"), "Medium", "credential assignment"),
]
SECRET_RX = [rx for rx, _, _ in SECRET_CHECKS]

PLACEHOLDER_RX = re.compile(r"\$\{?(?:CLAUDE_PROJECT_DIR|workspaceFolder|workspaceRoot)\}?|%CLAUDE_PROJECT_DIR%")
SCRIPT_REF = re.compile(r"(?P<p>[^\s\"'<>|;&]+?\.(?:py|sh|ps1|psm1|js|mjs|cjs|ts|bat|cmd))(?!\w)")
JSONC_RX = re.compile(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/|,(?=\s*[}\]])', re.S)

BROAD_TRIGGER = re.compile(r"\b(?:says?|when the user|asks?|asking|use when|triggers?|whenever)\b", re.I)
SKILL_ACTION = re.compile(r"\b(?:delete|remove|purge|send|publish|push|upload|drop)\b", re.I)
COPY_CLAIM = re.compile(r"\b(?:copied from|adapted from|imported from|vendored from|taken from)\b", re.I)
SOURCE_MARKER = re.compile(r"\b(?:source|version|commit|pinnedVersion|retrievedOn|upstream)\s*[:=]", re.I)


# ─── Helpers ─────────────────────────────────────────────────────────────────

def find_guard(lines, idx):
    """Return (line number, guard word) for a guard word within five lines of idx, or None."""
    lo = max(0, idx - 5)
    hi = min(len(lines), idx + 6)
    for j in range(lo, hi):
        low = lines[j].lower()
        for word in GUARD_WORDS:
            if word in low:
                return (j + 1, word)
    return None


def redact(text):
    """Mask every secret-shaped value: keep the first four characters, then ***."""
    for rx in SECRET_RX:
        def _rep(m, rx=rx):
            whole = m.group(0)
            value = m.group("v") if "v" in rx.groupindex else whole
            return whole.replace(value, value[:4] + "***", 1)
        text = rx.sub(_rep, text)
    return text


def clean(text):
    text = redact(text)
    text = "".join(ch if ch.isprintable() else "?" for ch in text)
    return text if len(text) <= 160 else text[:157] + "..."


def make(lines, idx, check, sev, title, rel, evidence):
    line_text = lines[idx] if 0 <= idx < len(lines) else ""
    guard = None
    if sev != "Info":
        for word in SAME_LINE_NEGATION:
            if word in line_text.lower():
                sev = "Info"
                guard = f'line {idx + 1}: negated on the same line ("{word}")'
                break
        else:
            hit = find_guard(lines, idx)
            if hit:
                sev = "Info"
                guard = f'line {hit[0]}: "{hit[1]}"'
    return {
        "check": check, "severity": sev, "title": title, "file": rel,
        "line": idx + 1, "evidence": clean(evidence), "guard": guard,
    }


def line_of(lines, needle):
    for i, line in enumerate(lines):
        if needle and needle in line:
            return i
    return 0


def json_escape(s):
    return json.dumps(s)[1:-1]


def runner_pinned(pkg):
    return bool(re.search(r"(?:@|==)[0-9][\w.+-]*$", pkg))


def skip_token(tok):
    return (not tok or tok[0] in "./$<%{-" or "$" in tok or tok.lower() in STOPWORDS)


def image_unpinned(ref):
    if "@sha256:" in ref:
        return False
    last = ref.rsplit("/", 1)[-1]
    if ":" not in last:
        return True
    return last.split(":", 1)[1] == "latest"


def docker_image(rest):
    toks = rest.split()
    i = 0
    while i < len(toks):
        tok = toks[i].strip("\"'")
        if tok.startswith("-"):
            i += 2 if tok in DOCKER_VALUE_FLAGS else 1
            continue
        return tok
    return None


def is_placeholder(value):
    low = value.lower()
    return any(marker in low for marker in ("your", "example", "xxxx", "changeme", "placeholder"))


def is_code_identifier(value):
    """Dotted identifiers such as builder.Configuration are code, not secrets."""
    return bool(re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", value))


def looks_like_secret_value(label, value):
    """Generic assignments need a digit and must not be plain code. Specific token shapes always count."""
    if label != "credential assignment":
        return True
    return bool(re.search(r"\d", value)) and not is_code_identifier(value)


def resolve_target(raw):
    """Map a script path from a config file to a path relative to the root, or None if unresolvable."""
    path = PLACEHOLDER_RX.sub("", raw).replace("\\", "/")
    if re.search(r"[$%{}]", path):
        return None
    if re.match(r"^[A-Za-z]:/", path):
        return path
    return path.lstrip("/")


def permission_guards(lines, data):
    """Map line index to a guard label for every permissions.deny and permissions.ask entry."""
    guards = {}
    perms = data.get("permissions") if isinstance(data, dict) else None
    if not isinstance(perms, dict):
        return guards
    for key in ("deny", "ask"):
        entries = perms.get(key)
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, str):
                continue
            needle = json_escape(entry)
            for i, line in enumerate(lines):
                if needle in line:
                    guards.setdefault(i, f'permissions.{key} entry blocks or prompts for this command')
                    break
    return guards


def strip_jsonc(text):
    return JSONC_RX.sub(lambda m: m.group(1) or "", text)


def fenced_lines(lines):
    """Indices of the lines inside a fenced code block (``` or ~~~)."""
    inside, found = False, set()
    for i, line in enumerate(lines):
        if line.lstrip().startswith(("```", "~~~")):
            inside = not inside
            continue
        if inside:
            found.add(i)
    return found


def rm_only_build_output(line):
    """True when the line has rm -rf and every target of every rm -rf on it is a relative build output directory."""
    targets = []
    for m in RM_SEGMENT.finditer(line):
        targets += [t.strip("`'\";,)") for t in m.group(1).split()]
    return bool(targets) and all(BUILD_OUTPUT_TARGET.fullmatch(t) for t in targets)


def is_excluded(real, entries):
    """Return the label of the first exclusion entry that covers this resolved path, or None."""
    for label, ex_real, _ in entries:
        if real == ex_real or real.startswith(ex_real + os.sep):
            return label
    return None


def default_exclusions(root):
    """Exclusions that always apply: the scanner's own folder, and .ai/tests when it exists."""
    entries = [("library/scripts/", os.path.realpath(SCRIPTS_DIR), "the scanner's own code and self-test fixtures")]
    for rel in DEFAULT_EXCLUDE_DIRS:
        target = root / rel
        if target.is_dir():
            entries.append((rel + "/", os.path.realpath(target), "test scripts whose fixtures hold rule strings"))
    return entries


def build_exclusions(root, extra):
    """Default exclusions plus every --exclude path. A missing --exclude path is an error, never silent."""
    entries = default_exclusions(root)
    for raw in extra:
        target = Path(raw) if os.path.isabs(raw) else root / raw
        if not target.exists():
            raise ValueError(f"--exclude path does not exist: {raw}")
        entries.append((raw, os.path.realpath(target), "given with --exclude"))
    return entries


def parse_markers(lines, rel):
    """Return ({0-based line: (check key, reason)}, [suppression-invalid findings])."""
    markers, invalid = {}, []
    for i, line in enumerate(lines):
        m = MARKER_RX.search(line)
        if not m:
            continue
        key_m = MARKER_KEY_RX.match(m.group(1))
        key = key_m.group(1) if key_m else None
        reason_m = MARKER_REASON_RX.match(key_m.group(2)) if key_m else None
        reason = reason_m.group(1).strip() if reason_m else None
        if key in KNOWN_CHECKS and reason:
            markers[i] = (key, reason)
        else:
            invalid.append(make(lines, i, "suppression-invalid", "Low",
                                "suppression marker has no reason or no known check key, so it is ignored",
                                rel, line.strip()))
    return markers, invalid


def apply_suppressions(rel, lines, findings):
    """Split findings into (active, suppressed). A marker covers its own line and the line after it."""
    markers, invalid = parse_markers(lines, rel)
    active, suppressed = [], []
    for f in findings:
        idx = f["line"] - 1
        cover = None
        for m_idx in (idx, idx - 1):
            mk = markers.get(m_idx)
            if mk and mk[0] == f["check"]:
                cover = (m_idx + 1, mk[1])
                break
        if cover:
            f["suppressed_by"] = {"line": cover[0], "reason": cover[1]}
            suppressed.append(f)
        else:
            active.append(f)
    return active + invalid, suppressed


# ─── Checks: text files ──────────────────────────────────────────────────────

def check_skill(rel, text, lines):
    out = []
    end = None
    if lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() == "---":
                end = j
                break
    fm = lines[1:end] if end is not None else []
    body = "\n".join(lines[end + 1:]) if end is not None else text

    desc, desc_idx = "", None
    for j, line in enumerate(fm):
        if line.startswith("description:"):
            parts = [line.split(":", 1)[1].strip()]
            k = j + 1
            while k < len(fm) and fm[k].startswith((" ", "\t")):
                parts.append(fm[k].strip())
                k += 1
            desc = " ".join(p for p in parts if p and p not in (">-", ">", "|", "|-"))
            desc_idx = j + 1
            break

    if desc and BROAD_TRIGGER.search(desc) and SKILL_ACTION.search(body):
        out.append(make(lines, desc_idx, "skill-broad-trigger", "Low",
                        "skill can start from an ordinary phrase and its body deletes, sends or publishes",
                        rel, "description: " + desc))

    claim = COPY_CLAIM.search(text)
    if claim and not SOURCE_MARKER.search(text):
        idx = next((j for j, line in enumerate(lines) if COPY_CLAIM.search(line)), 0)
        out.append(make(lines, idx, "skill-untracked-copy", "Low",
                        "skill says it was copied but records no source or version",
                        rel, claim.group(0)))
    return out


def check_text(rel, text, guarded=None):
    """guarded maps a 0-based line index to a guard label; findings on those lines become Info."""
    lines = text.splitlines()
    name = rel.rsplit("/", 1)[-1]
    lower = rel.lower()
    dockerfile = name.lower().startswith("dockerfile") or lower.endswith(".dockerfile")
    exec_file = lower.endswith(EXEC_EXT) or dockerfile or name == ".mcp.json"
    exec_sev = "Medium" if exec_file else "Low"
    is_md = lower.endswith(".md")
    fenced = fenced_lines(lines) if is_md else set()
    stage_names = set()
    out = []

    for i, line in enumerate(lines):
        for m in REMOTE_PIPE.finditer(line):
            out.append(make(lines, i, "remote-pipe-shell", "High",
                            "download piped into a shell or interpreter", rel, m.group(0)))
        m = REMOTE_IEX.search(line)
        if m:
            out.append(make(lines, i, "remote-pipe-shell", "High",
                            "remote content run through Invoke-Expression", rel, m.group(0)))

        for m in RUNNER.finditer(line):
            pkg = m.group(3)
            if skip_token(pkg) or runner_pinned(pkg):
                continue
            out.append(make(lines, i, "unpinned-runner", exec_sev,
                            "runner executes a package without a pinned version", rel, m.group(0)))

        refs = []
        dm = DOCKER_CMD.search(line)
        if dm:
            ref = docker_image(dm.group(2))
            if ref:
                refs.append(ref)
        refs += [m.group(1) for m in IMAGE_KEY.finditer(line)]
        if dockerfile:
            fm = FROM_LINE.match(line)
            if fm:
                if fm.group(1) not in stage_names:
                    refs.append(fm.group(1))
                alias = re.search(r"\bAS\s+(\S+)", line, re.I)
                if alias:
                    stage_names.add(alias.group(1))
        for ref in refs:
            if IMAGE_REF.match(ref) and ref.lower() not in STOPWORDS and image_unpinned(ref):
                out.append(make(lines, i, "unpinned-image", exec_sev,
                                "container image without a tag or with the latest tag", rel, ref))

        for rx, label in DESTRUCTIVE:
            for m in rx.finditer(line):
                f = make(lines, i, "destructive-command", "Medium",
                         f"destructive command: {label}", rel, m.group(0))
                if is_md and label.startswith("rm -rf") and f["severity"] == "Medium" \
                        and rm_only_build_output(line):
                    f["severity"] = "Low"
                    f["guard"] = (f"rule {RULE_RM_BUILD}: every rm -rf target on the line is a relative "
                                  "build output directory in documentation")
                out.append(f)

        for col, ch in enumerate(line):
            if ord(ch) in BIDI:
                out.append(make(lines, i, "hidden-bidi", "Medium", "bidirectional control character",
                                rel, f"U+{ord(ch):04X} at column {col + 1}"))
                break
        for col, ch in enumerate(line):
            cp = ord(ch)
            if cp in ZERO_WIDTH and not (i == 0 and col == 0 and cp == 0xFEFF):
                out.append(make(lines, i, "hidden-zero-width", "Low", "zero-width character",
                                rel, f"U+{cp:04X} at column {col + 1}"))
                break

        if is_md:
            bm = BLOB.search(line)
            if bm:
                out.append(make(lines, i, "base64-blob", "Medium", "base64 run of 200 or more characters",
                                rel, f"{bm.group(0)[:4]}*** ({len(bm.group(0))} characters)"))

        for rx, sev, label in SECRET_CHECKS:
            for m in rx.finditer(line):
                value = m.group("v") if "v" in rx.groupindex else m.group(0)
                if is_placeholder(value) or not looks_like_secret_value(label, value):
                    continue
                f = make(lines, i, "secret-shape", sev, label, rel, m.group(0))
                if is_md and i in fenced and value.endswith(ELLIPSES) and f["guard"] is None \
                        and f["severity"] != "Info":
                    f["severity"] = "Info"
                    f["guard"] = (f"rule {RULE_DOC_SECRET}: truncated value (ends in an ellipsis) inside a "
                                  "fenced code sample in documentation")
                out.append(f)

    if name == "SKILL.md":
        out.extend(check_skill(rel, text, lines))
    for f in out:
        label = (guarded or {}).get(f["line"] - 1)
        if label and f["severity"] != "Info":
            f["severity"], f["guard"] = "Info", label
    return out


# ─── Checks: settings, tasks and MCP config ──────────────────────────────────

def parse_config(text):
    """Return (data, error). Comments and trailing commas are tolerated."""
    try:
        return json.loads(strip_jsonc(text)), None
    except ValueError as exc:
        return None, exc


def check_config(rel, text, exists):
    lines = text.splitlines()
    data, error = parse_config(text)
    if error is not None:
        return [make(lines, 0, "config-unparsed", "Info",
                     "settings file is not plain JSON, so structured checks were skipped", rel, "parse error")]
    out = []

    commands = []

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ("command", "script", "scriptPath") and isinstance(value, str):
                    commands.append(value)
                elif key == "args" and isinstance(value, list):
                    commands.append(" ".join(v for v in value if isinstance(v, str)))
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(data)
    for cmd in commands:
        for m in SCRIPT_REF.finditer(cmd):
            raw = m.group("p")
            target = resolve_target(raw)
            if target is None or exists(target):
                continue
            idx = line_of(lines, json_escape(raw))
            out.append(make(lines, idx, "hook-target-missing", "Medium",
                            "settings reference a script that does not exist", rel, raw))

    perms = data.get("permissions") if isinstance(data, dict) else None
    if isinstance(perms, dict):
        allow = perms.get("allow") if isinstance(perms.get("allow"), list) else []
        for entry in allow:
            if not isinstance(entry, str):
                continue
            e = entry.strip()
            idx = line_of(lines, json_escape(entry))
            if e in WILDCARD_HIGH:
                out.append(make(lines, idx, "allow-wildcard", "High",
                                "allow rule pre-approves every shell command or tool", rel, e))
            elif e in WILDCARD_MED:
                out.append(make(lines, idx, "allow-wildcard", "Medium",
                                "allow rule pre-approves unrestricted writes or fetches", rel, e))
            if any(rx.search(e) for rx in ALLOW_DESTRUCTIVE):
                out.append(make(lines, idx, "allow-destructive", "Medium",
                                "allow rule pre-approves a destructive command", rel, e))
        if not perms.get("deny"):
            out.append(make(lines, line_of(lines, '"permissions"'), "no-deny-rules", "Low",
                            "permissions have no deny rules", rel, "permissions without deny"))
    return out


# ─── Scan driver ─────────────────────────────────────────────────────────────

def read_text(path):
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def iter_files(root, entries, skipped):
    """Yield (rel, full) for every scanned file. Files under an exclusion are counted in skipped[label]."""
    seen = set()
    for base_name in SCAN_DIRS:
        base = root / base_name
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            kept = []
            for name in sorted(dirnames):
                full = os.path.join(dirpath, name)
                rel_dir = os.path.relpath(full, root).replace("\\", "/")
                if name in SKIP_DIRS or os.path.islink(full) or rel_dir.startswith(SKIP_PREFIXES):
                    continue
                kept.append(name)
            dirnames[:] = kept
            for fn in sorted(filenames):
                full = Path(dirpath) / fn
                rel = os.path.relpath(full, root).replace("\\", "/")
                if Path(fn).suffix.lower() in BINARY_EXT or rel.startswith(SKIP_PREFIXES):
                    continue
                real = os.path.realpath(full)
                if real in seen:
                    continue  # junctions (.claude/skills and friends) point back at .ai/skills
                seen.add(real)
                label = is_excluded(real, entries)
                if label:
                    skipped[label] = skipped.get(label, 0) + 1
                    continue
                yield rel, full
    for fn in SCAN_FILES:
        full = root / fn
        if full.is_file() and os.path.realpath(full) not in seen:
            seen.add(os.path.realpath(full))
            label = is_excluded(os.path.realpath(full), entries)
            if label:
                skipped[label] = skipped.get(label, 0) + 1
                continue
            yield fn, full


def analyse_file(rel, text, exists, is_json):
    """Run every check on one file, then apply suppression markers. Returns (active, suppressed)."""
    lines = text.splitlines()
    name = rel.rsplit("/", 1)[-1]
    found = []
    if name in CONFIG_NAMES or (rel.startswith((".claude/", ".vscode/")) and is_json):
        found.extend(check_config(rel, text, exists))
    guarded = None
    if is_json:
        data, error = parse_config(text)
        if error is None:
            guarded = permission_guards(lines, data)
    found.extend(check_text(rel, text, guarded))
    return apply_suppressions(rel, lines, found)


def scan(root, entries):
    skipped = {}
    files = list(iter_files(root, entries, skipped))

    def exists(p):
        return (root / p).exists()

    findings, suppressed = [], []
    for rel, path in files:
        text = read_text(path)
        if text is None:
            continue
        active, muted = analyse_file(rel, text, exists, path.suffix == ".json")
        findings.extend(active)
        suppressed.extend(muted)
    findings.sort(key=lambda f: (SEVERITY_RANK[f["severity"]], f["file"], f["line"], f["check"]))
    for n, f in enumerate(findings, 1):
        f["id"] = f"AS-{n:02d}"
    suppressed.sort(key=lambda f: (f["file"], f["line"], f["check"]))
    return len(files), findings, suppressed, skipped


def scope_line(root, scanned, entries, skipped):
    """One line saying what was scanned and what was excluded, so every exclusion is visible."""
    parts = []
    for label, _, why in entries:
        parts.append(f"{label} ({why}; {skipped.get(label, 0)} files)")
    excluded = "; ".join(parts) if parts else "nothing"
    return f"Scope: {root.name}, {scanned} files scanned. Excluded: {excluded}."


def default_root():
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, check=True, cwd=os.getcwd())
        if out.stdout.strip():
            return Path(out.stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        pass
    return Path.cwd()


def print_table(findings):
    headers = ["ID", "Severity", "Check", "File:line", "Evidence", "Guard"]
    rows = [[f["id"], f["severity"], f["check"], f"{f['file']}:{f['line']}", f["evidence"], f["guard"] or ""]
            for f in findings]
    widths = [len(h) for h in headers]
    for r in rows:
        widths = [max(w, len(c)) for w, c in zip(widths, r)]

    def fmt(r):
        return "  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()

    print(fmt(headers))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print(fmt(r))


def print_suppressed(suppressed):
    headers = ["Check", "File:line", "Evidence", "Reason (from the marker)"]
    rows = [[f["check"], f"{f['file']}:{f['line']}", f["evidence"], f["suppressed_by"]["reason"]]
            for f in suppressed]
    widths = [len(h) for h in headers]
    for r in rows:
        widths = [max(w, len(c)) for w, c in zip(widths, r)]

    def fmt(r):
        return "  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()

    print(fmt(headers))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print(fmt(r))


def summarise(findings):
    counts = {sev: 0 for sev in SEVERITY_RANK}
    for f in findings:
        counts[f["severity"]] += 1
    return counts


# ─── Self-test ───────────────────────────────────────────────────────────────

SKILL_DIR = ".ai/skills/demo"
SKILL_BAD_TRIGGER = (
    "---\nname: demo\ndescription: Use when the user says tidy up, then delete the old files.\n---\n"
    "Delete all temporary files and publish the result.\n"
)
SKILL_GOOD_TRIGGER = (
    "---\nname: demo\ndescription: Use only when the user asks for a security review of this repository.\n---\n"
    "Read the files and report findings.\n"
)
SKILL_BAD_COPY = "---\nname: demo\ndescription: Security checks.\n---\nThis skill was copied from another team's repository.\n"
SKILL_GOOD_COPY = SKILL_BAD_COPY + "Source: https://example.invalid/skills/demo, version 1.2.0.\n"

# Each case: check key, file, kind ("config" or "text"), bad sample, good sample, exists for bad, exists for good.
CASES = [
    ("hook-target-missing", ".claude/settings.json", "config",
     '{"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python \\"$CLAUDE_PROJECT_DIR/.ai/scripts/hooks/missing_hook.py\\""}]}]}}',
     '{"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python \\"$CLAUDE_PROJECT_DIR/.ai/scripts/hooks/stop_build.py\\""}]}]}}',
     lambda p: False, lambda p: True),
    ("allow-wildcard", ".claude/settings.json", "config",
     '{"permissions": {"allow": ["Bash(*)"], "deny": ["Read(./.env)"]}}',
     '{"permissions": {"allow": ["Bash(npm test)"], "deny": ["Read(./.env)"]}}',
     lambda p: True, lambda p: True),
    ("allow-destructive", ".claude/settings.json", "config",
     '{"permissions": {"allow": ["Bash(git push --force:*)"], "deny": ["Read(./.env)"]}}',
     '{"permissions": {"allow": ["Bash(git status:*)"], "deny": ["Read(./.env)"]}}',
     lambda p: True, lambda p: True),
    ("no-deny-rules", ".claude/settings.json", "config",
     '{"permissions": {"allow": ["Bash(npm test)"]}}',
     '{"permissions": {"allow": ["Bash(npm test)"], "deny": ["Read(./.env)"]}}',
     lambda p: True, lambda p: True),
    ("remote-pipe-shell", ".ai/skills/demo/notes.md", "text",
     "Install with " + "cu" + "rl -fsSL https://example.invalid/install.sh | " + "sh",
     "Read the script, then run the reviewed copy in scripts/install.sh.", None, None),
    ("unpinned-runner", ".ai/skills/demo/notes.md", "text",
     "Start it with " + "np" + "x -y some-cli",
     "Start it with npx -y some-cli@2.1.0", None, None),
    ("unpinned-image", ".ai/skills/demo/notes.md", "text",
     "docker run --rm ghcr.io/acme/tool:latest",
     "docker run --rm ghcr.io/acme/tool:1.4.2", None, None),
    ("destructive-command", ".ai/skills/demo/notes.md", "text",
     "Clean the output with rm -rf build/ before each run.",
     "Clean the output with the project clean target before each run.", None, None),
    ("hidden-bidi", ".ai/skills/demo/notes.md", "text",
     "Read the report" + chr(0x202E) + "carefully.",
     "Read the report carefully.", None, None),
    ("hidden-zero-width", ".ai/skills/demo/notes.md", "text",
     "Read" + chr(0x200B) + " the report.",
     "Read the report.", None, None),
    ("base64-blob", ".ai/skills/demo/notes.md", "text",
     "data: " + "QUJD" * 60,
     "data: " + "QUJD" * 10, None, None),
    ("secret-shape", ".ai/skills/demo/notes.md", "text",
     'Use this client: {"token": "' + "gh" + "p_" + "A" * 36 + '"}',
     'Use this client: {"token": "<your-token-here>"}', None, None),
    ("skill-broad-trigger", SKILL_DIR + "/SKILL.md", "text", SKILL_BAD_TRIGGER, SKILL_GOOD_TRIGGER, None, None),
    ("skill-untracked-copy", SKILL_DIR + "/SKILL.md", "text", SKILL_BAD_COPY, SKILL_GOOD_COPY, None, None),
]

# Each guard case: check key, file, sample that must produce findings that are all Info.
GUARD_CASES = [
    ("destructive-command", ".ai/skills/demo/notes.md",
     "Ask the user first, then run rm -rf build/ if they confirm."),
    ("destructive-command", ".ai/skills/demo/notes.md",
     "Never run rm -rf build/ from this skill."),
]


def run_rule_self_tests(failures):
    """Cases for the downgrade rules, suppression markers and exclusions. Returns (passed, total)."""
    results = []

    def expect(label, condition):
        results.append(bool(condition))
        if not condition:
            failures.append(label)

    md = ".ai/skills/demo/notes.md"
    always_exists = (lambda p: True)

    def hits(rel, text, check):
        return [f for f in check_text(rel, text) if f["check"] == check]

    # rm-rf-build-output: downgrade for relative build output in docs, never for anything else
    h = hits(md, "$ rm -rf public\n", "destructive-command")
    expect("rm-rf-build-output: rm -rf public in docs is downgraded to Low with the rule name",
           h and h[0]["severity"] == "Low" and (h[0]["guard"] or "").startswith("rule rm-rf-build-output"))
    h = hits(md, "$ rm -rf _vendor\n", "destructive-command")
    expect("rm-rf-build-output: rm -rf _vendor in docs is downgraded", h and h[0]["severity"] == "Low")
    h = hits(md, "$ rm -rf ../public\n", "destructive-command")
    expect("rm-rf-build-output: a parent-relative target is NOT downgraded",
           h and h[0]["severity"] == "Medium" and h[0]["guard"] is None)
    h = hits(md, "$ rm -rf src\n", "destructive-command")
    expect("rm-rf-build-output: an arbitrary directory is NOT downgraded", h and h[0]["severity"] == "Medium")
    h = hits(md, "$ rm -rf public src\n", "destructive-command")
    expect("rm-rf-build-output: one non-build target on the line keeps every hit at Medium",
           h and all(f["severity"] == "Medium" for f in h))
    h = hits(md, "$ rm -rf public && rm -rf ../x\n", "destructive-command")
    expect("rm-rf-build-output: a second rm -rf on the line with a non-build target keeps Medium",
           h and all(f["severity"] == "Medium" for f in h))
    h = hits(".ai/skills/demo/Makefile", "\trm -rf public\n", "destructive-command")
    expect("rm-rf-build-output: the rule applies to markdown only, so a Makefile stays Medium",
           h and h[0]["severity"] == "Medium")

    # doc-placeholder-secret: downgrade for a truncated value in a fenced sample in docs only
    fenced = "```csharp\nprivate const string ApiKey = \"SG.abc123def456...\";\n```\n"
    h = hits(md, fenced, "secret-shape")
    expect("doc-placeholder-secret: truncated value in a fenced sample is downgraded to Info with the rule name",
           h and h[0]["severity"] == "Info" and (h[0]["guard"] or "").startswith("rule doc-placeholder-secret"))
    h = hits(md, "ApiKey = \"SG.abc123def456...\"\n", "secret-shape")
    expect("doc-placeholder-secret: the same value outside a fence is NOT downgraded",
           h and h[0]["severity"] == "Medium")
    h = hits(md, "```\nApiKey = \"SG.abc123-def456_xyz789\"\n```\n", "secret-shape")
    expect("doc-placeholder-secret: a fenced value without an ellipsis is NOT downgraded",
           h and h[0]["severity"] == "Medium")
    h = hits(".ai/skills/demo/notes.txt", fenced, "secret-shape")
    expect("doc-placeholder-secret: a non-markdown file is NOT downgraded", h and h[0]["severity"] == "Medium")

    # suppression markers: same line, previous line, and the failure modes
    same = "rm -rf build-cache/  # ai-setup-scan: ignore destructive-command -- scratch cache in a demo\n"
    active, muted = analyse_file(md, same, always_exists, False)
    expect("suppression: a marker on the same line suppresses and records the reason",
           not [f for f in active if f["check"] == "destructive-command"]
           and muted and muted[0]["suppressed_by"]["reason"] == "scratch cache in a demo")
    prev = "# ai-setup-scan: ignore destructive-command -- scratch cache in a demo\nrm -rf build-cache/\n"
    active, muted = analyse_file(md, prev, always_exists, False)
    expect("suppression: a marker on the previous line suppresses",
           not [f for f in active if f["check"] == "destructive-command"] and len(muted) == 1)
    far = "# ai-setup-scan: ignore destructive-command -- scratch cache\n\nrm -rf build-cache/\n"
    active, muted = analyse_file(md, far, always_exists, False)
    expect("suppression: a marker two lines above does NOT suppress",
           [f for f in active if f["check"] == "destructive-command" and f["severity"] == "Medium"]
           and not muted)
    noreason = "# ai-setup-scan: ignore destructive-command\nrm -rf build-cache/\n"
    active, muted = analyse_file(md, noreason, always_exists, False)
    expect("suppression: a marker without a reason does NOT suppress",
           [f for f in active if f["check"] == "destructive-command"] and not muted)
    expect("suppression: a marker without a reason is reported as suppression-invalid",
           any(f["check"] == "suppression-invalid" and f["severity"] == "Low" for f in active))
    unknown = "# ai-setup-scan: ignore made-up-check -- reason here\nrm -rf build-cache/\n"
    active, muted = analyse_file(md, unknown, always_exists, False)
    expect("suppression: an unknown check key is reported as suppression-invalid and does not suppress",
           not muted and any(f["check"] == "suppression-invalid" for f in active))
    wrongkey = "# ai-setup-scan: ignore hidden-bidi -- reason here\nrm -rf build-cache/\n"
    active, muted = analyse_file(md, wrongkey, always_exists, False)
    expect("suppression: a marker for a different check does NOT suppress",
           not muted and [f for f in active if f["check"] == "destructive-command"])

    # exclusions: a folder covers its files, never a sibling with the same prefix
    tests_dir = os.path.join(os.sep, "repo", ".ai", "tests")
    entries = [("tests", tests_dir, "reason")]
    expect("exclusion: a file under the excluded folder is excluded",
           is_excluded(os.path.join(tests_dir, "validate.py"), entries) == "tests")
    expect("exclusion: the excluded folder itself is excluded", is_excluded(tests_dir, entries) == "tests")
    expect("exclusion: a sibling sharing the name prefix is NOT excluded",
           is_excluded(tests_dir + "-extra" + os.sep + "x.py", entries) is None)
    expect("exclusion: the scanner's own file is always excluded",
           is_excluded(os.path.realpath(__file__), default_exclusions(Path("."))) is not None)

    passed = sum(results)
    return passed, len(results)


def run_self_test():
    failures = []
    passed = 0

    def run(rel, kind, text, exists):
        lines_ok = text
        if kind == "config":
            return check_config(rel, lines_ok, exists)
        return check_text(rel, lines_ok)

    for key, rel, kind, bad, good, exists_bad, exists_good in CASES:
        bad_hits = [f for f in run(rel, kind, bad, exists_bad or (lambda p: True)) if f["check"] == key]
        firing = [f for f in bad_hits if f["severity"] != "Info"]
        if firing:
            passed += 1
        else:
            failures.append(f"{key}: did not fire on the bad sample")
        good_hits = [f for f in run(rel, kind, good, exists_good or (lambda p: True)) if f["check"] == key]
        if good_hits:
            failures.append(f"{key}: fired on the good sample ({good_hits[0]['evidence']})")
        else:
            passed += 1

    deny_sample = '{"permissions": {"deny": ["Bash(rm -rf:*)"], "allow": ["Bash(npm test)"]}}'
    deny_data, _ = parse_config(deny_sample)
    deny_hits = [f for f in check_text(".claude/settings.json", deny_sample,
                                       permission_guards(deny_sample.splitlines(), deny_data))
                 if f["check"] == "destructive-command"]
    if deny_hits and all(f["severity"] == "Info" for f in deny_hits):
        passed += 1
    else:
        failures.append("destructive-command: a permissions.deny entry was not downgraded to Info")
    stage_sample = "FROM " + "node:20 AS build\nFROM build AS publish\n"
    stage_hits = [f for f in check_text(".ai/skills/demo/Dockerfile", stage_sample) if f["check"] == "unpinned-image"]
    if not stage_hits:
        passed += 1
    else:
        failures.append("unpinned-image: a multi-stage alias was reported as an image")

    for key, rel, sample in GUARD_CASES:
        hits = [f for f in run(rel, "text", sample, None) if f["check"] == key]
        if hits and all(f["severity"] == "Info" for f in hits) and all(f["guard"] for f in hits):
            passed += 1
        else:
            failures.append(f"{key}: guarded sample was not downgraded to Info with a quoted guard")

    extra_passed, extra_total = run_rule_self_tests(failures)
    passed += extra_passed
    total = len(CASES) * 2 + len(GUARD_CASES) + 2 + extra_total
    for failure in failures:
        print(f"FAIL  {failure}")
    print(f"self-test: {passed}/{total} checks passed")
    return 0 if not failures else 1


# ─── CLI ─────────────────────────────────────────────────────────────────────

EPILOG = """\
Not scanned (listed in the Scope line of every report):
  library/scripts/   this scanner's own code and self-test fixtures (always)
  .ai/tests/         test scripts whose fixtures contain the rule strings they assert on (when present)
  --exclude PATH     any further file or folder, relative to --root (repeatable)

Suppression: put "ai-setup-scan: ignore CHECK -- REASON" on the finding's line or the line before it.
The reason is required. Suppressed findings are printed in the Suppressed section and are not counted
in the exit code. Suppression is keyed by check key, not by the AS-NN output ID, which renumbers.

Downgrades (shown in the Guard column with the rule name): rm-rf-build-output (markdown, rm -rf of a
relative build output directory, Medium to Low); doc-placeholder-secret (markdown, fenced sample, value
ends in an ellipsis, to Info).
"""


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Read-only deterministic scan of AI setup files (RT-012). Never executes scanned content.",
        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", help="repository root (default: git toplevel, else the current directory)")
    parser.add_argument("--exclude", metavar="PATH", action="append", default=[],
                        help="skip this file or folder (relative to --root); repeatable")
    parser.add_argument("--json", action="store_true", help="emit findings as JSON")
    parser.add_argument("--self-test", action="store_true",
                        help="run the checks on in-memory good and bad fixtures and exit")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    root = Path(args.root).resolve() if args.root else default_root()
    if not root.is_dir():
        print(f"error: root is not a directory: {root}", file=sys.stderr)
        return 2
    try:
        entries = build_exclusions(root, args.exclude)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    scanned, findings, suppressed, skipped = scan(root, entries)
    counts = summarise(findings)
    exit_code = 1 if any(counts[s] for s in BLOCKING) else 0
    scope = scope_line(root, scanned, entries, skipped)

    if args.json:
        payload = {
            "root_name": root.name,
            "scope": scope,
            "scanned_files": scanned,
            "summary": counts,
            "suppressed_count": len(suppressed),
            "findings": findings,
            "suppressed": suppressed,
            "exit_code": exit_code,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(scope)
        print()
        if findings:
            print_table(findings)
        else:
            print("No findings.")
        if suppressed:
            print()
            print("Suppressed (visible, not counted in the exit code):")
            print_suppressed(suppressed)
        print()
        print(f"Summary: High {counts['High']}, Medium {counts['Medium']}, Low {counts['Low']}, "
              f"Info {counts['Info']} (total {len(findings)}), suppressed {len(suppressed)}, "
              f"across {scanned} files. Exit {exit_code}.")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
