# Clip Studio installer for Windows. Safe to run again: it skips what is already there.
# Run in PowerShell:
#   irm https://raw.githubusercontent.com/JannieSA/Claude-Skills/main/Clip-Studio/install/install-windows.ps1 | iex
# Installs for the current user, system-wide, so other skills can use the same tools:
#   Python, FFmpeg, yt-dlp, Deno, whisper.cpp, Claude Code, and the clip-studio + python-setup plugins.
& {
$ErrorActionPreference = 'Continue'
function Step($t) { Write-Host "`n== $t ==" -ForegroundColor Cyan }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine') }
function Has($name) { Refresh-Path; [bool](Get-Command $name -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\python' }) }
function Winget($id) {
  winget install --id $id -e --accept-source-agreements --accept-package-agreements --silent --disable-interactivity | Out-Host
}

Write-Host 'Clip Studio setup: this takes about 5-15 minutes.' -ForegroundColor Green

Step 'Windows app installer (winget)'
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
  Write-Host 'winget is missing. Install "App Installer" from the Microsoft Store, then run this again.' -ForegroundColor Red
  Start-Process 'ms-windows-store://pdp/?productid=9NBLGGH4NNS1'; return
}
Write-Host 'OK'

Step 'Python'
if (Has python) { Write-Host "Already installed: $(python --version)" }
else { Winget 'Python.Python.3.13'; if (Has python) { Write-Host "Installed: $(python --version)" } else { Write-Host 'Python did not install. Restart the PC and run this again.' -ForegroundColor Red; return } }

Step 'Video tools'
foreach ($t in @(@('ffmpeg','Gyan.FFmpeg'), @('yt-dlp','yt-dlp.yt-dlp'), @('deno','DenoLand.Deno'))) {
  if (Has $t[0]) { Write-Host "$($t[0]): already installed" } else { Write-Host "$($t[0]): installing..."; Winget $t[1] }
}

Step 'Speech-to-text (whisper.cpp, for accurate caption and beep timing)'
$wdir = Join-Path $env:LOCALAPPDATA 'whisper-cpp'
if (Test-Path (Join-Path $wdir 'whisper-cli.exe')) { Write-Host 'Already installed' }
else {
  try {
    $rel = Invoke-RestMethod 'https://api.github.com/repos/ggml-org/whisper.cpp/releases/latest' -Headers @{ 'User-Agent' = 'clip-studio-setup' }
    $asset = $rel.assets | Where-Object { $_.name -eq 'whisper-bin-x64.zip' } | Select-Object -First 1
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ('whisper-' + [guid]::NewGuid())
    New-Item -ItemType Directory -Force $tmp | Out-Null
    $zip = Join-Path $tmp 'whisper-bin-x64.zip'
    Invoke-WebRequest $asset.browser_download_url -OutFile $zip -UseBasicParsing
    $want = "$($asset.digest)" -replace '^sha256:', ''
    if ($want -and ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $want.ToUpper())) { throw 'checksum mismatch' }
    Expand-Archive $zip (Join-Path $tmp 'x') -Force
    New-Item -ItemType Directory -Force $wdir | Out-Null
    Get-ChildItem (Join-Path $tmp 'x') -Recurse -File | Where-Object { $_.Name -eq 'whisper-cli.exe' -or $_.Name -eq 'whisper.dll' -or $_.Name -like 'ggml*.dll' } | Copy-Item -Destination $wdir -Force
    Remove-Item $tmp -Recurse -Force
    Write-Host "Installed whisper.cpp $($rel.tag_name)"
  } catch { Write-Host "whisper.cpp did not install ($_). Claude can install it later: ask it to 'check the stream-clip setup'." -ForegroundColor Yellow }
}

Step 'Claude Code'
if (Has claude) { Write-Host 'Already installed' } else { Winget 'Anthropic.ClaudeCode' }

Step 'Skills (Claude plugins)'
if (Has claude) {
  claude plugin marketplace add JannieSA/Claude-Skills 2>&1 | Out-Host
  claude plugin install python-setup@claude-skills --scope user 2>&1 | Out-Host
  claude plugin install clip-studio@claude-skills --scope user 2>&1 | Out-Host
} else { Write-Host 'Claude Code is not ready yet. Close this window, open a new PowerShell and run the installer again.' -ForegroundColor Yellow; return }

Step 'Your clips folder'
$clips = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Stream-Clips'
New-Item -ItemType Directory -Force (Join-Path $clips 'videos') | Out-Null
Write-Host $clips

Step 'Check'
foreach ($t in 'python','ffmpeg','yt-dlp','deno','claude') { Write-Host ("{0,-7} {1}" -f $t, $(if (Has $t) { 'OK' } else { 'MISSING - run this installer again' })) }

Write-Host "`nAll set!" -ForegroundColor Green
Write-Host "1. Open the Claude desktop app (https://claude.ai/download), sign in, go to the Code tab and choose this folder:`n   $clips"
Write-Host "   (or open PowerShell, type:  cd `"$clips`"  then  claude )"
Write-Host "2. Ask: 'Give me 3 clip ideas from <YouTube or Twitch link>'"
Write-Host "Optional: if you use the FilmCraft editor, ask Claude to 'connect FilmCraft'."
}
