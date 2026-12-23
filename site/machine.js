const encoder = new TextEncoder();
const decoder = new TextDecoder();

export class Refusal extends Error {
  constructor({ line, message }) {
    super(message);
    this.line = line;
  }
}

export async function load(response) {
  const { instance } = await WebAssembly.instantiateStreaming(response, {});
  return new Kestrel(instance.exports);
}

export class Kestrel {
  #exports;
  #room = 1 << 18;

  constructor(exports) {
    this.#exports = exports;
    exports.__wasm_call_ctors?.();
  }

  #lend(slices, work) {
    const held = [];
    const pairs = slices.map((bytes) => {
      const size = Math.max(bytes.byteLength, 4);
      const at = this.#exports.blood_alloc(size, 16) >>> 0;
      new Uint8Array(this.#exports.memory.buffer).set(new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength), at);
      held.push([at, size]);
      return [at, bytes.length];
    });
    try {
      return work(pairs);
    } finally {
      for (const [at, size] of held) this.#exports.blood_free(at, size);
    }
  }

  #ask(slices, call) {
    return this.#lend(slices, (pairs) => {
      for (;;) {
        const room = this.#room;
        const out = this.#exports.blood_alloc(room, 16) >>> 0;
        try {
          const size = call(pairs, [out, room]) >>> 0;
          if (size > room) {
            this.#room = size * 2;
            continue;
          }
          const bytes = new Uint8Array(this.#exports.memory.buffer, out, size);
          const start = 4 + new DataView(bytes.buffer, out).getUint32(0, true);
          const answer = JSON.parse(decoder.decode(bytes.subarray(4, start)));
          if (answer.error) throw new Refusal(answer.error);
          return { ...answer.ok, machine: bytes.slice(start) };
        } finally {
          this.#exports.blood_free(out, room);
        }
      }
    });
  }

  assemble(source) {
    return this.#ask([encoder.encode(source)], ([text], out) => this.#exports.kestrel_assemble(...text, ...out));
  }

  advance(machine, { serial = "", levels = 0, breakpoints = [], ticks = 0, instructions = 0xffffffff }) {
    const slices = [machine, encoder.encode(serial), Uint32Array.from(breakpoints)];
    return this.#ask(slices, ([state, input, stops], out) =>
      this.#exports.kestrel_advance(...state, ...input, levels, ...stops, ticks, instructions, ...out),
    );
  }

  peek(machine, address, count) {
    return this.#lend([machine, new Uint8Array(count)], ([state, out]) => {
      const size = this.#exports.kestrel_peek(...state, address, ...out) >>> 0;
      return new Uint8Array(this.#exports.memory.buffer, out[0], size).slice();
    });
  }
}
