import { spawnSync } from "node:child_process";
import { python } from "./setup.mjs";
// Keep first-run installation progress out of machine-readable stdout.
const bootstrap = spawnSync(process.execPath, ["app/setup.mjs"], {
  stdio: ["ignore", 2, 2],
});
if (bootstrap.error) throw bootstrap.error;
if (bootstrap.status !== 0) process.exit(bootstrap.status ?? 1);
const child = spawnSync(
  python,
  ["-B", "app/decode.py", ...process.argv.slice(2)],
  { stdio: "inherit" },
);
if (child.error) throw child.error;
process.exitCode = child.status ?? 1;
