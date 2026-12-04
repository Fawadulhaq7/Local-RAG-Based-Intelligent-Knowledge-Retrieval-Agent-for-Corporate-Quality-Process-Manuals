@echo off
rem Double-click to start the demo: checks Ollama, builds the page, starts the server, opens the browser.
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set HF_HUB_DISABLE_PROGRESS_BARS=1
set TRANSFORMERS_VERBOSITY=error
rem work fully offline: the embedding model is already in the local cache
set HF_HUB_OFFLINE=1
set TRANSFORMERS_OFFLINE=1

where ollama >nul 2>nul || if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "PATH=%LOCALAPPDATA%\Programs\Ollama;%PATH%"
curl -s http://127.0.0.1:11434 >nul 2>nul || (echo Starting Ollama... & start "" /min ollama serve & timeout /t 4 >nul)

ollama list | findstr /c:"llama3.2:3b" >nul || ollama pull llama3.2:3b
ollama list | findstr /c:"qwen2.5:7b" >nul || ollama pull qwen2.5:7b

".venv\Scripts\python.exe" site\build_site.py
".venv\Scripts\python.exe" server.py
pause
