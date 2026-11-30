# 리본 캐릭터와 알탱이

`poses/`에는 인사, 독서, 필기, 편지 건네기, 컴퓨터 작업 자세의 상반신 원화가 들어 있습니다. 각 그림은 1254 × 1254 리그 좌표에 맞췄습니다. 팔꿈치, 소매, 손, 들고 있는 물건이 같은 그림 안에서 이어집니다. 인사와 필기 프레임은 완성된 그림을 손목이나 펜 주변에서 부드럽게 변형해 만듭니다.

`companion.webp`는 리본 캐릭터 곁에 놓는 작은 알탱이입니다. `sprites/`에는 표정과 별도로 재생하는 발화용 입 모양이, `speech-mouths.png`에는 입 모양의 제작 원화가 있습니다. 루트 README에 Studio 패키지와 앱용 자세 레이어를 다시 만드는 명령이 있습니다.

이전 버전의 손짓 원화는 `wave-hand.png`와 `wave-hand.webp`에 보관했습니다.

인사의 손가락 사이와 얼굴 옆은 공통 머리 원화가 보입니다. 얼굴 옆에서 손을 흔드는 동안에는 손목 아래의 소매가 자리를 유지합니다. 셔츠와 팔의 자세가 바뀔 때도 정수리와 귀 옆의 원래 색을 유지합니다.

Mesh Avatar Studio는 패키지 제작·검증과 메시 재생에 사용합니다. Keshin2D의 동일 축척 비교법은 대기·동작의 얼굴을 비교할 때 사용하고, 부품별 녹색 배경 검사는 원본 스크립트로 실행합니다. 파츠 검사 도구는 Keshin2D의 `028bd9a` 리비전에서 확인했습니다. 알비서는 검사 결과 PNG와 임시 검사용 목록을 실행 시점에 읽지 않습니다.

```sh
uv run --with numpy --with pillow python tools/audit-parts.py /path/to/Keshin2D/partsgen/tools/parts_audit.py studio/projects/altangee-ribbon/built studio/projects/altangee-ribbon/body studio/projects/altangee-ribbon/parts-review
```

[파츠 검사 원본](https://github.com/rotejin/Keshin2D/blob/028bd9a/partsgen/tools/parts_audit.py) · [원화 비교 기준](https://github.com/rotejin/Keshin2D/blob/028bd9a/partsgen/KNOWHOW.md)

도구 자세를 만들 때 목깃, 리본, 그대로 놓인 쪽 소매는 대기 원화를 공유합니다. 움직이는 소매는 원래 외곽 알파를 보존한 채 어두운 선의 폭을 줄이고 손가락과 소품의 맞닿는 선은 따로 보호합니다. 책상 그림에는 하나의 고정된 원근 키 배열을 합성합니다. 손가락이 키를 가리는 순서를 유지하고 변형은 키 뒤쪽 경계 위에서 끝납니다. 알비서에서는 책상 자세의 몸통 흔들림을 고정합니다.


인사는 `neutral` 위에 `lift01`부터 `lift22`까지 차례로 얹어 팔을 올립니다. 손과 소매가 몸 한쪽을 따라 올라오며, 손바닥은 올라오는 동안 천천히 정면을 향합니다. 얼굴 옆에서는 같은 바탕에 `wave0`부터 `wave4`로 손목을 흔듭니다. 내려올 때는 올리기 프레임을 역순으로 사용합니다. 알비서는 도중에 다른 동작을 요청해도 현재 높이에서 팔을 내립니다.

독서·필기·편지·책상은 각각 열 장의 진입 그림을 사용합니다. 예를 들어 독서 중간에는  `["neutral", "readIn05"]`를, 양손에 책을 든 뒤에는 `["read"]`를 선택합니다. 도구가 바뀌면 현재 높이에서 먼저 내려놓습니다. 같은 책상 위의 클릭·스크롤·끌기·타건 사이에는 책상을 유지합니다. 편지를 내밀 때는 `present0–2`, 마우스를 쥐고 옮길 때는 `drag1–3`을 사용합니다.
