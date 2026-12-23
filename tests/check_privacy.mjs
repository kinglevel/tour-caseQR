// Refuse account names, home directories, private addresses and keys in tracked files.
// The rule is in AGENTS.md. This check knows no real name: it looks for the shapes they take.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

const skip = /^(package-lock\.json|deploy\/licenses\/|LICENSE$)|\.(png|jpg|jpeg|webp|ico|woff2?|wasm|zip|whl)$/;
const allowed = [
  /noreply/,
  /@(example\.(com|org|net|invalid)|[a-z0-9.-]+\.example)$/,
  /^git@github\.com$/,
];
const rules = [
  ["home directory", /(?:\/Users\/|\/home\/|[A-Za-z]:\\+Users\\+)(?!pyodide\b|runner\b|<)[A-Za-z0-9._-]+/g],
  ["account at host or e-mail address", /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/g],
  ["private key", /-----BEGIN [A-Z ]*PRIVATE KEY-----/g],
  ["network address", /(?<![\d.=@v])(?!127\.|0\.0\.0\.0|255\.)(?:\d{1,3}\.){3}\d{1,3}(?![\d.])/g],
];
const git = (...args) =>
  execFileSync("git", args, { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
let listed;
try {
  listed = git("ls-files", "-z");
} catch {
  // A copy without its history, as the gate test makes. The checkout itself is checked.
  console.log("Privacy check skipped outside a git checkout.");
  process.exit(0);
}
const files = listed.split("\0").filter((file) => file && !skip.test(file));
const found = [];
for (const file of files) {
  let text;
  try {
    text = readFileSync(file, "utf8");
  } catch {
    continue; // deleted in the working tree
  }
  text.split("\n").forEach((line, index) => {
    for (const [kind, pattern] of rules)
      for (const [match] of line.matchAll(pattern)) {
        if (kind.startsWith("account") && allowed.some((ok) => ok.test(match))) continue;
        if (kind === "network address" && /==|version|[0-9]\.[0-9]+\.[0-9]+\.[0-9]+["']?\s*[,)]/i.test(line)) continue;
        // Report the place, never the value.
        found.push(`${file}:${index + 1}: ${kind}`);
      }
  });
}
// The newest commit must not carry a personal address either. A pull request run checks out
// a temporary merge commit that the host writes, so the push run is the one that counts.
if (process.env.GITHUB_EVENT_NAME !== "pull_request")
  for (const address of git("log", "-1", "--format=%ae%n%ce").trim().split("\n"))
    if (!/noreply/.test(address)) found.push("HEAD commit: author or committer address is not a noreply address");
if (found.length) {
  console.error(found.join("\n"));
  console.error("Remove these before committing. See AGENTS.md.");
  process.exit(1);
}
console.log(`No account names, home directories, private addresses or keys in ${files.length} tracked files.`);
