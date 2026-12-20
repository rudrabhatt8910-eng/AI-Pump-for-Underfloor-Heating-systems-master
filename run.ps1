# ============================================================
#  One-Click Launcher for AI Underfloor Heating System
#  Usage:  .\run.ps1
#          .\run.ps1 -Steps 5000
# ============================================================
param(
    [int]$Steps = 500
)

$python = ".\venv\Scripts\python.exe"
$port   = 50000

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  AI Underfloor Heating System - Launcher" -ForegroundColor Cyan
Write-Host "  Target: 22 C  |  Steps: $Steps" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# ── Step 1: Kill any leftover python processes on port 50000 ──
$existing = netstat -ano | Select-String ":$port\s"
if ($existing) {
    $pid_ = ($existing -split '\s+')[-1]
    Write-Host "[Launcher] Port $port in use by PID $pid_ - killing it..." -ForegroundColor Yellow
    Stop-Process -Id $pid_ -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
}

# ── Step 2: Start main.py (AI Server) in background ──
Write-Host "[Launcher] Starting AI server (main.py)..." -ForegroundColor Green
$aiProc = Start-Process -PassThru -WindowStyle Normal -FilePath "powershell" `
    -ArgumentList "-NoExit", "-Command", `
    "cd '$PWD'; Write-Host '=== AI SERVER ===' -ForegroundColor Cyan; & '$python' main.py -model torch_dqn -env shtl1"

# ── Step 3: Wait until port 50000 is actually LISTENING ──
Write-Host "[Launcher] Waiting for AI server to open port $port ..." -ForegroundColor Yellow
$ready = $false
for ($i = 1; $i -le 30; $i++) {
    Start-Sleep -Milliseconds 500
    $listening = netstat -ano | Select-String "127.0.0.1:$port\s+0.0.0.0:0\s+LISTENING"
    if ($listening) {
        $ready = $true
        Write-Host "[Launcher] Port $port is READY!" -ForegroundColor Green
        break
    }
    Write-Host "[Launcher] Waiting... ($i/30)" -ForegroundColor DarkGray
}

if (-not $ready) {
    Write-Host "[Launcher] ERROR: AI server did not start in time. Check the AI window for errors." -ForegroundColor Red
    exit 1
}

# ── Step 4: Run mock_simulator.py in THIS window ──
Write-Host ""
Write-Host "[Launcher] Starting simulator for $Steps steps..." -ForegroundColor Green
Write-Host ""
& $python mock_simulator.py --steps $Steps
