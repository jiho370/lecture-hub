# hub-opt 브랜치 통합 보고서 (2026-11-05)

기준: `origin/cloud-loop`(9a7b741) → 브랜치 `hub-opt/all`. 아래 판단은 코드를 읽어서 한 것이고, Windows에서 직접 돌려 보지는 않았습니다.

## 합친 브랜치 (10개 모두)
a11y, backend-safety, cleanup, frontend-perf, memorizer-link, paths, recsafe-discard, recsafe-jobs, sec-backend, tests-smoke

- 충돌은 `cleanup` 하나에서 났고 `ui/web/app.js` 일정 창 `close`/Esc 부분이었습니다. 두 쪽을 다 살려서 풀었습니다. cleanup 쪽에서는 일정 중복 요청을 1회로 줄인 것(`else loadExamChip()`)을, a11y 쪽에서는 Esc가 맨 위 창만 닫게 한 것(`isTop(scrim)`)을 가져왔습니다.
- 건너뛴 브랜치: 없음.

## 테스트
`TZ=Asia/Seoul pytest -q -x`를 돌렸지만 시간 안에 끝나지 않아 결과를 확인하지 못했습니다. 각 브랜치를 따로 돌렸을 때는 통과했다는 보고가 있습니다(paths: 758 passed, 1 skipped). 합친 상태에서는 다시 돌려 봐야 합니다.

## 보안·녹음 안전: 고친 것
- PowerShell 명령 주입 위험(PPT→PDF, 둥근 따옴표 파일 이름): 경로를 환경 변수로 넘기게 고쳤습니다. (sec-backend)
- 휴지통에 못 넣는 파일이 경고 없이 영구 삭제되던 문제: 영구 삭제 전에 경고하고 확인을 받습니다. (sec-backend)
- 과제 zip을 크기 제한 없이 읽던 문제: 상한을 두었습니다. (sec-backend)
- 녹음 중 전사를 이어 갈 때 동의를 다시 묻지 않던 문제: 다시 확인합니다. (sec-backend)
- eTL 토큰이 리디렉트를 따라 다른 호스트로 갈 수 있던 문제: 같은 호스트에만 보냅니다. (sec-backend)
- 녹음 중에 앱을 다시 열면 Google 전사와 녹음본 복사가 다시 돌던 문제: 녹음이 끝날 때까지 보류합니다. (recsafe-jobs)
- 앱 밖에서 시작한 녹음: 이때도 무거운 작업을 막습니다. (recsafe-jobs)
- `index`·`transcribe resume`: 녹음 중에는 거부합니다. (recsafe-jobs)
- 비정상 종료된 세션: [복구 필요]로 표시하고, 버릴 때 두 번 확인하며, [복구] 버튼을 두었습니다. (recsafe-discard)
- 병합 중에 녹음을 시작하려 할 때: 안내를 띄우고, 시간이 지나면 잠금을 풉니다. (recsafe-discard)
- eTL 파일을 옮길 때 다른 파일을 덮어쓰던 문제: 막았습니다. (recsafe-discard)
- 원자적 쓰기(core/fileio.py): 설정·메모가 쓰다 끊겨 망가지는 일을 막습니다. DB 잠금도 오래 쥐지 않게 줄였습니다. (backend-safety)
- 한글·공백 경로와 BOM·CRLF·cp949 파일: 읽기 오류를 고치고 테스트를 넣었습니다. (paths)

## 아직 열려 있는 것
- **[높음] 정리본 HTML iframe(`htmlFrame`)에 sandbox가 없습니다.** 그래서 노트 안의 스크립트가 `parent.pywebview.api`(버리기, 경로 열기, eTL 등)를 그대로 쓸 수 있습니다. 고치려면 `sandbox="allow-same-origin"`을 달고(allow-scripts 없이), `javascript:` 링크를 `preventDefault` 하면 됩니다. 다만 노트가 목차 등에 스크립트를 쓰는지 먼저 확인해야 합니다.
- [중간] 장치가 끊기면 녹음이 그대로 끝납니다. 자동으로 다시 붙지 않습니다.
- [중간] 원본 녹음을 지우는 일이 AGENTS에 적힌 예외 밖에서도 일어납니다. 문구와 동작을 맞춰야 합니다.
- [낮음] `open_path`로 실행 파일(.exe 등)을 그대로 열 수 있습니다.
- [낮음] 분류 정리는 DB에 등록된 녹음·전사만 보호합니다.
- [낮음] `study/`·`materials/` 쪽에 `encoding="utf-8"`로 읽는 곳이 남아 있습니다. 앱이 만든 json에도 일부 남아 있습니다.

## 사용자가 정할 것
1. **실명·학번 노출**: `docs/plans/folder_organize_2026-10-01.json`에 실명과 학번이 들어간 채로 GitHub에 올라가 있습니다. 파일에서 지우기만 할지, git 이력에서까지 지울지(이력을 다시 쓰고 강제 push 해야 함) 정해 주세요. 저장소 공개 여부도 함께 확인해 주세요.
2. **암기장 연결 방식**: 두 가지가 있습니다.
   - `cloud-loop`: 앱 안에 암기장을 넣고, 별도 창에서 `MemoBridge`로 엽니다.
   - `hub-opt/memorizer-link`: 아티팩트 주소를 Edge 앱 창으로 엽니다(`memorizer_link`, [암기장 열기]).

   사용자는 **후자**를 골랐습니다. 지금 hub-opt/all에는 두 방식이 다 들어 있습니다. 내장 방식(`MemoBridge`·`mem_load`/`mem_save`)을 지울지 정해 주세요. 지우기 전에, 내장 쪽에 남은 학습 기록을 아티팩트로 옮길지도 함께 정해야 합니다.
