# A-1 녹음기 시험판 결과 — 2026-09-28

## 한 일

작업 저장소는 `C:\dev\lh-a`, 브랜치는 `track-a`다. 이 폴더의 `docs/codex_prompts.md` §2와 §3 A-1, `AGENTS.md`, 정본 `docs/Lecture_Hub_Plan.md`를 읽고 진행했다. 대체 문서 경로는 사용하지 않았다.

- 트랙 A의 `src/lecturehub/recorder/`에 `devices`, `record`, `recover`, `finalize` CLI를 구현했다. 공용 CLI·다른 트랙·DB·공용 의존성은 수정하지 않았다.
- WASAPI 공유 모드, 네이티브 레이트 입력, 제한 크기 큐, 별도 파일 쓰기 스레드, 모노 PCM16 1분 WAV 회전을 연결했다. 콜백에서 디스크 작업·레벨 연산·출력을 하지 않는다.
- 로컬/UTC 시작 시각과 과목을 session.json에 기록하고 5초 heartbeat, 정상 종료 stop.json, 0.5초 peak/RMS 표시를 구현했다. Ctrl+C는 user_stop/confirmed다.
- 무음·작은 소리 및 오디오 데이터 무응답을 표시한다. 큐 초과·캡처 상태 경고·0샘플 출력은 불완전 세션으로 보고한다.
- 비정상 종료의 마지막 WAV 길이 복구, 추정 원인, 실행 중 세션 잠금, 마스터 병합 및 ±100 ms 검증을 구현했다. 기록된 샘플 합과 실제 세그먼트를 대조하여 마지막 세그먼트 누락도 거부한다.
- `docs/runbooks/recorder_quickstart.md`에 내일 수업 시작/종료 순서와 문제 대응을 정리했다.

공유 모드 근거는 [PyAudioWPatch의 PortAudio WASAPI 구현](https://github.com/s0d3s/PyAudioWPatch/blob/master/portaudio_v19/src/hostapi/wasapi/pa_win_wasapi.c)의 기본 `AUDCLNT_SHAREMODE_SHARED`다. exclusive flag/host-specific stream info를 넘기지 않는다. 실제 Windows 녹음기 동시 사용도 아래처럼 확인했다.

## 테스트 결과 (pytest 출력 요약)

Python 3.12.10의 `.venv\Scripts\python.exe`로 `pip install -e ".[dev,recorder]"`를 실행했다. 설치된 PyAudioWPatch는 0.2.12.8이다.

최종 전체 테스트:

```text
.venv\Scripts\python.exe -m pytest -q
.......................................................                  [100%]
55 passed in 8.51s
```

임시 테스트 출력이 작업 폴더를 벗어나지 않도록 실행 프로세스의 `PYTEST_ADDOPTS=--basetemp=work/pytest-final`을 사용했다. Recorder 소스와 새 테스트의 Ruff 검사는 `All checks passed!`, `git diff --check`도 통과했다.

검증 ID와 성질:

- **STOP-001**: 명시적 정지 및 CLI SIGINT → user_stop/confirmed, 큐 배출, stop.json.
- **STOP-002**: 실제 하위 프로세스 트리 강제 종료 → 잠금 해제, 비정상 종료 인식, 복구 원인은 estimated/unknown.
- **STOP-006**: 손상 길이 헤더를 실제 PCM 바이트 수로 복구하고 전후 샘플 수 보존.
- 1분 회전 및 총 길이, -47 dBFS RMS 합성 사인파 ±0.5 dB, 30초 연속 작은 소리, 제한 큐 초과 집계, 장치 오류/쓰기 오류 구분.
- 한글·공백·괄호 경로, 실제 학기 폴더 쓰기 경계, 실행 중 복구/병합 거부, 기존 마스터/세그먼트 보존.
- ffmpeg 실제 AAC 인코딩과 디코딩, ffmpeg 부재 시 WAV, ±100 ms 실패 거부, 누락 마지막 세그먼트/샘플 1개 손실 거부.

### 노트북 실기기 결과

이어폰 연결 후 `devices` 출력:

```text
ID  mode      native Hz  channels  default  device
12  mic       48000      2         *        마이크 배열(2- 디지털 마이크용 인텔® 스마트 사운드 기술)
13  loopback  48000      2         -        스피커(2- Realtek(R) Audio) [Loopback]
14  loopback  48000      2         *        헤드폰(AirPods - Find My) [Loopback]
```

이어폰 연결 전에는 마이크 9, 스피커 loopback 10이었다. 장치 ID가 바뀌므로 재연결 후 다시 조회해야 한다.

| 시험 | 관측 결과 | 판정 범위 |
|---|---|---|
| 기본 마이크 30초 | 29,994 ms, 1,439,744 샘플, 누락 0, 상태 경고 0 | 파일 캡처 성공. 첫 시험은 매우 조용한 입력이었다. |
| Windows 녹음기 + 앱 마이크 30초 | 앱 30,016 ms, 1,440,768 샘플, 누락 0, 상태 경고 0. 앱 파일 peak -23.78 / 전체 RMS -43.11 dBFS | 사용자 녹음 시작 확인에 이어 Windows 녹음기 화면에서 1:27.44 → 1:44.84 시간 증가·파형·정지/일시정지 버튼을 직접 확인. 동시 캡처 사전 확인 성공. |
| AirPods loopback 30초 | 사용자 이어폰 연결 확인, 기본 AirPods loopback에서 30,037 ms, 누락 0, 상태 경고 0. -30 dBFS 합성 440 Hz 시험음을 로컬 재생, 캡처 RMS -29.84 dBFS | 실제 이어폰 출력 캡처 성공. 시험 중 다른 시스템 소리가 섞일 수 있어 정밀 주파수/이득 보정 시험은 아니다. |
| 마이크 10분 | 벽시계 600.094초, 저장 599,978 ms, 28,798,976 샘플, 10개 WAV 세그먼트. 누락 0, 상태 경고 0, 큐 최대 6/128 블록 | 정상 종료·세그먼트 회전 성공. 장시간 실수업 안정성을 대신하지 않는다. |
| 10분 프로세스 자원 | CPU 누적 22.031초, 논리 코어 1개 기준 평균 3.67%. Working Set 38.30~39.16 MiB, 시작→끝 +0.86 MiB | 해당 프로세스의 관측값이며 시스템 전체 CPU 비율은 아니다. 10분만으로 장기 메모리 누수 부재를 확정하지 않는다. |
| 마스터 검증 | 위 네 세션 전부 AAC M4A 인코딩, 전체 디코딩 및 세그먼트 합과 길이 차이 0 ms | 출력 형식/길이 검증 통과. 원본 세그먼트와 병합 WAV를 보존했다. |
| 실제 출력 재생 | 동시 녹음 WAV 앞 5초를 현재 AirPods 출력에 재생, playback API 정상 완료 | 주관적인 청취 품질 평가는 수집하지 않았다. |

실제 녹음과 측정 JSON은 `C:\dev\lh-a\work\hardware\`에 로컬 보존했다. `work/.gitignore`로 작업 자료를 제외했으며 실제 녹음·음성 내용은 커밋하지 않는다. 실제 학기 폴더를 수정하지 않았고 외부 전송도 하지 않았다.

## 명세와 다르게 한 것 / 이유

- A-1에서 지정한 세그먼트 보존을 따랐다. 정본 §8.2의 병합 후 삭제는 이번 주에 수행하지 않는다.
- loopback 시험에는 유튜브 대신 작은 로컬 합성 시험음을 사용했다. 실제 AirPods 출력과 loopback 캡처 경로를 검증하면서 외부 재생 상태에 의존하지 않게 했다.
- 실기기 시험을 재현하기 위해 선택 사항인 `record --duration`을 추가했다. 시간 종료는 scheduled_stop으로, Ctrl+C는 user_stop으로 구분한다.
- REC-AB-001의 **동시 캡처 사전 확인**을 수행했다. Windows 녹음 파일과 앱 파일의 시작 오프셋·길이 차이 <1초·분당 음량 곡선 비교는 A-2 작업이며 이번에 완료한 것으로 표시하지 않는다.
- DB, OS 전원/장치 알림, 절전 방지, 자동 재연결, GUI는 A-1의 제외 범위를 지켰다.

## 다른 트랙에 요청할 것 (스키마·의존성 등)

- B: D2에서 session.json/stop.json/heartbeat.json/recovery.json을 RecordingSession·StopReport에 연결한다. 현재 새 스키마나 공용 의존성 변경 요청은 없다.
- B: 전체 DECISIONS.md 시드/병합 시 이 브랜치의 D-008/D-009/D-013 제안을 보존한다.

## DECISIONS.md에 남긴 제안

- **D-009**: RMS dBFS -50 미만 30초를 임시 경고값으로 사용, `--quiet-dbfs`로 설정. 실제 녹음 분포 검증 전까지 미정 유지.
- **D-008**: ffmpeg 기본 AAC 비트레이트는 임시값이며 손실 없는 WAV와 세그먼트도 보존. BENCH-001 전 확정하지 않음.
- **D-013**: 1분 WAV + 5초 heartbeat의 A-1 사용과 이번 주 세그먼트 보존을 제안으로 기록, 정본 권고 상태 유지.

## 사용자가 확인해야 할 것

내일(화) 10:05 수리학에서는 Windows 녹음기를 먼저 시작하고 아래 명령을 실행한다. 실제 수업 3회 연속 성공 전까지 두 앱을 함께 사용한다.

```powershell
cd C:\dev\lh-a
.venv\Scripts\python.exe -m lecturehub recorder record --mode mic --course "수리학" --out "C:\dev\lh-a\_lecturehub\recordings"
```

끝날 때 앱 Ctrl+C → stop.json 확인 → Windows 녹음기 정지 순서다. `finalize` 후 앞·중간·끝의 실제 청취 품질을 확인하고, A-2에서 두 파일의 길이와 음량 곡선을 비교한다. 세부 명령과 복구 절차는 `recorder_quickstart.md`를 따른다.
