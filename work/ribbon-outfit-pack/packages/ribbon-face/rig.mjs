import { createRig as createStudioRig } from "../../studio/packages/runtime/src/engine/rig.js";

function fade(a, b, value) {
  const v = Math.min(1, Math.max(0, (value - a) / (b - a)));
  return v * v * (3 - 2 * v);
}

export function createRig(rig) {
  const studio = createStudioRig(rig);
  return {
    ...studio,
    baseWeights(x, y, hair) {
      const w = studio.baseWeights(x, y, hair);
      // Replace the single forehead weight with one pivot per brow. Anchor the
      // ends where the fringe crosses the ink, so the hair keeps its outline.
      w.brow = 0;
      const left = x < 638;
      if (y > 370 && y < 437) {
        const cx = left ? 525 : 726,
          width = left ? 25 : 28;
        const u = (x - cx) / width;
        const inner = left ? u : -u;
        const line = (left ? 404 : 401) - 6 * inner + 2 * inner * inner;
        const mask =
          (1 - fade(0.64, 1.05, Math.abs(u))) *
          (1 - fade(7, 20, Math.abs(y - line)));
        if (mask > 0) w.ribbonBrow = { left, inner, mask };
      } else if (y > 447 && y < 565) {
        const u = (x - (left ? 533 : 742)) / 52,
          v = (y - 508) / 34;
        const mask = 1 - fade(0.85, 1.35, Math.hypot(u, v));
        if (mask > 0) w.ribbonEye = { inner: left ? u : -u, mask };
      } else if (y > 595 && y < 638) {
        const u = (x - 638) / 21;
        const mask =
          (1 - fade(0.89, 1.4, Math.abs(u))) *
          (1 - fade(8, 20, Math.abs(y - 615)));
        if (mask > 0) w.ribbonMouth = { u, mask };
      }
      return w;
    },
    deformBase(x, y, w, p, physics, out) {
      if (w.ribbonBrow) {
        const { mask, inner, left } = w.ribbonBrow;
        const asymmetry = (left ? 1 : -1) * (p.browBias ?? 0);
        y +=
          mask *
          (-9 * (p.browY + asymmetry) +
            9 * inner * p.browAngle -
            3 * (1 - inner * inner) * (p.browArch ?? 0));
      }
      if (w.ribbonEye) {
        const { inner, mask } = w.ribbonEye;
        const v = (y - 508) / 34; // Use the moving lid height even during a blink.
        y += mask * (8 * inner * (p.eyeTilt ?? 0) + 5 * v * (p.eyeWide ?? 0));
      }
      if (w.ribbonMouth) {
        const { u, mask } = w.ribbonMouth;
        const shut = 1 - fade(0.02, 0.2, p.mouthOpen);
        y +=
          mask *
          shut *
          ((17 * Math.min(1, u * u) - 7) * (p.lipFrown ?? 0) +
            3 * u * (p.lipSkew ?? 0));
      }
      return studio.deformBase(x, y, w, p, physics, out);
    },
  };
}
