import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

process.chdir(fileURLToPath(new URL("../", import.meta.url)));
export const python =
  process.platform === "win32"
    ? ".venv/Scripts/python.exe"
    : ".venv/bin/python";

export function run(command, args) {
  const child = spawnSync(command, args, { stdio: "inherit" });
  if (child.status !== 0)
    throw child.error || new Error(`${command} ${args.join(" ")} failed`);
}

export function setup() {
  if (!existsSync(python)) {
    const exe = [process.env.CASEQR_PYTHON, "python3.12", "python3", "python"]
      .filter(Boolean)
      .find(
        (cmd) =>
          spawnSync(cmd, [
            "-c",
            "import sys; assert (3,10) <= sys.version_info[:2] <= (3,14)",
          ]).status === 0,
      );
    if (!exe)
      throw Error(
        "Install Python 3.12 or set CASEQR_PYTHON to its executable.",
      );
    run(exe, ["-m", "venv", ".venv"]);
  }
  if (
    spawnSync(python, ["-B", "-c", "import cv2,numpy,reedsolo,qrcode,zxingcpp"])
      .status !== 0
  )
    run(python, ["-m", "pip", "install", "-r", "app/requirements.txt"]);
}
if (process.argv[1] === fileURLToPath(import.meta.url)) setup();
