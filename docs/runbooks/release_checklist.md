# 릴리스 체크리스트

공개 버전을 하나 낼 때마다 위에서 아래로 한다. 한 칸이라도 실패하면 내지 않는다.

## 준비

1. 녹음 중이 아닌지 확인한다.
2. `src/lecturehub/__init__.py`의 `__version__`을 올린다. 버전은 여기 한 곳에만 있다.
3. `CHANGELOG.md`의 "아직 내지 않음"을 새 버전 제목으로 바꾸고 날짜를 적는다. 수업 목록(DB) 형식이 바뀌면 그렇다고 적는다.
4. 패키지를 바꿨으면 `python tools/make_lock.py`로 `requirements/release.txt`를 다시 만든다. 테스트와 빌드를 통과한 환경에서 실행한다.

## 확인

5. 전체 테스트: `python -m pytest -q` (이 PC, 낮은 우선순위, 창 없이).
6. GitHub Actions `test`가 초록인지 본다.
7. 빌드: `python tools/build_app.py --out <저장소 밖 폴더> --installer`.
   - 개인정보 검사가 "scan clean"이어야 한다. `LECTUREHUB_PRIVATE_TERMS`(저장소 밖 파일)에 이름·과목명을 넣어 둔다.
   - "NOT FOR RELEASE"가 찍히면 고정 ffmpeg가 아니다. 그 빌드는 내지 않는다.
8. 자체 점검 두 가지가 모두 통과해야 한다.
   - `dist\LectureHub\LectureHubWorker.exe selfcheck`
   - `dist\LectureHub\LectureHub.exe --smoke --out <파일>` (숨긴 창 하나로 실제 화면을 걷는다: 회차·녹음 재생기·정리본·설정. 종료 코드 0)
9. GitHub Actions `build`가 초록인지 본다. 여기서 깨끗한 Windows에 조용히 설치 → 자체 점검 → 제거까지 한다.
10. 이 PC에서 손으로 한 번: 설치 프로그램으로 설치(임시 설정 경로) → 첫 설정 → 5분 녹음 → 수업 연결 → Google 전사 → 정리본 → 문제 보고 파일 → 제거. 제거 뒤 학기 폴더와 설정이 남아 있는지 본다.
11. 이전 버전 위에 새 버전을 설치해 본다. 설정과 수업 목록이 그대로이고, DB 형식이 바뀌었으면 `_lecturehub\backup`에 백업이 생겼는지 본다.

## 게시

12. 사용자에게 게시해도 되는지 묻는다. 매번 묻는다.
13. 공개 저장소에 태그 `v<버전>`을 붙인다. 릴리스 파일은 공개 저장소의 `build` 워크플로가 만든 것을 쓴다. 이 PC에서 만든 파일을 올리지 않는다.
14. 릴리스에 설치 프로그램, zip, `SHA256SUMS.txt`를 올리고 `CHANGELOG.md`의 해당 부분을 붙인다.
15. 릴리스 페이지에서 설치 프로그램을 다시 받아 해시가 `SHA256SUMS.txt`와 같은지 확인한다.
16. 앱의 새 버전 알림이 이전 버전에서 뜨는지 확인한다(하루 한 번이므로 `update_seen`을 지우고 다시 연다).

## 내고 나서

17. `docs/runbooks/stable_release.md`에 한 줄 적는다(버전, 커밋, 테스트 수, 자체 점검 결과).
18. 문제 보고가 오면 `info.json`의 버전부터 본다.
