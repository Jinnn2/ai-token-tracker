const { app, BrowserWindow, Menu, Tray, nativeImage, shell } = require('electron');
const path = require('path');
const { spawn, exec } = require('child_process');
const http = require('http');

let mainWindow = null;
let tray = null;
let pythonProcess = null;
const PORT = 8765;
const APP_URL = `http://127.0.0.1:${PORT}`;

// Check if backend port is already open
function checkPort(port, callback) {
  const req = http.get(`http://127.0.0.1:${port}/api/ping`, (res) => {
    callback(res.statusCode === 200);
  });
  req.on('error', () => {
    callback(false);
  });
  req.setTimeout(2000, () => {
    req.destroy();
    callback(false);
  });
}

// Start Python Backend
function startPythonBackend(callback) {
  checkPort(PORT, (isRunning) => {
    if (isRunning) {
      console.log(`Backend is already running on port ${PORT}`);
      callback();
      return;
    }

    console.log('Starting Python backend...');
    const pythonScript = path.join(__dirname, 'server.py');
    pythonProcess = spawn('python', [pythonScript, '--no-browser', `--port=${PORT}`], {
      cwd: __dirname,
      stdio: 'ignore',
      detached: false
    });

    pythonProcess.on('error', (err) => {
      console.error('Failed to start python backend:', err);
    });

    // Poll until ready
    let attempts = 0;
    const interval = setInterval(() => {
      attempts++;
      checkPort(PORT, (ready) => {
        if (ready || attempts > 20) {
          clearInterval(interval);
          callback();
        }
      });
    }, 300);
  });
}

function createWindow() {
  const iconPath = path.join(__dirname, 'icon.png');

  mainWindow = new BrowserWindow({
    width: 1024,
    height: 710,
    minWidth: 900,
    minHeight: 580,
    center: true,
    title: 'Antigravity Token Tracker',
    icon: iconPath,
    backgroundColor: '#0b0f17',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true
    },
    autoHideMenuBar: true,
    show: false
  });

  // Load App URL
  mainWindow.loadURL(APP_URL);

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  // Open external links in default browser
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('http:') || url.startsWith('https:')) {
      shell.openExternal(url);
    }
    return { action: 'deny' };
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  // Setup App Menu & Shortcuts
  const menuTemplate = [
    {
      label: '视图 (View)',
      submenu: [
        { label: '重新加载 (Reload)', accelerator: 'CmdOrCtrl+R', click: () => mainWindow && mainWindow.reload() },
        { label: '强制刷新 (Force Reload)', accelerator: 'CmdOrCtrl+Shift+R', click: () => mainWindow && mainWindow.webContents.reloadIgnoringCache() },
        { type: 'separator' },
        { label: '切换开发者工具 (DevTools)', accelerator: 'F12', click: () => mainWindow && mainWindow.webContents.toggleDevTools() },
        { type: 'separator' },
        { label: '实际大小', accelerator: 'CmdOrCtrl+0', role: 'resetZoom' },
        { label: '放大', accelerator: 'CmdOrCtrl+Plus', role: 'zoomIn' },
        { label: '缩小', accelerator: 'CmdOrCtrl+-', role: 'zoomOut' }
      ]
    },
    {
      label: '窗口 (Window)',
      submenu: [
        { label: '最小化', role: 'minimize' },
        { label: '关闭', role: 'close' }
      ]
    }
  ];

  Menu.setApplicationMenu(Menu.buildFromTemplate(menuTemplate));
}

function createTray() {
  const iconPath = path.join(__dirname, 'icon.png');
  const trayIcon = nativeImage.createFromPath(iconPath).resize({ width: 18, height: 18 });

  tray = new Tray(trayIcon);
  tray.setToolTip('Antigravity Token Tracker');

  const contextMenu = Menu.buildFromTemplate([
    {
      label: '⚡ 显示看板 (Open Dashboard)',
      click: () => {
        if (mainWindow) {
          if (mainWindow.isMinimized()) mainWindow.restore();
          mainWindow.focus();
        } else {
          createWindow();
        }
      }
    },
    {
      label: '🔄 刷新数据 (Refresh)',
      click: () => {
        if (mainWindow) mainWindow.reload();
      }
    },
    { type: 'separator' },
    {
      label: '🚪 退出 (Exit)',
      click: () => {
        app.quit();
      }
    }
  ]);

  tray.setContextMenu(contextMenu);
  tray.on('double-click', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    } else {
      createWindow();
    }
  });
}

// Single instance lock
const gotTheLock = app.requestSingleInstanceLock();

if (!gotTheLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });

  app.whenReady().then(() => {
    startPythonBackend(() => {
      createWindow();
      createTray();
    });

    app.on('activate', () => {
      if (BrowserWindow.getAllWindows().length === 0) {
        createWindow();
      }
    });
  });
}

// Cleanup on quit
app.on('will-quit', () => {
  if (pythonProcess) {
    try {
      pythonProcess.kill();
    } catch (e) {}
  }
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});
