# 클라우드 1회차 수정 (평가 A 85점 · B 84점 → 고친 것)

평가: `cloud_r01_score_a.md`, `cloud_r01_score_b.md`. 맞는 지적만 골랐다. 고르지 않은 것은 `cloud_r01_rejected.md`.

| 지적 | 고친 것 | 확인 |
|---|---|---|
| A6·B3 (큼) 녹음 화면 슬라이드가 고른 과목이 아니라 시간표의 다음 수업을 따름 | 회차를 열지 않았을 때 슬라이드는 지금 녹음하는(없으면 고른) 과목을 따른다. 과목을 바꾸면 다시 고르고, 칩은 "고른 과목 수리학"으로 표시(`app.js` `materialCourse`) | 헤드리스: 수리학을 고르면 칩이 "고른 과목 수리학", 저수지 문구 없음 |
| B1 (큼) 녹음 중 ★ 중요 표시가 회차에 연결되면 사라짐 | 회차 화면 머리에 ★ 시각 칩(누르면 그 시각부터 재생). 녹음 세션 폴더의 `bookmarks.jsonl`을 읽는다 — 회차가 D-055 복사본을 재생해도 같은 길이의 세션 녹음에서 찾음. 스키마 변경 없음(`library._bookmarks_for`) | `test_bookmarks_pressed_while_recording_show_in_the_lecture` |
| A2 미니 창에 ★ 없음 | 미니 창 아래 줄에 [★ 중요](녹음 중에만) | 340px 미니 창 넘침 없음(헤드리스) |
| B2 녹음 중 다시 연 화면이 "과목 없음" | 다시 연결한 뒤 녹음기가 과목을 쓰면 그때 맞춘다(첫 상태가 늦게 와도) | 코드 확인 |
| A9·B9·A1 짧은 녹음 [버리기] 실패가 "회차 연결 실패"로 보이고 Google 전사를 권함 | `discard_failed` 상태: "버리지 못했습니다: 이유 — 녹음은 그대로 있습니다 · [녹음 정리에서 다시]", 전사 권유 숨김. 1분 미만·버림 상태의 안내 문장도 상태에 맞게 | `test_a_recording_under_a_minute_waits_for_keep_or_discard`에 실패 경우 추가 |
| A8·B5 확인함 보류 이유가 영어 | 화면에 보이는 이유를 한국어로(`holds.reason_ko`, 저장된 원문은 그대로) | `test_hold_reasons_read_in_korean` |
| A7·B6 전사 형식을 잘못 고르면 막다른 카드 | 형식이 안 맞으면 다시 형식을 묻는다(4가지 선택지, 최신 답이 쓰임) | `test_wrong_format_asks_the_format_again_in_korean` |
| B10 깨진 파일 가져오기에 "ffprobe could not read audio" | "소리를 읽지 못했습니다 — 깨졌거나 소리가 들어 있지 않은 파일입니다" | `test_IMPORT_003_broken_file_reason_is_plain_korean` |
| A10 어두운 테마 주요 버튼 흰 글자 대비 2.3:1 | 어두운 테마에서 초록 버튼 글자를 짙은 색으로(`--on-accent`) | 헤드리스 측정 7.25:1 (녹음 버튼은 원래 짙은 초록이라 흰 글자 유지, 5.98:1) |
| A11 요일 머리·구역 이름 대비 2.2:1 | `--faint` → `--sub` | 어두운 테마 5.91:1 |
| B11·A12 상태 줄 링크가 단어 중간에서 접힘 | 상태 줄 줄바꿈은 항목 단위, 링크는 접지 않음 | CSS |
| B12·A13 메뉴가 Esc로 안 닫히고 키보드로 못 고름, 포커스 표시 없음 | 메뉴: 열면 포커스, ↑↓·Enter·Esc(연 버튼으로 돌아감). 공통 `:focus-visible` 테두리 | 헤드리스: Esc로 닫힘 |
| B4 [일정 취소]가 확인 없이 실행 | "이 일정을 취소할까요?" 확인(기록은 남음) | 코드 확인 |
| B8 1MB 미만이 "1MB" | KB로 표시 | 코드 확인 |
| A14·B14 ruff 8건 | 0건 | `ruff check src tests` |
| B(실행 메모) 도구의 합성 전사 시각 `[00:60]` | `tools/ui_headless.py`의 시각을 mm:ss로 | — |
| (평가 밖) 전체 실행에서만 가끔 실패하던 재연결 테스트 | 녹음기의 첫 상태 기록을 기다리게 | 전체 3회 통과 |

점검: `TZ=Asia/Seoul pytest -q` 750 passed, 1 skipped · ruff 0건 · `tools/ui_headless_check.js` all ok · JS 오류 0.
