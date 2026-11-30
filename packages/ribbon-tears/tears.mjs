import { createRig } from "../../studio/packages/runtime/src/engine/rig.js";

const ns = "http://www.w3.org/2000/svg";
const noHair = { gain: 0, bunL: [0, 0], bunR: [0, 0] };

function path(parent, shape, fill, stroke = "none", width = 1) {
  const item = document.createElementNS(ns, "path");
  item.setAttribute("d", shape);
  item.setAttribute("fill", fill);
  item.setAttribute("stroke", stroke);
  item.setAttribute("stroke-width", width);
  item.setAttribute("stroke-linecap", "round");
  parent.append(item);
  return item;
}
function group(parent) {
  const g = document.createElementNS(ns, "g");
  parent.append(g);
  return g;
}
function ramp(start, end, time) {
  const v = Math.max(0, Math.min(1, (time - start) / (end - start)));
  return v * v * (3 - 2 * v);
}

export function createTears(canvas, rig) {
  const engine = createRig(rig);
  const layer = document.createElementNS(ns, "svg");
  layer.setAttribute("aria-hidden", "true");
  layer.setAttribute("class", "pet-mesh ribbon-tears");
  layer.setAttribute("preserveAspectRatio", "none");
  layer.style.display = "none";
  canvas.after(layer);

  // Three skinned cheek points give each eye its own local frame, including
  // head roll, the difference in depth between the eyes, and body breathing.
  function eye(x, y, mirror) {
    const frame = group(layer),
      paint = group(frame);
    const anchors = [
      [x, y],
      [x + 32, y],
      [x, y + 64],
    ].map(([ax, ay]) => ({
      x: ax,
      y: ay,
      weights: engine.baseWeights(ax, ay, 0),
      point: [0, 0],
    }));
    paint.setAttribute("transform", "scale(" + mirror + " 1)");
    const pool = group(paint);
    path(
      pool,
      "M-13,-4 Q-3,1 11,-2 Q17,-3 20,-5 Q13,2 1,3 Q-10,4 -13,-4Z",
      "rgba(186,218,226,.72)",
      "rgba(135,152,169,.8)",
      1.2
    );
    path(pool, "M-10,-2 Q-4,1 3,0 M11,-1 L15,-2", "none", "#fffdf9", 2.8);
    return { frame, paint, pool, anchors };
  }

  const left = eye(514, 542, 1),
    right = eye(762, 541, -1);
  const track = path(left.paint, "", "none", "rgba(211,232,236,.68)", 3.5);
  const bead = group(left.paint);
  path(
    bead,
    "M0,-10 C-1,-6 -7.5,-2 -7.5,4 C-7.5,13.5 7,13 7,4 C7,0 2,-5 0,-10Z",
    "rgba(204,222,228,.72)",
    "rgba(130,147,159,.75)",
    1.5
  );
  path(bead, "M-3.7,1 Q-5,3 -4.3,5", "none", "#fffef9", 3);
  path(bead, "M1,8 Q3.5,8 4,6.5", "none", "rgba(255,255,255,.85)", 1.8);

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  let sad = false,
    age = 0,
    opacity = 0;
  const point = (p, s, ox, oy) => [ox + p[0] * s, oy + p[1] * s];
  return {
    setSad(value) {
      if (value && !sad) age = 0;
      sad = value;
    },
    draw(dt, parameters) {
      if (!sad && opacity === 0) return;
      opacity = Math.max(0, Math.min(1, opacity + dt * (sad ? 5 : -6)));
      if (!opacity) {
        layer.style.display = "none";
        return;
      }
      if (sad) age += dt;
      const w = canvas.width,
        h = canvas.height;
      if (!w || !h) return;
      const s = Math.min(
        w / (rig.image.width * (1 + 2 * rig.view.padSide)),
        h / (rig.image.height * (1 + rig.view.padTop))
      );
      const ox = (w - rig.image.width * s) / 2,
        oy = h - rig.image.height * s;
      const pose = parameters();
      layer.style.display = "block";
      layer.style.opacity = String(opacity);
      layer.setAttribute("viewBox", "0 0 " + w + " " + h);
      for (const e of [left, right]) {
        const [a, b, c] = e.anchors.map(({ x, y, weights, point: out }) =>
          point(engine.deformBase(x, y, weights, pose, noHair, out), s, ox, oy)
        );
        e.frame.setAttribute(
          "transform",
          "matrix(" +
            [
              (b[0] - a[0]) / 32,
              (b[1] - a[1]) / 32,
              (c[0] - a[0]) / 64,
              (c[1] - a[1]) / 64,
              ...a,
            ].join(" ") +
            ")"
        );
      }
      // Reduced motion keeps a wet lower lid and a small attached bead.
      const time = reduced.matches ? 0.57 : age;
      left.pool.setAttribute("opacity", ramp(0.04, 0.38, time));
      right.pool.setAttribute("opacity", 0.78 * ramp(0.13, 0.48, time));
      const slide = ramp(0.63, 1.48, time);
      // The lock of hair crosses the outside of the cheek. Follow the exposed
      // skin inward as the drop rolls away from the lower lash.
      const y = 5 + 54 * slide,
        x = -5 + 22 * slide * slide;
      const size = 0.68 + 0.32 * ramp(0.48, 0.88, time);
      const visible = ramp(0.24, 0.6, time) * (1 - ramp(1.32, 1.59, time));
      bead.setAttribute(
        "transform",
        "translate(" + x + " " + y + ") scale(" + size + ")"
      );
      bead.setAttribute("opacity", visible);
      track.setAttribute("d", "M-5,2 Q-5," + (2 + y) / 2 + " " + x + "," + y);
      track.setAttribute("opacity", 0.8 * slide * (1 - ramp(1.15, 1.59, time)));
    },
    destroy() {
      layer.remove();
    },
  };
}
