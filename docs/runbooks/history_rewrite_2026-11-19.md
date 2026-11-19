# 기록 다시 쓰기 2026-11-19

사용자 결정(2026-11-19): "옛 기록에서도 지워야지 나랑 내 학우 개인정보는 전부".

- **바꾼 것**:
  - 그스룸 기본 동반 이용자 목록(`src/lecturehub/booking/assets/gsr_core.js`)에 들어 있던 학우 3명의 실제 이름·학번을 합성 값(`가나다`·`라마바`·`사아자`, `2020000NN` 꼴)으로 바꿨다. 이 파일의 옛 판 9개가 대상이다.
  - 모든 커밋의 작성자·커미터 이메일(학교·개인 주소 두 개)을 GitHub noreply 주소로 바꿨다.
  - 그 밖의 파일, 커밋 메시지, 날짜는 그대로다. 검사 결과 각 브랜치 끝의 차이는 `gsr_core.js` 하나뿐이다.
- **방법**:
  - `git fast-export --all` → 바꾸기 → `git fast-import`. 먼저 빈 저장소에서 시험했다.
  - 이어 모든 ref(83개)와 작업 폴더(24개)를 새 커밋으로 옮겼다.
  - reflog를 만료하고 gc를 돌렸다. `lh-merge` 인덱스의 resolve-undo도 비웠다.
- **결과**: 이 저장소, stable 클론, GitHub 비공개 저장소(브랜치 19개, force-with-lease)가 모두 새 기록이다. 전체 객체 검사에서 0건이다.
- **앞으로**: 이 저장소와 stable 클론의 `user.email`은 noreply 주소로 둔다(저장소 설정).
- **옛 기록 묶음**: `C:\dev\lh-history-backup-20261119`. 안에 전체 대응표 `commit-map.txt`가 있다. 개인정보가 들어 있으므로 사용자가 확인하면 지운다.

주요 브랜치 끝:

| 브랜치 | 옛 | 새 |
|---|---|---|
| app-icon | 2209093 | 4da997b |
| attach-transcript | 83e2c71 | f525e3a |
| class-notices | c67c89b | b3ce921 |
| claude/determined-lichterman-453b7f | 4bbb820 | 703144d |
| claude/goofy-bardeen-17d34c | 646ae61 | 531046e |
| claude/goofy-gould-ffbac6 | ec95b0a | 2a30ee1 |
| claude/goofy-panini-900052 | 646ae61 | 531046e |
| claude/gsr-aside-d00462 | ddead2a | fadb605 |
| claude/musing-poincare-c1abed | 646ae61 | 531046e |
| claude/relaxed-ishizaka-e3af76 | 646ae61 | 531046e |
| cloud-loop | ab706fb | 641d64e |
| contest | ff7cf2f | d2f49af |
| contest-loop | 3cd6135 | fc655cc |
| copy-lectures | 5208c1f | 9f7d3ce |
| discard | 86815ca | 57d99ff |
| etl-files | 2e1c0fc | c6a10cc |
| etl-sync | b3cd0ee | 3a5641c |
| exam-pages | ce83977 | 4af269e |
| exam-prep | b891527 | 2f6313e |
| extra | 30ebfae | 1b6b6b4 |
| gsr | bd225d3 | 6c3f005 |
| gsr-chain | 9927697 | b828675 |
| gsr-chat | f27b869 | f1df1d3 |
| gsr-hours | 4aa123b | ed11b98 |
| history-map | 154d5e2 | 024feb6 |
| live | 0a2f9c3 | 366cb8c |
| loop | e30d152 | 814244d |
| mai-aside | 4fcb819 | ed61160 |
| main | 8e11860 | dffa21c |
| note-attach | 16a6686 | 0de2e8b |
| note-button | 4885f69 | 46f2536 |
| note-button2 | e7c86b0 | 09195b7 |
| note-repoint | cb76d87 | 734a64c |
| note-skill-fixes | 658c726 | dedae1b |
| optimize | fc3c846 | 64667b4 |
| organize | 31cba3c | a0edf62 |
| pause-resume | 6772a37 | 72c7897 |
| privacy-sweep | d58eabf | 0e20ee0 |
| qa-design | a188945 | c3ccfe7 |
| qa-tidy | 392af70 | e5922b8 |
| rec-ux | c27dd23 | 4eb5ea6 |
| release | b7d9356 | 9e9c1ad |
| release-fixes-wip | d7bf91c | 69fa454 |
| s4 | 923cc55 | 9906014 |
| security-fixes | 75d7353 | 4047bc7 |
| stable-contest-backup-20261114 | 18247df | 5451101 |
| stable-merge | f5f3a5e | 6b95f55 |
| synth-guard | 86e1a43 | a3894ed |
| track-a | 464914a | 4792733 |
| track-b | 7cf2e10 | 8de32a9 |
| track-c | 39d58c4 | a53aa67 |
| transcribe-language-ui | f97a700 | 7e81298 |
| transcript-relink | 746cd4f | 3c44afa |
| trim | d365701 | f24b072 |
| ui-app | 63cfac3 | 616eb93 |
| ui-dock | 1ffb135 | 7000d1a |
| ui-overhaul | 4a75c3f | 60a9b93 |
| ui-rail | b1d6e32 | a1d5577 |
| unsorted | 06ff6c7 | 6b13560 |
| worktree-agent-a2bae6c87ae3e0272 | ec95b0a | 2a30ee1 |
| worktree-agent-a71761d4a521c01c3 | ec95b0a | 2a30ee1 |
| worktree-agent-a990e87f9879c7ec5 | ec95b0a | 2a30ee1 |
| worktree-agent-aae521a7ea5e4effa | ec95b0a | 2a30ee1 |
