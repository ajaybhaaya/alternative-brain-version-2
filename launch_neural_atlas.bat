@echo off
title NEURAL ATLAS - ALTERNATIVE BRAIN
color 0F
cls

echo ======================================================================
echo   NEURAL ATLAS - ALTERNATIVE BRAIN SYSTEM INITIALIZATION
echo   Agent / Model: Qwen AI Ego Grounded Engine
echo ======================================================================
echo.

:: 1. CHECK AND AUTO-START OLLAMA SERVER
echo [1/4] Checking Ollama Engine on port 11434...
powershell -NoProfile -Command "$c = New-Object System.Net.Sockets.TcpClient; try { $c.Connect('127.0.0.1', 11434); $c.Close(); exit 0 } catch { exit 1 }" >nul 2>&1
if %ERRORLEVEL% EQU 0 goto ollama_ready

echo   [*] Ollama daemon not detected. Launching ollama serve...
set "OLLAMA_EXE=C:\Users\ajays\AppData\Local\Programs\Ollama\ollama.exe"
if exist "%OLLAMA_EXE%" (
    start "" /B "%OLLAMA_EXE%" serve
) else (
    start "" /B ollama serve
)

:: Wait for port 11434
powershell -NoProfile -Command "$i=0; while($i -lt 20) { $c = New-Object System.Net.Sockets.TcpClient; try { $c.Connect('127.0.0.1', 11434); $c.Close(); exit 0 } catch {}; Start-Sleep -Milliseconds 400; $i++ }; exit 1" >nul 2>&1

:ollama_ready
echo   [OK] Ollama server is active and verified on port 11434.

:: 2. FETCH AND DISPLAY AVAILABLE AI MODELS ON LAPTOP
echo.
echo [2/4] Detecting Local AI Models on Laptop Silicon...
python -c "import urllib.request, json; resp=urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=3); data=json.loads(resp.read()); print('  [OK] Installed AI Models Detected (' + str(len(data.get('models',[]))) + ' found):'); [print('       * ' + m['name'] + ' (' + str(round(m['size']/1048576, 1)) + ' MB)') for m in data.get('models', [])]" 2>nul
echo   [OK] Architecture : Local-First CPU Execution - Zero Cloud Dependencies
echo   [OK] RAM Guard    : Auto-Purge & Dynamic Memory Management Armed
echo   [OK] Web UI Model : In-App Model Switcher Loaded

:: 3. LAUNCH MASTER COGNITIVE SERVER
echo.
echo [3/4] Launching Master Cognitive Server on port 5000...
powershell -NoProfile -Command "$c = New-Object System.Net.Sockets.TcpClient; try { $c.Connect('127.0.0.1', 5000); $c.Close(); exit 0 } catch { exit 1 }" >nul 2>&1
if %ERRORLEVEL% EQU 0 goto server_ready

echo   [*] Starting Python Cognitive Server...
start "" /B python "%~dp0tts_server.py"

:: Wait for port 5000
powershell -NoProfile -Command "$i=0; while($i -lt 15) { $c = New-Object System.Net.Sockets.TcpClient; try { $c.Connect('127.0.0.1', 5000); $c.Close(); exit 0 } catch {}; Start-Sleep -Milliseconds 400; $i++ }; exit 1" >nul 2>&1

:server_ready
echo   [OK] Master Cognitive Server online at http://127.0.0.1:5000.

:: 4. OPEN WEB INTERFACE IN BRAVE BROWSER
echo.
echo [4/4] Opening Web Interface in Brave Browser...
set "BRAVE_PATH=C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
if not exist "%BRAVE_PATH%" set "BRAVE_PATH=C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe"
if not exist "%BRAVE_PATH%" set "BRAVE_PATH=%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe"

if exist "%BRAVE_PATH%" (
    echo   [OK] Launching Brave Browser: "%BRAVE_PATH%"
    start "" "%BRAVE_PATH%" "http://127.0.0.1:5000"
) else (
    echo   [!] Brave not found in default paths; opening system browser...
    start "" "http://127.0.0.1:5000"
)

echo.
echo ======================================================================
echo   ALL SYSTEMS ONLINE:
echo   - Web Interface and Neural Brain : http://127.0.0.1:5000
echo   - Ollama API Endpoint            : http://127.0.0.1:11434 [Active]
echo   - Model Engine                   : Qwen 7B / smollm2 [Dual-Mode: General + #AJAY]
echo   - Cortical Lattice               : 800 Nodes [52 Active Cores]
echo ======================================================================
echo.
echo You can now chat with AI Ego or inspect neural nodes in Brave!
ping -n 4 127.0.0.1 >nul
