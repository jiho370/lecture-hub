# 무료 코드 서명 신청 준비 (SignPath Foundation)

2026-11-19에 조건을 확인했다(<https://signpath.org/terms>). 신청은 사용자가 직접 한다: 계정 만들기와 2단계 인증이 필요하다. 이 문서는 준비물과 순서만 적는다.

## 서명이 바꾸는 것과 바꾸지 않는 것

- 코드는 전처럼 자유롭게 고친다. 서명은 버전을 낼 때마다 그 빌드 파일에 따로 받는다.
- 공개 저장소의 GitHub 자동 빌드로 만든 파일만 서명된다. 이 PC에서 만든 파일은 서명할 수 없다.
- 버전마다 서명 요청을 사람이 승인해야 한다(이 프로젝트에서는 저장소 주인).
- 서명자 이름은 "SignPath Foundation"으로 표시된다.
- 조건을 어기면 서명이 중단되거나 인증서가 취소될 수 있다.

## 신청 전에 갖춰야 하는 것

| 조건 | 지금 상태 |
|---|---|
| OSI 승인 라이선스, 상용 이중 라이선스 없음 | MIT. 됨 |
| 비공개 부품 없음 | 앱에 든 것은 `THIRD_PARTY_NOTICES.md`와 `licenses` 폴더에 있다. ffmpeg는 LGPL 공유 빌드. 됨 |
| 소스에서 자동으로 빌드 | 공개 저장소의 `build` 워크플로. 됨 |
| 이미 그 형태로 공개된 릴리스가 있음 | **아직 없음.** 공개 전환과 v1.0.0 릴리스 뒤에 가능 |
| 실행 파일의 "확인 가능한 평판" | **불확실.** 막 공개한 프로젝트는 거절되거나 시간이 걸릴 수 있다. 기준은 공개되어 있지 않다 |
| 저장소와 SignPath 계정에 2단계 인증 | 사용자가 켠다 |
| 홈페이지(README)에 "Code signing policy" | 아래 초안. **승인 전에는 README에 넣지 않는다**(아직 사실이 아니므로) |
| 개인정보 문장 | `docs/PRIVACY.md`가 있다. 아래 초안에서 연결 |
| 설치 프로그램에 제거 방법 | 제거 프로그램 포함, `docs/INSTALL.md`에 설명. 됨 |
| 사용자가 모르는 시스템 설정 변경 없음 | 관리자 권한 없이 사용자 폴더에 설치. 됨 |
| 지정하지 않은 곳으로 데이터를 보내면 정책·설치 중 표시·끄기 | 외부 전송은 제공자·과목별 동의 뒤에만 하고 설정에서 끈다. 새 버전 확인(하루 한 번, 버전 번호만)은 설정에서 끈다. **"설치 중 표시"는 없다.** 요구될 수 있다 |

## 승인 뒤 README에 넣을 초안

```markdown
## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

- Committers and reviewers: the repository owner
- Approvers: the repository owner

Releases are built from this repository by GitHub Actions (`.github/workflows/build.yml`) and signed from that build.

Privacy: this program will not transfer any information to other networked systems unless specifically requested by
the user or the person installing or operating it. What is sent, when, and how to turn it off is described in
[docs/PRIVACY.md](docs/PRIVACY.md).
```

위 개인정보 문장을 그대로 쓰려면 한 가지를 정해야 한다. 앱은 하루에 한 번 새 버전을 확인하고(끄기 가능), 수업 공지 검사는 Google 전송에 동의한 과목에서 기본으로 켜져 있다. 둘 다 사용자가 한 동의·설정 범위 안이지만, 심사에서 "요청했을 때만"으로 보지 않을 수 있다. 그때는 문장을 PRIVACY 문서의 내용으로 바꿔 적는다.

## 순서

1. 실제 장치 확인(절전, 장치 뽑기, 마이크 접근 끄기)을 마친다.
2. 공개 저장소를 공개로 바꾸고 v1.0.0 릴리스를 낸다(`release_checklist.md`).
3. 사용자가 signpath.org에서 오픈소스 프로젝트 신청서를 낸다. 저장소 주소, 라이선스, 빌드 방법(GitHub Actions), 내려받는 곳을 적는다.
4. 승인되면 `build.yml`의 서명 자리(주석으로 표시해 둔 곳)에 SignPath 단계를 넣고, README에 위 초안을 넣는다.
5. 그때까지는 서명 없이 낸다. README의 "알려진 한계"와 `docs/INSTALL.md`에 SmartScreen 경고와 SHA-256 확인 방법이 있다.
