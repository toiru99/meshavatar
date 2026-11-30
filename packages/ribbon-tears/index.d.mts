import type { Rig } from "mesh-avatar";
export function createTears(
  canvas: HTMLCanvasElement,
  rig: Rig
): {
  setSad(value: boolean): void;
  draw(dt: number, parameters: () => Record<string, number>): void;
  destroy(): void;
};
