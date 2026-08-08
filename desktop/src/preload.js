const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('djDesktop', {
  pickFolders: () => ipcRenderer.invoke('pick-folders'),
  runSync: (payload) => ipcRenderer.invoke('run-sync', payload),
})
