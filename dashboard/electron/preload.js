const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
    platform: process.platform,
    // Add window control functions
    minimizeWindow: () => ipcRenderer.send('minimize-window'),
    maximizeWindow: () => ipcRenderer.send('maximize-window'),
    closeWindow: () => ipcRenderer.send('close-window'),
    // Check if window is maximized
    isMaximized: () => ipcRenderer.invoke('is-maximized'),
    onMaximizeChange: (callback) => {
        ipcRenderer.on('window-maximized', (event, isMaximized) => callback(isMaximized));
    }
});