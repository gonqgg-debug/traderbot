/**
 * PM2 process file for Oscar (bare metal).
 * Usage: pm2 start ecosystem.config.js
 *
 * Loads `.env` from repo root so processes get the same variables as run_scanner.sh (API also uses dotenv in api.py).
 */
const fs = require("fs");
const path = require("path");

function loadDotEnv(filePath) {
  const out = {};
  if (!fs.existsSync(filePath)) return out;
  for (const line of fs.readFileSync(filePath, "utf8").split("\n")) {
    const t = line.trim();
    if (!t || t.startsWith("#")) continue;
    const eq = t.indexOf("=");
    if (eq <= 0) continue;
    const key = t.slice(0, eq).trim();
    let val = t.slice(eq + 1).trim();
    if (
      (val.startsWith('"') && val.endsWith('"')) ||
      (val.startsWith("'") && val.endsWith("'"))
    ) {
      val = val.slice(1, -1);
    }
    out[key] = val;
  }
  return out;
}

const repoRoot = __dirname;
const envFromFile = loadDotEnv(path.join(repoRoot, ".env"));
const baseEnv = {
  ...envFromFile,
  MEMORY_DB_PATH:
    envFromFile.MEMORY_DB_PATH ||
    "/root/polymarket_bot/data/openclaw_memory.db",
};

module.exports = {
  apps: [
    {
      name: "oscar-api",
      script: "api.py",
      cwd: "/root/polymarket_bot",
      interpreter: "/root/polymarket_bot/venv/bin/python",
      env: {
        ...baseEnv,
        MEMORY_DB_PATH: baseEnv.MEMORY_DB_PATH,
      },
    },
    {
      name: "oscar-scanner",
      cwd: "/root/polymarket_bot",
      script: "skills/market_scanner/market_scanner.py",
      interpreter: "/root/polymarket_bot/venv/bin/python",
      // Scanner loops internally (SCAN_INTERVAL_SEC, default 300s); do not use cron_restart here.
      autorestart: true,
      env: {
        ...baseEnv,
        MEMORY_DB_PATH: baseEnv.MEMORY_DB_PATH,
      },
    },
    {
      name: "oscar-optimizer",
      script: "autoresearch/optimizer.py",
      cwd: "/root/polymarket_bot",
      interpreter: "/root/polymarket_bot/venv/bin/python",
      args: "5",
      cron_restart: "0 2 * * *",
      autorestart: false,
      env: {
        ...baseEnv,
        MEMORY_DB_PATH: baseEnv.MEMORY_DB_PATH,
      },
    },
  ],
};
