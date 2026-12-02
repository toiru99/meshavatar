"""Shared facts for motions whose in-betweens come from generated footage."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTHORED = ROOT / "characters/altangee-ribbon/gestures/authored"
KEY = (0, 177, 64)  # Flat backdrop behind the kit stills. No paint on the character is near it.
EYES = (435, 405, 825, 560)  # Studio keeps the eyes off the body texture.
# Entry cels in playing order, and the finished drawing each entry lands on.
MOTIONS = {
    "wave": ([f"lift{i:02d}" for i in range(1, 22)], "lift22"),
    "read": ([f"readIn{i:02d}" for i in range(1, 14)], "read"),
    "present": ([f"presentIn{i:02d}" for i in range(1, 14)], "present0"),
    "write": ([f"writeIn{i:02d}" for i in range(1, 14)], "write1"),
    "desk": ([f"deskIn{i:02d}" for i in range(1, 21)], "type1"),
}

# Generated footage may repaint only the upper body below the shoulders, and for
# the greeting also the space beside the cheek that the raised hand passes.
UPPER_BODY = [(0, 1240), (100, 1080), (212, 902), (285, 807), (338, 744), (432, 740), (507, 769),
              (755, 769), (831, 741), (920, 767), (1047, 933), (1162, 1097), (1253, 1240),
              (1253, 1253), (0, 1253)]
ZONES = {"wave": [[(0, 380), (400, 380), (400, 540), (600, 600), (600, 1253), (0, 1253)]]}
# Paint that stays put in the footage, as (left, top, right, bottom). Each frame
# is slid until it sits on the portrait there. The head suits two-handed
# pickups. In a greeting the generator sways the head, so the chest is used.
HEAD = (300, 110, 960, 700)
STEADY = {"wave": (480, 800, 800, 1250)}
