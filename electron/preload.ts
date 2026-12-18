import { contextBridge, ipcRenderer } from "electron";

contextBridge.exposeInMainWorld("omrApi", {
  getAppInfo: () => ipcRenderer.invoke("app:get-info"),
  getBackendHealth: () => ipcRenderer.invoke("backend:health"),
  request: (payload: { method: string; path: string; body?: unknown; sessionToken?: string }) =>
    ipcRenderer.invoke("backend:request", payload),
  openFile: (options?: { filters?: { name: string; extensions: string[] }[] }) =>
    ipcRenderer.invoke("dialog:open-file", options || {}),
  saveFile: (options: { defaultPath?: string; filters?: { name: string; extensions: string[] }[]; dataBase64: string }) =>
    ipcRenderer.invoke("dialog:save-file", options)
});
