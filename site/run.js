const CHUNK = 20_000;
const FIRST_STRIDE = 8_192;
const MOST_SNAPSHOTS = 256;
const MOST_EDGES = 60_000;
const MOST_SERIAL = 200_000;
const SHOWN_SERIAL = 4_000;

export class Run {
  constructor(kestrel, program) {
    this.kestrel = kestrel;
    this.program = program;
    this.inputs = [];
    this.snapshots = [{ tick: 0, retired: 0, machine: program.machine, levels: 0, serial: 0, input: 0 }];
    this.stride = FIRST_STRIDE;
    this.reached = 0;
    this.sent = [];
    this.lost = 0;
    this.restore(this.snapshots[0]);
    this.advance(0);
  }

  restore(snapshot) {
    this.tick = snapshot.tick;
    this.retired = snapshot.retired;
    this.machine = snapshot.machine;
    this.levels = snapshot.levels;
    this.input = snapshot.input;
    this.sent.length = Math.max(snapshot.serial - this.lost, 0);
    this.times = [];
    this.pins = [];
    this.touch = null;
    this.frame = null;
  }

  advance(ticks, { instructions = Infinity, breakpoints = [] } = {}) {
    const end = this.tick + ticks;
    const enough = this.retired + instructions;
    for (;;) {
      let serial = "";
      while (this.input < this.inputs.length && this.inputs[this.input].tick <= this.tick) {
        const given = this.inputs[this.input++];
        if (given.serial !== undefined) serial += given.serial;
        else this.levels = given.levels;
      }
      const start = this.tick;
      const next = Math.min(end, start + CHUNK, this.inputs[this.input]?.tick ?? Infinity, this.snapshots.at(-1).tick + this.stride);
      const frame = this.kestrel.advance(this.machine, {
        serial,
        levels: this.levels,
        breakpoints,
        ticks: Math.max(next - start, 0),
        instructions: Math.min(enough - this.retired, 0xffffffff),
      });
      this.take(frame, start);
      if (frame.stop !== "Ticks" || this.tick >= end) return frame;
    }
  }

  take(frame, start) {
    this.machine = frame.machine;
    this.tick = start + frame.ticks;
    this.retired = frame.retired;
    this.touch = frame.touch ?? this.touch;
    this.frame = frame;
    for (const byte of frame.serial) this.sent.push(byte);
    if (this.sent.length > MOST_SERIAL) this.lost += this.sent.splice(0, MOST_SERIAL / 2).length;
    for (let i = 0; i < frame.edges.length; i += 2) {
      const pins = frame.edges[i + 1] >>> 0;
      if (this.pins.length && this.pins.at(-1) === pins) continue;
      this.times.push(start + frame.edges[i]);
      this.pins.push(pins);
    }
    if (this.times.length > MOST_EDGES) {
      this.times.splice(0, MOST_EDGES / 2);
      this.pins.splice(0, MOST_EDGES / 2);
    }
    this.reached = Math.max(this.reached, this.tick);
    if (this.tick - this.snapshots.at(-1).tick >= this.stride) this.remember();
  }

  remember() {
    const { tick, retired, machine, levels, input } = this;
    this.snapshots.push({ tick, retired, machine, levels, input, serial: this.lost + this.sent.length });
    if (this.snapshots.length <= MOST_SNAPSHOTS) return;
    this.snapshots = this.snapshots.filter((_, i) => i % 2 === 0);
    this.stride *= 2;
  }

  give(input) {
    this.inputs.length = this.input;
    this.inputs.push({ tick: this.tick, ...input });
    this.snapshots = this.snapshots.filter((s) => s.tick <= this.tick);
    this.reached = this.tick;
    return this.advance(0);
  }

  before(tick) {
    return this.snapshots.findLast((s) => s.tick <= tick) ?? this.snapshots[0];
  }

  seek(tick, lookback = 0) {
    this.restore(this.before(Math.max(tick - lookback, 0)));
    return this.advance(tick - this.tick);
  }

  back(lookback = 0) {
    const wanted = this.retired - 1;
    if (wanted <= 0) return this.seek(0);
    const snapshot = this.snapshots.findLast((s) => s.retired < wanted) ?? this.snapshots[0];
    this.restore(snapshot);
    this.advance(this.reached - this.tick, { instructions: wanted - this.retired });
    return this.seek(this.tick, lookback);
  }

  serialText() {
    return new TextDecoder().decode(Uint8Array.from(this.sent.slice(-SHOWN_SERIAL)));
  }

  exposure(ticks) {
    const from = Math.max(this.tick - ticks, 0);
    const span = this.tick - from;
    const pins = new Float64Array(32);
    const cells = new Float64Array(128);
    const add = (levels, duration) => {
      for (let pin = 0; pin < 32; pin++) if ((levels >>> pin) & 1) pins[pin] += duration;
      for (let row = 0; row < 8; row++) {
        if (!((levels >>> (16 + row)) & 1)) continue;
        for (let column = 0; column < 16; column++) if ((levels >>> (15 - column)) & 1) cells[row * 16 + column] += duration;
      }
    };
    if (span === 0) add(this.pins.at(-1) ?? 0, 1);
    for (let i = this.times.length - 1, end = this.tick; i >= 0 && end > from; end = this.times[i--]) {
      add(this.pins[i], end - Math.max(this.times[i], from));
    }
    const share = (value) => value / (span || 1);
    return { pins: pins.map(share), cells: cells.map(share) };
  }
}
