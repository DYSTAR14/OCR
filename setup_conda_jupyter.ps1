# Sets up Miniconda + a "langchain-env" environment + JupyterLab on Windows.
# Usage (from PowerShell in this folder):
#   powershell -ExecutionPolicy Bypass -File .\setup_conda_jupyter.ps1
#   powershell -ExecutionPolicy Bypass -File .\setup_conda_jupyter.ps1 -WithExtensions -WithProviders
#   powershell -ExecutionPolicy Bypass -File .\setup_conda_jupyter.ps1 -InstallDir D:\tools\miniconda3
# Miniconda goes to G:\program_file\miniconda3 by default; envs land in <InstallDir>\envs.
# Everything is written under G:\program_file\ only: miniconda3\ (conda, envs, pkgs cache, kernelspec),
# tmp\ (temporary files) and setup_conda_jupyter.log (log of each run).
param(
    [string]$InstallDir = "G:\program_file\miniconda3",
    [string]$EnvName = "langchain-env",
    [string]$PythonVersion = "3.12",
    [string]$KernelDisplayName = "LangChain-Env",
    [switch]$WithExtensions,
    [switch]$WithProviders
)

$ErrorActionPreference = "Stop"
# Windows PowerShell 5.1's progress bar makes Invoke-WebRequest many times slower on large downloads
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
# Keep temporary files (pip builds, conda extraction) on the install drive too - this process only
$tmpDir = Join-Path (Split-Path $InstallDir -Parent) "tmp"
New-Item -ItemType Directory -Force $tmpDir | Out-Null
$env:TEMP = $tmpDir; $env:TMP = $tmpDir
Start-Transcript -Path (Join-Path (Split-Path $InstallDir -Parent) "setup_conda_jupyter.log") | Out-Null
trap { Write-Host "FAILED: $_" -ForegroundColor Red; Stop-Transcript | Out-Null; exit 1 }

function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    Write-Host ">> $Exe $($Arguments -join ' ')" -ForegroundColor Cyan
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $Exe $($Arguments -join ' ')" }
}

# 1. Use conda from $InstallDir only (never another install, e.g. on C:); install Miniconda there if missing
$conda = "$InstallDir\Scripts\conda.exe"
if (-not (Test-Path $conda)) {
    if ($InstallDir -match '\s') { throw "InstallDir must not contain spaces: $InstallDir" }
    if (Test-Path $InstallDir) { throw "$InstallDir exists but has no conda.exe. Remove or rename it, then re-run." }
    $installRoot = Split-Path $InstallDir -Parent
    New-Item -ItemType Directory -Force $installRoot | Out-Null
    $installer = Join-Path $installRoot "Miniconda3-latest-Windows-x86_64.exe"
    Write-Host "conda not found - downloading Miniconda..." -ForegroundColor Yellow
    Invoke-WebRequest "https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe" -OutFile $installer -UseBasicParsing
    $sig = Get-AuthenticodeSignature $installer
    if ($sig.Status -ne "Valid" -or $sig.SignerCertificate.Subject -notmatch "Anaconda") {
        throw "Installer signature check failed ($($sig.Status), $($sig.SignerCertificate.Subject)). Not running it."
    }
    Write-Host "Installer signature OK: $($sig.SignerCertificate.Subject)" -ForegroundColor Green
    Write-Host "Installing Miniconda silently to $InstallDir (takes a few minutes)..." -ForegroundColor Yellow
    # /D= must be the last argument and must not be quoted
    $p = Start-Process $installer -Wait -PassThru -ArgumentList @(
        "/InstallationType=JustMe", "/RegisterPython=0", "/AddToPath=0", "/S", "/D=$InstallDir")
    if ($p.ExitCode -ne 0) { throw "Miniconda installer exited with code $($p.ExitCode)" }
    Remove-Item $installer -ErrorAction SilentlyContinue
    if (-not (Test-Path $conda)) { throw "Miniconda install finished but $conda was not found." }
}
Write-Host "Using conda: $conda" -ForegroundColor Green
Invoke-Checked $conda @("--version")

# Accept the default-channel Terms of Service (newer conda refuses create/install until accepted;
# older conda has no "tos" command - either way, failures here are ignored).
# Under "Stop", PowerShell 5.1 turns redirected native stderr into a terminating error, so relax it here.
$env:CONDA_PLUGINS_AUTO_ACCEPT_TOS = "yes"
$ErrorActionPreference = "Continue"
foreach ($ch in @("main", "r", "msys2")) {
    & $conda tos accept --override-channels --channel "https://repo.anaconda.com/pkgs/$ch" *> $null
}
$ErrorActionPreference = "Stop"

# 2. Create the environment at an explicit path under $InstallDir (skip if it already exists).
#    -p instead of -n so conda can never fall back to %USERPROFILE%\.conda\envs on C:.
#    It still activates by name ("conda activate langchain-env") because it sits in <InstallDir>\envs.
$envPrefix = Join-Path $InstallDir "envs\$EnvName"
$envPython = Join-Path $envPrefix "python.exe"
if (Test-Path $envPython) {
    Write-Host "Environment '$EnvName' already exists at $envPrefix - reusing it." -ForegroundColor Yellow
} else {
    Invoke-Checked $conda @("create", "-p", $envPrefix, "python=$PythonVersion", "-y")
    if (-not (Test-Path $envPython)) { throw "Environment was not created at $envPrefix." }
}
$actualPy = (& $envPython -c "import sys; print('%d.%d' % sys.version_info[:2])").Trim()
if ($actualPy -ne $PythonVersion) {
    throw "Environment '$EnvName' has Python $actualPy, expected $PythonVersion. Remove it with: & '$conda' env remove -p '$envPrefix'"
}

# 3. LangChain (pip only). Floors = latest releases verified on Python 3.12 (Sep 2026);
#    caps block the next major version so a breaking release can't slip in on re-run.
Invoke-Checked $envPython @("-m", "pip", "install", "--upgrade", "pip")
Invoke-Checked $envPython @("-m", "pip", "install", "--upgrade",
    "langchain>=1.4.2,<2.0.0",
    "langchain-core>=1.6.5,<2.0.0",
    "langchain-text-splitters>=1.1.2,<2.0.0",
    "langchain-community>=0.4.2,<0.5.0")

# 4. JupyterLab + kernel registration (pip, like LangChain: mixing conda-forge into a defaults env
#    after pip installs can make conda overwrite pip-installed dependencies)
Invoke-Checked $envPython @("-m", "pip", "install", "--upgrade", "jupyterlab>=4.6.4,<5.0.0", "ipykernel>=7.3.0,<8.0.0")
# --sys-prefix stores the kernelspec inside the env on G: (not %APPDATA%\jupyter on C:)
Invoke-Checked $envPython @("-m", "ipykernel", "install", "--sys-prefix", "--name", $EnvName, "--display-name", $KernelDisplayName)

# 5. Optional extensions
if ($WithExtensions) {
    Invoke-Checked $envPython @("-m", "pip", "install", "--upgrade",
        "jupyterlab-lsp>=5.3.0", "python-lsp-server[all]>=1.15.0",
        "lckr-jupyterlab-variableinspector>=3.2.4")
}

# 5b. Optional LLM provider integrations (from the original notes: openai + Google Gemini)
if ($WithProviders) {
    Invoke-Checked $envPython @("-m", "pip", "install", "--upgrade",
        "langchain-openai>=1.6.6,<2.0.0", "langchain-google-genai>=4.4.0,<5.0.0")
}

# 6. Project requirements, if present next to this script
$req = Join-Path $PSScriptRoot "requirements.txt"
if (Test-Path $req) {
    Invoke-Checked $envPython @("-m", "pip", "install", "-r", $req)
}

# 7. Verify
Invoke-Checked $envPython @("-c", "import sys, langchain, langchain_core, langchain_community, jupyterlab; print(sys.executable); print('langchain', langchain.__version__, '| core', langchain_core.__version__, '| jupyterlab', jupyterlab.__version__)")
Invoke-Checked $envPython @("-m", "pip", "check")
Invoke-Checked $envPython @("-m", "jupyter", "kernelspec", "list")
$kernels = & $envPython -m jupyter kernelspec list --json | Out-String | ConvertFrom-Json
if (-not $kernels.kernelspecs.$EnvName) { throw "Kernel '$EnvName' is not registered." }

Write-Host ""
Write-Host "Done. To start JupyterLab:" -ForegroundColor Green
Write-Host "  conda activate $EnvName   (in Anaconda Prompt, or after 'conda init powershell')"
Write-Host "  jupyter lab"
Write-Host "Or without activating:  & '$envPython' -m jupyter lab"
Stop-Transcript | Out-Null
