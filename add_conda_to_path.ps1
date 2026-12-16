# Makes conda and JupyterLab available from any terminal, without replacing the system Python.
#   - Appends ONLY <InstallDir>\condabin and G:\program_file\bin to the user PATH (not miniconda3\ or Scripts\,
#     which would shadow G:\program_file\python3.12)
#   - Runs "conda init powershell" so "conda activate" works in PowerShell
#   - Turns off auto-activation of "base" so plain "python" stays the system Python
#   - Creates a "jlab" command that starts JupyterLab from langchain-env in the current folder
# Usage: powershell -ExecutionPolicy Bypass -File .\add_conda_to_path.ps1
# Safe to re-run. The previous PATH is backed up to G:\program_file\path_backup_<timestamp>.txt.
param(
    [string]$InstallDir = "G:\program_file\miniconda3",
    [string]$EnvName = "langchain-env",
    [string]$BinDir = "G:\program_file\bin"
)

$ErrorActionPreference = "Stop"
$conda = "$InstallDir\Scripts\conda.exe"
$condabin = "$InstallDir\condabin"
$envPrefix = "$InstallDir\envs\$EnvName"
if (-not (Test-Path $conda)) { throw "conda not found at $conda. Run setup_conda_jupyter.ps1 first." }
if (-not (Test-Path "$envPrefix\python.exe")) { throw "Environment not found at $envPrefix. Run setup_conda_jupyter.ps1 first." }

# 1. "jlab" command: activates the env's folders for this process only, then starts JupyterLab here
New-Item -ItemType Directory -Force $BinDir | Out-Null
$jlab = @"
@echo off
rem Starts JupyterLab from the $EnvName conda env in the current folder. Extra args pass through.
set "ENV_PREFIX=$envPrefix"
set "PATH=%ENV_PREFIX%;%ENV_PREFIX%\Library\mingw-w64\bin;%ENV_PREFIX%\Library\usr\bin;%ENV_PREFIX%\Library\bin;%ENV_PREFIX%\Scripts;%ENV_PREFIX%\bin;%PATH%"
set "CONDA_PREFIX=%ENV_PREFIX%"
set "CONDA_DEFAULT_ENV=$EnvName"
"%ENV_PREFIX%\python.exe" -m jupyter lab %*
"@
Set-Content -Path "$BinDir\jlab.bat" -Value $jlab -Encoding ascii
Write-Host "Created $BinDir\jlab.bat" -ForegroundColor Green

# 2. User PATH: append condabin and bin dir (at the end, so existing tools keep priority)
$key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment", $true)
$kind = $key.GetValueKind("Path")
$raw = $key.GetValue("Path", "", [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
Set-Content -Path "G:\program_file\path_backup_$stamp.txt" -Value $raw -Encoding utf8
$parts = @($raw -split ';' | Where-Object { $_ })
$added = @()
foreach ($dir in @($condabin, $BinDir)) {
    if (-not ($parts | Where-Object { $_.TrimEnd('\') -ieq $dir.TrimEnd('\') })) { $parts += $dir; $added += $dir }
}
if ($added) {
    $key.SetValue("Path", ($parts -join ';'), $kind)
    Write-Host "Added to user PATH: $($added -join ', ')" -ForegroundColor Green
} else {
    Write-Host "User PATH already contains $condabin and $BinDir" -ForegroundColor Yellow
}
$key.Close()

# Tell Explorer and new terminals that the environment changed (same as the System Properties dialog does)
Add-Type -Namespace Win32 -Name Env -MemberDefinition @"
[DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Auto)]
public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam, uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);
"@
$result = [UIntPtr]::Zero
[Win32.Env]::SendMessageTimeout([IntPtr]0xffff, 0x1A, [UIntPtr]::Zero, "Environment", 2, 5000, [ref]$result) | Out-Null

# 3. conda init powershell + never auto-activate base
& $conda init powershell
if ($LASTEXITCODE -ne 0) { throw "conda init powershell failed ($LASTEXITCODE)" }
$ErrorActionPreference = "Continue"
& $conda config --set auto_activate_base false *> $null   # older conda key
& $conda config --set auto_activate false *> $null        # newer conda key
$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "Done. Close ALL terminals (and restart VS Code) so they pick up the new PATH. Then, from any folder:" -ForegroundColor Green
Write-Host "  jlab                          start JupyterLab here (no activation needed)"
Write-Host "  conda activate $EnvName       use the env in PowerShell or cmd"
Write-Host "  conda deactivate"
