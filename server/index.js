// The retired Express entry point remains in Git at c7d5ec5.
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const result = spawnSync(
  "powershell.exe",
  ["-NoProfile", "-File", path.join(__dirname, "..", "Start.ps1")],
  { stdio: "inherit" },
);
if (result.error) console.error(result.error.message);
process.exitCode = result.status ?? 1;
