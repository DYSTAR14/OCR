# Installs PaddleOCR 3.x + PaddleOCR-VL (0.9B VLM) + PP-ChatOCRv4 deps on Windows into its own conda env,
# all under G:\program_file\.
# Requires setup_conda_jupyter.ps1 to have been run first (it installs Miniconda to G:\program_file\miniconda3).
# Usage (from PowerShell in this folder):
#   powershell -ExecutionPolicy Bypass -File .\install_paddleocr.ps1                 # NVIDIA GPU (default)
#   powershell -ExecutionPolicy Bypass -File .\install_paddleocr.ps1 -Device cpu     # CPU only
#   powershell -ExecutionPolicy Bypass -File .\install_paddleocr.ps1 -SkipModelTest  # don't download/test the VL model
#   ... -OcrModels "PP-OCRv5_mobile_det,PP-OCRv5_mobile_rec"                          # PP-OCR models to fetch (det,rec pairs)
#   ... -SkipOcrModels                                                                # skip PP-OCR model download
# Everything is written under G:\program_file\:
#   miniconda3\envs\paddle-env\   the env (PaddlePaddle, PaddleOCR, CUDA runtime wheels, kernelspec)
#   paddle_cache\                 models: paddlex\ (PADDLE_PDX_CACHE_HOME), huggingface\ (HF_HOME), modelscope\
#   pip-cache\, tmp\, install_paddleocr.log
# Safe to re-run.
param(
    [string]$InstallDir = "G:\program_file\miniconda3",
    [string]$EnvName = "paddle-env",
    [string]$PythonVersion = "3.12",
    [ValidateSet("gpu", "cpu")][string]$Device = "gpu",
    # Latest Windows cp312 builds on each Paddle index as of Sep 2026. cu126 is the channel the PaddleOCR-VL docs use.
    [string]$CudaTag = "cu126",
    [string]$PaddleVersion = "3.3.1",
    [string]$KernelDisplayName = "PaddleOCR-Env",
    [string]$CacheRoot = "G:\program_file\paddle_cache",
    # PP-OCR models to download + smoke-test (step 9). Pairs of "det,rec". Default = PP-OCRv5 Mobile
    # (as used by the bank-statement pipeline) + the English-specific mobile recognizer (85.25% vs 81.29%).
    [string[]]$OcrModels = @("PP-OCRv5_mobile_det,PP-OCRv5_mobile_rec", "PP-OCRv5_mobile_det,en_PP-OCRv5_mobile_rec"),
    [switch]$SkipModelTest,
    [switch]$SkipOcrModels
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$root = Split-Path $InstallDir -Parent
$tmpDir = Join-Path $root "tmp"
New-Item -ItemType Directory -Force $tmpDir | Out-Null
$env:TEMP = $tmpDir; $env:TMP = $tmpDir
$env:PIP_CACHE_DIR = Join-Path $root "pip-cache"
Start-Transcript -Path (Join-Path $root "install_paddleocr.log") | Out-Null
trap { Write-Host "FAILED: $_" -ForegroundColor Red; Stop-Transcript | Out-Null; exit 1 }

function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    Write-Host ">> $Exe $($Arguments -join ' ')" -ForegroundColor Cyan
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $Exe $($Arguments -join ' ')" }
}

# 1. Preconditions
$conda = "$InstallDir\Scripts\conda.exe"
if (-not (Test-Path $conda)) { throw "conda not found at $conda. Run setup_conda_jupyter.ps1 first." }
if ($Device -eq "gpu") {
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if (-not $smi) { throw "No NVIDIA driver found (nvidia-smi missing). Re-run with -Device cpu." }
    Write-Host "GPU: $(& nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader)" -ForegroundColor Green
}

# 2. Model / download caches on G: - persistent for this user, and for this process
$caches = [ordered]@{
    PADDLE_PDX_CACHE_HOME = Join-Path $CacheRoot "paddlex"      # PaddleX/PaddleOCR models (default ~\.paddlex)
    HF_HOME               = Join-Path $CacheRoot "huggingface"  # Hugging Face model source (default ~\.cache\huggingface)
    MODELSCOPE_CACHE      = Join-Path $CacheRoot "modelscope"   # ModelScope model source (default ~\.cache\modelscope)
}
foreach ($name in $caches.Keys) {
    New-Item -ItemType Directory -Force $caches[$name] | Out-Null
    [Environment]::SetEnvironmentVariable($name, $caches[$name], "User")
    Set-Item "env:$name" $caches[$name]
    Write-Host "$name = $($caches[$name])" -ForegroundColor Green
}

# 3. Env (explicit path so it can never land on C:)
$env:CONDA_PLUGINS_AUTO_ACCEPT_TOS = "yes"
$envPrefix = Join-Path $InstallDir "envs\$EnvName"
$envPython = Join-Path $envPrefix "python.exe"
if (Test-Path $envPython) {
    Write-Host "Environment '$EnvName' already exists at $envPrefix - reusing it." -ForegroundColor Yellow
} else {
    Invoke-Checked $conda @("create", "-p", $envPrefix, "python=$PythonVersion", "-y")
}
$actualPy = (& $envPython -c "import sys; print('%d.%d' % sys.version_info[:2])").Trim()
if ($actualPy -ne $PythonVersion) { throw "Env has Python $actualPy, expected $PythonVersion. Remove it: & '$conda' env remove -p '$envPrefix'" }
Invoke-Checked $envPython @("-m", "pip", "install", "--upgrade", "pip")

# 4. PaddlePaddle from Paddle's own index (GPU 3.x is not on PyPI). The GPU wheel pulls the CUDA/cuDNN
#    runtime as nvidia-* wheels from PyPI, so no system CUDA toolkit is needed - only the NVIDIA driver.
if ($Device -eq "gpu") {
    Invoke-Checked $envPython @("-m", "pip", "install", "paddlepaddle-gpu==$PaddleVersion",
        "-i", "https://www.paddlepaddle.org.cn/packages/stable/$CudaTag/",
        "--extra-index-url", "https://pypi.org/simple")
} else {
    Invoke-Checked $envPython @("-m", "pip", "install", "paddlepaddle==$PaddleVersion",
        "-i", "https://www.paddlepaddle.org.cn/packages/stable/cpu/",
        "--extra-index-url", "https://pypi.org/simple")
}

# 5. PaddleOCR with extras: doc-parser = PaddleOCR-VL, ie = PP-ChatOCRv4 (OCR + RAG + LLM key-value extraction).
#    Note: paddlex[ie] pins langchain<1.0 (0.3.x) - that is why this lives in its own env, not langchain-env (1.x).
#    Plus MRZ parsing, image I/O, Jupyter kernel.
Invoke-Checked $envPython @("-m", "pip", "install", "--upgrade",
    "paddleocr[doc-parser,ie]>=3.7.0,<3.8.0",
    "mrz>=0.6.2",
    "pillow",
    "pandas",
    "ipykernel>=7.3.0,<8.0.0")

# 6. Kernel: stored inside the env; carries the cache variables so notebooks use G: even if the
#    user-level variables are not loaded yet (VS Code starts kernels without "conda activate")
Invoke-Checked $envPython @("-m", "ipykernel", "install", "--sys-prefix", "--name", $EnvName, "--display-name", $KernelDisplayName)
$kernelJson = Join-Path $envPrefix "share\jupyter\kernels\$EnvName\kernel.json"
$spec = Get-Content $kernelJson -Raw | ConvertFrom-Json
$envBlock = [ordered]@{}
foreach ($name in $caches.Keys) { $envBlock[$name] = $caches[$name] }
$spec | Add-Member -NotePropertyName env -NotePropertyValue $envBlock -Force
$spec | ConvertTo-Json -Depth 5 | Set-Content $kernelJson -Encoding ascii
Write-Host "Kernel '$KernelDisplayName' registered with cache env vars" -ForegroundColor Green

# 7. Verify the framework and the device
Invoke-Checked $envPython @("-m", "pip", "check")
$check = @'
import paddle, paddleocr, paddlex
print("paddle", paddle.__version__, "| paddleocr", paddleocr.__version__, "| paddlex", paddlex.__version__)
print("compiled with CUDA:", paddle.is_compiled_with_cuda(), "| GPUs:", paddle.device.cuda.device_count() if paddle.is_compiled_with_cuda() else 0)
paddle.utils.run_check()
from paddleocr import PaddleOCRVL, PaddleOCR, PPChatOCRv4Doc  # import check only
import langchain
print("PaddleOCRVL / PaddleOCR / PPChatOCRv4Doc import OK | langchain", langchain.__version__)
'@
$checkPy = Join-Path $tmpDir "paddle_check.py"
Set-Content $checkPy $check -Encoding ascii
Invoke-Checked $envPython @($checkPy)

# 8. Real model test: downloads PaddleOCR-VL (~2 GB) into the G: cache and reads a generated image
if (-not $SkipModelTest) {
    $modelTest = @"
import os, time
from PIL import Image, ImageDraw, ImageFont
img = Image.new("RGB", (900, 260), "white")
d = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("arial.ttf", 44)
except OSError:
    font = ImageFont.load_default()
d.text((30, 40), "INCOME TAX DEPARTMENT", fill="black", font=font)
d.text((30, 140), "PAN: ABCDE1234F", fill="black", font=font)
path = os.path.join(r"$tmpDir", "vl_test.png")
img.save(path)

from paddleocr import PaddleOCRVL
t = time.time()
vl = PaddleOCRVL(device="$(if ($Device -eq 'gpu') { 'gpu:0' } else { 'cpu' })")
print(f"model load: {time.time() - t:.1f}s")
t = time.time()
out = vl.predict(path, max_new_tokens=512)
text = "".join(r.markdown["markdown_texts"] for r in out)
print(f"predict: {time.time() - t:.1f}s")
print("TEXT:", text.replace("\n", " | "))
assert "ABCDE1234F" in text.replace(" ", ""), "PAN not found in VL output"
print("PaddleOCR-VL model test OK")
"@
    $modelPy = Join-Path $tmpDir "paddle_vl_test.py"
    Set-Content $modelPy $modelTest -Encoding ascii
    Invoke-Checked $envPython @($modelPy)
    $cacheSize = (Get-ChildItem $CacheRoot -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
    Write-Host "Model cache size: $([math]::Round($cacheSize / 1GB, 2)) GB in $CacheRoot" -ForegroundColor Green
}

# 9. PP-OCR models (e.g. PP-OCRv5 Mobile): download into the G: cache and read a generated line of text.
#    enable_mkldnn=False on CPU: PaddlePaddle 3.3.1's oneDNN path fails on PaddleX 3.7 PIR models on Windows
#    ("ConvertPirAttribute2RuntimeAttribute not support"). GPU is unaffected.
if ($OcrModels -and -not $SkipOcrModels) {
    $pairs = ($OcrModels | ForEach-Object { "(`"$($_.Split(',')[0].Trim())`", `"$($_.Split(',')[1].Trim())`")" }) -join ", "
    $ocrTest = @"
import os, time
from PIL import Image, ImageDraw, ImageFont
img = Image.new("RGB", (900, 120), "white")
try:
    font = ImageFont.truetype("arial.ttf", 40)
except OSError:
    font = ImageFont.load_default()
ImageDraw.Draw(img).text((20, 35), "01-04-2026 NEFT-SALARY 1,23,456.78", fill="black", font=font)
path = os.path.join(r"$tmpDir", "ocr_test.png")
img.save(path)
from paddleocr import PaddleOCR
device = "$(if ($Device -eq 'gpu') { 'gpu:0' } else { 'cpu' })"
extra = {} if device.startswith("gpu") else {"enable_mkldnn": False}
for det, rec in [$pairs]:
    t = time.time()
    ocr = PaddleOCR(text_detection_model_name=det, text_recognition_model_name=rec, device=device,
                    use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, **extra)
    text = " ".join(list(ocr.predict(path))[0]["rec_texts"])
    ok = "1,23,456.78" in text
    print(f"{det} + {rec}: {time.time() - t:.1f}s -> {text!r} {'OK' if ok else 'MISMATCH'}")
    assert ok, f"{rec} did not read the test line"
print("PP-OCR model test OK")
"@
    $ocrPy = Join-Path $tmpDir "paddle_ocr_models_test.py"
    Set-Content $ocrPy $ocrTest -Encoding ascii
    Invoke-Checked $envPython @($ocrPy)
}

Write-Host ""
Write-Host "Done. In VS Code: open a notebook -> Select Kernel -> $KernelDisplayName" -ForegroundColor Green
Write-Host "Restart VS Code once so it sees the new PADDLE_PDX_CACHE_HOME / HF_HOME / MODELSCOPE_CACHE variables."
Stop-Transcript | Out-Null
