# 리본 알탱이 개발 인계

## 현재 배포본

| 항목 | V2 기준 |
| --- | --- |
| 사용자가 받는 파일 | [dist/altangee-ribbon-albiseo-v2.zip](dist/altangee-ribbon-albiseo-v2.zip) |
| 설치 폴더와 `pet.toml` ID | `altangee-ribbon-v2` |
| 앱 표시 이름 | 리본 알탱이 V2 |
| ZIP SHA-256 | `b8d57dc2a4622640bcf50bb234260216086c772129c45f88a89e8c088834121e` |

현재의 **V2**는 2026-12-02에 다시 빌드한 것이다. 눈 위 잔털 수정본(작업 기록의 **V3.2**)에서 인사·독서·봉투의 프레임을 생성 영상으로 바꾸고, 전신 프레임을 장수는 줄이고 512px로 키웠다. 그 전 V2(SHA-256 `9bb5f3b7…d555`)는 커밋 `7652f3a`, 더 이전 V2는 커밋 `2ba7aff`의 같은 경로에서 복원할 수 있다.

## 무엇을 바꿀 때 어디를 보나

다음 경로는 V2 ZIP을 푼 캐릭터 폴더 기준이다. 저장소 루트의 `albiseo/`, `characters/altangee-ribbon/`, `dist/altangee-ribbon.mavatar`와 README 하단 제작 예시는 V1용이다.

| 작업 | 첫 진입점 | 현재 동작 |
| --- | --- | --- |
| 도구 연결 | `mesh/tools.json` | `search_web` → 타건, `read_url` → 스크롤, `read_file` → 독서, `write_file` → 필기, `document.export` → 봉투 건네기. `browser_act`는 클릭·타건·스크롤·드래그로 세분한다. 일반 `call_mcp_tool`은 책상 자세다. |
| 이벤트와 동작 순서 | `mesh/motions.json`의 `onChatOpen`, `onFileDrop`, `clips`, `bodyLayers` | 대화창 열기는 인사, 파일을 받으면 문서 받기. 각 동작의 진입 프레임, 반복 시작점과 시선 목표가 들어 있다. 공개 앱이 쓰는 `clips`의 프레임 구성은 제작 폴더 `albiseo/build.py`의 `FLAT` 표가 정한다. 공개 앱은 `onFileDrop`을 읽지 않는다. |
| 감정과 발화 | 알비서의 `electron/pet/voice.mts`, `src/mesh-pet.ts`와 팩의 `effects`, `speech` | 모델이 표정 도구로 고른 감정을 앱이 전달한다. 슬픔은 눈물 효과를 더한다. 발화는 입 모양 다섯 가지를 사용한다. 도구 완료를 웃는 표정에 연결하지 않는다. |
| 얼굴과 머리 | `mesh/rig.json`, `body-core.png`, `hairmask.png`, `eye0_*.png`, `eye1_*.png` (모두 `mesh/` 아래) | 눈꺼풀·흰자·홍채의 움직임을 분리했다. 머리카락 12묶음과 리본 3부분이 움직인다. 가운데 앞머리는 `fringeMiddle`이 담당한다. 별도 그림을 겹치면 고개를 돌릴 때 끝선이 둘로 보인다. 오른쪽 눈썹 쪽의 비스듬한 잔선은 원화와 얼굴 텍스처 양쪽에서 제거했다. |
| 팔·소매·도구 그림 | `mesh/body-*.png`, `mesh/motions.json`의 `bodyLayers` | 기본 소매에서 팔꿈치가 먼저 접히고 손목이 따라 올라온다. 책·펜·마우스를 쥔 손과 소매의 불투명 영역을 프레임별로 보존한다. 기본 렌더러는 `mesh/wave.png`, `mesh/read.png` 등의 전신 프레임을 사용한다. 인사·독서·봉투는 전신 프레임이 영상의 인물 전체이고, 레이어 시트는 영상에서 팔과 소매만 가져온다. |
| Windows 클릭 통과 | 알비서의 `electron/pet/host.mts`, `pet.html` | 로컬 확장판은 팩의 사각 히트박스 안에서도 합성된 펫 창의 투명도를 확인한다. 빈 곳은 뒤 창이 클릭을 받고, 얼굴은 대화창을 연다. README 하단의 `packages/ribbon-hit`는 이전 실험 구현이다. |

## 제작 소스와 앱 변경

V2 소스는 이 저장소의 [work/ribbon-outfit-pack/](work/ribbon-outfit-pack/)에 있다. 이 폴더를 기준으로 아래 경로를 읽는다. [제작 폴더의 빌드 절차](work/ribbon-outfit-pack/README.md)로 원화에서 설치용 ZIP을 만들 수 있다. 알비서 앱 소스와 Windows 앱 검증 도구는 원래 개발 작업공간에서 각각 `work/albiseo/`, `work/ribbon-motion-repair/`에 있다.

- 제작 원본의 `dist/altangee-ribbon-v2.mavatar`에는 잔선을 정리한 `source.png`와 `built/base.png`가 있다. 입이나 눈을 고칠 때는 먼저 어느 레이어가 선을 그리고 있는지 확인한다.
- 인사는 `tools/articulated_wave.py`, 책과 봉투는 `tools/prop_sleeves.py`, 책상·타건은 `tools/desk_motion.py`에서 생성한다. `tools/build-body-poses.py`가 프레임과 손 영역을 만들고, `albiseo/paint_parts.py`와 `albiseo/build.py`가 최종 ZIP을 조립한다.
- 인사·독서·봉투의 진입 프레임은 `characters/altangee-ribbon/gestures/authored/`의 그림이 생성기 결과를 대신한다. 이 그림은 `tools/ingest-generated-motion.py`가 생성 영상에서 만든다. 절차는 [생성 키트](work/ribbon-outfit-pack/generation-kit/README.md)에 있다.
- 앱의 로컬 브랜치는 `feature/layered-mesh-poses`다. `d01bd3afc`는 레이어·시선·발화, `be9ebf101`은 눈 경계와 중단된 도구 전환, `1c12f7a87`은 Windows 투명 영역 클릭을 다룬다. ZIP 배포와 앱 브랜치 병합은 별개다.

## 생성 영상으로 만든 동작

기본 자세에서 인사·독서·봉투로 넘어가는 프레임은 생성기가 서로 따로 그린 원화 사이를 계산으로 이어 만들었다. 원화끼리 주름 대응이 없어 두 그림이 반투명하게 겹쳐 보였다. 2026-12-02부터 이 세 동작은 Gemini로 만든 영상에서 프레임을 가져온다.

- 영상 한 편은 `generation-kit/start-16x9.png` 한 장과 프롬프트로 만든다. 끝 그림을 함께 넣은 요청은 생성되지 않았다.
- `tools/ingest-generated-motion.py`가 영상의 첫 프레임을 원화에 맞춰 크기·위치·색을 되돌리고, `--cels`로 지정한 프레임을 `gestures/authored/`에 저장한다. `authored/<셀>.png`는 팔과 소매만 가져온 레이어용 그림, `authored/full/<셀>.png`는 인물 전체(공개 앱의 전신 프레임용)다.
- 필기·책상·타건·클릭·스크롤·드래그는 생성기 결과 그대로다. 이 동작들은 진입 프레임의 겹침이 남아 있고, 동작 중에 머리가 멈춰 있다.
- 받기(`receive`)는 봉투의 그림을 함께 쓴다.

## 공개 앱에서 동작 중 몸이 멈추고 흐려지는 이유

공개 앱(알비서 0.10.x)은 동작 클립이 재생되는 동안 메시 캔버스를 숨기고 전신 프레임을 그린다(앱의 `apps/desktop/src/mesh-pet.ts`, `show()`). 호흡·머리카락·눈 깜박임은 메시에만 있어 함께 멈춘다. 영상에서 가져온 세 동작은 프레임 안에서 머리가 움직이므로 이 문제가 덜하다.

앱은 팩이 읽히는 PNG의 합계를 24×1024×1024픽셀, 한 장을 2048×2048, 클립을 36프레임으로 제한한다(`apps/desktop/electron/pet/mesh-pack.mts`). 화면 배율 2인 맥에서 앱이 그리는 캔버스는 대기 중 880px, 동작 중에는 프레임 한 칸 크기다. 예전 V2는 181프레임을 310px로 담아 2.84배로 늘어났다. 지금은 `albiseo/build.py`의 `FLAT` 표대로 79프레임을 512px로 담아 1.72배다. 공개 앱이 재생하지 않는 받기만 256px다. 팩 합계는 25,052,799픽셀로 한도까지 113,025픽셀 남는다. 프레임을 늘리려면 다른 동작에서 그만큼 줄여야 한다.

클릭 영역은 `pet.toml`의 사각형 하나다(앱의 `electron/pet/world.mts`, `hitboxOf`). 캐릭터 윤곽 밖도 눌린다. 투명한 곳을 통과시키는 판정은 로컬 확장판에만 있다.

## 맥에서 개발 빌드로 확인하기

알비서 개발 빌드는 화면을 `http://localhost:1420`에서 싣는다. 이 상태에서는 mesh-avatar 0.2.0이 `app://bundle/__pet/…` 그림의 픽셀을 읽다가 교차 출처로 막혀 "[pet] Mesh pack could not be rendered"가 나오고 펫이 정지 그림으로 보인다. 팩 문제가 아니다. 앱 저장소의 `apps/desktop`에서 `npm run build`로 `dist/`를 만든 뒤 `ALBISEO_DEV_URL=app://bundle`을 주고 띄우면 메시 펫이 그려진다. 앱은 펫을 고르는 시점에 팩을 한 번만 읽으므로, 팩 파일을 바꾼 뒤에는 펫을 다시 고르거나 앱을 재시작한다.

2026-12-02에 이 방법으로 확인한 것: 팩이 불려 오고(`mesh-ready`), 시작 직후 인사가 512×512 캔버스로 재생된 뒤 대기 메시(880×880)로 돌아온다. 독서·봉투·타건 등 도구 호출이 있어야 나오는 동작은 앱에서 재생해 보지 않았다.

## 재검증 순서

1. `python -m zipfile -t dist/altangee-ribbon-albiseo-v2.zip`으로 무결성을 확인한다. 압축을 풀고 폴더 이름, `pet.toml` ID, 앱 선택기의 표시 이름을 대조한다.
2. 기본 앱에서 인사·독서·타건·눈물을 재생한다. 이번 호환 검증 기준은 Windows의 `beta/develop` 커밋 `cae6670`이다. 인사와 타건은 여러 프레임이 보이는지, 독서는 책을 들어 올린 뒤 같은 자세로 안정되는지 확인한다.
3. 확장판에서는 기본 자세에서 인사로 넘어가는 첫 순간, 마우스에서 키보드로 손을 옮길 때, 작업 도중 다른 도구를 호출할 때를 실제 속도로 녹화한다. 손등으로 머리카락이 비치거나 소매가 갑자기 나타나는지 본다. 확대하면 인사 중 팔꿈치 안쪽 주름이 잠시 겹쳐 보일 수 있다.
4. 정면·극좌·눈 감기·고개 돌림·독서에서 오른쪽 눈썹과 가운데 앞머리 사이를 같은 배율로 비교한다. 클릭은 펫 뒤에 테스트 창을 놓고 투명한 곳과 얼굴을 각각 직접 눌러 확인한다.

아래는 예전 V2(커밋 `7652f3a`)의 Windows 검증 기록이다. 그때 공개 V2 이름으로 다시 설치한 검사에서 기본 앱은 인사 19종·독서 진입 15종·타건 15종의 서로 다른 프레임과 눈물을 표시했다. 기본 앱 콘솔에는 선택적 `sprites/sprites.json` 로드 경고가 남았다. 확장판에서는 대기·생각·독서 세 자세를 440×440으로 캡처했고 페이지 오류가 없었다.

로컬 작업공간 루트에서 아래 PowerShell 명령으로 재현할 수 있다. 각 테스트는 별도 앱 프로필을 사용한다. 클릭 검사는 테스트 창이 떠 있는 동안 실제 마우스 포인터를 움직인다.

```powershell
$qa = "work/ribbon-motion-repair"
$testRoot = Join-Path $qa ("public-v2-" + [guid]::NewGuid().ToString("N"))
Expand-Archive work/ribbon-v2-release/dist/altangee-ribbon-albiseo-v2.zip "$testRoot/input"
$pack = "$testRoot/input/altangee-ribbon-v2"
node "$qa/verify-beta-fallback.cjs" "$testRoot/beta" $pack
node "$qa/verify.cjs" $pack "$testRoot/face" --junction-only
node "$qa/verify.cjs" $pack "$testRoot/motion" --sequence-only
node "$qa/check-hit.cjs" $pack "$testRoot/click" --click-through
```
