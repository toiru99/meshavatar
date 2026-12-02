# 리본 알탱이

알비서에서 대화하거나 도구를 쓸 때 함께 움직이는 데스크톱 캐릭터입니다.

| 다운로드 | 특징 |
| --- | --- |
| [리본 알탱이 V2 ZIP](https://raw.githubusercontent.com/toiru99/meshavatar/main/dist/altangee-ribbon-albiseo-v2.zip) | 초콜릿색 의상. 인사·독서·봉투는 팔과 함께 머리와 머리카락이 움직이는 동작, 책상에서 이어지는 타건·클릭·필기, 눈 위 잔선을 정리한 앞머리 |
| [리본 알탱이 V1 ZIP](https://raw.githubusercontent.com/toiru99/meshavatar/main/dist/altangee-ribbon-albiseo.zip) | 크림색 의상과 노란 리본을 착용한 초기 모델 |

## 필요한 알비서 버전

**알비서 v0.10.0 이상**에서 움직입니다. 메시 펫 팩은 v0.10.0부터 지원합니다. 그보다 낮은 버전에서도 캐릭터를 고를 수는 있지만, `pet.toml`에 넣어 둔 대체 그림 `portrait.png` 한 장만 보입니다. 인사, 작업 동작, 표정 변화는 나오지 않습니다.

캐릭터가 정지 그림으로만 보이면 알비서 버전과 `pets/<캐릭터 폴더>/mesh/` 폴더가 있는지 먼저 확인하세요. `mesh/` 안의 파일 하나라도 앱의 검사를 통과하지 못하면 앱은 팩 전체를 대체 그림으로 표시합니다.

## 설치

1. 알비서를 종료하고 ZIP을 풉니다. Windows는 `%USERPROFILE%\.albiseo\pets\`, macOS는 `~/.albiseo/pets/`에 ZIP 속 캐릭터 폴더를 넣습니다.
2. V2를 설치하면 `pets/altangee-ribbon-v2/pet.toml`이 보여야 합니다. 이전에 같은 폴더를 설치했다면 기존 폴더를 `pets` 밖에 잠시 보관하고 새 폴더를 넣으세요. V1은 `altangee-ribbon` 폴더를 사용하므로 함께 설치할 수 있습니다.
3. 알비서를 다시 열고 캐릭터 설정에서 **리본 알탱이 V2**를 선택합니다.

## V2에서 보이는 동작

아래는 공개된 알비서(v0.10.0 이상)에서 보이는 동작입니다.

- **작업 동작**: 대화창을 열면 손을 흔듭니다. 웹 검색에서는 타건하고, URL을 읽을 때는 스크롤하고, 파일을 읽을 때는 책을 들어 올립니다. 파일 쓰기에는 펜과 노트, 문서 내보내기에는 봉투를 사용합니다. 브라우저 조작은 클릭·타건·스크롤·드래그로 나뉘고, 셸 실행이나 MCP 도구 호출 같은 일반 작업은 책상 자세입니다. 각 동작은 전신 애니메이션으로 재생됩니다. 인사·독서·봉투는 영상에서 만든 프레임이라 팔과 함께 머리와 머리카락도 움직입니다.
- **표정**: 답변하는 모델이 대화 분위기에 맞춰 기쁨·수줍음·슬픔·놀람·짜증·차분함 중 하나를 고르면 얼굴 표정이 바뀝니다. 인사나 작별에서는 손을 흔듭니다. 슬픔에는 눈물이 함께 맺힙니다.
- **말하기**: 답변 글자가 들어오는 동안 입이 움직이고, 문장 부호나 답변이 끝나면 다뭅니다.
- **작은 알탱이**: 누르면 가볍게 뛰고, 리본 캐릭터가 그쪽을 바라봅니다.

표정에는 조건이 있습니다.

- 펫이 화면에 보이고 메시 팩이 정상으로 불러와졌을 때, 펫과 연결된 메인 대화에서만 모델이 표정을 고릅니다. 다른 대화에서는 표정이 바뀌지 않습니다.
- 표정은 한 턴에 한 번까지 고르고, 고를지는 모델이 판단합니다. 감정이 드러나지 않는 단순한 작업 요청에서는 고르지 않을 수 있습니다.
- 작업 동작 그림이 나오는 동안에는 얼굴 표정 대신 그 그림이 보이고, 눈물 같은 효과만 위에 겹칩니다.

작업 동작은 대기 중보다 덜 선명합니다. 공개 앱은 동작 중에 미리 만든 전신 그림을 펫 크기로 늘려서 보여 주고, 팩 하나가 담을 수 있는 그림의 양을 제한합니다. V2는 그 한도 안에서 동작마다 장수를 4~16장으로 줄이고 한 장을 512픽셀로 키웠습니다. 재생 속도는 초당 8~16장입니다.

알비서에 아직 병합되지 않은 실험용 렌더러는 이보다 동작이 많습니다. 도구를 바꿀 때 손이 중간 자세에서 자연스럽게 돌아오고, 작업 중에도 눈과 입이 움직입니다. Windows에서 캐릭터 주변의 빈 곳을 누르면 뒤 창으로 클릭이 전달되는 기능도 이 렌더러에서만 검증했습니다. 자세한 내용은 아래 [실험용 렌더러에서 재생하기](#실험용-렌더러에서-재생하기)에 있습니다.

팩 내부 파일, 도구 매핑, 앱 쪽 변경과 검증 방법은 [개발 인계 문서](CLAUDE.md)에 정리했습니다.

## V2 제작 원본

[전체 제작 폴더](work/ribbon-outfit-pack/) · [Studio에서 열 V2 편집 파일](work/ribbon-outfit-pack/dist/altangee-ribbon-v2.mavatar) · [ZIP 빌드 방법](work/ribbon-outfit-pack/README.md) · [영상으로 동작을 만드는 방법](work/ribbon-outfit-pack/generation-kit/README.md)

제작 폴더에서 빌더를 실행하면 위 다운로드 링크의 `dist/altangee-ribbon-albiseo-v2.zip`이 다시 만들어집니다.

## V1 미리보기와 제작 자료

![알비서 펫 창에서 녹화한 리본 알탱이](preview/ribbon-and-altangee.webp)

[포즈 검토 이미지](preview/pose-sheet.png) · [몸동작과 알탱이 원화](characters/altangee-ribbon/gestures/)

[Studio에서 열 파일](dist/altangee-ribbon.mavatar) · [편집용 원화와 리그](characters/altangee-ribbon) · [기본 대화 동작 예시](dist/actions.json)

### 알비서 ZIP 업데이트

> 이 절과 아래 Studio 절차는 **V1(`altangee-ribbon`) 기준**입니다. V2는 위 [V2 제작 원본](#v2-제작-원본)의 폴더에서 빌드합니다. 파일 위치는 [개발 인계 문서](CLAUDE.md)에 있습니다.

도구와 동작의 연결은 [tools.json](albiseo/tools.json), 이름·크기·클릭 영역은 [pet.toml](albiseo/pet.toml)에서 수정합니다. [팩 빌더](albiseo/build.py)는 이 저장소의 Studio 파일, 자세 원화, 눈물 애니메이션으로 설치용 ZIP을 만듭니다. 원화나 리그를 편집했다면 아래 Studio 빌드 절차로 `dist/altangee-ribbon.mavatar`를 먼저 갱신합니다.

```sh
git submodule update --init studio
uv run --python 3.12 --with-requirements albiseo/requirements.txt python -m playwright install chromium --only-shell
uv run --python 3.12 --with-requirements albiseo/requirements.txt python albiseo/build.py
```

생성된 `dist/altangee-ribbon-albiseo.zip`과 수정한 소스를 함께 커밋합니다. `main`에 반영하면 위 다운로드 링크에서 새 ZIP을 받을 수 있습니다.

### Studio에서 열기

[Mesh Avatar Studio](https://github.com/shinshin86/mesh-avatar-studio)의 **Open project → Import .mavatar**에서 파일을 엽니다. 에디터에서 눈을 감기거나 입을 벌린 상태로 윤곽을 조정할 수 있습니다. 눈과 입은 원화에서 추출한 레이어와 메시를 사용합니다.

### 원화에서 다시 빌드하기

Node.js 25와 uv를 사용했습니다. 이 저장소의 루트에서 실행하세요.

```sh
git submodule update --init studio
(cd studio && npm ci)
mkdir -p studio/projects/altangee-ribbon
cp characters/altangee-ribbon/{avatar.json,source.png,rig.draft.json} studio/projects/altangee-ribbon/
(cd studio && uv run --with numpy --with pillow --with opencv-python-headless tools/build-layers.py projects/altangee-ribbon --rig rig.draft.json)
cp -R characters/altangee-ribbon/gestures/sprites studio/projects/altangee-ribbon/built/
(cd studio && npm run validate-avatar -- projects/altangee-ribbon)
(cd studio && npm run pack-avatar -- projects/altangee-ribbon -o projects/altangee-ribbon/rebuilt.mavatar)
```

패커는 새 파일을 만듭니다. 반복 빌드할 때는 새 출력 이름을 사용하세요. 포즈를 검토하려면 Studio 폴더에서 다음을 실행합니다.

```sh
npx playwright install chromium --only-shell
npm run render-poses -- projects/altangee-ribbon
```

검토 이미지는 `studio/projects/altangee-ribbon/review/`에 생성됩니다. 편집 내용을 보존하려면 수정한 원화와 리그를 `characters/altangee-ribbon/`에 반영하고, 새로 검증한 패키지를 `dist/`에 복사합니다.

### 실험용 렌더러에서 재생하기

> 이 절은 알비서에 **아직 병합되지 않은 실험 브랜치** 기준입니다. 공개된 알비서 v0.10.x는 `mesh-avatar` 0.2.0을 사용합니다. 아래의 `body-core.png` 기본 텍스처, `setOverlays` 자세 레이어, `packages/ribbon-desk` 양팔 리그는 공개 앱에서 쓰지 않습니다. 공개 앱에서 보이는 동작은 위 [V2에서 보이는 동작](#v2에서-보이는-동작)을 참고하세요.

실험 브랜치의 알비서는 같은 화면에서 리본 캐릭터와 작은 알탱이를 그립니다. 알탱이를 누르면 가볍게 뛰고 리본 캐릭터가 그쪽을 바라봅니다. 파일 읽기에는 펼친 책, 쓰기에는 펜과 노트, 문서 내보내기에는 양손으로 건네는 봉투가 등장합니다. 클릭과 드래그, 스크롤, 타건은 한 책상에서 이어집니다. 인사할 때는 아래에서 팔을 올려 손목을 흔들고, 수줍을 때는 시선을 내립니다.

Studio 패키지에는 기본 초상화와 입 모양이 들어 있습니다. 앱에서 도구별 몸동작을 재생하려면 다음 명령으로 몸통 공통 부분과 자세 레이어를 생성합니다.

```sh
uv run --with numpy --with pillow --with opencv-python-headless python tools/build-body-poses.py studio/projects/altangee-ribbon/built/base.png studio/projects/altangee-ribbon/body
```

실험 브랜치의 mesh-avatar 0.9.0 렌더러는 `body-core.png`를 기본 텍스처로 사용하고, `overlays/overlays.json`의 자세 레이어를 `setOverlays`로 선택합니다. 처음에는 `neutral`을 선택합니다. 타건은 `packages/ribbon-desk`의 실시간 양팔 리그를 사용합니다. 알비서는 대기 상체 위에 어깨·팔꿈치·손목에 연결한 두 메시와 키보드를 그리고, 손이 도착하면 검지와 중지만 움직입니다. 빌드한 `desk-skin.png`를 이 패키지에 복사한 뒤 `npm pack`으로 앱에 동봉합니다. 인사와 다른 도구 동작에는 상체 자세 그림을 사용합니다. 예를 들어 `setOverlays(["lift12"])`는 팔을 올리는 중간 자세, `setOverlays(["deskIn08"])`는 마우스 동작에서 책상으로 손을 뻗는 중간 자세입니다. 답변 중에는 들어온 텍스트 조각으로 발화 타이밍을 정하며, 문장 부호와 답변 종료 시에는 입을 다뭅니다. 작은 알탱이의 아홉 방향 시선은 `tools/build-companion-gaze.py`가 `gestures/companion.webp`에서 생성합니다.

제작 도구는 서브모듈로 버전을 고정했습니다. 도구와 예제 자산의 라이선스는 [Studio의 라이선스 안내](https://github.com/shinshin86/mesh-avatar-studio#license)를 따릅니다. 이 캐릭터에는 새로 제작한 원화를 사용했습니다.

### 리본 캐릭터의 클릭 영역

`packages/ribbon-hit`는 리본 메시 캔버스와 작은 알탱이의 현재 그림을 128 × 128 투명도 마스크로 읽습니다. 마스크 좌표는 캐릭터 전체 사각형의 왼쪽 위가 (0, 0)이고 오른쪽 아래가 (1, 1)인 기본 방향을 따릅니다. 앱은 화면 좌표를 이 좌표로 바꾸며, 좌우 반전과 모니터 경계도 반영합니다. V1 실험 구현은 이 패키지를 npm tarball로 동봉했습니다. 현재 V2의 Windows 클릭 처리는 위 개발 인계 문서에 설명되어 있습니다.
