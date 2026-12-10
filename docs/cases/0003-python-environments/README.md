# Case 0003 · A notebook server that would not start, traced to the system interpreter and fixed with one environment per project

**Who this is for:** data scientists, data engineers and ML engineers who work in notebooks, and the platform, DevOps and MLOps engineers who have to turn that work into pipelines, training jobs and services. Also team leads who onboard people onto data projects.
**What you need first:** what a Python package is and how `pip install` is used. Every other term is explained where it first appears and in the [glossary](#glossary).

**Type:** developer-workstation audit, with an environment standard for data work · **Stack:** Ubuntu 24.04 (Python 3.12), uv 0.13, venv, pipx, JupyterLab 4.6, ipykernel, a JetBrains IDE · **Outcome:** the notebook server started on the first cell; 7 packages removed from the system interpreter (7 → 0); 1 internal command-line tool moved to an isolated environment at the same version (2.9.0); 8 dead interpreter references removed; 17 project environments kept untouched; everything backed up and reversible.

Training handout with all diagrams: [guide.html](guide.html).

!!! tip "Read next"
    **Blog posts from this case:**
    [Your notebook does not start because of the interpreter, not Jupyter](../../blog/posts/0003-the-interpreter-not-jupyter.md)

    **Runbooks:** [Python workstation audit and clean-up](../../runbooks/python-workstation-audit.md)

---

## 1. Executive summary

A course notebook would not run in the IDE. The IDE offered to install Jupyter and failed with *"System Python packages are read-only"*. The notebook, the data and Jupyter were all fine: **the IDE had opened a folder of 14 course projects as one project, and that project's interpreter was the operating system's Python**. Ubuntu marks that interpreter as externally managed ([PEP 668](https://peps.python.org/pep-0668/)), so nothing could be installed into it, and the server never started.

Fixing the one notebook was a two-minute job. The audit that followed showed the same pattern across the whole workstation, and it is the pattern behind most "works on my machine" problems in data teams: packages installed into the user's copy of the system interpreter, a command-line tool that only worked because of them, a catch-all environment nobody owned, and interpreter registrations pointing at folders that had been renamed.

![Three layers of Python on one data workstation: the system interpreter, tools installed once, and one .venv per project used as a Jupyter kernel](diagrams/environment-layers.svg)

- **The risk:** environments that depend on the system interpreter break silently on the next OS upgrade, and a notebook that ran on one laptop does not reproduce on another, in CI or in production.
- **The decision:** three layers, each with one owner. The system Python receives nothing. Tools (JupyterLab, command-line programs) are installed once, each isolated. Every project has its own `.venv` built from `pyproject.toml` and a lockfile, and that same lockfile is what CI, containers, pipelines and training jobs install ([ADR](decisions/0001-one-environment-per-project.md)).
- **What was validated:** the IDE started the server with the project's `.venv`; the notebook ran end to end; the project's 16 tests passed; the internal tool reported the same version after the move; a user service kept running because it starts Python with `-I`, which ignores user packages.
- **What the audit corrected:** 8 patterns, from "one IDE window for many projects" to "no lockfile" ([section 7](#7-audit-findings)).
- **Residual risk, accepted and written down:** one dead interpreter entry remains in a second IDE until it is next closed; one course lab that imports `pymongo` outside its container now needs its own environment.

---

## 2. Situation

![Before: one IDE project for 14 course folders used the system Python and Jupyter could not be installed. After: one IDE project per repository with its own .venv, and the server starts](diagrams/before-after.svg)

| | Before | After |
|---|---|---|
| IDE project | One window for a folder of 14 course projects | One window per repository |
| Interpreter used by the notebook | `/usr/bin/python3`, externally managed | `<project>/.venv/bin/python`, created by `uv sync` |
| Packages in the system interpreter's user directory | 7 (boto3, botocore, s3transfer, jmespath, pymongo, dnspython, an internal CLI) | 0 |
| Internal command-line tool | Launcher with `#!/usr/bin/python3`, worked only because of the user packages | `uv tool install --editable`, own environment, same version |
| Jupyter | Not installed anywhere outside project environments | Installed once as a tool; one kernel per project |
| Catch-all environment in the home folder | 1, with unrelated packages, referenced by nothing | Removed (recoverable) |
| Dead interpreter references | 7 in one IDE, 1 Jupyter kernel, 1 in a second IDE | 0, 0, 1 pending |
| Project environments | 17, all on the system Python 3.12.3 except one on 3.13 | 17, untouched |
| Lockfile in the course repository | None | `uv.lock` committed |

## 3. Constraints

1. **The operating system owns its Python.** Ubuntu 24.04 ships Python 3.12 marked as externally managed; `sudo pip` or `--break-system-packages` would work today and break on the next upgrade.
2. **An internal tool is used every day.** Its two commands had to keep working at the same version, with source edits still taking effect immediately (an editable install).
3. **Course notebooks must also run in Google Colab**, where nothing can be installed beforehand: the notebook stays self-contained, and the local environment must give the same results.
4. **17 other projects live on the same machine.** None of their environments could be touched.
5. **Everything had to be reversible:** list of removed packages, original launchers, IDE tables and kernels saved before any change; files moved to the trash, not deleted.

---

## 4. Analysis

### 4.1 Five concepts that are usually mixed up

| Concept | What it is | Where it lives |
|---|---|---|
| **Interpreter** | The `python` program that runs code | `/usr/bin/python3`, or a copy referenced by an environment |
| **Environment** | An interpreter plus its own set of installed packages ([PEP 405](https://peps.python.org/pep-0405/)) | A `.venv` folder per project, or a conda environment |
| **Installer / resolver** | Chooses versions that fit together and installs them | `pip`, `uv`, `conda`/`mamba` |
| **Project definition and lockfile** | What the project needs, and the exact versions that were resolved | `pyproject.toml` ([PEP 621](https://peps.python.org/pep-0621/)) and `uv.lock`, `poetry.lock` or `pylock.toml` ([PEP 751](https://peps.python.org/pep-0751/)) |
| **Jupyter server vs kernel** | The server opens and saves notebooks; the kernel is the Python that runs the cells | One server per machine; one kernel per project `.venv` |

![One Jupyter server, one kernel per project: the IDE or browser talks to the server, which starts the Python of each project's .venv](diagrams/server-and-kernels.svg)

The last row explains the incident: **packages must be in the kernel, not in the server.** Installing pandas "into Jupyter" is the most common mistake in data teams, and the IDE hid it by starting the server with whatever interpreter the project had.

### 4.2 Options, compared by blast radius

Exposure here is **how many projects break when one package changes**, and **whether the environment can be rebuilt on another machine**.

| Option | Blast radius of one upgrade | Rebuildable elsewhere | Verdict |
|---|---|---|---|
| Install into the system Python (`sudo pip`, `--break-system-packages`) | The OS and every project | No | Refused by PEP 668, rightly |
| `pip install --user` | Every project that uses the system interpreter, plus tools whose launcher points to it | No | What the audit found; removed |
| One shared environment for everything (`~/venv`) | Every project that uses it | No, nobody knows what it must contain | What the audit found; removed |
| One conda environment per project | One project | Yes, with an exported spec | Right when non-Python libraries are needed (CUDA, GDAL); heavier |
| One `.venv` per project with `pip` + `requirements.txt` | One project | Partly: without a lock, versions drift | Acceptable, not enough for production |
| **One `.venv` per project with `uv` + `pyproject.toml` + lockfile** | One project | Yes, byte-for-byte versions | **Chosen** |

### 4.3 The same question in each data role

The environment problem looks different in each role, but it is the same problem: **the code that ran is not the code that gets deployed, because the packages around it differ.**

| Role | Typical symptom | What the standard gives them |
|---|---|---|
| **Data scientist** | "The notebook worked yesterday"; pandas behaves differently on a colleague's laptop | A kernel per project, pinned by the lockfile |
| **Data engineer (DataOps)** | A pipeline task fails in Airflow/Dagster with a version the developer never had | The task image is built from the same lockfile |
| **ML engineer (MLOps)** | A model trained on one scikit-learn version is served on another and predictions shift | The training run records the lock (MLflow logs the model's environment); serving uses the same image |
| **Platform / DevOps** | CI passes, production fails; images differ every build | `uv sync --frozen` in CI and in the image: the build fails instead of drifting |

![The same lockfile from the notebook to production: local .venv, CI, container image, pipeline task, training run and serving](diagrams/lockfile-to-production.svg)

### 4.4 The standards that apply

- [PEP 668](https://peps.python.org/pep-0668/): the OS may mark its interpreter as externally managed; tools must refuse to install into it.
- [PEP 405](https://peps.python.org/pep-0405/): virtual environments.
- [PEP 621](https://peps.python.org/pep-0621/) and [PEP 517](https://peps.python.org/pep-0517/): project metadata and builds declared in `pyproject.toml`.
- [PEP 751](https://peps.python.org/pep-0751/): a standard lockfile format (`pylock.toml`), so locks are not tied to one tool.
- [PEP 723](https://peps.python.org/pep-0723/): dependencies declared inside a single script, for one-off data scripts that do not deserve a project.
- The [Twelve-Factor App](https://12factor.net/dependencies), factor II: declare and isolate dependencies; never rely on system-wide packages.

### 4.5 What the industry does, and why not all of it here

- **Containers and dev containers** make the whole OS part of the environment. They are the next step for a team, and the lockfile is what goes inside them; on a single workstation they would have added a layer without fixing the IDE configuration.
- **conda / mamba / pixi** handle non-Python binaries (GPU toolkits, geospatial libraries). None of these projects needed them. Organisations should also check the licence terms of Anaconda's default channel; conda-forge is the community channel.
- **Managed notebook platforms** (Colab, Databricks, SageMaker, Vertex AI) give each notebook a kernel the platform owns. The course notebook already runs in Colab; the local setup has to match it, not replace it.

---

## 5. Decision

Recorded as [ADR 0001 · One environment per project with uv; Jupyter and command-line tools installed once, isolated](decisions/0001-one-environment-per-project.md).

**What it costs**

- Disk: every project has its own copy of its packages. uv keeps one global cache and links from it, which limits the cost; heavy stacks (PyTorch, Spark) still take gigabytes per project.
- One more step per project for notebooks: register the `.venv` as a kernel, or open the project in its own IDE window.
- A tool to learn: `uv sync`, `uv add`, `uv run`, `uv tool install` replace `pip install`.
- Discipline: the lockfile is committed and changed only through the tool, never by hand.

---

## 6. Validation before production

| Question | Answer |
|---|---|
| Does the IDE start the Jupyter server with the project's environment? | Yes. The IDE reported `<project>/.venv/bin/python` (venv, uv) and the server started on the first cell. |
| Does the notebook run end to end with the project kernel, outside the IDE too? | Yes, executed headless with the registered kernel: no errors. |
| Do the project's tests pass in that environment? | Yes, 16 of 16 with `uv run`. |
| Does the internal tool keep its version and stay editable after leaving the user packages? | Yes: 2.9.0 before and after, both commands answer, launcher now points to its own environment. |
| Does anything that ran with the system Python lose a package it needed? | One user service: no, it starts with `python3 -I`, which ignores user packages. One course lab that imports `pymongo` outside its container: yes, it needs its own environment (accepted, written down). |
| Can every change be undone? | Yes: package list, launchers, kernel and IDE table copied first; folders moved to the trash. |

Limits: validated on one workstation and one IDE family. The second IDE was open and keeps its in-memory copy of the interpreter table, so its one dead entry is removed only when it is next closed.

---

## 7. Audit findings

| # | Pattern | What would have happened | Severity | Correction |
|---|---|---|---|---|
| F1 | One IDE window for a folder of many projects | The IDE picks one interpreter for all of them, usually the system one; notebooks cannot start a server | High | One IDE window per repository; each module uses its own `.venv` |
| F2 | A tool whose launcher is the system interpreter plus user packages | The next OS upgrade (new Python minor version) breaks it with no change on your side | High | `uv tool install` (or `pipx`): the tool gets its own environment |
| F3 | Libraries installed with `pip install --user` | Every script run with `python3` silently depends on them; nobody can say which project needs what | Medium | Move each dependency into the project that uses it; leave the user directory empty |
| F4 | Packages installed "into Jupyter" instead of into the project kernel | `ModuleNotFoundError` in the notebook while `pip list` shows the package | Medium | Install Jupyter once as a tool; register each project `.venv` as a kernel with `ipykernel` |
| F5 | No lockfile | A rebuild months later resolves newer versions; results and models change without a code change | Medium | Commit `uv.lock` (or `pylock.toml`); CI and images run `uv sync --frozen` |
| F6 | Two environment managers acting on the same repository | The IDE created a second environment in a subfolder while one existed at the root: two sets of versions | Medium | One rule written down: the environment lives next to the `pyproject.toml` that defines it |
| F7 | A catch-all environment in the home folder | Version conflicts between unrelated work; impossible to clean without breaking someone | Low | Delete it once nothing references it; create per-project environments instead |
| F8 | Interpreter and kernel registrations pointing to renamed folders | Dead entries in pickers; a kernel that fails at start with an unhelpful error | Low | Remove dead entries; prefer environments inside the project so renames move them too |

---

## 8. Execution

The order matters: **move what depends on something before removing that something.**

1. **Inventory, read-only.** Interpreters on `PATH`, the PEP 668 marker, user packages, every `pyvenv.cfg` under the home folder, Jupyter kernels, IDE interpreter tables, launchers in `~/.local/bin`, user services and their command lines.
2. **Map dependencies.** For each user package, find who imports it and with which interpreter; for each launcher, read its first line.
3. **Back up.** Package list (`pip list --user --format=freeze`), original launchers, kernel folders, IDE tables, to a dated folder outside the projects.
4. **Move the tool first.** Uninstall it from the user directory, install it with `uv tool install --editable`, check the version.
5. **Empty the user directory.** Uninstall the remaining packages; check that the directory is empty.
6. **Install shared tools once.** `uv tool install jupyterlab --with-executables-from jupyter-core`.
7. **Clean references.** Dead kernels and IDE interpreter entries; only in IDEs that are closed, because an open IDE rewrites its tables from memory.
8. **Fix the project.** Open the repository on its own, let the IDE create or detect the `.venv`, add `ipykernel` as a development dependency, `uv sync`, register the kernel.
9. **Verify** with the questions of section 6.

**Abort criteria:** any tool whose version changes after the move; any service that fails to start. **Rollback:** reinstall from the saved list, restore launchers and tables from the backup, restore folders from the trash.

The step-by-step procedure, parameterised for any workstation, is the [Python workstation audit runbook](../../runbooks/python-workstation-audit.md).

---

## 9. A method you can reuse

1. Write down the three layers and who owns each: OS, tools, projects.
2. Make the system interpreter read-only in practice: no `sudo pip`, no `--user`, no `--break-system-packages`.
3. Give every repository a `pyproject.toml`, a lockfile in Git and a `.venv` next to them that nobody commits.
4. Install command-line tools and Jupyter once, each isolated, and register one kernel per project.
5. Use the lockfile everywhere the code runs: notebook kernel, CI, container image, pipeline task, training run, serving.
6. Record the environment with every result that matters: the lockfile hash next to the experiment, the model and the dataset version.
7. Audit workstations the way you audit servers, once a quarter or when someone joins.

**Checklist for your own platform**

- [ ] `python3 -m pip list --user` is empty on every developer machine.
- [ ] Every launcher in `~/.local/bin` points to its own environment, not to `/usr/bin/python3`.
- [ ] Every repository has `pyproject.toml` and a committed lockfile; `.venv/` is in `.gitignore`.
- [ ] `jupyter kernelspec list` shows one kernel per active project, all of them pointing to existing paths.
- [ ] Each IDE window holds one repository, and its interpreter is that repository's `.venv`.
- [ ] CI installs with the lock in frozen mode and fails if the lock is out of date.
- [ ] Container images are built from the same lock as CI.
- [ ] Training runs log the lockfile (or the environment the tool exports) next to the model.
- [ ] A new team member can run the project with two commands: clone and `uv sync`.

---

## Appendix A · Commands side by side

| Task | pip + venv | uv | conda |
|---|---|---|---|
| Create the environment | `python3 -m venv .venv` | `uv venv` (or `uv sync`) | `conda create -n proj python=3.12` |
| Add a dependency | `pip install pandas` + edit `requirements.txt` | `uv add pandas` | `conda install pandas` |
| Install exactly what the project declares | `pip install -r requirements.txt` | `uv sync` (`--frozen` in CI) | `conda env create -f environment.yml` |
| Run without activating | `.venv/bin/python script.py` | `uv run script.py` | `conda run -n proj python script.py` |
| Another Python version | Install it separately | `uv python install 3.13` | `conda create -n proj python=3.13` |
| Install a command-line tool | `pipx install ruff` | `uv tool install ruff` | Not its purpose |
| Register a notebook kernel | `python -m ipykernel install --user --name proj` | `uv run python -m ipykernel install --user --name proj` | Same, inside the environment |

## Appendix B · The data ecosystem at a glance

A map, not a benchmark: where each family of tools sits, so that the environment rules above can be applied to each one. Each row needs its own project environment; none of them belongs in the system interpreter.

| Layer | What it does | Common choices |
|---|---|---|
| Environments and packaging | Interpreters, environments, locks | uv, pip + venv, Poetry, PDM, Hatch, conda / mamba / pixi |
| Interactive work | Exploration and reporting | JupyterLab, notebooks in VS Code or JetBrains IDEs, marimo, Google Colab |
| Data processing, one machine | Dataframes and SQL on local data | pandas, Polars, DuckDB, PyArrow |
| Data processing, distributed | Data that does not fit one machine | Apache Spark (PySpark), Dask, Ray |
| Storage formats and tables | Files and table formats for analytics | Parquet, Delta Lake, Apache Iceberg |
| Orchestration (DataOps) | Scheduled, dependent pipeline tasks | Apache Airflow, Dagster, Prefect |
| Transformation in the warehouse | SQL models with tests | dbt |
| Data quality | Checks on data, not code | Great Expectations, Pandera, Soda |
| Machine learning | Training models | scikit-learn, XGBoost, LightGBM, PyTorch, TensorFlow / Keras |
| Experiment tracking and registry (MLOps) | Runs, parameters, metrics, model versions | MLflow, Weights & Biases |
| Model serving | Models as services | FastAPI, BentoML, KServe, Seldon |
| Code quality | Tests, lint, types, hooks | pytest, Ruff, mypy, pre-commit |
| Delivery (DevOps) | Build, test and ship | Git, GitHub Actions / GitLab CI, Docker, Kubernetes, Argo CD |
| Managed platforms | All of the above as a service | Databricks, Snowflake, AWS SageMaker, Google Vertex AI, Azure ML |

How the roles meet on this map: data science lives in the interactive and processing rows; DataOps owns orchestration, transformation and quality; MLOps owns tracking, registry and serving; DevOps owns delivery. **The lockfile is the one artefact that crosses all of them.**

## Appendix C · Video script (5 minutes, in Spanish)

| Tiempo | Imagen | Voz |
|---|---|---|
| 0:00–0:20 | Error del IDE: *"System Python packages are read-only"* | «Este error le ha costado horas a medio mundo. Y no es culpa de Jupyter.» |
| 0:20–1:10 | Diagrama antes/después | «El IDE arranca Jupyter con el Python del proyecto. Si abres una carpeta con 14 proyectos, ese Python es el del sistema operativo, y Ubuntu no te deja instalar nada en él. Con razón.» |
| 1:10–2:00 | Diagrama de capas | «Tres capas, tres dueños: el sistema operativo, tus herramientas y tus proyectos. En el Python del sistema no se instala nada. Herramientas como Jupyter, una vez y aisladas. Cada proyecto, su `.venv`.» |
| 2:00–2:40 | Diagrama servidor y kernels | «Servidor no es kernel. El servidor abre notebooks; el kernel ejecuta las celdas. pandas va en el kernel del proyecto, no en Jupyter.» |
| 2:40–3:40 | Terminal: `uv sync`, `uv add pandas`, `uv run`, registrar kernel | «Con uv: `uv sync` crea el entorno desde el `pyproject` y el lock. `uv add` añade dependencias. Un kernel por proyecto y listo.» |
| 3:40–4:30 | Diagrama del lockfile a producción | «Y aquí entra DevOps, DataOps y MLOps: el mismo lock en tu notebook, en CI, en la imagen, en el pipeline de Airflow, en el entrenamiento que registra MLflow y en el modelo servido. Si una versión cambia, ya no es el resultado que probaste.» |
| 4:30–5:00 | Checklist | «Tu checklist: `pip list --user` vacío, una ventana de IDE por repo, lock en Git, `--frozen` en CI. El enlace al caso completo, abajo.» |

## Appendix D · Further reading

- Python Packaging User Guide: [Installing packages using pip and virtual environments](https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/) and [Writing your pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/).
- PEPs [405](https://peps.python.org/pep-0405/), [621](https://peps.python.org/pep-0621/), [668](https://peps.python.org/pep-0668/), [723](https://peps.python.org/pep-0723/), [751](https://peps.python.org/pep-0751/).
- uv documentation: [projects](https://docs.astral.sh/uv/guides/projects/), [tools](https://docs.astral.sh/uv/guides/tools/), [using uv with Jupyter](https://docs.astral.sh/uv/guides/integration/jupyter/), [using uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/).
- Jupyter documentation: [kernels](https://docs.jupyter.org/en/latest/projects/kernels.html) and [ipykernel: installing a kernel for an environment](https://ipython.readthedocs.io/en/stable/install/kernel_install.html).
- MLflow documentation: [model dependencies](https://mlflow.org/docs/latest/model/dependencies.html).
- [The Twelve-Factor App, II. Dependencies](https://12factor.net/dependencies).

## Glossary

| Term | Meaning |
|---|---|
| Interpreter | The `python` executable that runs code. |
| System interpreter | The Python the operating system installs and uses for its own tools (`/usr/bin/python3` on Ubuntu). |
| Externally managed | A PEP 668 marker telling installers not to modify an interpreter that another tool (the OS package manager) owns. |
| Virtual environment (`.venv`) | A folder with its own interpreter link and its own packages, one per project. |
| User site packages | Packages installed with `pip install --user` into the user's home; every script run with that interpreter sees them. |
| Lockfile | A file with the exact version of every package, direct and indirect, that the resolver chose. |
| `pyproject.toml` | The standard file where a Python project declares its metadata and dependencies. |
| uv | A package and project manager that creates environments, resolves and locks dependencies, installs Python versions and isolated tools. |
| conda | A package and environment manager that also distributes non-Python binaries. |
| pipx / `uv tool` | Installers for command-line programs, each in its own isolated environment. |
| Jupyter server | The process that serves notebooks to a browser or IDE and starts kernels. |
| Kernel | The process that runs a notebook's cells; for Python, an interpreter from a specific environment. |
| ipykernel | The package that lets an environment act as a Jupyter kernel and registers it. |
| Editable install | An install that points to the source folder, so code edits take effect without reinstalling. |
| Frozen sync | Installing exactly the lockfile, and failing if it does not match `pyproject.toml`. |
| DataOps | Practices that apply delivery discipline (versioning, tests, automation) to data pipelines. |
| MLOps | The same discipline for training, tracking, deploying and monitoring models. |
