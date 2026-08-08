const { app, BrowserWindow, dialog, ipcMain } = require('electron')
const fs = require('fs')
const path = require('path')
const { spawn } = require('child_process')

const repoRoot = path.join(__dirname, '..', '..')

function resolvePythonExecutable() {
  const candidates = [
    path.join(repoRoot, '.venv', 'bin', 'python'),
    path.join(repoRoot, '.venv', 'bin', 'python3'),
    path.join(repoRoot, 'venv', 'bin', 'python'),
    path.join(repoRoot, 'venv', 'bin', 'python3'),
    'python3',
  ]
  for (const candidate of candidates) {
    if (candidate === 'python3' || fs.existsSync(candidate)) {
      return candidate
    }
  }
  return 'python3'
}

function createWindow() {
  const win = new BrowserWindow({
    width: 900,
    height: 640,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  })
  win.loadFile(path.join(__dirname, 'renderer', 'index.html'))
}

ipcMain.handle('pick-folders', async () => {
  const result = await dialog.showOpenDialog({
    properties: ['openDirectory', 'multiSelections'],
  })
  return result.canceled ? [] : result.filePaths
})

ipcMain.handle('run-sync', async (_event, payload) => {
  const sidecar = path.join(__dirname, '..', 'sidecar', 'sync.py')
  const python = resolvePythonExecutable()
  return new Promise((resolve, reject) => {
    const child = spawn(python, [sidecar, JSON.stringify(payload)], {
      cwd: repoRoot,
      env: {
        ...process.env,
        PYTHONPATH: path.join(repoRoot, 'src'),
      },
    })
    let stdout = ''
    let stderr = ''
    child.stdout.on('data', (chunk) => {
      stdout += chunk.toString()
    })
    child.stderr.on('data', (chunk) => {
      stderr += chunk.toString()
    })
    child.on('close', (code) => {
      if (code !== 0) {
        const hint =
          stderr.includes('ModuleNotFoundError') || stderr.includes('No module named')
            ? `\n\nUse the project virtualenv: cd ${repoRoot} && pip install -e ".[audio]"`
            : ''
        reject(new Error((stderr || stdout || `Sidecar exited with code ${code}`) + hint))
        return
      }
      try {
        resolve(JSON.parse(stdout.trim() || '{}'))
      } catch (err) {
        reject(err)
      }
    })
  })
})

app.whenReady().then(() => {
  createWindow()
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow()
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit()
})
