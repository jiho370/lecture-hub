// 관정관 4층 그룹스터디룸(6인실) 예약 코어 — P-019.
// booking/claude_cli.py가 Claude in Chrome으로 k-rsv.snu.ac.kr 탭에 주입한다(앱은 브라우저를 직접 조작하지 않음, D-003).
// 사이트가 수동 예약 때 부르는 요청 순서를 그대로 따른다:
//   getRoomList → roomForm → getUserCheck(동반자별) → setRoomBooking
// 반납은 예약취소와 같은 API(setCancelBooking)라서 목록을 새로 받아 사용중(3)·반납 가능일 때만 보낸다.
// 호출: JSON.stringify(await GSR.act({action: 'list' | 'book' | 'return', ...}))
(() => {
  const CFG = {
    companions: [            // 신청인(로그인 계정)은 자동으로 맨 앞에 들어간다
      ['가나다', '202000011'],
      ['라마바', '202000012'],
      ['사아자', '202000013'],
    ],
    roomNo: '141',           // 관정관 그룹스터디룸
    sectorNo: '14103',       // 4층 6인실 (14101 = 402/403/423/425, 14102 = 401)
    sectorName: '6인실',
    center: 416.5,           // 복도 중간(416~417)에 가까운 방부터
    exclude: ['G431'],       // 개방형(예약 없이 선착순)
    dur: 180,                // 항상 3시간(사용자 결정)
  };
  const BASE = '/NEW_SNU_BOOKING';

  const toMin = (hhmm) => Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(2, 4));
  const toHHMM = (m) => String(Math.floor(m / 60)).padStart(2, '0') + String(m % 60).padStart(2, '0');
  const ymd = (d) => d.getFullYear() + String(d.getMonth() + 1).padStart(2, '0') + String(d.getDate()).padStart(2, '0');
  const slotsOf = (start, dur) => {
    const s = toMin(start), out = [];
    for (let m = s; m < s + dur; m += 30) out.push(toHHMM(m));
    return out;
  };

  async function post(path, params, asJson = true) {
    const r = await fetch(BASE + path, {
      method: 'POST',
      credentials: 'same-origin',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'OS_KIND': 'WEB',
        'X-Requested-With': 'XMLHttpRequest',
      },
      body: new URLSearchParams(params).toString(),
    });
    if (r.status === 999) throw new Error('로그인이 만료됐습니다');
    const t = await r.text();
    if (!asJson) return t;
    try { return JSON.parse(t); }
    catch (e) { throw new Error('서버 응답을 읽지 못했습니다 (로그인 만료 가능성)'); }
  }

  async function getRooms(date) {
    const j = await post('/json/getRoomList', { roomNo: CFG.roomNo, sectorNo: CFG.sectorNo, searchDate: date });
    if (j.successYN !== 'Y') throw new Error(j.msg || '빈 방 조회 실패');
    const rank = (n) => Math.abs(Number(n.replace(/\D/g, '')) - CFG.center);
    return (j.BookingTimeList || [])
      .filter((r) => !CFG.exclude.includes(r.NAME))
      .map((r) => ({
        seat: r.SEATNO, name: r.NAME, open: r.OPENTIME, close: r.CLOSETIME,
        able: new Set((r.ABLETIME || '').split(',').filter(Boolean).map((s) => s.slice(11, 16).replace(':', ''))),
      }))
      .sort((a, b) => rank(a.name) - rank(b.name) || a.name.localeCompare(b.name));
  }

  const fits = (room, start, dur) => slotsOf(start, dur).every((s) => room.able.has(s));

  // 원하는 시각에 방이 없을 때: 길이는 그대로 두고 가까운 시작시각 순으로 최대 limit개
  function alternatives(rooms, start, dur, limit = 6) {
    const out = [], s0 = toMin(start);
    for (let off = 30; off <= 840 && out.length < limit; off += 30) {
      for (const m of [s0 + off, s0 - off]) {
        if (m < 540 || m + dur > 1380 || out.length >= limit) continue;
        const room = rooms.find((r) => fits(r, toHHMM(m), dur));
        if (room) out.push({ room: room.name, start: toHHMM(m), end: toHHMM(m + dur) });
      }
    }
    return out;
  }

  // 내 예약. 서버는 신청일(REGTIME) 기준으로 거른다. status: 2 예약완료 · 3 사용중 · 4 좌석미반납 · 5 본인반납
  async function myList(days = 14) {
    const now = new Date(), s = new Date(now);
    s.setDate(s.getDate() - days);
    const j = await post('/json/getMyBookingList', { start: ymd(s), end: ymd(now) });
    if (j.successYN !== 'Y') throw new Error(j.msg || '예약 목록 조회 실패');
    return (j.bookingList || []).map((b) => ({
      id: String(b.BSEQNO), seat: b.SEAT_VNAME, start: b.USESTART, end: b.USEEXPIRE,
      status: Number(b.STATUS), statusName: b.STATUS_NAME, returnable: b.RETURN_YN === 'Y',
    }));
  }

  async function book(room, date, start, useDesc) {
    const dur = CFG.dur;
    // 1) 예약 폼(수동 예약 때 여는 페이지)에서 신청인 정보·hidden 필드 확보
    const html = await post('/pc/booking/roomForm', {
      searchDate: date, roomNo: CFG.roomNo, sectorNo: CFG.sectorNo, seatNo: room.seat,
      TIME_START: room.open, TIME_END: room.close, ABLETIME: [...room.able].join(','),
      NAME: room.name, sectorName: CFG.sectorName, roomName: '그룹스터디룸', tab_on: 'tabBooking', libNo: '1',
    }, false);
    const doc = new DOMParser().parseFromString(html, 'text/html');
    const form = doc.getElementById('bookingFrm');
    if (!form) throw new Error('예약 폼을 불러오지 못했습니다 (로그인 만료 또는 예약 불가 상태)');
    const fields = {};
    form.querySelectorAll('input').forEach((i) => { if (i.name) fields[i.name] = i.value; });
    const phone = doc.querySelector('.phoneNum')?.value || '';
    const email = doc.querySelector('.eMail')?.value || '';
    if (!phone || !email) throw new Error('사이트에 연락처/이메일이 비어 있습니다. 한 번 수동으로 입력해 두세요');
    const selfName = (/tmpUserNames\s*=\s*["']([^"']*)/.exec(html) || [])[1];
    const selfNo = (/tmpSchoolNos\s*=\s*["']([^"']*)/.exec(html) || [])[1];
    if (!selfName || !selfNo) throw new Error('신청인 정보를 찾지 못했습니다');

    // 2) 동반이용자 확인 (사이트의 '동반이용자 추가' 버튼과 같은 요청)
    const members = [[selfName, selfNo]];
    for (const [n, no] of CFG.companions) {
      if (no === selfNo) continue;
      const j = await post('/json/getUserCheck', { pRoomNo: CFG.roomNo, pUserName: n, pSchoolNo: no });
      if (j.successYN !== 'Y') throw new Error(`동반이용자 확인 실패: ${n} (${j.msg || '사유 미상'})`);
      members.push([j.useCheckInfo.NAME, j.useCheckInfo.SCHOOLNO]);
    }
    if (members.length < 4) throw new Error(`최소 4명 필요 (현재 ${members.length}명)`);

    // 3) 예약
    const end = toHHMM(toMin(start) + dur);
    Object.assign(fields, {
      bookTime: `${start}-${end}`, bookDate: date, useDesc, phoneNum: phone, eMail: email,
      sMemberJsInfo: members.map((m) => m.join(',')).join(','),
    });
    if ('memberCnt' in fields) fields.memberCnt = String(members.length);
    if ('unitCnt' in fields) fields.unitCnt = String(dur / 30);
    const j = await post('/json/setRoomBooking', fields);
    const base = { room: room.name, date, start, end };
    if (j.successYN !== 'Y') {
      const f = j.bookingFailInfo;
      const why = f && f.BSEQNO ? `이미 예약 있음 — ${f.USER_NAME || ''} ${f.USESTART || ''}~${f.USEEXPIRE || ''}` : (j.msg || '예약 실패');
      return { ok: false, ...base, why };
    }
    const at = `${date.slice(0, 4)}-${date.slice(4, 6)}-${date.slice(6)} ${start.slice(0, 2)}:${start.slice(2)}:00`;
    const mine = await myList(1).catch(() => []);
    const hit = mine.find((b) => b.seat === room.name && b.start === at);
    return { ok: true, ...base, id: hit ? hit.id : null, members: members.map((m) => m[0]) };
  }

  // 조건(날짜·시작, 선택: 방)에 맞는 3시간 빈 방 중 중간에 가까운 방을 예약
  async function run({ date, start, useDesc = '과제', room: want } = {}) {
    const rooms = await getRooms(date);
    const cand = rooms.filter((r) => (!want || r.name === want) && fits(r, start, CFG.dur));
    if (!cand.length) {
      return { ok: false, date, start, why: '그 시각에 3시간 빈 방이 없습니다', alternatives: alternatives(rooms, start, CFG.dur) };
    }
    return book(cand[0], date, start, useDesc);
  }

  async function returnBooking(id) {
    const b = (await myList()).find((x) => x.id === String(id));
    if (!b) return { ok: false, id: String(id), why: '예약을 찾지 못했습니다' };
    if (b.status !== 3 || !b.returnable) {
      return { ok: false, skipped: true, id: b.id, room: b.seat, why: `반납하지 않음 (상태: ${b.statusName})` };
    }
    const j = await post('/json/setCancelBooking', { bseqno: b.id });
    return j.successYN === 'Y' ? { ok: true, id: b.id, room: b.seat } : { ok: false, id: b.id, room: b.seat, why: j.msg || '반납 실패' };
  }

  // Claude의 JS 도구는 긴 결과를 자르므로(약 1.5천 자) 최근 예약만 짧은 행으로: [id, 방, 시작, 끝, 상태, 반납가능, 상태이름]
  function compact(list, limit = 10) {
    const since = new Date(Date.now() - 3 * 86400000);
    const iso = `${ymd(since).slice(0, 4)}-${ymd(since).slice(4, 6)}-${ymd(since).slice(6)}`;
    return list.filter((b) => b.end.slice(0, 10) >= iso)
      .sort((a, b) => (a.start < b.start ? 1 : -1)).slice(0, limit)
      .map((b) => [b.id, b.seat, b.start.slice(0, 16), b.end.slice(0, 16), b.status, b.returnable ? 1 : 0, b.statusName]);
  }

  // 한 번의 호출로 작업 + 최신 예약 목록을 돌려준다(앱의 status.json 갱신용)
  async function act(req = {}) {
    let out = { ok: false, action: req.action };
    try {
      if (req.action === 'list') out.ok = true;
      else if (req.action === 'book') out = { ...out, ...(await run(req)) };
      else if (req.action === 'return') out = { ...out, ...(await returnBooking(req.id)) };
      else throw new Error(`알 수 없는 작업: ${req.action}`);
    } catch (e) {
      out.ok = false;
      out.error = e.message;
      out.login_required = /로그인/.test(e.message);
    }
    try { out.bookings = compact(await myList()); } catch (e) { out.bookings_error = e.message; }
    delete out.members;
    return out;
  }

  window.GSR = { CFG, getRooms, fits, alternatives, myList, book, run, returnBooking, act };
})();
