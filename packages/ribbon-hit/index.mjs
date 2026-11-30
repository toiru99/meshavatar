// One fixed-size mask in unflipped sprite coordinates. The renderer samples the
// art, while the native host decides whether the overlay receives mouse input.
export const MASK_SIDE = 128;
export const MASK_BYTES = MASK_SIDE * MASK_SIDE / 8;

export function coveredPixel(bits, x, y) {
  if (!bits || !(x >= 0 && x < 1 && y >= 0 && y < 1)) return false;
  const pixel = Math.floor(y * MASK_SIDE) * MASK_SIDE + Math.floor(x * MASK_SIDE);
  return (bits[pixel >> 3] & (1 << (pixel & 7))) !== 0;
}

function pack(alpha) {
  const bits = new Uint8Array(MASK_BYTES);
  for (let i = 0; i < MASK_SIDE * MASK_SIDE; i++) {
    if (alpha[i * 4 + 3] >= 40) bits[i >> 3] |= 1 << (i & 7);
  }
  return bits;
}

function applyTransform(ctx, style) {
  if (style.transform === "none") return;
  const [x, y] = style.transformOrigin.split(" ").map(parseFloat);
  const m = new DOMMatrix(style.transform);
  ctx.translate(x, y);
  ctx.transform(m.a, m.b, m.c, m.d, m.e, m.f);
  ctx.translate(-x, -y);
}

export function createRibbonHit(sprite, atlasUrl) {
  const surface = document.createElement("canvas");
  surface.width = surface.height = MASK_SIDE;
  const ctx = surface.getContext("2d", { willReadFrequently: true });
  const atlas = new Image();
  atlas.src = atlasUrl;
  const portrait = new Image();
  let body;
  let buddy;
  let nextSample = 0;
  let previous = "";

  return {
    reset(url) {
      body = buddy = undefined;
      previous = "";
      nextSample = 0;
      if (url) portrait.src = url;
    },
    sample(now) {
      if (now < nextSample || !sprite.offsetWidth || !sprite.offsetHeight) return;
      nextSample = now + 82;
      ctx.resetTransform();
      ctx.clearRect(0, 0, MASK_SIDE, MASK_SIDE);
      ctx.save();
      ctx.scale(MASK_SIDE / sprite.offsetWidth, MASK_SIDE / sprite.offsetHeight);
      applyTransform(ctx, getComputedStyle(sprite));
      const button = sprite.querySelector(".ribbon-companion");
      const canvas = sprite.querySelector("canvas");
      if (button && atlas.naturalWidth) {
        const style = getComputedStyle(button);
        const art = getComputedStyle(button, "::before");
        const w = atlas.naturalWidth / 3, h = atlas.naturalHeight / 3;
        const col = Math.round(parseFloat(style.getPropertyValue("--buddy-x") || "50") / 50);
        const row = Math.round(parseFloat(style.getPropertyValue("--buddy-y") || "50") / 50);
        ctx.save();
        ctx.translate(button.offsetLeft, button.offsetTop);
        applyTransform(ctx, style);
        applyTransform(ctx, art);
        ctx.drawImage(atlas, col*w, row*h, w, h, 0, 0, button.offsetWidth, button.offsetHeight);
        ctx.restore();
        buddy = pack(ctx.getImageData(0, 0, MASK_SIDE, MASK_SIDE).data);
      } else buddy = undefined;
      if (canvas && sprite.classList.contains("mesh-ready")) {
        // The mesh renderer preserves its transparent WebGL drawing buffer.
        ctx.drawImage(canvas, canvas.offsetLeft, canvas.offsetTop, canvas.offsetWidth, canvas.offsetHeight);
      } else if (portrait.naturalWidth) {
        ctx.drawImage(portrait, 0, 0, sprite.offsetWidth, sprite.offsetHeight);
      }
      ctx.restore();
      body = pack(ctx.getImageData(0, 0, MASK_SIDE, MASK_SIDE).data);
      const encoded = btoa(String.fromCharCode(...body));
      if (encoded === previous) return;
      previous = encoded;
      return encoded;
    },
    target(x, y) {
      if (coveredPixel(buddy, x, y)) return "buddy";
      if (coveredPixel(body, x, y)) return "ribbon";
      return null;
    },
  };
}
