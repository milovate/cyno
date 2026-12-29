export function pebbles(
  data: Record<string, unknown>,
  options?: { idle?: boolean; views?: Partial<Record<'head' | 'skin' | 'paint' | 'end', string>> | null },
): { canvas: HTMLCanvasElement; ready: Promise<void>; look(view: number): void; tune(mix: Record<string, number>): void; play(on: boolean, direction?: number): void; close(): void } | null;
