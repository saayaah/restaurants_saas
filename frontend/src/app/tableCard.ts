import { toDataURL } from "qrcode";

export type FrameStyle = "CLASSIC" | "ROUNDED" | "DOUBLE" | "RIBBON" | "CORNERS";
export type FrameFont = "SANS" | "SERIF";
export type HeaderSize = "SMALL" | "MEDIUM" | "LARGE";

/** What the owner chose on the Look and feel page. The preview and the download use this same design. */
export interface CardDesign {
  frameBackground: string;
  frameText: string;
  frameStyle: FrameStyle;
  accent: string;
  font: FrameFont;
  headerSize: HeaderSize;
  headerText: string;
  footerText: string;
  platformFooter: string;
  restaurantName: string;
}

export interface CardInput extends CardDesign {
  tableNumber: string;
  url: string;
}

/** A 13 x 18 cm card at 300 dpi. */
const WIDTH = 1535;
const HEIGHT = 2126;
const FONT_FAMILY: Record<FrameFont, string> = {
  SANS: "Arial, Helvetica, sans-serif",
  SERIF: "Georgia, 'Times New Roman', serif",
};
const HEADER_PX: Record<HeaderSize, number> = { SMALL: 64, MEDIUM: 84, LARGE: 112 };

function channel(v: number): number {
  const c = v / 255;
  return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
}

function luminance(hex: string): number {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
}

function contrast(a: string, b: string): number {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (light + 0.05) / (dark + 0.05);
}

/** Black or white, whichever reads better on this colour. */
function readableOn(background: string): string {
  return contrast(background, "#000000") >= contrast(background, "#FFFFFF") ? "#000000" : "#FFFFFF";
}

function wrapLines(ctx: CanvasRenderingContext2D, text: string, maxWidth: number): string[] {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let line = "";
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (ctx.measureText(candidate).width > maxWidth && line) {
      lines.push(line);
      line = word;
    } else {
      line = candidate;
    }
  }
  if (line) lines.push(line);
  return lines;
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = src;
  });
}

function roundedRectPath(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

/** Draws the frame. Returns the colour the header should use. */
function drawFrame(ctx: CanvasRenderingContext2D, design: CardDesign): string {
  const accent = design.accent;
  ctx.strokeStyle = accent;
  ctx.fillStyle = accent;

  switch (design.frameStyle) {
    case "ROUNDED":
      ctx.lineWidth = 16;
      roundedRectPath(ctx, 40, 40, WIDTH - 80, HEIGHT - 80, 70);
      ctx.stroke();
      ctx.lineWidth = 5;
      roundedRectPath(ctx, 80, 80, WIDTH - 160, HEIGHT - 160, 40);
      ctx.stroke();
      return design.frameText;

    case "DOUBLE":
      ctx.lineWidth = 14;
      ctx.strokeRect(40, 40, WIDTH - 80, HEIGHT - 80);
      ctx.lineWidth = 5;
      ctx.strokeRect(80, 80, WIDTH - 160, HEIGHT - 160);
      return design.frameText;

    case "CORNERS": {
      const inset = 60;
      const length = 220;
      ctx.lineWidth = 20;
      const corners: [number, number, number, number][] = [
        [inset, inset, 1, 1],
        [WIDTH - inset, inset, -1, 1],
        [inset, HEIGHT - inset, 1, -1],
        [WIDTH - inset, HEIGHT - inset, -1, -1],
      ];
      for (const [x, y, dx, dy] of corners) {
        ctx.beginPath();
        ctx.moveTo(x, y + dy * length);
        ctx.lineTo(x, y);
        ctx.lineTo(x + dx * length, y);
        ctx.stroke();
      }
      return design.frameText;
    }

    case "RIBBON":
      ctx.fillRect(0, 0, WIDTH, 340);
      ctx.lineWidth = 16;
      ctx.strokeRect(40, 40, WIDTH - 80, HEIGHT - 80);
      return readableOn(accent);

    default:
      ctx.lineWidth = 16;
      ctx.strokeRect(40, 40, WIDTH - 80, HEIGHT - 80);
      return design.frameText;
  }
}

/** Draws the framed card and returns it as a PNG data address. */
export async function drawTableCard(input: CardInput): Promise<string> {
  const canvas = document.createElement("canvas");
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Could not draw the card.");

  ctx.fillStyle = input.frameBackground;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  const headerColour = drawFrame(ctx, input);

  const family = FONT_FAMILY[input.font];
  const headerPx = HEADER_PX[input.headerSize];
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";

  // Header: the restaurant's own words, or its name
  ctx.fillStyle = headerColour;
  ctx.font = `bold ${headerPx}px ${family}`;
  const header = input.headerText || input.restaurantName;
  wrapLines(ctx, header, WIDTH - 240)
    .slice(0, 2)
    .forEach((line, i) => ctx.fillText(line, WIDTH / 2, 170 + i * (headerPx + 16)));

  // QR code: always black, on a white panel with a clear margin so it scans
  const panel = 920;
  const qrSize = 780;
  const panelTop = 480;
  ctx.fillStyle = "#FFFFFF";
  ctx.fillRect((WIDTH - panel) / 2, panelTop, panel, panel);
  const qr = await loadImage(await toDataURL(input.url, { width: qrSize, margin: 0, errorCorrectionLevel: "M", color: { dark: "#000000", light: "#FFFFFF" } }));
  ctx.drawImage(qr, (WIDTH - qrSize) / 2, panelTop + (panel - qrSize) / 2, qrSize, qrSize);

  // Table number under the code
  ctx.fillStyle = input.frameText;
  ctx.font = `bold 150px ${family}`;
  ctx.fillText(`Table ${input.tableNumber}`, WIDTH / 2, panelTop + panel + 170);

  // Restaurant's footer text
  if (input.footerText) {
    ctx.font = `56px ${family}`;
    ctx.fillText(input.footerText, WIDTH / 2, panelTop + panel + 310);
  }

  // Fixed platform line at the bottom
  ctx.font = `44px ${family}`;
  ctx.globalAlpha = 0.75;
  ctx.fillText(input.platformFooter, WIDTH / 2, HEIGHT - 120);
  ctx.globalAlpha = 1;

  return canvas.toDataURL("image/png");
}

/** The bare QR code as a high-resolution PNG, with a white border so phones can read it. */
export async function qrCodePng(url: string): Promise<string> {
  return toDataURL(url, { width: 1200, margin: 4, errorCorrectionLevel: "M", color: { dark: "#000000", light: "#FFFFFF" } });
}
