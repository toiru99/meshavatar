# 리본 알탱이

알비서에서 대화할 때 쓸 수 있는 2D 메시 캐릭터입니다. 정면 상반신 원화에 양쪽 눈과 입의 윤곽, 얼굴과 머리카락의 변형 범위를 지정했습니다.

![알비서 펫 창에서 녹화한 리본 알탱이](preview/reactions.gif)

[포즈 검토 이미지](preview/pose-sheet.png) · [인사 동작과 손 원화](characters/altangee-ribbon/gestures/)

[Studio에서 열 파일](dist/altangee-ribbon.mavatar) · [편집용 원화와 리그](characters/altangee-ribbon) · [앱 동작 정의](dist/actions.json)

## Studio에서 열기

[Mesh Avatar Studio](https://github.com/shinshin86/mesh-avatar-studio)의 **Open project → Import .mavatar**에서 파일을 엽니다. 에디터에서 눈을 감기거나 입을 벌린 상태로 윤곽을 조정할 수 있습니다. 눈과 입은 원화에서 추출한 레이어와 메시를 사용합니다.

## 원화에서 다시 빌드하기

Node.js 25와 uv를 사용했습니다. 이 저장소의 루트에서 실행하세요.

```sh
git submodule update --init studio
(cd studio && npm ci)
mkdir -p studio/projects/altangee-ribbon
cp characters/altangee-ribbon/{avatar.json,source.png,rig.draft.json} studio/projects/altangee-ribbon/
(cd studio && uv run --with numpy --with pillow --with opencv-python-headless tools/build-layers.py projects/altangee-ribbon --rig rig.draft.json)
(cd studio && npm run validate-avatar -- projects/altangee-ribbon)
(cd studio && npm run pack-avatar -- projects/altangee-ribbon -o projects/altangee-ribbon/rebuilt.mavatar)
```

패커는 새 파일을 만듭니다. 반복 빌드할 때는 새 출력 이름을 사용하세요. 포즈를 검토하려면 Studio 폴더에서 다음을 실행합니다.

```sh
npx playwright install chromium --only-shell
npm run render-poses -- projects/altangee-ribbon
```

검토 이미지는 `studio/projects/altangee-ribbon/review/`에 생성됩니다. 편집 내용을 보존하려면 수정한 원화와 리그를 `characters/altangee-ribbon/`에 반영하고, 새로 검증한 패키지를 `dist/`에 복사합니다.

## 앱에서 재생하기

앱은 대화 상태가 바뀔 때 `actions.json`에서 같은 이름의 항목을 읽습니다. `setExpression`과 `setSpeaking`을 적용하고, `motion` 값이 있을 때 한 번 `play`를 호출합니다. 말하는 동안에는 `setVoiceLevel`로 입의 열림을 조절합니다. 마이크나 외부 동작 서버 없이도 재생할 수 있습니다.

| 상태 | 동작 |
| --- | --- |
| idle | 정면 대기, 눈 깜빡임 |
| listen | 입력을 열면 고개 기울이기 |
| think | 응답을 기다리는 동안 생각하는 동작 |
| reply | 답변이 흐르는 동안 미소와 입 움직임 |
| complete | 답변이 끝나면 가볍게 끄덕이기 |

제작 도구는 서브모듈로 버전을 고정했습니다. 도구와 예제 자산의 라이선스는 [Studio의 라이선스 안내](https://github.com/shinshin86/mesh-avatar-studio#license)를 따릅니다. 이 캐릭터에는 새로 제작한 원화를 사용했습니다.
