---
name: github-pr-workflow
description: >
  ai-azt 저장소에서 작업 브랜치를 만들고 커밋·푸시한 뒤 main 대상 PR을 생성하거나
  수정할 때 사용한다. 브랜치명·커밋 메시지·PR 템플릿 채우기·로컬 감사 실행 순서를
  고정한다. PR 머지, 릴리스·태그, 브랜치 보호·권한·워크플로 설정 변경, main 직접
  커밋에는 쓰지 않는다(머지·설정은 A3 대표 승인 후 사람이 한다).
---

# GitHub PR 워크플로

## 전제
- `skills/github` 처럼 `git`·`gh`가 이미 인증된 환경에서 실행한다. 토큰을 직접 다루지 않는다.
- 작업 전 `AGENTS.md`의 라우팅 표와 `templates/task-brief.md`를 확인한다. 브리프의 승인 등급이 A2 이상인지 확인한다.
- 기록 원칙: 세션 간에 넘기는 내용은 `templates/handoff.md`로 남긴다.

## 1. 브랜치
`main` 최신(`origin/main`)을 기준으로 만든다. main에 직접 커밋하지 않는다.
```bash
git fetch origin
git switch main && git pull --ff-only origin main
git switch -c feat/<ID>-<설명>      # 새 기능·구조 변경
# fix/<ID>-<설명>    버그·오류 수정
# docs/<ID>-<설명>   문서만 변경
# chore/<ID>-<설명>  잡무·설정(설정 변경은 A3)
```
- 기존 작업 브랜치가 있으면 그것을 이어 쓴다. 남의 브랜치에 강제 푸시하지 않는다.
- `git push --force`는 금지다. rebase가 필요하면 브리프에 명시된 경우에만 한다.

## 2. 커밋
- Conventional Commits: `docs:`, `feat:`, `fix:`, `chore:`, `ci:`, `refactor:`, `test:` + 짧은 제목, 본문에 이유와 검증 결과.
- 여러 줄 메시지는 `git commit -F <파일>`로 쓴다(셸 따옴표 안 백틱 실행 방지).
- 커밋 전 실제 diff를 확인하고, 비밀 정보·개인정보·불필요한 생성물이 없는지 본다.
- 커밋 메시지 끝에 도구 서명을 임의로 붙이지 않는다.

## 3. 커밋 전 로컬 검증
```bash
python3 scripts/audit_agents.py; echo "exit=$?"
git diff --check
git status --short
```
- 결과를 PR 본문에 그대로 적는다. 실행하지 않은 검사는 "미실행"으로 적는다.

## 4. PR 생성
- 템플릿 `.github/PULL_REQUEST_TEMPLATE.md`의 모든 항목을 채운다.
- 본문은 파일에 쓴 뒤 `--body-file`로 올린다.
```bash
gh pr create -R upgradetears-gif/ai-azt --base main --head <브랜치> \
  --title "docs: <제목>" --body-file <pr-body.md>
```
- 본문 필수 내용: 무엇을/왜, 연결(고정 ID·Notion), 승인 등급·대표 승인 번호, 변경 파일, 작성자/검수자 분리 확인, 실제 실행한 검증(명령+결과), 미실행 검증·미확인, 롤백 방법, 검수 요청 사항.
- PR 본문에 비밀 정보·전화번호·주소 등 개인정보를 적지 않는다.

## 5. 푸시 후 확인과 인계
```bash
gh pr view <PR번호> -R upgradetears-gif/ai-azt --json number,url,state,headRefName,commits,files
gh pr checks <PR번호> -R upgradetears-gif/ai-azt
```
- PR 상태·체크 결과를 확인하고 `eos-report` 형식으로 보고한다.
- 검수는 별도 담당(`pr-review` 스킬)이 한다. 작성자 자체 검토를 독립 검수라고 부르지 않는다.

## 하지 않는 것
- **머지하지 않는다.** 대표님의 A3 승인 기록이 있어야 사람이 머지한다.
- 릴리스·태그, 브랜치 보호·ruleset, 협업자 권한, `.github/workflows/` 변경은 별도 A3 승인 없이는 하지 않는다.
- 검수자가 요청하지 않은 범위를 임의로 넓히지 않는다. 범위 이탈이 필요하면 멈추고 보고한다.
- 실패한 푸시·PR 생성이 실제로 남았을 수 있다. 다시 시도하기 전에 `gh pr list`/`git ls-remote`로 상태를 확인한다.
