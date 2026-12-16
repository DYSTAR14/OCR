# Conda Command Reference (Windows)

Checked against the [official conda docs](https://docs.conda.io/projects/conda/en/stable/) and tested on this machine's **conda 26.7.1** on 2026-09-26. The web cheat sheet documents conda 25.3.1, so newer commands on this install (`self`, `pypi`, `check`, `tos`) were confirmed with `conda <command> --help`.

**This machine:**

| Item | Value |
| --- | --- |
| Miniconda | `G:\program_file\miniconda3` |
| Project env | `langchain-env` (Python 3.12) at `G:\program_file\miniconda3\envs\langchain-env` |
| Jupyter kernel | `langchain-env`, shown as **LangChain-Env** |
| On PATH | `...\miniconda3\condabin` and `G:\program_file\bin` (holds `jlab`) |
| Default `python` | `G:\program_file\python3.12` (conda `base` does not auto-activate) |

Replace `ENVNAME` and `PKGNAME` with your own names. Every command works in PowerShell and cmd. In PowerShell, `conda activate` needs the one-time `conda init powershell`, which is already done here.

## Everyday commands

| Task | Command |
| --- | --- |
| Start JupyterLab in the current folder | `jlab` |
| Use the project env in this terminal | `conda activate langchain-env` |
| Leave the env | `conda deactivate` |
| Run one command in an env without activating it | `conda run -n langchain-env python script.py` |
| Same, with live output (for long jobs) | `conda run --live-stream -n langchain-env python script.py` |
| Show which env is active and where conda is | `conda info` |
| List all envs (`*` = active) | `conda env list` or `conda info --envs` |

## Environments

| Task | Command |
| --- | --- |
| Create with a Python version | `conda create -n ENVNAME python=3.12 -y` |
| Create at an exact path (keeps it on G:) | `conda create -p G:\program_file\miniconda3\envs\ENVNAME python=3.12 -y` |
| Create from a file | `conda create -n ENVNAME --file environment.yml` |
| Clone | `conda create -n NEWENV --clone ENVNAME` |
| Rename | `conda rename -n ENVNAME NEWENVNAME` |
| Delete | `conda remove -n ENVNAME --all` or `conda env remove -n ENVNAME` |
| Update from a file, removing packages that are not in it | `conda env update --file environment.yml --prune` |
| Show the change history | `conda list -n ENVNAME --revisions` |
| Roll back to a revision | `conda install -n ENVNAME --revision NUMBER` |
| Health check | `conda doctor -n ENVNAME` |

`conda env create --file` still works, but the docs now prefer `conda create --file`.

## Packages (conda)

| Task | Command |
| --- | --- |
| List packages in the active env | `conda list` |
| List with the channel each came from | `conda list --show-channel-urls` |
| Check whether one package is installed | `conda list -n ENVNAME PKGNAME` |
| Search available versions | `conda search PKGNAME` |
| Details for a package | `conda search PKGNAME --info` |
| Install | `conda install -n ENVNAME PKGNAME` |
| Install an exact version | `conda install PKGNAME=3.1.4` |
| Install within a version range | `conda install "PKGNAME>2.5,<3.2"` |
| Install from a specific channel | `conda install -c conda-forge PKGNAME` or `conda install conda-forge::PKGNAME` |
| Update one package | `conda update PKGNAME` |
| Update everything in an env | `conda update -n ENVNAME --all` |
| Uninstall | `conda remove -n ENVNAME PKGNAME` |
| Skip the yes/no prompt | add `-y` (or `--yes`) to any command |

## Packages (pip inside conda)

`langchain-env` uses **pip** for LangChain and Jupyter, so use pip for those packages. Always call pip through the env's Python so the install lands in the right env:

| Task | Command (env active) |
| --- | --- |
| Install or upgrade | `python -m pip install --upgrade PKGNAME` |
| Install from a requirements file | `python -m pip install -r requirements.txt` |
| List pip packages | `python -m pip list` |
| Check for broken dependencies | `python -m pip check` |
| Show where a package is installed | `python -m pip show PKGNAME` |

The official guidance is to install with conda first, then pip. Avoid installing the same package with both. After pip installs, `conda doctor` lists them as "not installed by conda". That is expected in this env.

## Export and share an environment

| Task | Command |
| --- | --- |
| Cross-platform spec (only what you asked for) | `conda export --from-history --file environment.yml` |
| Full YAML with exact versions | `conda export --file environment.yml` |
| Same, without build strings | `conda export --no-builds --file environment.yml` |
| Exact package URLs, same OS only | `conda export --file explicit.txt` (or `conda list --explicit > explicit.txt`) |
| Older syntax, still supported | `conda env export > environment.yml` |
| Recreate elsewhere | `conda create -n ENVNAME --file environment.yml` |

`conda export` detects the format from the file name: `.yml`/`.yaml` = environment YAML, `explicit.txt` = explicit list. `--format` overrides it. `conda export --from-history` doesn't record pip-installed packages. Also save `python -m pip freeze > requirements.txt` for those.

## Jupyter kernels

| Task | Command (env active) |
| --- | --- |
| Register the active env as a kernel (stored inside the env, on G:) | `python -m ipykernel install --sys-prefix --name ENVNAME --display-name "Nice-Name"` |
| List kernels | `jupyter kernelspec list` |
| Remove a kernel | `jupyter kernelspec uninstall KERNELNAME` |
| Start JupyterLab without activating | `jlab` |

## Configuration (`.condarc`)

| Task | Command |
| --- | --- |
| Show all settings | `conda config --show` |
| Show which files the settings come from | `conda config --show-sources` |
| Explain a setting | `conda config --describe auto_activate` |
| Don't auto-activate `base` (set here) | `conda config --set auto_activate false` |
| Add a channel | `conda config --add channels conda-forge` |
| Hide the env name in the prompt | `conda config --set changeps1 false` |
| Set up a shell for `conda activate` | `conda init powershell` (or `cmd.exe`) |

`auto_activate` is the current name. The older `auto_activate_base` still works as an alias.

## Per-environment variables

| Task | Command |
| --- | --- |
| Set (e.g. an API key used only in this env) | `conda env config vars set OPENAI_API_KEY=... -n ENVNAME` |
| List | `conda env config vars list -n ENVNAME` |
| Unset | `conda env config vars unset OPENAI_API_KEY -n ENVNAME` |

Reactivate the env after setting or unsetting a variable. The values are stored as plain text inside the env folder.

## Maintenance

| Task | Command |
| --- | --- |
| Update conda itself | `conda update -n base conda` |
| Update conda or plugins safely (26.x) | `conda self update` |
| Reset `base` to essential packages only | `conda self reset` |
| Preview what a cleanup would delete | `conda clean --all --dry-run` |
| Free disk space (package cache, tarballs, index cache) | `conda clean --all` |
| View or accept channel Terms of Service | `conda tos view` / `conda tos accept` |
| Show channel notices | `conda notices` |
| Help for any command | `conda COMMAND --help` |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `conda` is not recognized | Open a new terminal. PATH changes only reach new terminals; restart VS Code too. |
| `conda activate` fails in PowerShell | Run `conda init powershell` once, then reopen the terminal |
| `python` is the wrong one after activating | `Get-Command python` should show `...\envs\langchain-env\python.exe`. If not, run `conda deactivate` then `conda activate langchain-env` again. |
| Notebook can't import a package | The kernel is wrong. In VS Code: **Select Kernel** → **LangChain-Env**. |
| An install is refused with a Terms of Service message | `conda tos accept` |
| An env is broken | `conda doctor -n ENVNAME`, then roll back with `--revision`, or delete and recreate it from `environment.yml` |

## Sources

- [Conda cheat sheet](https://docs.conda.io/projects/conda/en/stable/user-guide/cheatsheet.html)
- [Managing environments](https://docs.conda.io/projects/conda/en/stable/user-guide/tasks/manage-environments.html)
- [Command reference](https://docs.conda.io/projects/conda/en/stable/commands/index.html)
- Installed version: `conda --help` and `conda <command> --help` on conda 26.7.1
