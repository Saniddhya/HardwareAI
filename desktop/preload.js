"use strict";

const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("hardwareAI", Object.freeze({
  getAppInfo: () => ipcRenderer.invoke("app:info"),
  showAbout: () => ipcRenderer.invoke("app:about")
}));
