export const MASK_SIDE: number;
export const MASK_BYTES: number;
export function coveredPixel(bits: Uint8Array | undefined, x: number, y: number): boolean;
export function createRibbonHit(sprite: HTMLElement, atlasUrl: string): {
  reset(portraitUrl?: string): void;
  sample(now: number): string | undefined;
  target(x: number, y: number): "buddy" | "ribbon" | null;
};
