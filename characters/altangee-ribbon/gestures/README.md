# 리본 캐릭터와 알탱이

`poses/`에는 인사, 독서, 필기, 컴퓨터 작업 자세의 상반신 원화가 들어 있습니다. 각 그림은 1254 × 1254 리그 좌표에 맞췄습니다. 팔꿈치, 소매, 손, 들고 있는 물건이 같은 그림 안에서 이어집니다. 인사와 필기 프레임은 완성된 그림을 손목이나 펜 주변에서 부드럽게 변형해 만듭니다.

`companion.webp`는 리본 캐릭터 곁에 놓는 작은 알탱이입니다. `sprites/`에는 표정과 별도로 재생하는 발화용 입 모양이, `speech-mouths.png`에는 입 모양의 제작 원화가 있습니다. 루트 README에 Studio 패키지와 앱용 자세 레이어를 다시 만드는 명령이 있습니다.

이전 버전의 손짓 원화는 `wave-hand.png`와 `wave-hand.webp`에 보관했습니다.

인사의 손가락 사이와 얼굴 옆은 공통 머리 원화가 보입니다. 올린 손바닥의 윤곽을 분리해 손목 아래는 고정합니다. 셔츠와 팔의 자세가 바뀔 때도 정수리와 귀 옆의 원래 색을 유지합니다.

Mesh Avatar Studio는 패키지 제작·검증과 메시 재생에 사용합니다. Keshin2D의 동일 축척 비교법은 대기·동작의 얼굴을 비교할 때 사용하고, 부품별 녹색 배경 검사는 원본 스크립트로 실행합니다. 파츠 검사 도구는 Keshin2D의 `028bd9a` 리비전에서 확인했습니다. 알비서는 검사 결과 PNG와 임시 검사용 목록을 실행 시점에 읽지 않습니다.

```sh
uv run --with numpy --with pillow python tools/audit-parts.py /path/to/Keshin2D/partsgen/tools/parts_audit.py studio/projects/altangee-ribbon/built studio/projects/altangee-ribbon/body studio/projects/altangee-ribbon/parts-review
```

[파츠 검사 원본](https://github.com/rotejin/Keshin2D/blob/028bd9a/partsgen/tools/parts_audit.py) · [원화 비교 기준](https://github.com/rotejin/Keshin2D/blob/028bd9a/partsgen/KNOWHOW.md)
