# ai-azt

EOS 에이전트 운영 저장소입니다. 에이전트 공통 규칙(라우터), 실무 스킬, 템플릿, 자동 검증 CI와 버전 이력을 관리합니다.

- 업무 원장: Notion (`EOS 운영 지침 v2.1` 전문 포함)
- 소통: Slack `#에이젼트-소통`
- 규칙·코드·버전 관리: 이 저장소

## 구조

```text
ai-azt/
├── AGENTS.md                     # 모든 에이전트 공통 진입점 (짧은 라우터, 50~120줄)
├── CLAUDE.md                     # Claude Code 진입점 (@AGENTS.md import)
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── ISSUE_TEMPLATE/task.yml
│   ├── CODEOWNERS                # 민감 경로 → @upgradetears-gif
│   └── workflows/audit.yml       # PR마다 audit_agents.py 실행
├── docs/
│   ├── approval-matrix.md        # A0~A5 ↔ GitHub 행동 매핑
│   └── decisions/                # 결정 기록(ADR) — 000-template.md
├── templates/
│   ├── task-brief.md
│   ├── handoff.md
│   └── review-report.md
├── .agents/skills/               # 실무 스킬 원본
│   ├── github-pr-workflow/SKILL.md
│   ├── pr-review/SKILL.md
│   ├── gh-fix-ci/SKILL.md
│   └── eos-report/SKILL.md
├── .claude/skills -> ../.agents/skills   # Claude Code용 심링크
└── scripts/audit_agents.py       # 규칙 문서 감사 스크립트
```

## 사용법

- 작업을 시작할 때 `AGENTS.md`의 라우팅 표에서 해당 작업의 스킬·템플릿을 읽습니다.
- 커밋·PR 전에 로컬 감사를 실행합니다.

```bash
python3 scripts/audit_agents.py
```

- 변경은 `main` 직접 커밋 없이 작업 브랜치 → PR로 올립니다. 작성자와 검수자를 분리하고, 머지는 이대표님 승인(A3) 후 사람이 합니다.
- 토큰·비밀번호·API 키 등 비밀 정보는 파일·이슈·PR·Slack·Notion에 남기지 않습니다.
