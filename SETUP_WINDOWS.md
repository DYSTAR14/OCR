# Conda + JupyterLab Setup on Windows

Sep 25, 2026 · @DY

## Overview

This guide sets up Miniconda, a `langchain-env` environment (Python 3.12) with LangChain 1.x, and JupyterLab on Windows 11. The environment is registered as a Jupyter kernel named **LangChain-Env**. Setup takes about 15 minutes.

It corrects these points in the original macOS-style notes:

| Original note | Problem on Windows | Use instead |
| --- | --- | --- |
| `/opt/miniconda3/...` paths | macOS/Linux path | `G:\program_file\miniconda3\envs\langchain-env\python.exe` |
| `which python`, `unalias python` | Not Windows commands | `where python` (cmd) or `Get-Command python` (PowerShell) |
| `nano ~/.jupyter/...` | No nano, different path | `notepad $env:USERPROFILE\.jupyter\jupyter_lab_config.py` |
| `--name paddle_m4` kernel | Copied from another project | `--name langchain-env --display-name "LangChain-Env"` |
| `langchain<0.4.0` pins | Block every current release (LangChain is now on 1.x) | The Step 2 pins: latest 1.x, capped below 2.0 |
| `conda install langchain` **and** `pip install langchain` | Two package managers install the same package and can clash | Install LangChain with pip only, using the pinned versions |
| `jupyter lab build` + Node.js | Not needed for JupyterLab 4 extensions from pip | Skip both |
| `conda activate` in PowerShell | Fails until the shell is set up | Use **Anaconda Prompt**, or run `conda init powershell` once |

## Step 1: Install Miniconda

Install Miniconda. It is a small installer that includes only conda and Python. Full Anaconda also works, but it adds about 3 GB of packages you do not need here.

1. Download the **Windows 64-bit** Miniconda installer from [anaconda.com/download](https://www.anaconda.com/download). The "skip registration" link on that page leads to the free installers.
2. Run the installer with these choices:
   - Install for: **Just Me** (no admin rights needed)
   - Destination folder: click Browse and enter `G:\program_file\miniconda3`. The path must not contain spaces.
   - Leave **Add Miniconda to PATH** unchecked (the recommended option)
   - Uncheck **Register Miniconda as default Python**. This keeps your existing `G:\program_file\python3.12` as the system default.
3. Open **Anaconda Prompt (miniconda3)** from the Start menu and check the install:

```
conda --version
python --version
conda update -n base -c defaults conda
```

4. (Optional) To use conda from normal PowerShell and the VS Code terminal, run this once, then close and reopen the terminal:

```
conda init powershell
```

If PowerShell then shows a script-execution error, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## Step 2: Create the environment and install LangChain

Create one environment for the project. Run every later command inside it. In Anaconda Prompt:

```
conda env list
conda create -n langchain-env python=3.12 -y
conda activate langchain-env
python -m pip install --upgrade pip
python -m pip install "langchain>=1.4.2,<2.0.0" "langchain-core>=1.6.5,<2.0.0" "langchain-text-splitters>=1.1.2,<2.0.0" "langchain-community>=0.4.2,<0.5.0"
```

These are the latest releases, checked on PyPI on 2026-09-25. A pip dry run on Python 3.12 for Windows resolved all of them with no conflicts. Each pin sets the verified version as the minimum and blocks the next major version:

| Package | Version | Note |
| --- | --- | --- |
| `langchain` | 1.4.2 | 1.x line; the old `<0.4.0` pin blocked it |
| `langchain-core` | 1.6.5 | Needs 1.6.4 or later for `langchain-openai` 1.6.6 |
| `langchain-text-splitters` | 1.1.2 | |
| `langchain-community` | 0.4.2 | Still on 0.x; it pulls in `langchain-classic` 1.0.8 |
| `jupyterlab` | 4.6.4 | |
| `ipykernel` | 7.3.0 | |

Code written for LangChain 0.3 can break on 1.x. `LLMChain`, `RetrievalQA`, `ConversationBufferMemory` and other legacy chains moved to `langchain_classic`. For agents, `langchain.agents.create_agent` replaces `AgentExecutor`.

The prompt should now start with `(langchain-env)`. Use `python -m pip` rather than bare `pip`. It guarantees the install goes into the active environment's Python.

If the project has a `requirements.txt`, install it the same way:

```
python -m pip install -r requirements.txt
```

Run `conda deactivate` only when you are finished working in the environment.

## Step 3: Install JupyterLab and register the kernel

Install JupyterLab and ipykernel in the same environment. Then register that environment as a kernel. With `langchain-env` active:

```
python -m pip install jupyterlab ipykernel
jupyter lab --version
python -m ipykernel install --sys-prefix --name langchain-env --display-name "LangChain-Env"
jupyter kernelspec list
```

`jupyter kernelspec list` should show `langchain-env`. Start JupyterLab:

```
jupyter lab
```

The browser opens at `http://localhost:8888/lab`. Open a notebook, pick **LangChain-Env** as the kernel, and check it:

```
import sys, langchain
print(sys.executable)        # G:\program_file\miniconda3\envs\langchain-env\python.exe
print(langchain.__version__)  # 1.4.x
```

To stop the server, press `Ctrl+C` twice in the terminal. The classic interface is optional: `python -m pip install notebook`, then launch it with `jupyter notebook`.

## Step 4: Set the JupyterLab start folder

JupyterLab shows the folder it was started from. The quickest option is to `cd` into your project before you run `jupyter lab`:

```
cd /d E:\ai_project
jupyter lab
```

In Anaconda Prompt, `cd /d` also changes the drive. To make a folder the permanent default, generate the config file and open it:

```
jupyter lab --generate-config
notepad %USERPROFILE%\.jupyter\jupyter_lab_config.py
```

Find the `root_dir` line, uncomment it, and set it. Use a raw string, `r'...'`, so the backslashes are kept:

```
c.ServerApp.root_dir = r'E:\ai_project'
```

The folder must already exist. If it does not, JupyterLab will not start.

## Step 5: Optional extensions

JupyterLab 4 extensions from pip come prebuilt, so you do not need Node.js or `jupyter lab build`. Install them with `langchain-env` active, then restart JupyterLab.

| Feature | Install command |
| --- | --- |
| Autocomplete, hover docs, and linting (LSP) | `python -m pip install jupyterlab-lsp "python-lsp-server[all]"` |
| Variable inspector panel | `python -m pip install lckr-jupyterlab-variableinspector` |
| LangChain model providers | `python -m pip install langchain-openai langchain-google-genai` |
| AI chat and code assistant in JupyterLab | `python -m pip install jupyter-ai` |

Run `jupyter labextension list` to confirm the extensions are enabled.

The original notes used `jupyter_copilot`, a small third-party package. It needs `jupyter server extension enable --sys-prefix jupyter_copilot`. `jupyter-ai` is the Jupyter project's maintained alternative. The notes also listed `google-generativeai`. It is deprecated, and Google's current SDK is `google-genai`.

## Step 6: Run the automated setup script

`setup_conda_jupyter.ps1` in `E:\ai_project\OCR` runs Steps 1–3 in one go. It is safe to re-run. From PowerShell in that folder:

```
powershell -ExecutionPolicy Bypass -File .\setup_conda_jupyter.ps1
```

Two options add more packages. `-WithExtensions` installs the LSP and variable inspector extensions from Step 5. `-WithProviders` installs `langchain-openai` and `langchain-google-genai`. Each run writes a log to `G:\program_file\setup_conda_jupyter.log`. The script does the following:

1. Uses only the conda in `G:\program_file\miniconda3`. It never uses a conda install on C:. If that conda is missing, it downloads the official installer and installs Miniconda silently to `G:\program_file\miniconda3`. It first checks that the installer is signed by Anaconda, Inc. You can pass `-InstallDir` to choose another folder.
2. Creates `langchain-env` with Python 3.12, or reuses it if it already exists. It stops if an existing environment has a different Python version.
3. Installs the latest LangChain 1.x packages with pip (see the version table in Step 2).
4. Installs `jupyterlab` and `ipykernel` with pip and registers the **LangChain-Env** kernel.
5. Installs `requirements.txt` if one is next to the script.
6. Verifies the setup. It imports the key packages, runs `pip check` for broken dependencies, and confirms the kernel is registered.

Everything the script writes goes on G:. That covers Miniconda, the environment, the kernel registration (`--sys-prefix`), the conda and pip caches, and temporary files (`G:\program_file\tmp`). It calls the environment's `python.exe` directly, so it works in PowerShell without `conda init`. Miniconda is not added to PATH. To use conda afterwards, open Anaconda Prompt, or run `G:\program_file\miniconda3\Scripts\conda.exe init powershell` once and reopen the terminal.

## Step 7: Use conda and JupyterLab from any folder

Run `add_conda_to_path.ps1` once to make `conda` and a `jlab` command work in every terminal:

```
powershell -ExecutionPolicy Bypass -File .\add_conda_to_path.ps1
```

It adds only `G:\program_file\miniconda3\condabin` and `G:\program_file\bin` to the end of your user PATH, so `python` stays `G:\program_file\python3.12`. It also runs `conda init powershell` and turns off auto-activation of `base`. It saves a backup of the previous PATH to `G:\program_file\path_backup_<timestamp>.txt`. Close all terminals and restart VS Code afterwards.

| Command | What it does |
| --- | --- |
| `jlab` | Starts JupyterLab from `langchain-env` in the current folder. No activation needed. |
| `conda activate langchain-env` | Uses the environment in PowerShell or cmd |
| `conda deactivate` | Goes back to the system Python |

## Troubleshooting

Most problems come from running the wrong Python. Check which one is active first:

```
where python          # Anaconda Prompt / cmd
Get-Command python    # PowerShell
python -c "import sys; print(sys.executable)"
```

The path should end in `\miniconda3\envs\langchain-env\python.exe`. If it points to `WindowsApps\python.exe`, the Microsoft Store alias is taking over. Turn it off under Settings > Apps > Advanced app settings > App execution aliases. This replaces `unalias python` from the macOS notes.

| Symptom | Fix |
| --- | --- |
| `conda` is not recognized | Use Anaconda Prompt, or run `conda init powershell` and reopen the terminal |
| PowerShell: running scripts is disabled | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| **LangChain-Env** is missing from the kernel list | Activate the environment and re-run the `ipykernel install` command from Step 3 |
| `ModuleNotFoundError: langchain` in a notebook | The notebook is on the wrong kernel. Choose Kernel > Change Kernel > **LangChain-Env** |
| Remove a stale kernel | `jupyter kernelspec uninstall <name>`, for example the old `paddle_m4` |
| Port 8888 already in use | `jupyter lab --port 8889`, or close the other Jupyter window |
| Start from scratch | `conda env remove -n langchain-env`, then repeat from Step 2 |

Packages are installed in `G:\program_file\miniconda3\envs\langchain-env\Lib\site-packages`. That is the Windows equivalent of the `Location:` line from `pip show`.
