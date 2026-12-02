// Artist coordinates, in a 350-unit square. The third joint lies below the
// source crop in the hanging pose. Positive y points towards the desk.
const arms = [
  {
    shoulder: [90, 266],
    elbow: [
      [86, 324],
      [26, 319],
    ],
    wrist: [
      [92, 365],
      [54, 316],
    ],
  },
  {
    shoulder: [258, 266],
    elbow: [
      [265, 324],
      [294, 319],
    ],
    wrist: [
      [253, 365],
      [243, 315],
    ],
  },
];
const mix = (a, b, t) => a + (b - a) * t;
const ramp = (a, b, x) => {
  const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

function segment(root, start, end, phase) {
  const a = Math.atan2(start[1], start[0]),
    b = Math.atan2(end[1], end[0]);
  const angle = a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * phase;
  // Length in the portrait plane shortens as the forearm turns toward us.
  const length = mix(Math.hypot(...start), Math.hypot(...end), phase);
  return [
    root[0] + length * Math.cos(angle),
    root[1] + length * Math.sin(angle),
  ];
}
const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];

export function armPose(side, reach) {
  const { shoulder, elbow, wrist } = arms[side];
  const opening = ramp(0, 0.85, reach),
    folding = ramp(0.055, 0.8, reach);
  const e = segment(
    shoulder,
    sub(elbow[0], shoulder),
    sub(elbow[1], shoulder),
    opening
  );
  const w = segment(
    e,
    sub(wrist[0], elbow[0]),
    sub(wrist[1], elbow[1]),
    folding
  );
  w[1] -= 7 * ramp(0.38, 0.72, reach) * (1 - ramp(0.72, 1, reach));
  return { shoulder, elbow: e, wrist: w };
}

// The rectangle of each contact sleeve unfolds into a hanging sleeve. Rows
// are registered at the shoulder, elbow, cuff and fingertips. Skin weights
// remain fixed for the life of the mesh, including during an interruption.
const rows = [246, 259, 274, 289, 304, 318, 334, 351];
const contours = [
  [
    [79, 104, 80, 105],
    [69, 109, 81, 108],
    [52, 109, 82, 113],
    [34, 105, 79, 110],
    [19, 98, 77, 103],
    [9, 94, 74, 108],
    [10, 90, 73, 118],
    [10, 90, 72, 120],
  ],
  [
    [269, 240, 270, 239],
    [276, 239, 270, 239],
    [288, 237, 271, 238],
    [302, 237, 273, 241],
    [312, 217, 275, 247],
    [315, 193, 276, 242],
    [314, 181, 278, 232],
    [314, 181, 279, 229],
  ],
];

export function bindArm(side, x, y) {
  const guides = contours[side];
  let row = 0;
  while (row < rows.length - 2 && rows[row + 1] < y) row++;
  const f = Math.max(
    0,
    Math.min(1, (y - rows[row]) / (rows[row + 1] - rows[row]))
  );
  const [outside, inside, restOutside, restInside] = guides[row].map((v, i) =>
    mix(v, guides[row + 1][i], f)
  );
  const u = (x - outside) / (inside - outside);
  const wx = side === 0 ? ramp(0.1, 0.55, u) : ramp(0.12, 0.58, u);
  const upper = ramp(260, 316, y);
  const wrist = upper * wx * ramp(282, 312, y);
  const elbow = upper - wrist;
  const rx = mix(restOutside, restInside, u);
  const ry = y + (side === 0 ? 49 : 50) * wrist + 5 * elbow;
  return [rx, ry, x, y, elbow, wrist];
}

export function correction(side, reach) {
  const { elbow, wrist } = arms[side];
  const pose = armPose(side, reach);
  const delta = (p, pair) =>
    p.map((v, i) => v - mix(pair[0][i], pair[1][i], reach));
  return [...delta(pose.elbow, elbow), ...delta(pose.wrist, wrist)];
}
