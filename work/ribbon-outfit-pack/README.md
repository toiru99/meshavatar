# 리본 알탱이 V2 제작 폴더

## 설치용 ZIP 다시 만들기

저장소를 클론한 뒤 아래 명령을 저장소 루트에서 실행한다. Python 3.12 환경과 Chromium headless shell을 사용한다. 빌더는 이 폴더의 Studio 런타임 소스와 눈물 모듈을 읽는다.

```sh
cd work/ribbon-outfit-pack
uv run --python 3.12 --with-requirements albiseo/requirements.txt python -m playwright install chromium --only-shell
uv run --python 3.12 --with-requirements albiseo/requirements.txt python albiseo/build.py
python -m zipfile -t ../../dist/altangee-ribbon-albiseo-v2.zip
```

빌더는 저장소 루트의 [V2 배포 ZIP](../../dist/altangee-ribbon-albiseo-v2.zip)을 다시 만든다. 다른 곳에 만들려면 `--output`을 준다. ZIP을 풀면 `altangee-ribbon-v2/pet.toml`이 보인다.

| 이어서 할 작업 | 시작 파일 |
| --- | --- |
| 최종 원화·눈·머리 편집 | [V2 Studio 파일](dist/altangee-ribbon-v2.mavatar). 안의 `source.png`와 `built/base.png`에는 오른쪽 눈 위 잔털 수정이 반영돼 있다. |
| 소매·손·도구 포즈 수정 | [그림 원본](characters/altangee-ribbon/gestures/)과 [프레임 생성기](tools/build-body-poses.py). 인사·책상·소품 동작은 같은 디렉터리의 모듈을 사용한다. |
| 인사·독서·봉투 동작 교체 | [생성 키트](generation-kit/README.md)의 그림으로 영상을 만들고 [변환 도구](tools/ingest-generated-motion.py)로 [영상에서 가져온 그림](characters/altangee-ribbon/gestures/authored/)을 갱신한다. |
| 공개 앱용 전신 프레임 구성 | [패키지 빌더](albiseo/build.py)의 `FLAT` 표. 동작별 프레임, 반복 시작점, 초당 장수, 크기를 정한다. |
| 앱 이벤트와 동작 연결 | [도구 매핑](albiseo/tools.json), [팩 설정](albiseo/pet.toml), [패키지 빌더](albiseo/build.py) |
| 제작 중간 상태 살펴보기 | [Studio 작업 프로젝트](studio/projects/chocolate/), [검토 이미지](preview/)와 이 폴더의 포즈별 시안 |
| 호환 범위와 변경 이력 확인 | [저장소 README](../../README.md), [Claude Code 인계 문서](../../CLAUDE.md) |

<details>
<summary>초기 모델 제작 당시의 작업 메모</summary>

알비서에서 대화할 때 쓸 수 있는 2D 메시 캐릭터입니다. 정면 상반신 원화에 양쪽 눈과 입의 윤곽, 얼굴과 머리카락의 변형 범위를 지정했습니다.

**[알비서용 리본 알탱이 ZIP 다운로드](https://raw.githubusercontent.com/toiru99/meshavatar/main/dist/altangee-ribbon-albiseo.zip)**

**[리본 알탱이 v2 ZIP 다운로드](https://raw.githubusercontent.com/toiru99/meshavatar/main/dist/altangee-ribbon-albiseo-v2.zip)** · 크림색 레이스 칼라와 카디건을 입은 별도 캐릭터입니다. ZIP 안의 `altangee-ribbon-v2` 폴더를 같은 펫 설치 위치에 넣고 앱을 다시 열면 **리본 알탱이 v2**를 선택할 수 있습니다. 두 팩은 함께 설치할 수 있습니다.

외부 메시 펫을 지원하는 알비서에서 사용할 수 있습니다.

1. ZIP 안의 `altangee-ribbon` 폴더를 Windows에서는 `%USERPROFILE%\.albiseo\pets\`, macOS에서는 `~/.albiseo/pets/`에 넣습니다. 압축을 푼 뒤 `pets/altangee-ribbon/pet.toml`이 보여야 합니다.
2. 알비서를 완전히 종료한 뒤 다시 열고, 캐릭터 설정에서 **리본 알탱이**를 선택합니다.

펫을 눌러 대화창을 열면 손을 흔듭니다. 웹 검색은 타이핑, URL 읽기는 스크롤, MCP 도구 호출은 책상 동작으로 이어집니다. 슬픈 표정에서는 눈물이 흐릅니다. [도구별 동작 매핑](albiseo/tools.json)

발화 클립을 지원하는 알비서에서는 답변 글자가 나오는 동안 입을 움직이고 구두점에서 잠시 쉽니다. 업데이트할 때는 기존 폴더에 새 ZIP을 덮어쓴 뒤 앱을 다시 열어 주세요.

몸동작 레이어를 지원하는 알비서에서는 책을 들거나 타이핑하는 중에도 눈·표정과 머리카락이 계속 움직입니다. 타건할 때는 키보드를 보고 화면으로 시선을 올립니다. 머리 리본의 세 끈은 매듭을 고정하고 길이에 따라 다르게 따라옵니다. 다섯 가지 모음을 지원하는 알비서에서 한글 답변은 해당 입 모양으로 움직입니다. 같은 ZIP에 이전 버전용 전신 동작도 들어 있습니다.

책을 읽으면 시선이 책장에 머물고, 기록할 때는 펜촉을 따라갑니다. 스크롤할 때는 마우스를 쥔 채 검지로 휠을 굴립니다. 파일 받기 반응을 지원하는 버전에서는 채팅에 첨부가 성공하면 양손으로 문서를 받아 내립니다. 작은 친구의 시선과 대기 점프는 팩의 `companionMotion`에서 설정합니다.

![알비서 펫 창에서 녹화한 리본 알탱이](preview/ribbon-and-altangee.webp)

[포즈 검토 이미지](preview/pose-sheet.png) · [몸동작과 알탱이 원화](characters/altangee-ribbon/gestures/)

[Studio에서 열 파일](dist/altangee-ribbon.mavatar) · [편집용 원화와 리그](characters/altangee-ribbon) · [기본 대화 동작 예시](dist/actions.json)

## 알비서 ZIP 업데이트

도구와 동작의 연결은 [tools.json](albiseo/tools.json), 이름·크기·클릭 영역은 [pet.toml](albiseo/pet.toml)에서 수정합니다. [팩 빌더](albiseo/build.py)는 이 저장소의 Studio 파일, 자세 원화, 눈물 애니메이션으로 설치용 ZIP을 만듭니다. 원화나 리그를 편집했다면 아래 Studio 빌드 절차로 `dist/altangee-ribbon.mavatar`를 먼저 갱신합니다.

```sh
git submodule update --init studio
uv run --python 3.12 --with-requirements albiseo/requirements.txt python -m playwright install chromium --only-shell
uv run --python 3.12 --with-requirements albiseo/requirements.txt python albiseo/build.py
```

v2 빌드는 `dist/altangee-ribbon-albiseo-v2.zip`을 생성합니다. 기존 리본 알탱이 ZIP은 별도 파일입니다.

## Studio에서 열기

[Mesh Avatar Studio](https://github.com/shinshin86/mesh-avatar-studio)의 **Open project → Import .mavatar**에서 파일을 엽니다. 에디터에서 눈을 감기거나 입을 벌린 상태로 윤곽을 조정할 수 있습니다. 눈과 입은 원화에서 추출한 레이어와 메시를 사용합니다.

## 원화에서 다시 빌드하기

Node.js 25와 uv를 사용했습니다. 이 저장소의 루트에서 실행하세요.

```sh
git submodule update --init studio
(cd studio && npm ci)
mkdir -p studio/projects/altangee-ribbon
cp characters/altangee-ribbon/{avatar.json,source.png,rig.draft.json} studio/projects/altangee-ribbon/
uv run --python 3.12 --with-requirements albiseo/requirements.txt python tools/build-ribbon-layers.py studio/projects/altangee-ribbon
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

## 실험용 렌더러에서 재생하기

알비서는 같은 화면에서 리본 캐릭터와 작은 알탱이를 그립니다. 알탱이를 누르면 가볍게 뛰고 리본 캐릭터가 그쪽을 바라봅니다. 파일 읽기에는 펼친 책, 쓰기에는 펜과 노트, 문서 내보내기에는 양손으로 건네는 봉투가 등장합니다. 클릭과 드래그, 스크롤, 타건은 한 책상에서 이어집니다. 인사할 때는 아래에서 팔을 올려 손목을 흔들고, 수줍을 때는 시선을 내립니다.

Studio 패키지에는 기본 초상화와 입 모양이 들어 있습니다. 앱에서 도구별 몸동작을 재생하려면 다음 명령으로 몸통 공통 부분과 자세 레이어를 생성합니다.

```sh
uv run --with numpy --with pillow --with opencv-python-headless python tools/build-body-poses.py studio/projects/altangee-ribbon/built/base.png studio/projects/altangee-ribbon/body
```

알비서의 mesh-avatar 0.9.0 렌더러는 `body-core.png`를 기본 텍스처로 사용하고, `overlays/overlays.json`의 자세 레이어를 `setOverlays`로 선택합니다. 처음에는 `neutral`을 선택합니다. 타건은 `packages/ribbon-desk`의 실시간 양팔 리그를 사용합니다. 알비서는 대기 상체 위에 어깨·팔꿈치·손목에 연결한 두 메시와 키보드를 그리고, 손이 도착하면 검지와 중지만 움직입니다. 빌드한 `desk-skin.png`를 이 패키지에 복사한 뒤 `npm pack`으로 앱에 동봉합니다. 인사와 다른 도구 동작에는 상체 자세 그림을 사용합니다. 예를 들어 `setOverlays(["lift12"])`는 팔을 올리는 중간 자세, `setOverlays(["deskIn08"])`는 마우스 동작에서 책상으로 손을 뻗는 중간 자세입니다. 답변 중에는 들어온 텍스트 조각으로 발화 타이밍을 정하며, 문장 부호와 답변 종료 시에는 입을 다뭅니다. 작은 알탱이의 아홉 방향 시선은 `tools/build-companion-gaze.py`가 `gestures/companion.webp`에서 생성합니다.

제작 도구는 서브모듈로 버전을 고정했습니다. 도구와 예제 자산의 라이선스는 [Studio의 라이선스 안내](https://github.com/shinshin86/mesh-avatar-studio#license)를 따릅니다. 이 캐릭터에는 새로 제작한 원화를 사용했습니다.

## 리본 캐릭터의 클릭 영역

`packages/ribbon-hit`는 리본 메시 캔버스와 작은 알탱이의 현재 그림을 128 × 128 투명도 마스크로 읽습니다. 마스크 좌표는 캐릭터 전체 사각형의 왼쪽 위가 (0, 0)이고 오른쪽 아래가 (1, 1)인 기본 방향을 따릅니다. 앱은 화면 좌표를 이 좌표로 바꾸며, 좌우 반전과 모니터 경계도 반영합니다. 알비서 로컬판은 이 패키지를 npm tarball로 동봉합니다.

</details>
