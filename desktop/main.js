"use strict";

const { app, BrowserWindow, dialog, ipcMain, Menu, shell } = require("electron");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");

const APP_VERSION = app.getVersion();
const API_URL = "http://127.0.0.1:8000";
const UI_URL = "http://127.0.0.1:3000";
let backend = null;
let frontend = null;
let mainWindow = null;
let stopping = false;
const hasInstanceLock = app.requestSingleInstanceLock();
if (!hasInstanceLock) app.quit();
app.on("second-instance", () => {
  if (mainWindow) {
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.focus();
  }
});

function packagedResource(...parts) {
  return path.join(process.resourcesPath, ...parts);
}

function requestOk(url, timeout = 1000) {
  return new Promise((resolve) => {
    const req = http.get(url, (res) => { res.resume(); resolve(res.statusCode >= 200 && res.statusCode < 500); });
    req.setTimeout(timeout, () => { req.destroy(); resolve(false); });
    req.on("error", () => resolve(false));
  });
}

async function waitFor(url, child, label, ms = 20000) {
  const deadline = Date.now() + ms;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) throw new Error(`${label} exited with code ${child.exitCode}.`);
    if (await requestOk(url)) return;
    await new Promise((r) => setTimeout(r, 300));
  }
  throw new Error(`${label} did not become ready at ${url}. Check logs in ${app.getPath("logs")}.`);
}

function spawnOwned(command, args, options, label) {
  const child = spawn(command, args, { ...options, stdio: ["ignore", "pipe", "pipe"], windowsHide: true });
  const logStream = fs.createWriteStream(path.join(app.getPath("logs"), `${label.toLowerCase()}-process.log`), { flags: "a", mode: 0o600 });
  child.stdout.pipe(logStream);
  child.stderr.pipe(logStream);
  child.once("exit", () => logStream.end());
  child.on("error", (error) => {
    if (!stopping) dialog.showErrorBox(`${label} error`, error.message);
  });
  return child;
}

async function startServices() {
  const userData = app.getPath("userData");
  const dataDir = path.join(userData, "data");
  const logsDir = app.getPath("logs");
  fs.mkdirSync(dataDir, { recursive: true, mode: 0o700 });
  fs.mkdirSync(logsDir, { recursive: true, mode: 0o700 });

  if (await requestOk(`${API_URL}/api/v1/health`)) {
    throw new Error("Port 8000 is already serving an API. HardwareAI will not attach to or terminate a process it did not start.");
  }
  if (await requestOk(UI_URL)) {
    throw new Error("Port 3000 is already serving a web application. Close the other application before starting HardwareAI.");
  }

  const backendPath = packagedResource("backend", "hardwareai-backend");
  if (!fs.existsSync(backendPath)) throw new Error("The packaged FastAPI backend is missing. Rebuild the Linux installer.");
  backend = spawnOwned(backendPath, [], {
    env: {
      ...process.env,
      HARDWAREAI_HOST: "127.0.0.1",
      HARDWAREAI_PORT: "8000",
      HARDWAREAI_DATA_DIR: dataDir,
      HARDWAREAI_LOGS_DIR: logsDir,
      HARDWAREAI_DATABASE_URL: `sqlite:///${path.join(dataDir, "hardware_ai.db")}`,
      HARDWAREAI_CORS_ORIGINS: '["http://127.0.0.1:3000"]',
      PYTHONUNBUFFERED: "1"
    }
  }, "Backend");
  await waitFor(`${API_URL}/api/v1/health`, backend, "Backend");

  const frontendDir = packagedResource("frontend");
  const serverPath = path.join(frontendDir, "server.js");
  if (!fs.existsSync(serverPath)) throw new Error("The packaged Next.js server is missing. Rebuild the Linux installer.");
  frontend = spawnOwned(process.execPath, [serverPath], {
    cwd: frontendDir,
    env: { ...process.env, ELECTRON_RUN_AS_NODE: "1", HOSTNAME: "127.0.0.1", PORT: "3000", NODE_ENV: "production" }
  }, "Frontend");
  await waitFor(UI_URL, frontend, "Frontend");
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280, height: 850, minWidth: 900, minHeight: 640,
    title: `HardwareAI ${APP_VERSION}`,
    icon: path.join(__dirname, "assets", "icon.png"),
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith("https://")) shell.openExternal(url);
    return { action: "deny" };
  });
  mainWindow.webContents.on("will-navigate", (event, url) => {
    if (!url.startsWith(UI_URL)) event.preventDefault();
  });
  mainWindow.webContents.on("did-fail-load", (_event, code, description) => {
    if (!stopping) dialog.showErrorBox("HardwareAI could not load", `${description} (${code}). Check the application logs and restart HardwareAI.`);
  });
  mainWindow.loadURL(UI_URL);
}

function showAbout() {
  return dialog.showMessageBox(mainWindow, {
  type: "info", title: "About HardwareAI", message: "HardwareAI", detail: `Offline-first Linux hardware intelligence assistant\nVersion ${APP_VERSION}`
  });
}
ipcMain.handle("app:info", () => ({ name: "HardwareAI", version: APP_VERSION }));
ipcMain.handle("app:about", showAbout);

function stopChild(child) {
  if (!child || child.exitCode !== null) return Promise.resolve();
  return new Promise((resolve) => {
    const timer = setTimeout(() => { child.kill("SIGKILL"); resolve(); }, 4000);
    child.once("exit", () => { clearTimeout(timer); resolve(); });
    child.kill("SIGTERM");
  });
}

if (hasInstanceLock) app.whenReady().then(async () => {
  app.setAppUserModelId("io.hardwareai.desktop");
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    { label: "File", submenu: [{ role: "close" }] },
    { label: "Edit", submenu: [{ role: "undo" }, { role: "redo" }, { type: "separator" }, { role: "cut" }, { role: "copy" }, { role: "paste" }, { role: "selectAll" }] },
    { label: "View", submenu: [{ role: "reload" }, { role: "togglefullscreen" }, { role: "zoomIn" }, { role: "zoomOut" }, { role: "resetZoom" }] },
    { label: "Help", submenu: [{ label: "About HardwareAI", click: showAbout }] }
  ]));
  try { await startServices(); createWindow(); }
  catch (error) {
    dialog.showErrorBox("HardwareAI startup failed", `${error.message}\n\nConfirm that Ollama is installed and running. The app does not download models or use cloud AI automatically.`);
    app.quit();
  }
});

app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
app.on("before-quit", (event) => {
  if (stopping) return;
  stopping = true;
  event.preventDefault();
  Promise.all([stopChild(frontend), stopChild(backend)]).finally(() => app.exit(0));
});
app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
