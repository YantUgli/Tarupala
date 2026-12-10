/**
 * Every colour in src/app/globals.css (and any hex literal in src/) must be a palette B
 * token from the DESIGN.md frontmatter `colors:`. Colour functions (rgb, hsl, oklch, …)
 * and colour-mix are refused outright so no colour can be invented outside DESIGN.md.
 *
 * Usage: tsx scripts/check-colors.ts
 */
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { parse } from "yaml";

const root = resolve(import.meta.dirname, "..");
const designMd = readFileSync(resolve(root, "../../DESIGN.md"), "utf8");
const front = /^---\n([\s\S]*?)\n---/.exec(designMd)?.[1];
if (!front) throw new Error("DESIGN.md has no frontmatter");
const tokens = (parse(front) as { colors: Record<string, string> }).colors;
const allowed = new Map<string, string>();
for (const [name, hex] of Object.entries(tokens)) {
  const key = hex.toLowerCase();
  allowed.set(key, allowed.has(key) ? `${allowed.get(key)}/${name}` : name);
}

const HEX = /#[0-9a-fA-F]{3,8}\b/g;
const FUNC = /\b(?:rgba?|hsla?|oklch|oklab|lab|lch|hwb|color|color-mix)\(/g;

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) return files(p);
    return /\.(css|tsx?|mts)$/.test(name) && !name.endsWith(".d.ts") ? [p] : [];
  });
}

const problems: string[] = [];
let checked = 0;
for (const file of files(resolve(root, "src"))) {
  const lines = readFileSync(file, "utf8").split("\n");
  lines.forEach((line, i) => {
    const where = `${relative(root, file)}:${i + 1}`;
    for (const m of line.match(HEX) ?? []) {
      checked++;
      if (!allowed.has(m.toLowerCase())) problems.push(`${where}  ${m} is not in DESIGN.md colors`);
    }
    for (const m of line.match(FUNC) ?? []) problems.push(`${where}  colour function ${m}…) is not allowed; use a DESIGN.md hex`);
  });
}

const css = readFileSync(resolve(root, "src/app/globals.css"), "utf8");
const used = new Set((css.match(HEX) ?? []).map((h) => h.toLowerCase()));

if (problems.length) {
  console.error(`GAGAL: ${problems.length} warna di luar DESIGN.md\n` + problems.join("\n"));
  process.exit(1);
}
const names = [...used].map((h) => allowed.get(h)).join(", ");
console.log(`OK  check:colors: ${checked} nilai hex di src/ — semua ada di DESIGN.md (${used.size} warna di globals.css: ${names})`);
