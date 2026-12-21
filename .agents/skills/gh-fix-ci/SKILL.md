---
name: gh-fix-ci
description: >
  ai-azt PR의 CI(예: audit-agents)가 실패했을 때 `gh pr checks`와
  `gh run view --log-failed`로 원인을 확인하고, 수정 계획을 제시한 뒤 승인을 받아
  고칠 때 사용한다. CI 로그 확인만 하고 넘어갈 때는 이 스킬 없이 gh 명령으로 충분하다.
  실패한 검사를 끄거나 약화해 통과시키는 데는 쓰지 않는다. 머지·배포·권한 변경에도 쓰지 않는다.
---

# CI 실패 원인 확인과 수정

## 원칙
- 로그를 먼저 본다. 추측으로 코드를 고치지 않는다.
- 통과를 위해 검사를 삭제·비활성화·`continue-on-error`로 바꾸지 않는다. 규칙이 틀렸다면 규칙을 바꾸는 별도 A3 PR을 제안한다.
- 수정 계획을 보고하기 전에는 파일을 편집하지 않는다. 승인 후 같은 작업 브랜치에 커밋한다.

## 절차
1. **현재 체크 상태 확인**
```bash
gh pr checks <PR번호> -R upgradetears-gif/ai-azt
```
2. **실패한 run의 로그 확인**
```bash
gh run list -R upgradetears-gif/ai-azt --branch <브랜치> --limit 5
gh run view <run-id> -R upgradetears-gif/ai-azt --log-failed
```
- 실패 단계와 첫 오류 메시지를 찾는다. 로그 전체를 붙이지 말고 실패 지점만 요약한다.
3. **로컬 재현**
```bash
python3 scripts/audit_agents.py; echo "exit=$?"
```
- 로컬에서 재현되면 원인을 고정할 수 있다. 재현되지 않으면 환경 차이(파이썬 버전, 파일 권한, 심링크)를 확인한다.
4. **수정 계획 보고**: 원인, 수정할 파일, 예상 변경, 검증 명령을 1~5줄로 정리해 보고한다.
5. **승인 후 수정**: 브리프 범위 안의 A2 수정은 바로 같은 브랜치에 커밋·푸시하고, 승인 범위를 넘으면 멈추고 묻는다.
6. **재검증**
```bash
python3 scripts/audit_agents.py; echo "exit=$?"
git push
gh pr checks <PR번호> -R upgradetears-gif/ai-azt
```
- 푸시 후 새 체크 결과를 실제로 확인해 보고한다. 체크가 끝나지 않았으면 "진행 중"으로 적는다.

## 하지 않는 것
- 기준 브랜치(`main`)를 직접 고치거나 main에 푸시하지 않는다.
- 워크플로 파일(`.github/workflows/`) 변경은 A3다. 수정이 필요하면 제안과 승인 요청만 한다.
- 실패 로그에 비밀 정보가 들어 있을 수 있으니 원문을 PR·Slack·Notion에 그대로 복사하지 않는다.
- 머지는 하지 않는다.
