@AGENTS.md

# Claude Code 메모

- 공통 규칙은 위에 불러온 `AGENTS.md` 한 곳만 고친다. 이 파일에는 Claude Code 전용 최소 안내만 둔다.
- 스킬 원본은 `.agents/skills/<name>/SKILL.md`이고, `.claude/skills`는 그 심링크다. 새 스킬은 `.agents/skills/`에 만든다.
- EOS v2.1 전문은 Notion 원본을 참조하고 이 저장소에 복사하지 않는다.
- 커밋·PR 전에 `python3 scripts/audit_agents.py`를 실행해 exit 0을 확인한다.
- 리뷰 역할일 때는 읽기 전용으로만 동작한다(편집·커밋·머지 금지).
