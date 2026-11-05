"""``aside repl``에 넘길 클로바노트 스크립트(한 줄 JS). 결과는 ``RESULT: {json}``.

결과 형식: ``{ok, login_required?, error?, skipped_uploading, notes: [{id, created(ISO), duration, title,
files: [{kind: audio|text, path(세션 폴더 기준)}]}]}``. 클로바노트에서는 정렬·내려받기만 한다(삭제·공유·수정 없음).
로그인 화면(nid.naver.com)이 나오면 아무것도 입력하지 않고 ``login_required``로 끝낸다.
"""
from __future__ import annotations

import json

TIMEOUT_S = 150  # aside repl의 한 번 제한이 120초
HOME = "https://clovanote.naver.com/"


def build(known_ids: list[str], limit: int) -> str:
    known = json.dumps(list(known_ids))
    js = (
        "let cnOut; let cnTab; try {"
        f" const cnKnown = new Set({known}); const cnLimit = {int(limit)};"
        f" cnTab = await openTab({json.dumps(HOME)});"
        " const cnLogin = cnTab.getByRole('button', {name: '로그인'}).first();"
        " if (await cnLogin.count()) { await cnLogin.click();"
        " for (let i = 0; i < 40; i++) { await sleep(250); const u = String(await cnTab.url());"
        " if (/nid\\.naver\\.com|clovanote\\.naver\\.com\\/./.test(u)) break; } }"
        " if (/nid\\.naver\\.com/.test(String(await cnTab.url()))) {"
        " cnOut = {ok: false, login_required: true, error: 'Aside에서 네이버 로그인 필요'}; } else {"
        " cnOut = {ok: false, error: '노트 목록 읽기는 아직 만들지 않았습니다', notes: [], skipped_uploading: 0}; }"
        " } catch (e) { cnOut = {ok: false, error: 'Aside 실행 중 오류: ' + String(e && e.message || e).slice(0, 200)}; }"
        " finally { if (cnTab) { try { await closeTab(cnTab); } catch (e) {} } }"
        " console.log('RESULT: ' + JSON.stringify(cnOut));"
    )
    return js + "\nexit\n"
