// The active CaseQR version, read from the codec. Every web page follows it. See AGENTS.md.
import { readFileSync } from "node:fs";

export const active = Number(
  readFileSync("caseqr/__init__.py", "utf8").match(/^ACTIVE_VERSION = (\d+)$/m)[1],
);
// The scanner's example image and the order of the specification page.
export const example = active === 1 ? "examples/trunk.png" : `examples/trunk-v${active}.png`;
const all = { 1: "SPEC.md", 2: "SPEC-v2.md" };
export const specs = [all[active], ...Object.values(all).filter((file) => file !== all[active])];
