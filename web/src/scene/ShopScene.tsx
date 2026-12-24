/** The pixel shop street. Its pile of parcels is the number of orders to ship. */

import { useEffect, useRef } from "react";

import { fitCanvas, startLoop } from "../theme/pixelCanvas";
import { THEME_CHANGED } from "../theme/themes";
import { drawStreet, readPalette } from "./shopStreet";

export function ShopScene({ ordersToShip }: { ordersToShip: number }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current!;
    const context = canvas.getContext("2d")!;
    let palette = readPalette();
    const updatePalette = () => (palette = readPalette());
    window.addEventListener(THEME_CHANGED, updatePalette);
    const stop = startLoop((frame) => {
      fitCanvas(canvas);
      drawStreet(context, palette, frame, ordersToShip);
    });
    return () => {
      stop();
      window.removeEventListener(THEME_CHANGED, updatePalette);
    };
  }, [ordersToShip]);

  return (
    <canvas
      ref={canvasRef}
      className="shop-scene"
      role="img"
      aria-label={`A shop with ${ordersToShip} parcels waiting outside`}
    />
  );
}
