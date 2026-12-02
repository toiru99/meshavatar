export function createDeskRig(
  canvas: HTMLCanvasElement,
  atlas: string,
  view: { padTop: number; padSide: number }
): Promise<{
  draw(reach: number, index: number, middle: number): void;
  destroy(): void;
}>;
