const REGISTER = "zero|ra|sp|gp|tp|fp|t[0-6]|s1[01]|s[0-9]|a[0-7]|x(?:[12]?[0-9]|3[01])";
const TOKEN = new RegExp(
  [
    String.raw`(?<comment>#.*)`,
    String.raw`(?<text>"(?:\\.|[^"\\])*"?)`,
    String.raw`(?<bits>0b[01]+)`,
    String.raw`(?<label>^\s*(?:[A-Za-z_.$][\w.$]*|\d+):)`,
    String.raw`(?<directive>\.[A-Za-z_]\w*)`,
    String.raw`(?<number>-?\b(?:0x[0-9a-fA-F]+|\d+)\b)`,
    String.raw`(?<register>\b(?:${REGISTER})\b)`,
  ].join("|"),
  "g",
);

const escape = (text) => text.replaceAll("&", "&amp;").replaceAll("<", "&lt;");

const bits = (text) => `<i class="bits">0b</i>${text.slice(2).replace(/1+|0+/g, (run) => `<i class="${run[0] === "1" ? "one" : "nil"}">${run}</i>`)}`;

export function paintLine(line) {
  let out = "";
  let at = 0;
  for (const match of line.matchAll(TOKEN)) {
    const kind = Object.keys(match.groups).find((name) => match.groups[name] !== undefined);
    out += escape(line.slice(at, match.index));
    out += kind === "bits" ? bits(match[0]) : `<i class="${kind}">${escape(match[0])}</i>`;
    at = match.index + match[0].length;
  }
  return out + escape(line.slice(at));
}
