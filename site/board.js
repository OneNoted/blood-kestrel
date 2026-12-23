const DARK = [74, 36, 19];
const LIT = [255, 198, 41];

const mix = (share) => `rgb(${DARK.map((from, i) => Math.round(from + (LIT[i] - from) * share)).join(" ")})`;

export function fit(canvas) {
  const scale = Math.min(window.devicePixelRatio || 1, 3);
  const { width, height } = canvas.getBoundingClientRect();
  const [w, h] = [Math.round(width * scale), Math.round(height * scale)];
  if (canvas.width !== w || canvas.height !== h) Object.assign(canvas, { width: w, height: h });
  const ink = canvas.getContext("2d");
  ink.setTransform(scale, 0, 0, scale, 0, 0);
  ink.clearRect(0, 0, width, height);
  return { ink, width, height };
}

function lamp(ink, x, y, radius, light) {
  if (light > 0.04) {
    const glow = ink.createRadialGradient(x, y, radius * 0.8, x, y, radius * 1.7);
    glow.addColorStop(0, `rgb(${LIT.join(" ")} / ${light * 0.5})`);
    glow.addColorStop(1, `rgb(${LIT.join(" ")} / 0)`);
    ink.fillStyle = glow;
    ink.fillRect(x - radius * 1.7, y - radius * 1.7, radius * 3.4, radius * 3.4);
  }
  ink.fillStyle = mix(light);
  ink.beginPath();
  ink.arc(x, y, radius, 0, 7);
  ink.fill();
}

export function drawMatrix(canvas, cells) {
  const { ink, width, height } = fit(canvas);
  const [w, h] = [width / 16, height / 8];
  for (let i = 0; i < 128; i++) {
    const light = Math.min(cells[i] * 8.6, 1);
    lamp(ink, (i % 16) * w + w / 2, Math.floor(i / 16) * h + h / 2, Math.min(w, h) * 0.36, light);
  }
}

export function drawLamps(canvas, pins) {
  const { ink, width, height } = fit(canvas);
  const [w, h] = [width / 8, height / 4];
  const radius = Math.min(w, h) * 0.27;
  ink.font = `${Math.min(12, h * 0.26)}px B612, sans-serif`;
  ink.textAlign = "center";
  ink.textBaseline = "middle";
  for (let pin = 0; pin < 32; pin++) {
    const x = (pin % 8) * w + w / 2;
    const y = Math.floor(pin / 8) * h + h * 0.42;
    lamp(ink, x, y, radius, pins[pin] ** 0.7);
    ink.fillStyle = "#c79a80";
    ink.fillText(pin, x, y + radius + h * 0.17);
  }
}

const INPUT = "#b07800";
const ROW = "#3f5568";
const COLUMN = "#8e3f20";

export function drawTrace(canvas, run, span, { isMatrix, isSteady }) {
  const { ink, width, height } = fit(canvas);
  const left = 30;
  const top = 4;
  const lane = (height - top - 20) / 32;
  const scale = (width - left) / span;
  const outputs = run.frame.outputs;
  let end = run.tick;
  if (isSteady) {
    for (let i = run.times.length - 1; i > 0 && run.times[i] > run.tick - span; i--) {
      if (run.pins[i] & (1 << 16) && !(run.pins[i - 1] & (1 << 16))) {
        end = run.times[i];
        break;
      }
    }
  }
  const start = end - span;
  ink.font = "11px B612, sans-serif";
  ink.fillStyle = "#33475a";
  ink.textAlign = "right";
  ink.textBaseline = "middle";
  for (const pin of [0, 8, 16, 24]) {
    ink.fillText(pin, left - 8, top + lane * pin + 6);
    ink.globalAlpha = 0.2;
    ink.fillRect(left, top + lane * pin, width - left, 1);
    ink.globalAlpha = 1;
  }
  for (let i = run.times.length - 1, until = run.tick; i >= 0 && until > start; until = run.times[i--]) {
    const from = Math.max(run.times[i], start, 0);
    const to = Math.min(until, end);
    if (to <= from) continue;
    const x = left + (from - start) * scale;
    const w = Math.max((to - from) * scale, 0.75);
    for (let pin = 0; pin < 32; pin++) {
      if (!((run.pins[i] >>> pin) & 1)) continue;
      ink.fillStyle = !((outputs >>> pin) & 1) ? INPUT : pin >= 16 && isMatrix ? ROW : COLUMN;
      ink.fillRect(x, top + lane * pin + 0.5, w, Math.max(lane - 1, 1));
    }
  }
  ink.fillStyle = "#33475a";
  ink.textBaseline = "alphabetic";
  ink.textAlign = "left";
  const first = Math.max(start, 0);
  const from = left + (first - start) * scale;
  if (width - from > 140) ink.fillText(`tick ${first.toLocaleString("en")}`, from, height - 4);
  ink.textAlign = "right";
  ink.fillText(end.toLocaleString("en"), width, height - 4);
}
