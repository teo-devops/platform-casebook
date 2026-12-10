# Python workstation audit and clean-up

**When to use:** a notebook server or kernel will not start; an IDE offers to install packages into the system Python; someone joins the team; once a quarter on every machine used for data work.
**Who:** the owner of the workstation, with a second person reading the plan before step 5.
**Expected result:** nothing installed in the system interpreter; every tool in its own environment; one `.venv` and one kernel per project; no dead references; every change reversible.

Parameters: `$BACKUP` a dated folder outside any project (for example `~/.local/share/python-cleanup-$(date +%F)`).

## 1. Inventory (read-only)

```bash
which -a python3 pip3 jupyter uv pipx conda
ls /usr/lib/python3*/EXTERNALLY-MANAGED            # present = the OS owns this interpreter
python3 -m pip list --user                          # should be empty
find ~ -maxdepth 5 -name pyvenv.cfg -not -path '*/.cache/*' 2>/dev/null
jupyter kernelspec list 2>/dev/null
for f in ~/.local/bin/*; do head -1 "$f" | grep -q python && echo "$(basename "$f"): $(head -1 "$f")"; done
uv tool list; pipx list --short
```

IDE interpreter tables (JetBrains): `~/.config/JetBrains/<IDE><version>/options/jdk.table.xml`.

- [ ] Every interpreter and kernel path in the tables exists.
- [ ] No launcher in `~/.local/bin` starts with `#!/usr/bin/python3` unless it uses only the standard library.

## 2. Map dependencies

- [ ] For each user package: which code imports it, run with which interpreter (`grep -rlE '^(import|from) <pkg>'`, skipping `.venv` folders).
- [ ] For each user service or scheduled job: its command line. `python3 -I` ignores user packages.
- [ ] For each shared environment outside a project: who references it (shell profiles, cron, services, IDE tables).

## 3. Back up

```bash
mkdir -p "$BACKUP"
python3 -m pip list --user --format=freeze > "$BACKUP/pip-user-freeze.txt"
cp ~/.local/bin/<launchers-that-use-user-packages> "$BACKUP/"
cp -r ~/.local/share/jupyter/kernels/<dead-kernel> "$BACKUP/"
cp ~/.config/JetBrains/<IDE><version>/options/jdk.table.xml "$BACKUP/<IDE>-jdk.table.xml"
```

## 4. Move tools before removing their dependencies

```bash
python3 -m pip uninstall --break-system-packages -y <tool-package>   # user install only
uv tool install --editable <path-to-tool-source>                      # or: uv tool install <name>
<tool> --version                                                       # same version as before
```

- [ ] Gate: the version is the same and every command of the tool answers. If not, stop and restore.

## 5. Empty the user directory

```bash
python3 -m pip uninstall --break-system-packages -y <remaining packages>
python3 -m pip list --user        # empty
```

## 6. Install shared tools once

```bash
uv tool install jupyterlab --with-executables-from jupyter-core
```

## 7. Clean references

- [ ] Dead kernels: move their folder to the trash (`gio trash`), not `rm`.
- [ ] Dead IDE interpreters: edit `jdk.table.xml` **only while that IDE is closed**, or remove them in *Project Structure > SDKs*. An open IDE rewrites the table from memory when it exits.
- [ ] Shared environments that nothing references: to the trash.

## 8. Fix each project

```bash
cd <project>
uv add --dev ipykernel           # once per project
uv sync
uv run python -m ipykernel install --user --name <project> --display-name "Python (<project>)"
```

- [ ] The project is open in its own IDE window and its interpreter is `<project>/.venv/bin/python`.
- [ ] `uv.lock` committed; `.venv/` in `.gitignore`.

## Checks

- [ ] A notebook of the project runs with *Run All*.
- [ ] `uv run` runs the project's tests.
- [ ] Services and scheduled jobs still start.

## Rollback

```bash
python3 -m pip install --user --break-system-packages -r "$BACKUP/pip-user-freeze.txt"
uv tool uninstall <tool> && cp "$BACKUP/<launchers>" ~/.local/bin/
cp "$BACKUP/<IDE>-jdk.table.xml" ~/.config/JetBrains/<IDE><version>/options/jdk.table.xml   # IDE closed
```

Restore folders from the trash with the file manager or `gio trash --restore`.
