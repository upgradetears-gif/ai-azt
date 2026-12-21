#!/usr/bin/env python3
"""ai-azt 에이전트 규칙 문서 감사 스크립트.

로컬과 CI(.github/workflows/audit.yml)에서 같은 검사를 실행한다.
외부 패키지 없이 표준 라이브러리만 사용한다.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# AGENTS.md 상한 (라우터로 유지)
MIN_AGENTS_LINES = 50
MAX_AGENTS_LINES = 120
MAX_AGENTS_BYTES = 32 * 1024

REQUIRED_SKILLS = [
    "github-pr-workflow",
    "pr-review",
    "gh-fix-ci",
    "eos-report",
]

TEMPLATE_SECTIONS = {
    "templates/task-brief.md": [
        "## 목표",
        "## 포함 범위",
        "## 제외 범위",
        "## 원본 버전·위치",
        "## 승인 등급과 승인 범위",
        "## 수용 기준",
        "## 제약·위험",
        "## 확인 사실 / 가정 / 미확인",
        "## 다음 담당·기한",
    ],
    "templates/handoff.md": [
        "## 현재 결과",
        "## 변경 파일·브랜치·커밋/PR",
        "## 결정 사항과 이유",
        "## 실제 실행한 검증",
        "## 실행하지 않은 검증",
        "## 막힌 항목",
        "## 허용되지 않은 다음 행동",
        "## 다음 단일 행동",
    ],
    "templates/review-report.md": [
        "## 결론",
        "## 치명적(blocking) findings",
        "## 비치명(non-blocking) findings",
        "## 누락된 증거 / 실행되지 않은 검증",
        "## 범위 이탈 여부",
    ],
}

AGENTS_REQUIRED_HEADINGS = [
    "## 원칙",
    "## 역할과 경계",
    "## 작업별 필수 읽기",
    "## Code Review Rules",
    "## 보고 형식",
]

CODEOWNER = "@upgradetears-gif"
CODEOWNER_SENSITIVE = ["/AGENTS.md", "/.github/", "/scripts/", "/.agents/", "*"]

# 비밀 정보 패턴: 실제 값이 들어 있어야만 매칭되도록 구성한다.
SECRET_PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")),
    ("github token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("github fine-grained pat", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("aws access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("slack token", re.compile(r"xox[abprs]-[0-9A-Za-z-]{10,}")),
    ("openai-style key", re.compile(r"sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}")),
    ("google api key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    (
        "credential assignment",
        re.compile(
            r"(?i)(?:password|passwd|api[_-]?key|secret[_-]?key|access[_-]?token)"
            r"\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}"
        ),
    ),
]

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^\s'\"]+)['\"]?")
PINNED_ACTION_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")

results: list[tuple[str, str]] = []


def record(ok: bool, name: str, detail: str) -> bool:
    results.append(("PASS" if ok else "FAIL", f"{name}: {detail}"))
    return ok


def warn(name: str, detail: str) -> None:
    results.append(("WARN", f"{name}: {detail}"))


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(text: str):
    """YAML frontmatter에서 최상위 key/value와 접힌 블록(>, |)을 단순 파싱한다."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None
    data: dict[str, object] = {}
    key = None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw[0] not in " \t" and ":" in raw:
            k, _, v = raw.partition(":")
            key = k.strip()
            v = v.strip()
            data[key] = [] if v in (">", "|", ">-", "|-") else v
        elif key is not None and isinstance(data.get(key), list):
            data[key].append(raw.strip())
    for k, v in list(data.items()):
        if isinstance(v, list):
            data[k] = " ".join(x for x in v if x)
    return data


def check_skills() -> None:
    errors: list[str] = []
    skills_dir = ROOT / ".agents" / "skills"
    if not skills_dir.is_dir():
        record(False, "skills", ".agents/skills 디렉터리가 없음")
        return
    found = sorted(p.name for p in skills_dir.iterdir() if p.is_dir())
    for name in REQUIRED_SKILLS:
        if name not in found:
            errors.append(f"필수 스킬 누락: {name}")
    for name in found:
        skill_md = skills_dir / name / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{name}/SKILL.md 없음")
            continue
        fm = parse_frontmatter(read_text(skill_md))
        if fm is None:
            errors.append(f"{name}: YAML frontmatter 없음")
            continue
        fm_name = str(fm.get("name", "")).strip()
        desc = str(fm.get("description", "")).strip()
        if not fm_name:
            errors.append(f"{name}: frontmatter name 없음")
        elif fm_name != name:
            errors.append(f"{name}: name '{fm_name}'이 폴더명과 불일치")
        elif not SKILL_NAME_RE.match(fm_name):
            errors.append(f"{name}: name은 소문자·숫자·하이픈만 허용")
        if not desc:
            errors.append(f"{name}: frontmatter description 없음")
        else:
            if len(desc) < 40:
                errors.append(f"{name}: description이 너무 짧음({len(desc)}자)")
            if "쓰지 않" not in desc:
                errors.append(f"{name}: description에 '언제 쓰지 않는지' 안내 없음")
    record(not errors, "skills", "; ".join(errors) if errors else f"{len(found)}개 스킬 유효 ({', '.join(found)})")


def check_templates() -> None:
    errors: list[str] = []
    for rel, sections in TEMPLATE_SECTIONS.items():
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"{rel} 없음")
            continue
        text = read_text(path)
        for sec in sections:
            if sec not in text:
                errors.append(f"{rel}: '{sec}' 섹션 누락")
    record(not errors, "templates", "; ".join(errors) if errors else f"{len(TEMPLATE_SECTIONS)}개 템플릿 필수 섹션 충족")


def check_agents_md() -> None:
    path = ROOT / "AGENTS.md"
    if not path.is_file():
        record(False, "AGENTS.md", "파일 없음")
        return
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    lines = text.splitlines()
    line_count = len(lines)
    byte_count = len(raw)
    errors: list[str] = []
    if line_count < MIN_AGENTS_LINES:
        errors.append(f"줄 수 {line_count} < 최소 {MIN_AGENTS_LINES}")
    if line_count > MAX_AGENTS_LINES:
        errors.append(f"줄 수 {line_count} > 상한 {MAX_AGENTS_LINES}")
    if byte_count > MAX_AGENTS_BYTES:
        errors.append(f"바이트 {byte_count} > 상한 {MAX_AGENTS_BYTES}")
    for heading in AGENTS_REQUIRED_HEADINGS:
        if heading not in text:
            errors.append(f"필수 제목 누락: {heading}")
    if "Notion" not in text:
        errors.append("Notion 원본 참조 없음")
    detail = f"{line_count}줄 / {byte_count}바이트 (허용 {MIN_AGENTS_LINES}~{MAX_AGENTS_LINES}줄, ≤{MAX_AGENTS_BYTES}바이트)"
    if errors:
        detail = "; ".join(errors) + f" [{detail}]"
    record(not errors, "AGENTS.md", detail)


def check_claude_md() -> None:
    path = ROOT / "CLAUDE.md"
    if not path.is_file():
        record(False, "CLAUDE.md", "파일 없음")
        return
    text = read_text(path)
    ok = any(line.strip() == "@AGENTS.md" for line in text.splitlines())
    record(ok, "CLAUDE.md", "@AGENTS.md import 확인" if ok else "@AGENTS.md import 누락")


def check_secrets() -> None:
    skip_dirs = {".git", "__pycache__", "node_modules"}
    findings: list[str] = []
    scanned = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for fn in filenames:
            p = Path(dirpath) / fn
            if p.is_symlink():
                continue
            try:
                if p.stat().st_size > 1024 * 1024:
                    continue
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            scanned += 1
            rel = p.relative_to(ROOT)
            for lineno, line in enumerate(text.splitlines(), start=1):
                for label, pattern in SECRET_PATTERNS:
                    if pattern.search(line):
                        findings.append(f"{rel}:{lineno} ({label})")
    record(not findings, "secrets", "; ".join(findings) if findings else f"비밀 패턴 없음 ({scanned}개 파일 스캔)")


def check_claude_symlink() -> None:
    link = ROOT / ".claude" / "skills"
    if not link.is_symlink():
        record(False, "claude skills symlink", ".claude/skills 심링크 없음")
        return
    target = os.readlink(link)
    resolved = link.resolve()
    expected = (ROOT / ".agents" / "skills").resolve()
    ok = target == "../.agents/skills" and resolved == expected and resolved.is_dir()
    record(ok, "claude skills symlink", f".claude/skills -> {target}")


def check_workflow() -> None:
    wf = ROOT / ".github" / "workflows" / "audit.yml"
    if not wf.is_file():
        record(False, "workflow", ".github/workflows/audit.yml 없음")
        return
    text = read_text(wf)
    errors: list[str] = []
    if not re.search(r"^permissions:\s*$", text, re.M) or not re.search(r"^\s+contents:\s*read\s*$", text, re.M):
        errors.append("permissions: contents: read 없음")
    uses: list[str] = []
    for line in text.splitlines():
        m = USES_RE.match(line)
        if m:
            uses.append(m.group(1))
    unpinned = [u for u in uses if not u.startswith("./") and not PINNED_ACTION_RE.match(u)]
    if not uses:
        errors.append("actions uses 없음")
    for u in unpinned:
        errors.append(f"full SHA 미고정 action: {u}")
    if "scripts/audit_agents.py" not in text:
        errors.append("audit_agents.py 실행 단계 없음")
    pinned = [u for u in uses if PINNED_ACTION_RE.match(u)]
    detail = "; ".join(errors) if errors else f"permissions contents: read, action {len(pinned)}개 full SHA 고정"
    record(not errors, "workflow", detail)


def check_codeowners() -> None:
    path = ROOT / ".github" / "CODEOWNERS"
    if not path.is_file():
        record(False, "CODEOWNERS", ".github/CODEOWNERS 없음")
        return
    errors: list[str] = []
    patterns: dict[str, list[str]] = {}
    for raw in read_text(path).splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 2:
            patterns.setdefault(parts[0], []).extend(parts[1:])
    for key in CODEOWNER_SENSITIVE:
        owners = patterns.get(key)
        if not owners or CODEOWNER not in owners:
            errors.append(f"'{key}' 경로에 {CODEOWNER} 미지정")
    detail = "; ".join(errors) if errors else f"{CODEOWNER} 지정, 민감 경로 {len(CODEOWNER_SENSITIVE)}개 커버"
    record(not errors, "CODEOWNERS", detail)


def check_event() -> None:
    event = os.environ.get("GITHUB_EVENT_NAME")
    if not event:
        return
    if event != "pull_request":
        warn("event", f"GITHUB_EVENT_NAME={event} — PR 이벤트가 아님을 확인")


def main() -> int:
    print("== ai-azt agent config audit ==")
    check_skills()
    check_templates()
    check_agents_md()
    check_claude_md()
    check_secrets()
    check_claude_symlink()
    check_workflow()
    check_codeowners()
    check_event()

    for status, message in results:
        print(f"[{status}] {message}")

    fails = sum(1 for status, _ in results if status == "FAIL")
    warns = sum(1 for status, _ in results if status == "WARN")
    print(f"결과: {'PASS' if fails == 0 else 'FAIL'} (오류 {fails}, 경고 {warns})")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
