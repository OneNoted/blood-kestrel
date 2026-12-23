import { load } from "./machine.js";
import { Run } from "./run.js";
import { paintLine } from "./paint.js";
import { drawLamps, drawMatrix, drawTrace } from "./board.js";

const PROGRAMS = {
  hover: {
    speed: 40_000,
    ticksPerPixel: 3.6,
    button: 24,
    still: 3_000,
    about: document.getElementById("about").textContent,
  },
  beacon: {
    speed: 4_000,
    ticksPerPixel: 0.6,
    button: 0,
    about: "A lamp on pin 8, dimmed by short pulses. Hold the button and the pulses get three times as long. What you send to the serial port comes back.",
  },
  pulse: {
    speed: 60,
    ticksPerPixel: 0.4,
    button: 24,
    about: "Three kinds of interrupts. The software interrupt prints a colon and the timer four dots. What you send before the last dot comes back.",
  },
  checksum: {
    speed: 20,
    ticksPerPixel: 0.2,
    button: 24,
    about: "The FNV-1a hash of a short string, twenty instructions a second, so that you can follow it through the registers. At the end, step back to see how it came about.",
  },
  banner: {
    speed: 20,
    ticksPerPixel: 0.2,
    button: 24,
    about: "A boot message put together by macros, repeats and conditions. Click a line inside a macro to see the instructions it became.",
  },
};
const LINKED = { ...PROGRAMS.hover, about: "This program came with the link. Kestrel assembles it here and runs it on a simulated chip. Nothing was uploaded." };
const NAMES = "zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6".split(" ");
const MATRIX_PINS = 0xffffff;
const FASTEST = 6;

const $ = (id) => document.getElementById(id);
const hex = (value, digits = 8) => (value >>> 0).toString(16).padStart(digits, "0");
const count = (value) => value.toLocaleString("en");
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

const source = $("source");
const paint = $("paint");
const gutter = $("gutter");
const place = $("place");
const registers = NAMES.map((name) => $(`r-${name}`));
const legs = [...document.querySelectorAll(".leg")].sort((a, b) => a.dataset.pin - b.dataset.pin);

let kestrel;
let run;
let settings = PROGRAMS.hover;
let speed = settings.speed;
let isRunning = false;
let isVisible = true;
let last = 0;
let owed = 0;
let fault = null;
let shown = [];
let breakpoints = new Set();
let lineOf = new Map();
let rowsOf = new Map();
let sentLength = -1;
let summary = "";

const exposureTicks = () => Math.max(Math.round(speed / 15), 1);
const span = () => Math.round($("trace").clientWidth * settings.ticksPerPixel);
const lookback = () => Math.max(exposureTicks(), span() * 2);

function assemble() {
  try {
    const program = kestrel.assemble(source.value);
    fault = null;
    lineOf = new Map(program.rows.map((row) => [row.address, row.line]));
    rowsOf = new Map();
    for (const row of program.rows) rowsOf.set(row.line, [...(rowsOf.get(row.line) ?? []), row]);
    breakpoints = new Set([...breakpoints].filter((line) => rowsOf.has(line)));
    const levels = run?.levels ?? 0;
    run = new Run(kestrel, program);
    if (levels) run.give({ levels });
    shown = [];
    describeProgram(program);
  } catch (refusal) {
    fault = refusal;
  }
  paintSource();
  explain();
  if (run) draw();
}

function describeProgram(program) {
  const sets = program.architecture.replace(/^rv32i\d+p\d+/, "RV32I").replace(/_?([a-z]+)\d+p\d+/g, (_, name) => (name.length === 1 ? name.toUpperCase() : ` ${name}`));
  summary = `${count(program.bytes)} bytes for ${sets}`;
}

function paintSource() {
  const lines = source.value.split("\n");
  paint.innerHTML = lines.length > 4000 ? "" : lines.map((line, i) => `<div${fault?.line === i + 1 ? ' class="wrong"' : ""}>${paintLine(line) || " "}</div>`).join("");
  source.classList.toggle("bare", lines.length > 4000);
  gutter.replaceChildren(
    ...lines.map((_, i) => {
      const mark = document.createElement("div");
      mark.textContent = i + 1;
      mark.dataset.line = i + 1;
      mark.classList.toggle("stops", breakpoints.has(i + 1));
      return mark;
    }),
  );
}

const caretLine = () => source.value.slice(0, source.selectionStart).split("\n").length;

function explain() {
  const note = $("note");
  note.classList.toggle("wrong", Boolean(fault));
  if (fault) {
    note.textContent = `${fault.line ? `Line ${fault.line}: ` : ""}${fault.message}. ${run ? "The chip still runs the last version that assembled." : ""}`;
    return;
  }
  const isEditing = document.activeElement === source;
  $("stop-here").hidden = isRunning && !isEditing;
  if (isRunning && !isEditing) {
    note.textContent = `${summary}\nClick a line to see its instructions and to stop there.`;
    return;
  }
  const line = isEditing ? caretLine() : lineOf.get(run?.frame.pc);
  const rows = rowsOf.get(line) ?? [];
  $("stop-here").hidden = !rows.length;
  $("stop-here").textContent = breakpoints.has(line) ? "Remove stop" : `Stop at line ${line ?? ""}`;
  $("stop-here").dataset.line = line;
  if (!rows.length) {
    note.textContent = line ? `Line ${line} makes no instruction.` : "";
    return;
  }
  const words = rows.slice(0, 3).map((row) => `${hex(row.address)}  ${hex(row.word, row.size * 2)}  ${row.text}`);
  if (rows.length > 3) words.push(`and ${rows.length - 3} more`);
  note.textContent = words.join("\n");
}

function draw() {
  const { frame } = run;
  const isMatrix = (frame.outputs & MATRIX_PINS) === MATRIX_PINS;
  const light = run.exposure(exposureTicks());
  if (isMatrix) drawMatrix($("panel"), light.cells);
  else drawLamps($("panel"), light.pins);
  $("wiring").textContent = isMatrix ? "Pins 15 to 0 drive the columns, 16 to 23 the rows" : "One lamp for each of the 32 pins";
  $("sideways").hidden = !isMatrix;
  drawTrace($("trace"), run, span(), { isMatrix, isSteady: isMatrix && isRunning && speed > 2000 });
  for (const [pin, leg] of legs.entries()) {
    leg.style.setProperty("--light", isMatrix && pin < 24 && speed > 300 ? Math.min(light.pins[pin] * 2, 1) : light.pins[pin]);
    const isOutput = (frame.outputs >>> pin) & 1;
    leg.setAttribute("aria-disabled", isOutput ? "true" : "false");
    leg.setAttribute("aria-pressed", (run.levels >>> pin) & 1 ? "true" : "false");
  }
  const isSlow = !isRunning || speed <= 200;
  for (const [i, value] of frame.registers.entries()) {
    const cell = registers[i];
    cell.classList.toggle("changed", isSlow && shown.length > 0 && shown[i] !== value);
    if (shown[i] !== value) cell.textContent = hex(value);
  }
  shown = frame.registers;
  $("pc").textContent = hex(frame.pc);
  $("state").textContent = stateName(frame);
  $("ticks").textContent = count(run.tick);
  const time = $("time");
  time.max = Math.max(run.reached, 1);
  time.value = run.tick;
  followLine(frame.is_waiting ? sleepLine(frame.pc) : lineOf.get(frame.pc));
  drawSerial();
  drawMemory();
  if (document.activeElement !== source && !fault && !isRunning) explain();
}

function stateName(frame) {
  if (frame.stop === "Ebreak") return "Stopped at ebreak";
  if (frame.stop === "Fault") return `Fault: ${frame.reason}`;
  if (!isRunning) return frame.stop === "Line" ? "Stopped at your line" : "Paused";
  return frame.is_waiting ? "Asleep in wfi" : "Running";
}

const sleepLine = (pc) => run.program.rows.find((row) => row.address + row.size === pc)?.line;

let followed = 0;
function followLine(line) {
  if (line === followed && !place.hidden) return;
  followed = line;
  place.hidden = !line || Boolean(fault);
  if (!line) return;
  place.style.setProperty("--line", line - 1);
}

function revealLine(line) {
  if (!line) return;
  const height = parseFloat(getComputedStyle(source).lineHeight);
  const top = (line - 1) * height;
  if (top < source.scrollTop || top > source.scrollTop + source.clientHeight - height * 2) {
    source.scrollTop = top - source.clientHeight / 2;
  }
}

function drawSerial() {
  if (run.lost + run.sent.length === sentLength) return;
  sentLength = run.lost + run.sent.length;
  const screen = $("serial");
  screen.textContent = run.serialText();
  screen.scrollTop = screen.scrollHeight;
}

const narrow = matchMedia("(max-width: 620px)");
let memoryStart = null;
function drawMemory() {
  const width = narrow.matches ? 8 : 16;
  const shownBytes = 8 * width;
  const { sections } = run.program;
  const touch = run.touch;
  const wanted = $("section").value;
  let home = sections.find((s) => s.name === wanted);
  if (!home && touch) home = sections.find((s) => touch.address >= s.address && touch.address < s.address + s.size);
  home ??= sections.find((s) => s.name !== ".text") ?? sections[0];
  if (!home) return;
  if (memoryStart === null || memoryStart < (home.address & ~15) >>> 0 || memoryStart >= home.address + home.size) memoryStart = (home.address & ~15) >>> 0;
  const isInside = touch && touch.address >= home.address && touch.address < home.address + home.size;
  if (isInside && !wanted && (touch.address < memoryStart || touch.address >= memoryStart + shownBytes)) memoryStart = (touch.address & ~15) >>> 0;
  const bytes = kestrel.peek(run.machine, memoryStart, shownBytes);
  const lines = [];
  for (let at = 0; at < bytes.length; at += width) {
    const row = [...bytes.subarray(at, at + width)];
    const cells = row.map((byte, i) => {
      const address = memoryStart + at + i;
      const isTouched = isInside && address >= touch.address && address < touch.address + touch.size;
      return isTouched ? `<b class="${touch.is_write ? "written" : "read"}">${hex(byte, 2)}</b>` : hex(byte, 2);
    });
    const text = row.map((byte) => (byte > 31 && byte < 127 ? String.fromCharCode(byte) : ".")).join("");
    lines.push(`<span>${hex(memoryStart + at)}</span> ${cells.join(" ")}${"   ".repeat(width - row.length)} <span>${text.replaceAll("&", "&amp;").replaceAll("<", "&lt;")}</span>`);
  }
  $("memory").innerHTML = lines.join("\n");
}

function setRunning(next) {
  isRunning = next;
  last = 0;
  owed = 0;
  $("run").textContent = next ? "Pause" : "Run";
  $("run").classList.toggle("is-running", next);
  explain();
  if (next) requestAnimationFrame(turn);
}

const isOver = () => run.frame.stop === "Ebreak" || run.frame.stop === "Fault";
const addresses = () => [...breakpoints].map((line) => rowsOf.get(line)[0].address);

function turn(now) {
  if (!isRunning) return;
  if (!isVisible || document.hidden) {
    last = 0;
    setTimeout(() => requestAnimationFrame(turn), 200);
    return;
  }
  const elapsed = last ? Math.min(now - last, 60) : 16;
  last = now;
  owed += (elapsed / 1000) * speed;
  const ticks = Math.floor(owed);
  if (ticks > 0) {
    owed -= ticks;
    const frame = run.advance(ticks, { breakpoints: addresses() });
    if (frame.stop !== "Ticks") {
      setRunning(false);
      revealLine(lineOf.get(frame.pc));
    }
    draw();
  }
  if (isRunning) requestAnimationFrame(turn);
}

function pauseAnd(work) {
  setRunning(false);
  work();
  revealLine(lineOf.get(run.frame.pc));
  draw();
}

function restart() {
  run.inputs = [];
  run = new Run(kestrel, run.program);
  shown = [];
  sentLength = -1;
  draw();
}

function setSpeed(next) {
  speed = next;
  $("speed").value = (Math.log10(next) / FASTEST) * 100;
  describeSpeed();
}

function describeSpeed() {
  const text = `${count(speed)} ${speed === 1 ? "tick" : "ticks"} a second`;
  $("pace").textContent = text;
  $("speed").setAttribute("aria-valuetext", text);
}

function press(level) {
  const bit = 2 ** settings.button;
  const levels = level ? (run.levels | bit) >>> 0 : (run.levels & ~bit) >>> 0;
  $("push").classList.toggle("is-down", level);
  if (levels === run.levels >>> 0) return;
  run.give({ levels });
  draw();
}

function use(name, text) {
  settings = PROGRAMS[name] ?? LINKED;
  $("program").value = name;
  $("about").textContent = settings.about;
  if (text !== undefined) source.value = text;
  source.scrollTop = 0;
  breakpoints = new Set();
  memoryStart = null;
  sentLength = -1;
  $("push-pin").textContent = `pin ${settings.button}`;
  run = undefined;
  setSpeed(settings.speed);
  assemble();
  const names = run ? run.program.sections.map((s) => s.name) : [];
  $("section").replaceChildren(new Option("Follow the program", ""), ...names.map((s) => new Option(s, s)));
  if (!run) return;
  run.advance(settings.still ?? 0);
  setRunning(!calm);
  draw();
}

async function deflate(text) {
  const stream = new Blob([text]).stream().pipeThrough(new CompressionStream("deflate-raw"));
  const bytes = new Uint8Array(await new Response(stream).arrayBuffer());
  return btoa(String.fromCharCode(...bytes)).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

async function inflate(code) {
  const bytes = Uint8Array.from(atob(code.replaceAll("-", "+").replaceAll("_", "/")), (c) => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
  return new Response(stream).text();
}

async function linkedSource() {
  const code = /^#source=([\w-]+)$/.exec(location.hash)?.[1];
  return code ? inflate(code).catch(() => undefined) : undefined;
}

function listen() {
  let waiting;
  source.addEventListener("input", () => {
    paintSource();
    clearTimeout(waiting);
    waiting = setTimeout(() => {
      const wasRunning = isRunning || (run && isOver());
      assemble();
      if (!fault && wasRunning && !isRunning) setRunning(true);
    }, 180);
  });
  const slide = () => {
    paint.style.transform = `translate(${-source.scrollLeft}px, ${-source.scrollTop}px)`;
    place.style.translate = `0 ${-source.scrollTop}px`;
    gutter.style.transform = `translateY(${-source.scrollTop}px)`;
  };
  source.addEventListener("scroll", slide, { passive: true });
  for (const kind of ["keyup", "pointerup", "focus", "blur"]) source.addEventListener(kind, explain);
  gutter.addEventListener("click", ({ target }) => target.dataset.line && toggleStop(Number(target.dataset.line)));
  $("stop-here").addEventListener("mousedown", (event) => event.preventDefault());
  $("stop-here").addEventListener("click", ({ currentTarget }) => toggleStop(Number(currentTarget.dataset.line)));

  $("run").addEventListener("click", () => {
    if (!isRunning && isOver()) restart();
    setRunning(!isRunning);
    draw();
  });
  $("step").addEventListener("click", () => pauseAnd(() => run.advance(1_000_000, { instructions: 1 })));
  $("back").addEventListener("click", () => pauseAnd(() => run.back(lookback())));
  $("restart").addEventListener("click", () => {
    restart();
    setRunning(true);
  });
  $("speed").addEventListener("input", ({ currentTarget }) => {
    const exact = 10 ** ((currentTarget.value / 100) * FASTEST);
    const grain = 10 ** Math.max(Math.floor(Math.log10(exact)), 0);
    speed = Math.round(exact / grain) * grain;
    describeSpeed();
    if (!isRunning) draw();
  });
  $("time").addEventListener("input", ({ currentTarget }) => pauseAnd(() => run.seek(Number(currentTarget.value), lookback())));

  const push = $("push");
  push.addEventListener("pointerdown", (event) => {
    push.setPointerCapture(event.pointerId);
    press(true);
  });
  for (const kind of ["pointerup", "pointercancel", "blur"]) push.addEventListener(kind, () => press(false));
  push.addEventListener("contextmenu", (event) => event.preventDefault());
  for (const [kind, level] of [["keydown", true], ["keyup", false]]) {
    push.addEventListener(kind, (event) => {
      if (event.key !== " " && event.key !== "Enter") return;
      event.preventDefault();
      if (!event.repeat) press(level);
    });
  }
  for (const [pin, leg] of legs.entries()) {
    leg.addEventListener("click", () => {
      if (leg.getAttribute("aria-disabled") === "true") return;
      run.give({ levels: (run.levels ^ (2 ** pin)) >>> 0 });
      draw();
    });
    leg.addEventListener("keydown", (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (!step) return;
      const order = [...document.querySelectorAll(".leg")];
      const next = order[(order.indexOf(leg) + step + 32) % 32];
      leg.tabIndex = -1;
      next.tabIndex = 0;
      next.focus();
    });
  }

  $("send").addEventListener("submit", (event) => {
    event.preventDefault();
    const field = $("typed");
    run.give({ serial: `${field.value}\n` });
    field.value = "";
    if (!isRunning && !isOver()) setRunning(true);
    draw();
  });
  $("section").addEventListener("change", () => {
    memoryStart = null;
    draw();
  });
  $("program").addEventListener("change", async ({ currentTarget }) => {
    const name = currentTarget.value;
    history.replaceState(null, "", location.pathname);
    use(name, await (await fetch(`programs/${name}.s`)).text());
  });
  $("share").addEventListener("click", async ({ currentTarget }) => {
    history.replaceState(null, "", `#source=${await deflate(source.value)}`);
    const wrote = await navigator.clipboard?.writeText(location.href).then(() => true, () => false);
    currentTarget.textContent = wrote ? "Link copied" : "Link is in the address bar";
    setTimeout(() => (currentTarget.textContent = "Copy link"), 2500);
  });
  for (const button of document.querySelectorAll("[data-try]")) button.addEventListener("click", () => attempt(button.dataset.try));

  addEventListener("hashchange", async () => {
    const text = await linkedSource();
    if (text !== undefined) use("", text);
  });
  new ResizeObserver(() => run && draw()).observe($("bench"));
  new IntersectionObserver(([entry]) => (isVisible = entry.isIntersecting)).observe($("bench"));
}

function toggleStop(line) {
  if (!rowsOf.has(line)) return;
  if (!breakpoints.delete(line)) breakpoints.add(line);
  gutter.children[line - 1].classList.toggle("stops", breakpoints.has(line));
  explain();
}

function attempt(what) {
  const isStill = !isRunning;
  if (what === "slow") setSpeed(speed > 100 ? 100 : settings.speed);
  if (what === "back") return $("back").click();
  if (what === "dive") {
    press(true);
    setTimeout(() => press(false), 1500);
  }
  if (isStill && !isOver()) setRunning(true);
  draw();
  $("bench").scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
}

async function start() {
  paintSource();
  const [ready, text] = await Promise.all([load(fetch("kestrel.wasm")), linkedSource()]);
  kestrel = ready;
  listen();
  use(text === undefined ? "hover" : "", text);
  document.documentElement.classList.add("is-ready");
}

start().catch((problem) => {
  $("note").textContent = `The simulator did not start: ${problem.message}`;
  $("note").classList.add("wrong");
});
