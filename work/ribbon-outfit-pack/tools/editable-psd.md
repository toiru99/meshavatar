# 리본 원화 PSD 재생성

`build-editable-psd.py`는 1254×1254 원화와 같은 판의 Studio 파일에서 편집용 PSD를 만든다. 준비된 Python 환경에는 `psd-tools[composite]`, Pillow, NumPy, OpenCV가 필요하다.

```sh
python tools/build-editable-psd.py characters/altangee-ribbon/source.png dist/altangee-ribbon.mavatar ribbon-chocolate-master.psd --foregrounds studio/projects/chocolate/body-motions/overlays
```

- PSD는 정면 기본 자세로 열린다. 눈동자·흰자·위아래 속눈썹·눈썹, 얼굴과 목, 앞머리와 양옆 컬, 리본과 두 꼬리, 칼라와 몸판, 가디건 소매를 따로 편집할 수 있다. 가동 부위 뒤에는 작은 움직임에서 드러날 부분을 다시 채웠다.
- `Expression alternatives`에서 발화용 입이나 감정별 눈을 하나씩 켠다. `Gestures`에서는 사용할 작업 그룹 하나를 켠다. 각 그룹은 손·소품·옷을 원화 좌표에 겹쳐 놓았다. 작업 그룹을 만들 때는 현재 의상에서 빌드한 `overlays/`가 필요하다. 이 인자를 생략하면 기본 자세와 표정만 저장한다.
- `psd-parts.json`은 원화 위에서 그린 의상과 머리의 외곽선이다. 눈과 표정의 위치는 Studio 파일과 `gestures/sprites/sprites.json`, 동작별 가림 순서는 작업 원화를 따른다. 캐릭터의 실루엣이나 손 위치가 바뀌면 해당 윤곽도 다시 맞춘다.
- 마지막에 저장된 PSD를 다시 열고 기본 자세를 합성해 원화와 RGB·알파 차이를 확인한다. `--preview neutral.png`를 추가하면 그 합성 결과도 받을 수 있다.
- 머리카락 또는 머리 리본의 경계를 편집했으면 SciPy를 설치한 제작 환경에서 `python tools/build-hair-material-mask.py ribbon-chocolate-master.psd characters/altangee-ribbon/hair-material-mask.png`를 실행한다. 이어서 `python tools/build-ribbon-layers.py studio/projects/chocolate`를 실행하면 해당 경계가 스프링 가중치에 반영된다.
