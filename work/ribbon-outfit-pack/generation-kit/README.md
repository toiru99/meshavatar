# 영상으로 동작 만들기

기본 자세에서 인사·독서·봉투로 넘어가는 프레임은 영상 생성물에서 가져온다. 따로 그린 원화 사이를 계산으로 이으면 옷 주름이 프레임 사이에 이어지지 않기 때문이다.

| 파일 | 쓰임 |
| --- | --- |
| `start-16x9.png` | 영상 생성에 넣는 첫 프레임. 16:9만 받는 도구용으로 초록 화면 가운데에 캐릭터를 놓았다. |
| `start.png` | 변환 도구가 영상의 위치·크기·색을 되돌릴 때 기준으로 삼는 그림. |
| `wave-end.png`, `read-end.png`, `present-end.png`, `write-end.png`, `desk-end.png` | 동작별 끝 자세. 프레임을 직접 지정하지 않을 때 변환 도구가 움직임 구간을 찾는 기준이다. |

이 그림들은 `tools/export-generation-kit.py <body> generation-kit`으로 다시 만든다. `<body>`는 `tools/build-body-poses.py`의 출력 폴더다.

## 영상 만들기

Gemini 앱의 "동영상 만들기"에 `start-16x9.png` 한 장과 프롬프트를 넣는다. 화면비는 16:9를 쓴다. 끝 그림을 함께 넣은 요청은 생성되지 않았다.

인사:

```text
Animate this image as the exact first frame. 2D anime cel animation of the same character. She smoothly raises her right hand (on the left side of the picture) from her side up beside her cheek with an open palm, waves it twice, then lowers the arm back down to the exact starting pose. The knit cardigan sleeve bends naturally at the elbow with continuous cloth folds. Only that arm moves. Her head, face, hair, ribbon and torso stay perfectly still, no blinking, no mouth movement. Locked static camera, no zoom, no pan. Keep the flat solid green background unchanged. Keep the line art, colors and character size identical to the image. No sound, no text.
```

독서:

```text
Animate this image as the exact first frame. 2D anime cel animation of the same character. She smoothly lifts an open hardcover book with both hands from below the frame up to chest height and starts reading it. The book has a reddish-brown cover with thin gold corner ornaments and a small gold plant emblem. Her knit cardigan sleeves bend naturally at the elbows with continuous cloth folds. After the book is raised she keeps holding it in the same pose until the end of the video, looking down at the pages, with only gentle natural breathing and blinking. Locked static camera, no zoom, no pan. Keep the flat solid green background unchanged. Keep the line art, colors and character size identical to the image. No sound, no text.
```

봉투는 독서 프롬프트의 책 설명을 `a sealed cream-colored envelope with a round orange wax seal`로 바꾸고 `presents it toward the viewer`로 끝낸다.

## 팩에 넣기

`work/ribbon-outfit-pack/`에서 실행한다. 영상은 mp4, GIF, 프레임 폴더 가운데 어느 것이든 된다.

```sh
uv run --with numpy --with pillow --with opencv-python-headless python tools/ingest-generated-motion.py wave <영상> <body> --preview wave-check.png \
  --cels lift02=19,lift03=21,lift04=24,lift05=26,lift06=28,lift07=31,lift08=33,lift10=38,lift12=43,lift14=48,lift16=53,lift18=57,lift20=62,lift22=67,wave0=60,wave1=64,wave3=70,wave4=73
uv run --python 3.12 --with-requirements albiseo/requirements.txt python albiseo/build.py
```

`--cels`는 셀 이름과 영상 프레임 번호를 짝짓는다. 위 값은 지금 팩에 들어 있는 인사의 것이다. 독서와 봉투는 `readIn01=16`부터 2프레임 간격으로 `readIn14=42`, 유지 자세 `read=46`(봉투는 `present0=46,present1=47,present2=48`)을 썼다. `--cels`를 빼면 도구가 끝 자세 그림과 비교해 움직임 구간을 찾고 고르게 뽑는다. `--preview`로 나온 그림에서 주름이 이어지는지 확인한 뒤 빌드한다.

변환 도구는 두 가지를 `characters/altangee-ribbon/gestures/authored/`에 저장한다.

- `<셀>.png`: 팔과 소매만 영상에서 가져온 그림. 실험용 렌더러의 레이어 시트에 쓴다. 머리는 살아 있는 메시가 그린다.
- `full/<셀>.png`: 영상의 인물 전체. 공개 앱의 전신 프레임에 쓴다. 공개 앱은 동작 중에 메시를 숨기므로, 영상 속 머리와 머리카락의 움직임을 그대로 살린다.

빌더는 이 폴더에 있는 셀을 생성기 결과 대신 쓴다. 어떤 셀이 전신 프레임에 들어가는지는 `albiseo/build.py`의 `FLAT` 표가 정한다.

## 알아 둘 점

- 인사 영상에서 머리는 좌우로 최대 9픽셀(1254px 기준) 움직이고 가슴은 1픽셀 안에 머문다. 그래서 인사의 레이어용 그림은 가슴을 기준으로 위치를 맞춘다(`tools/generated_motion.py`의 `STEADY`). 다른 동작은 머리를 기준으로 맞춘다. 전신 프레임은 머리 움직임을 지우지 않도록 위치를 맞추지 않는다.
- 인사를 내리는 구간은 올리는 구간을 거꾸로 쓴다. 영상 속 내리는 동작은 팔이 화면 밖으로 크게 돌아 나가서 쓰지 않았다.
- 영상의 소품과 소매 무늬는 원화와 조금 다르다. 소매에 꽈배기 무늬가 생기고, 독서에서는 시선이 정면을 향한다.
- 레이어 시트에서는 영상에서 가져온 그림의 손 영역 정보가 없어 손이 앞머리 위로 그려진다.
- 필기와 책상은 책상이 화면 아래에서 올라와야 해서 아직 영상으로 만들지 않았다.
