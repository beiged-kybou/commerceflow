/** Draws the pixel shop street. One function per thing in the picture. */

import { themeValue } from "../theme/pixelCanvas";

/** Most parcels drawn; a larger number is still given in words beside the scene. */
export const MAX_PARCELS = 28;
const PARCEL = 5;
const PARCEL_STEP = PARCEL + 1;
const SHOP_WIDTH = 46;
const SHOP_HEIGHT = 30;

/** Where trees stand, as a share of the width, and how wide their crowns are. */
const TREES = [
  { place: 0.02, size: 12 },
  { place: 0.62, size: 16 },
  { place: 0.7, size: 20 },
  { place: 0.9, size: 12 },
];

type Context = CanvasRenderingContext2D;
type Palette = Record<
  | "hill" | "leaf" | "trunk" | "wall" | "roof" | "awning"
  | "light" | "dark" | "parcel" | "ground" | "cap",
  string
>;

/** Reads the scene colours of the active theme. */
export function readPalette(): Palette {
  const names = [
    "hill", "leaf", "trunk", "wall", "roof", "awning", "light", "dark", "parcel", "ground", "cap",
  ] as const;
  return Object.fromEntries(names.map((name) => [name, themeValue(`--scene-${name}`)])) as Palette;
}

/** Fills a rectangle; all shapes in the scene are made of these. */
function box(context: Context, color: string, x: number, y: number, w: number, h: number): void {
  context.fillStyle = color;
  context.fillRect(Math.round(x), Math.round(y), w, h);
}

/** Draws distant hills as columns that follow two slow waves. */
function drawHills(context: Context, palette: Palette, ground: number): void {
  for (let x = 0; x < context.canvas.width; x += 2) {
    const height = 12 + Math.round(5 * Math.sin(x / 23) + 4 * Math.sin(x / 9 + 2));
    box(context, palette.hill, x, ground - height, 2, height);
  }
}

/** Draws a round-topped tree. `size` is the width of its crown. */
function drawTree(context: Context, palette: Palette, x: number, ground: number, size: number): void {
  const crownTop = ground - size - 6;
  box(context, palette.trunk, x + size / 2 - 1, ground - 8, 2, 8);
  box(context, palette.leaf, x + 2, crownTop, size - 4, size);
  box(context, palette.leaf, x, crownTop + 2, size, size - 4);
  // A few gaps in the leaves show the trunk colour, which gives the crown some depth.
  for (const [across, down] of [[0.3, 0.45], [0.65, 0.3], [0.55, 0.7]] as const) {
    box(context, palette.trunk, x + size * across, crownTop + size * down, 2, 1);
  }
  box(context, palette.cap, x + 2, crownTop, size - 4, 2);
}

/** Draws the striped awning above the shop window. */
function drawAwning(context: Context, palette: Palette, x: number, y: number): void {
  for (let stripe = 0; stripe < SHOP_WIDTH / 4; stripe++) {
    const color = stripe % 2 ? palette.wall : palette.awning;
    box(context, color, x + stripe * 4, y, Math.min(4, SHOP_WIDTH - stripe * 4), 5);
  }
}

/** Draws the shop: walls, roof, awning, window and door. */
function drawShop(context: Context, palette: Palette, x: number, ground: number): void {
  const top = ground - SHOP_HEIGHT;
  box(context, palette.wall, x, top, SHOP_WIDTH, SHOP_HEIGHT);
  box(context, palette.roof, x - 2, top - 4, SHOP_WIDTH + 4, 5);
  box(context, palette.cap, x - 2, top - 5, SHOP_WIDTH + 4, 2);
  box(context, palette.dark, x + 5, top + 14, 22, 12);
  box(context, palette.light, x + 6, top + 15, 20, 10);
  box(context, palette.dark, x + 15, top + 15, 1, 10);
  box(context, palette.dark, x + 32, top + 13, 10, 17);
  box(context, palette.light, x + 34, top + 15, 6, 6);
  drawAwning(context, palette, x, top + 6);
}

/** Draws one parcel with its tape. */
function drawParcel(context: Context, palette: Palette, x: number, y: number): void {
  box(context, palette.parcel, x, y, PARCEL, PARCEL);
  box(context, palette.dark, x + 2, y, 1, 2);
  box(context, palette.dark, x, y + PARCEL - 1, PARCEL, 1);
}

/** Returns where each parcel sits, in a pile no wider than `maxColumns`. */
export function stackParcels(count: number, maxColumns = 7): { column: number; row: number }[] {
  const shown = Math.min(count, MAX_PARCELS, (maxColumns * (maxColumns + 1)) / 2);
  const places: { column: number; row: number }[] = [];
  let rowLength = 1;
  while ((rowLength * (rowLength + 1)) / 2 < shown) rowLength++;
  for (let row = 0; places.length < shown; row++, rowLength--) {
    for (let column = 0; column < rowLength && places.length < shown; column++) {
      places.push({ column: column + row / 2, row });
    }
  }
  return places;
}

/** Draws the pile of parcels waiting to be shipped and returns where it ends. */
function drawParcels(context: Context, palette: Palette, x: number, ground: number, count: number): number {
  const pile = stackParcels(count, Math.floor((context.canvas.width - x) / PARCEL_STEP));
  for (const { column, row } of pile) {
    drawParcel(context, palette, x + column * PARCEL_STEP, ground - (row + 1) * PARCEL);
  }
  return x + Math.max(0, ...pile.map(({ column }) => column + 1)) * PARCEL_STEP;
}

/** Draws a delivery rickshaw van. Its wheels blink to look as if they turn. */
function drawVan(context: Context, palette: Palette, x: number, ground: number, frame: number): void {
  const spoke = frame % 6 < 3 ? palette.light : palette.dark;
  box(context, palette.awning, x, ground - 10, 14, 5);
  box(context, palette.parcel, x + 3, ground - 14, 5, 4);
  box(context, palette.dark, x + 14, ground - 7, 7, 1);
  box(context, palette.dark, x + 18, ground - 13, 2, 7);
  for (const wheel of [x + 2, x + 9, x + 19]) {
    box(context, palette.dark, wheel, ground - 4, 4, 4);
    box(context, spoke, wheel + 1, ground - 3, 2, 2);
  }
}

/** Draws the whole street for one frame. */
export function drawStreet(
  context: Context,
  palette: Palette,
  frame: number,
  parcelCount: number,
): void {
  const { width, height } = context.canvas;
  const ground = height - 3;
  const shopX = Math.round(width * 0.12);
  context.clearRect(0, 0, width, height);
  drawHills(context, palette, ground);
  drawShop(context, palette, shopX, ground);
  const pileEnd = drawParcels(context, palette, shopX + SHOP_WIDTH + 6, ground, parcelCount);
  TREES.forEach(({ place, size }) => {
    const x = Math.round(width * place);
    // Narrow screens have no room for trees that would cover the shop or the pile.
    if (x + size < shopX || x > pileEnd) drawTree(context, palette, x, ground, size);
  });
  drawVan(context, palette, ((frame * 0.35) % (width + 60)) - 30, ground, frame);
  box(context, palette.ground, 0, ground, width, 3);
}
