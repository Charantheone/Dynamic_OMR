import { app, BrowserWindow, ipcMain, dialog } from "electron";
import path from "node:path";
import fs from "node:fs";
import { spawn, ChildProcessByStdio } from "node:child_process";
import crypto from "node:crypto";
import http from "node:http";
import type { Readable } from "node:stream";

type BackendHealth = {
  status: "ok" | "error";
  service: string;
  version: string;
  database: "ok" | "error";
  timestamp: string;
  message?: string;
};

const APP_NAME = "OMREvaluation";
const BACKEND_HOST = "127.0.0.1";
const BACKEND_PORT = 8000;
const BACKEND_URL = `http://${BACKEND_HOST}:${BACKEND_PORT}`;

function getAppIconPath(): string {
  const candidates = [
    path.join(process.resourcesPath, "icon.png"),
    path.join(process.resourcesPath, "resources", "icon.png"),
    path.resolve(__dirname, "..", "resources", "icon.png"),
    path.resolve(__dirname, "..", "Logo", "LOgo.JPG"),
  ];
  return candidates.find((p) => fs.existsSync(p)) ?? candidates[candidates.length - 1];
}
let mainWindow: BrowserWindow | null = null;
let backendProcess: ChildProcessByStdio<null, Readable, Readable> | null = null;
let backendToken = "";
let backendLogStream: fs.WriteStream | null = null;

function getDataDir(): string {
  const base = process.env.LOCALAPPDATA || app.getPath("appData");
  const dir = path.join(base, APP_NAME);
  fs.mkdirSync(dir, { recursive: true });
  for (const sub of ["database", "Exams", "Backups", "Logs", "Temp", "Config"]) {
    fs.mkdirSync(path.join(dir, sub), { recursive: true });
  }
  return dir;
}

function getBackendCommand(dataDir: string): { cmd: string; args: string[]; cwd: string } {
  const packagedExe = path.join(process.resourcesPath, "python-engine", "omr-engine.exe");
  if (app.isPackaged && fs.existsSync(packagedExe)) {
    return { cmd: packagedExe, args: [], cwd: path.dirname(packagedExe) };
  }
  const projectRoot = path.resolve(__dirname, "..");
  const venvPython = path.join(projectRoot, "python-engine", ".venv", "Scripts", "python.exe");
  const pythonCmd = fs.existsSync(venvPython) ? venvPython : "py";
  const args = fs.existsSync(venvPython)
    ? ["-m", "uvicorn", "app.main:app", "--host", BACKEND_HOST, "--port", String(BACKEND_PORT)]
    : ["-3.14", "-m", "uvicorn", "app.main:app", "--host", BACKEND_HOST, "--port", String(BACKEND_PORT)];
  return { cmd: pythonCmd, args, cwd: path.join(projectRoot, "python-engine") };
}

function startBackend(dataDir: string) {
  if (backendProcess) return;
  backendToken = crypto.randomBytes(32).toString("hex");
  const logPath = path.join(dataDir, "Logs", "backend.log");
  backendLogStream = fs.createWriteStream(logPath, { flags: "a" });
  const { cmd, args, cwd } = getBackendCommand(dataDir);
  backendLogStream.write(`\n[${new Date().toISOString()}] starting backend: ${cmd} ${args.join(" ")}\n`);
  backendProcess = spawn(cmd, args, {
    cwd,
    env: {
      ...process.env,
      OMR_DATA_DIR: dataDir,
      OMR_BACKEND_HOST: BACKEND_HOST,
      OMR_BACKEND_PORT: String(BACKEND_PORT),
      OMR_APP_TOKEN: backendToken,
      OMR_ENV: app.isPackaged ? "production" : "development"
    },
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true
  });
  backendProcess.stdout.on("data", (d) => backendLogStream?.write(d));
  backendProcess.stderr.on("data", (d) => backendLogStream?.write(d));
  backendProcess.on("exit", (code, signal) => {
    backendLogStream?.write(`[${new Date().toISOString()}] backend exited code=${code} signal=${signal}\n`);
    backendProcess = null;
  });
}

function stopBackend() {
  if (!backendProcess) return;
  try {
    backendProcess.kill();
  } catch {
    // ignore
  }
  backendProcess = null;
  backendLogStream?.end();
  backendLogStream = null;
}

function httpGetJson<T>(urlPath: string): Promise<T> {
  return new Promise((resolve, reject) => {
    const req = http.request(
      {
        hostname: BACKEND_HOST,
        port: BACKEND_PORT,
        path: urlPath,
        method: "GET",
        headers: { "X-App-Token": backendToken }
      },
      (res) => {
        let data = "";
        res.on("data", (c) => (data += c));
        res.on("end", () => {
          try {
            const parsed = JSON.parse(data || "{}");
            if (res.statusCode && res.statusCode >= 200 && res.statusCode < 300) resolve(parsed as T);
            else reject(new Error(parsed?.detail || parsed?.message || `HTTP ${res.statusCode}`));
          } catch (e) {
            reject(e);
          }
        });
      }
    );
    req.on("error", reject);
    req.setTimeout(3000, () => { req.destroy(new Error("Health check timeout")); });
    req.end();
  });
}

function backendRequest(opts: { method: string; path: string; body?: unknown; sessionToken?: string }, attempt = 0): Promise<any> {
  const method = (opts.method || "GET").toUpperCase();
  const allowed = ["GET", "POST", "PUT", "PATCH", "DELETE"];
  if (!allowed.includes(method)) return Promise.reject(new Error("Method not allowed"));
  if (!opts.path.startsWith("/api/")) return Promise.reject(new Error("Invalid API path"));
  const headers: Record<string, string> = { "X-App-Token": backendToken, Accept: "application/json" };
  if (opts.sessionToken) headers["X-Session-Token"] = opts.sessionToken;
  let body: string | undefined;
  if (opts.body !== undefined) {
    body = JSON.stringify(opts.body);
    headers["Content-Type"] = "application/json";
    headers["Content-Length"] = Buffer.byteLength(body).toString();
  }
  return new Promise((resolve, reject) => {
    const req = http.request({ hostname: BACKEND_HOST, port: BACKEND_PORT, path: opts.path, method, headers }, (res) => {
      let data = "";
      res.on("data", (c) => (data += c));
      res.on("end", () => {
        let parsed: any = null;
        try { parsed = data ? JSON.parse(data) : null; } catch { parsed = data; }
        if (res.statusCode && res.statusCode >= 200 && res.statusCode < 300) resolve(parsed);
        else {
          const msg = (parsed && (parsed.detail || parsed.message)) || `HTTP ${res.statusCode}`;
          reject(new Error(typeof msg === "string" ? msg : JSON.stringify(msg)));
        }
      });
    });
    req.on("error", (err: any) => {
      const code = err?.code;
      if ((code === "ECONNREFUSED" || code === "ECONNRESET") && attempt < 20) {
        setTimeout(() => { backendRequest(opts, attempt + 1).then(resolve).catch(reject); }, 500);
        return;
      }
      reject(err);
    });
    req.setTimeout(10000, () => req.destroy(new Error("Backend request timeout")));
    if (body) req.write(body);
    req.end();
  });
}

async function createWindow() {
  const dataDir = getDataDir();
  startBackend(dataDir);

  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1100,
    minHeight: 700,
    show: false,
    title: "Dynamic OMR Evaluation System",
    icon: getAppIconPath(),
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false
    }
  });

  mainWindow.once("ready-to-show", () => mainWindow?.show());
  mainWindow.webContents.on("preload-error", (_event, preloadPath, error) => {
    console.error("Preload error:", preloadPath, error);
  });
  mainWindow.on("closed", () => { mainWindow = null; });

  const devUrl = process.env.VITE_DEV_SERVER_URL;
  if (devUrl) {
    const loadWithRetry = async (retries = 20, delayMs = 500): Promise<void> => {
      try {
        await mainWindow?.loadURL(devUrl);
      } catch (err) {
        if (retries <= 0) throw err;
        await new Promise((r) => setTimeout(r, delayMs));
        return loadWithRetry(retries - 1, delayMs);
      }
    };
    await loadWithRetry();
  } else {
    const indexPath = path.resolve(__dirname, "../dist-renderer/index.html");
    await mainWindow.loadFile(indexPath);
  }
}

function registerIpc() {
  ipcMain.handle("app:get-info", async () => {
    return {
      name: "Dynamic OMR Evaluation System",
      version: app.getVersion(),
      dataDir: getDataDir(),
      backendUrl: BACKEND_URL
    };
  });

  ipcMain.handle("backend:health", async (): Promise<BackendHealth> => {
    try {
      return await httpGetJson<BackendHealth>("/api/health");
    } catch (e) {
      return {
        status: "error",
        service: "backend",
        version: "unknown",
        database: "error",
        timestamp: new Date().toISOString(),
        message: e instanceof Error ? e.message : "Backend unavailable"
      };
    }
  });

  ipcMain.handle("backend:request", async (_evt, payload: { method: string; path: string; body?: unknown; sessionToken?: string }) => {
    if (!payload || typeof payload.path !== "string") throw new Error("Invalid request");
    return backendRequest(payload);
  });

  ipcMain.handle("dialog:open-file", async (_evt, options: { filters?: { name: string; extensions: string[] }[] }) => {
    const res = await dialog.showOpenDialog(mainWindow!, {
      properties: ["openFile"],
      filters: options?.filters || [{ name: "Files", extensions: ["xlsx", "pdf", "jpg", "jpeg", "png"] }]
    });
    if (res.canceled || !res.filePaths[0]) return null;
    const filePath = res.filePaths[0];
    const buf = fs.readFileSync(filePath);
    return { name: path.basename(filePath), path: filePath, dataBase64: buf.toString("base64") };
  });

  ipcMain.handle("dialog:save-file", async (_evt, options: { defaultPath?: string; filters?: { name: string; extensions: string[] }[]; dataBase64: string }) => {
    const res = await dialog.showSaveDialog(mainWindow!, {
      defaultPath: options?.defaultPath || "export.xlsx",
      filters: options?.filters || [{ name: "Excel", extensions: ["xlsx"] }]
    });
    if (res.canceled || !res.filePath) return null;
    fs.writeFileSync(res.filePath, Buffer.from(options.dataBase64, "base64"));
    return { path: res.filePath };
  });
}

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });

  app.whenReady().then(async () => {
    registerIpc();
    await createWindow();
  });

  app.on("before-quit", () => stopBackend());
  app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
  app.on("activate", async () => { if (BrowserWindow.getAllWindows().length === 0) await createWindow(); });
}
