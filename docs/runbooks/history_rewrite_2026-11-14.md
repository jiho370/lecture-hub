# 기록 다시 쓰기 2026-11-14

사용자 결정(2026-11-14): 학번 칸 작업 중 주석에 들어간 실제 학번 모양 숫자를 기록에서도 지운다. `git filter-branch --index-filter`로 `src/lecturehub/ui/web/app.js`의 그 문자열만 `YYYY-NNNNN`으로 바꿨다(0a7cb1a부터의 contest·main 커밋만, 그 앞 기록은 그대로). GitHub contest는 force-with-lease, stable 클론은 새 main으로 옮기고 reflog 만료·gc, 이 저장소도 refs/original 삭제·reflog 만료·gc. 옛 기록 묶음: `C:\dev\lh-history-backup-20261114`(사용자가 확인하면 지운다).

| 옛 | 새 | 커밋 |
|---|---|---|
| 0a7cb1a | 899cdbc | gsr prefs back in the full build; split student-no boxes; public drops captions; layout fixes |
| df40177 | 507c3e3 | 옆으로 보기; top-bar 질의응답·자막 buttons removed |
| 731605f | 26efbb8 | merge: contest (gsr prefs back in the full build, split student-no boxes, 옆으로 보기, layout fixes, 질의응답·자막 buttons out) |
| 34ef777 | a922cad | 질의응답·자막 buttons: hidden in the public edition only (the owner's app keeps them) |
| 4018184 | 56b605c | merge: contest (질의응답·자막 hidden in the public edition only) |
| 08b5b51 | 75ba092 | remove a real-looking student number from a comment; test numbers in the usual 8-digit form |
| 72a3ce8 | 4244cd1 | merge: contest (privacy: comment and test numbers) |
| 8c1a154 | 1753bfd | stable_release: 72a3ce8 (gsr prefs back in the full build, 옆으로 보기, layout fixes) |
| 62032e9 | 94ca1b0 | gsr: the name box fits a 3-letter name and widens for longer ones |
| 96d9012 | cfc20f0 | merge: contest (gsr name box width) |
| f82684d | f84b0fd | public app: its own logo (contest) |
