import curves from "./motion.json" with { type: "json" };

export function sampleExpression(name, time) {
  const pose = {};
  for (const [channel, keys] of Object.entries(curves[name])) {
    const next = keys.findIndex(([at]) => at > time);
    if (next === -1) pose[channel] = keys.at(-1)[1];
    else if (next === 0) pose[channel] = keys[0][1];
    else {
      const [start, a] = keys[next - 1],
        [stop, b] = keys[next];
      const t = (time - start) / (stop - start);
      pose[channel] = a + (b - a) * t * t * (3 - 2 * t);
    }
  }
  return pose;
}
