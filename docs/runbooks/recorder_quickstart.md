# 녹음 CLI 빠른 사용법 — A-1 시험판

2026-09-29(화) 10:05 수리학 수업에서는 **Windows 녹음기를 먼저 켜고 Lecture Hub를 함께 켠다.** 앱 녹음이 실제 수업에서 3회 연속 문제없이 끝날 때까지 이 순서를 유지한다(D-032). 아래 명령은 PowerShell에서 직접 실행하며, 별도 PowerShell 스크립트는 필요 없다.

## 원클릭(권장): 바탕화면 "수업 녹음"

1. **Windows 녹음기를 먼저 시작한다.**
2. 바탕화면의 **수업 녹음**을 더블클릭한다. 창 머리에 과목·장치·저장 위치·"끝낼 때: Ctrl+C"가 나오고, 아래 줄에 경과 시간과 peak/RMS가 0.5초마다 갱신된다. 창 제목에도 과목과 경과 시간이 보인다.
   - 과목: 시간표에서 시작 15분 전~종료 시각에 수업이 **정확히 하나**일 때만 채운다. 없거나 겹치면 `(과목 미지정)`이다(나중에 고치면 된다).
   - 장치: 설정의 `device_name`(부분 일치)으로 찾는다. 못 찾으면 `!!` 경고와 함께 기본 입력 장치로 녹음한다. 이 경고가 보이면 Windows 녹음기가 계속 도는지 꼭 확인한다.
3. 수업이 끝나면 **창에서 Ctrl+C**를 누른다. `녹음 종료: user_stop (confirmed)` → 병합 → `병합 완료` 순서로 나온다. Enter를 누르면 창이 닫힌다.
   - 창을 X로 닫아도 stop.json은 저장된다(`user_stop / estimated / console_close`). 이때는 병합이 실행되지 않으니 수업 후 `recorder finalize <세션>`을 돌린다.
4. **그다음 Windows 녹음기를 정지·저장한다.**

- 바로가기 대상: `conhost.exe "C:\dev\lecture-hub\.venv\Scripts\python.exe" -m lecturehub recorder class --pause`(시작 위치 `C:\dev\lecture-hub`). 배치 파일 대신 conhost를 직접 실행한다. 그래야 Ctrl+C를 눌렀을 때 cmd의 "일괄 작업을 끝내시겠습니까(Y/N)?" 질문이 뜨지 않고, 창 닫기도 확실히 처리된다.
- 설정 파일: `%APPDATA%\lecturehub\recorder.toml`(환경변수 `LECTUREHUB_RECORDER_CONFIG`로 바꿀 수 있다). 한글 경로는 이 파일에만 쓴다.

```toml
[recorder]
out_dir = 'C:\Users\JH\Documents\대학\26-2\_lecturehub\recordings'
device_name = "마이크 배열"
mode = "mic"
timetable = 'C:\Users\JH\Documents\대학\26-2\시간표.csv'
course_lead_minutes = 15
quiet_dbfs = -50   # D-009 미정, 임시값
```

- 조용한 방에서는 RMS가 −100 dBFS 이하, 표본 대부분이 정확히 0으로 나올 수 있다. 이 노트북의 "마이크 배열" 드라이버가 잡음을 억제하기 때문이다. 말소리가 나면 값이 올라가는지만 확인한다. 2채널을 모노로 합칠 때의 위상 상쇄는 이 장치에서 없음을 실측했다(D3 재검토 A 절). `stop.json`의 `stereo_mix_loss_db`가 −6보다 크게 낮으면 알려 준다.
- 시작할 때 stop.json이 없는 이전 세션이 있으면 헤더만 자동 복구하고 알려 준다. 병합은 무거운 작업이라 수업 후에 한다.
- 덮개를 닫거나 절전하면 녹음이 멈춘다(A-2 전까지 미처리). 녹음 중에는 덮개를 열어 둔다.

아래 절차는 원클릭이 안 될 때 쓰는 수동 명령이다. 경로를 `C:\dev\lh-a` 대신 `C:\dev\lecture-hub`(main)로 바꿔 실행해도 된다. `record`에도 `--device-name "마이크 배열"`을 쓸 수 있다.

## 수업 전: 장치 확인과 30초 사전 시험

1. 노트북 덮개를 열고, 화면 잠금과 별개로 PC가 절전 상태에 들어가지 않도록 사용자가 상태를 확인한다. A-1에는 절전 방지와 전원 알림 처리가 없다. 녹음 도중 절전·재부팅·장치 변경을 피한다.
2. 이어폰을 사용할 예정이면 **먼저 연결하고**, Windows에서 사용할 입력·출력 장치를 확인한다. 장치 연결을 바꾼 뒤에는 `devices`를 다시 실행한다.
3. 작업 폴더로 이동하고 현재 장치를 확인한다.

```powershell
cd C:\dev\lh-a
.venv\Scripts\python.exe -m lecturehub recorder devices
```

`mode=mic`은 입력 장치, `mode=loopback`은 PC 출력 소리다. `default` 열의 `*`는 현재 기본 장치다. `--device`를 생략하면 해당 모드의 기본 장치를 선택한다. **장치 ID는 재연결이나 재부팅 후 바뀔 수 있으므로 이전 숫자를 재사용하지 않는다.** 특정 장치를 고를 때만 방금 출력된 ID를 `--device 12`처럼 전달한다.

Windows 녹음기를 먼저 시작하고, 같은 마이크를 사용하도록 확인한 뒤 다음 명령으로 앱을 30초 시험한다. 짧게 말하고 두 앱의 녹음 상태를 확인한다.

```powershell
.venv\Scripts\python.exe -m lecturehub recorder record --mode mic --course "수리학 사전 시험" --out "C:\dev\lh-a\_lecturehub\recordings" --duration 30
```

30초 뒤 앱은 `scheduled_stop`으로 종료된다. 앱의 종료 JSON이 나온 뒤 Windows 녹음기도 정지한다. 두 파일을 재생해 말소리가 들어 있는지 확인한다. 앱 세그먼트는 시작 때 출력된 `세션:` 폴더에 있다. WAV를 기본 플레이어에서 열거나, 아래 `finalize` 명령으로 하나의 파일을 만든 뒤 재생한다.

이 사전 시험은 **두 앱이 동시에 캡처하고 파일을 재생할 수 있는지 확인하는 단계**다. REC-AB-001의 전체 통과 판정은 D2의 길이·분당 음량 곡선 비교까지 수행한 뒤 기록한다.

## 10:05 수업 녹음 순서

1. **Windows 녹음기를 먼저 시작한다.** 녹음 시간이 늘어나는지 확인한다.
2. 같은 마이크를 사용하는 Lecture Hub를 시작한다. 수업 녹음에는 `--duration 30`을 붙이지 않는다.

```powershell
.venv\Scripts\python.exe -m lecturehub recorder record --mode mic --course "수리학" --out "C:\dev\lh-a\_lecturehub\recordings"
```

3. 콘솔에 `세션: C:\dev\lh-a\_lecturehub\recordings\YYYYMMDD_HHMMSS_mic`과 공유 모드·샘플레이트가 표시되는지 확인한다. **이 세션 경로를 보관한다.** 여러 녹음의 폴더를 섞지 않는다.
4. 말소리가 있을 때 peak/RMS 수치가 변하는지 확인한다. 수치는 0.5초 간격으로 갱신된다. 계속 무음이면 수업 전에 아래 문제 해결 절차를 확인한다.
5. 수업 중에는 이 콘솔을 열어 두고 Windows 녹음기도 계속 켜 둔다. Whisper·대량 전사·LLM 작업은 녹음이 끝난 뒤 실행한다.

WASAPI 공유 모드와 장치의 네이티브 샘플레이트를 사용한다. 저장되는 세그먼트는 모노 16-bit WAV이며 1분마다 회전한다. 큐 누락이나 캡처 상태 경고가 표시되면 Windows 녹음기가 계속 동작하는지 확인하고 해당 세션을 검토 대상으로 남긴다.

## 수업 종료 순서

1. **앱 콘솔에서 Ctrl+C를 한 번 누른다.** 창을 닫아도 stop.json은 남지만(estimated) Ctrl+C가 원칙이다. 작업 관리자로 강제 종료하지 않는다(그때는 recover가 필요하다).
2. 파일 쓰기가 끝나고 종료 JSON과 명령 프롬프트가 나올 때까지 기다린다.
3. 정상 수동 종료라면 `cause: user_stop`, `certainty: confirmed`가 표시되고 세션 폴더에 `stop.json`이 생긴다. `partial: false`, `dropped_samples: 0`, `capture_status_count: 0`인지 함께 확인한다.
4. **그다음 Windows 녹음기를 정지하고 저장한다.** Windows 녹음도 실제로 재생되는지 확인한다.
5. 앱 세그먼트를 병합하고 결과 파일의 앞·중간·끝을 확인한다.

아래 예시 폴더는 실제 콘솔에 출력된 세션 경로로 바꾼다.

```powershell
.venv\Scripts\python.exe -m lecturehub recorder finalize "C:\dev\lh-a\_lecturehub\recordings\20260929_100400_mic"
```

ffmpeg가 PATH에 있으면 AAC `.m4a`와 병합된 `.wav`가 생기고, 없으면 `.wav`가 생긴다. 출력 JSON의 `master`가 재생할 최종 파일 경로다. `verified: true`와 `duration_difference_ms`를 확인한다. 길이는 세그먼트 합과 **±100 ms 이내**여야 검증을 통과한다.

이번 주에는 **모든 세그먼트를 보존한다.** 반복 병합은 새 이름의 마스터를 만들며 이전 마스터도 남긴다. AAC 마스터 비트레이트(D-008)는 아직 미정이고, 현재 CLI는 ffmpeg 인코더의 임시 기본값을 사용한다. 이 값을 품질 기준으로 확정한 것이 아니다.

## PC 소리: 이어폰을 낀 상태의 loopback 시험

이어폰을 먼저 연결하고 Windows 기본 출력으로 선택한다. 장치를 다시 확인하고, 사용자가 재생할 소리를 준비한 뒤 30초 시험한다.

```powershell
.venv\Scripts\python.exe -m lecturehub recorder devices
.venv\Scripts\python.exe -m lecturehub recorder record --mode loopback --course "PC 소리 사전 시험" --out "C:\dev\lh-a\_lecturehub\recordings" --duration 30
```

`--device` 생략 시 현재 기본 출력의 loopback을 선택한다. 특정 출력이 필요하면 이번 `devices` 결과의 loopback ID를 지정한다. 출력 장치를 바꾸면 기존 녹음을 정상 종료한 뒤 장치를 다시 조회하고 새 세션을 시작한다. A-1은 장치 변경 시 자동으로 이어 녹음하지 않는다.

loopback은 PC에서 재생되는 소리를 캡처한다. 재생이 멈추면 무음이 들어올 수 있다. A-1의 무음 경고만으로 사용자 일시정지·사이트 장애·네트워크 문제를 구분할 수 없다.

## 작은 소리 경고와 설정

RMS가 기본 **-50 dBFS 아래로 30초 이상** 이어지면 `소리 매우 작음` 경고가 나온다. -50은 D-009의 임시 시험값이며 실제 강의의 적정 음량이 확정된 것은 아니다. 다음처럼 실행 시 바꿀 수 있다.

```powershell
.venv\Scripts\python.exe -m lecturehub recorder record --mode mic --course "수리학" --out "C:\dev\lh-a\_lecturehub\recordings" --quiet-dbfs -50
```

경고를 없애기 위해 임계값부터 낮추지 말고 마이크 음소거·잘못 선택된 입력·Windows 마이크 권한·실제 말소리 유무를 먼저 확인한다. 이 CLI는 Windows 권한이나 시스템 설정을 자동 변경하지 않는다. `-inf`는 해당 측정 구간이 디지털 무음이라는 뜻이다.

## 종료 표시가 없을 때 복구

콘솔이 갑자기 닫히거나 PC가 중단됐다면 해당 세션의 `stop.json` 유무를 확인한다. **`stop.json`이 없고 녹음 프로세스가 끝난 세션**에 아래 명령을 실행한다. 세션은 자동 검색하지 않으므로 시작 때 출력된 경로를 지정한다.

```powershell
.venv\Scripts\python.exe -m lecturehub recorder recover "C:\dev\lh-a\_lecturehub\recordings\20260929_100400_mic"
.venv\Scripts\python.exe -m lecturehub recorder finalize "C:\dev\lh-a\_lecturehub\recordings\20260929_100400_mic"
```

`recover`는 마지막 WAV의 길이 필드를 실제 데이터 길이로 복구하고 세그먼트 목록·총 샘플·추정 원인을 출력한다. `recovery.json`을 남기며, 정상 종료처럼 보이게 `stop.json`을 만들지 않는다. `process_killed`는 **추정(estimated)**이고, 근거가 부족하면 `unknown`이다. 강제 종료 원인을 확정했다는 뜻이 아니다.

녹음 중이거나 다른 복구·병합이 진행 중인 세션은 잠금으로 거부된다. 헤더가 44바이트보다 짧거나 채널·샘플레이트 등의 구조까지 손상됐다면 안전하게 해석할 수 없어 복구를 거부한다. 파일을 직접 편집하거나 삭제하지 말고 오류와 폴더를 보존한다. `stop.json`이 이미 있는 세션은 자동 헤더 복구 대상이 아니다.

## 문제가 생겼을 때

| 증상 | 확인 및 대응 |
|---|---|
| 장치가 없거나 열기 실패 | Windows 입력·출력을 확인하고 `devices`를 다시 실행한다. 이어폰 재연결 후에는 새 ID를 사용한다. Windows 녹음기는 계속 유지한다. |
| peak/RMS가 계속 매우 작거나 `-inf` | 사용자가 음소거·마이크 권한·선택 장치를 확인한다. loopback이면 기본 출력에서 실제 소리가 재생되는지 확인한다. |
| `partial: true` 또는 캡처 누락/상태 경고 | 일부 음성이 누락됐을 가능성이 있다. 두 녹음을 보존하고 Windows 녹음과 비교한다. 단순히 파일 생성만으로 성공 처리하지 않는다. |
| `disk_full` / `write_error` | Windows 녹음 저장 상태를 확인한다. 확보된 세그먼트와 종료 JSON을 보존한다. 원본을 지우지 말고 앱 출력에 쓸 다른 위치의 여유 공간을 확인한다. |
| 장치 제거·절전 후 중단 | A-1에는 자동 재연결·이어 녹음이 없다. 기존 세션을 보존하고 장치를 확인한 뒤 새 녹음을 시작한다. 앱이 확정하지 못한 원인은 `unknown`으로 남을 수 있다. |
| `사용 중인 세션` | 해당 녹음·복구·병합이 끝날 때까지 기다린다. `.recording.lock` 파일을 수동 삭제하지 않는다. 잠금은 프로세스 종료 시 OS가 해제한다. |
| 병합 실패 또는 길이 검증 실패 | 원래 세그먼트와 생성된 WAV가 남는다. 오류를 보관하고 WAV 재생 상태를 확인한다. 출력된 실패를 검증 통과로 간주하지 않는다. |
| 한글·공백·괄호가 든 경로 | 전체 경로를 큰따옴표로 감싼다. 명령은 항상 `.venv\Scripts\python.exe`로 실행한다. `uv run`은 사용하지 않는다. |

실제 학기 데이터 폴더 `C:\Users\JH\Documents\대학\26-2`에는 `_lecturehub` 안에만 쓸 수 있다. 이 안내의 기본 출력은 별도 작업 폴더 `C:\dev\lh-a\_lecturehub\recordings`다. 실제 녹음은 저장소에 커밋하지 않는다.

## REC-AB-001 확인 기록

30초 사전 확인:

- [ ] Windows 녹음기를 먼저 켠 상태에서 앱도 시작됐다.
- [ ] 두 앱 모두 같은 마이크를 사용했고 녹음 상태가 유지됐다.
- [ ] 앱 종료 JSON과 `stop.json`을 확인했다.
- [ ] 두 녹음 모두 말소리를 재생할 수 있다.
- [ ] 앱 누락 샘플과 캡처 상태 경고가 0이다.

D2 수업 비교:

- [ ] 두 앱 시작·종료 시각과 실제 시작/종료 조작 간격을 기록했다.
- [ ] 비교 대상과 조작 간격을 명시하고 길이 차이 < 1초 여부를 확인했다. 조작 간격 때문에 비교가 불명확하면 통과로 쓰지 않는다.
- [ ] 같은 구간을 맞춰 분당 음량 곡선을 비교했다.
- [ ] 드롭아웃 0과 파일 재생 상태를 확인했다.
- [ ] 필요 시 동일 음성 재실행 수준의 전사 차이인지 비교했다.

이 문서는 A-1 사용 절차다. DB 연동, OS 전원·장치 알림, 자동 이어 녹음, GUI는 이번 시험판 범위에 포함되지 않는다. 30초 파일 생성이나 합성 테스트만으로 전체 A-1 및 실수업 안정성 검증을 완료했다고 표시하지 않는다.
