---
title: "Your notebook does not start because of the interpreter, not Jupyter"
date: 2026-12-10
slug: the-interpreter-not-jupyter
series: platform-casebook
part: 3
case: "0003"
categories:
  - Data and ML environments
  - MLOps
  - Change management
---

# Your notebook does not start because of the interpreter, not Jupyter

*Part 3 of the platform-casebook series.*

A course notebook would not run. The IDE offered to install Jupyter and stopped with
*"System Python packages are read-only"*. The notebook was fine, the data was fine and Jupyter was
fine. The IDE had opened a folder of 14 projects as a single project, and that project's
interpreter was the operating system's Python, which Ubuntu does not let anyone modify. The
two-minute fix led to an audit of the whole workstation: 7 packages in the system interpreter,
one daily-use tool that only worked because of them, one environment nobody owned and 8 dead
interpreter references. It is the same mess behind most "it works on my laptop" in data teams.

<!-- more -->

![Before: one IDE project for 14 folders used the system Python and Jupyter could not be installed. After: one IDE project per repository with its own .venv, and the server starts](../../cases/0003-python-environments/diagrams/before-after.svg)

## The server opens notebooks; the kernel runs them

Most confusion around notebooks comes from treating Jupyter as one thing. It is two:

- The **Jupyter server** opens, saves and serves notebooks. One per machine is enough.
- The **kernel** is the Python process that runs the cells. It belongs to a project: it is the
  interpreter of that project's virtual environment (`.venv`).

An IDE that "starts Jupyter" starts a server with the interpreter of the project the notebook
belongs to. If that interpreter is the system one, there is no Jupyter in it, and since
[PEP 668](https://peps.python.org/pep-0668/) the installer refuses to add one. The error message
is right; the project configuration is wrong.

The same confusion causes the other classic: `pip install pandas` succeeds, and the notebook still
says `ModuleNotFoundError`. The package went into one environment and the kernel runs in another.
**Packages belong in the kernel's environment, never "in Jupyter".**

![One Jupyter server, one kernel per project: the IDE or browser talks to the server, which starts the Python of each project's .venv](../../cases/0003-python-environments/diagrams/server-and-kernels.svg)

## Three layers, each with one owner

The audit found three bad habits, and each one breaks a different layer:

| Habit found | What it breaks | Severity |
|---|---|---|
| `pip install --user` into the system Python (7 packages) | Every script run with `python3` depends on them invisibly | Medium |
| A command-line tool whose launcher was `/usr/bin/python3` | The next OS Python upgrade breaks it with no change on your side | High |
| One shared environment in the home folder | One upgrade affects all work; nobody knows what it must contain | Low |

The rule that fixes all three is to give every layer one owner:

1. **System Python: the operating system.** Nothing is installed into it. No `sudo pip`, no
   `--user`, no `--break-system-packages`.
2. **Tools: installed once, each isolated.** JupyterLab, linters and internal command-line tools
   go in with `uv tool install` or `pipx`. The internal tool moved there at the same version,
   2.9.0, still linked to its source.
3. **Projects: one `.venv` each,** built from `pyproject.toml` and a committed lockfile, and
   registered as a Jupyter kernel with `ipykernel`.

![Three layers of Python on one data workstation: the system interpreter, tools installed once, and one .venv per project used as a Jupyter kernel](../../cases/0003-python-environments/diagrams/environment-layers.svg)

[uv](https://docs.astral.sh/uv/) covers layers 2 and 3 with one tool: `uv sync` builds the
environment from the lock, `uv add` changes dependencies and the lock together, `uv run` runs
without activating anything, `uv python install` brings another Python version and `uv tool install`
isolates tools. conda remains the right answer when a project needs non-Python binaries such as
GPU toolkits or geospatial libraries, with the same rule: one environment per project, its
specification in Git.

## The lockfile is where data science meets DevOps, DataOps and MLOps

A workstation that is clean is only half the point. The environment a notebook ran in has to be
the one the pipeline, the training job and the model service run in, and the lockfile is the
only artefact that can travel that far.

![The same lockfile from the notebook to production: local .venv, CI, container image, pipeline task, training run and serving](../../cases/0003-python-environments/diagrams/lockfile-to-production.svg)

- **Data science:** the notebook kernel is the project `.venv`. A colleague gets the same pandas
  version with `uv sync`, not with a list in a chat message.
- **DevOps:** CI runs `uv sync --frozen`, which installs exactly the lock and fails if
  `pyproject.toml` changed without it. The container image is built the same way.
- **DataOps:** the Airflow or Dagster task runs that image. A version the developer never had
  cannot appear in the pipeline.
- **MLOps:** the training run records its environment next to the model (MLflow does this with
  the model's dependency files) and serving uses the same image. A model trained on one
  scikit-learn version is not served on another.

The case's [appendix B](../../cases/0003-python-environments/README.md#appendix-b-the-data-ecosystem-at-a-glance)
places the usual frameworks (pandas, Polars, Spark, Airflow, dbt, MLflow, PyTorch, Databricks…)
on one map, layer by layer. Each of them needs its own project environment; none belongs in the
system interpreter.

## What to take to your own platform

Run these on any machine used for data work, yours first:

- `python3 -m pip list --user` returns nothing.
- `head -1 ~/.local/bin/*` shows no tool launched by `/usr/bin/python3` with third-party imports.
- `jupyter kernelspec list` shows one kernel per active project, all pointing to existing paths.
- Every repository has `pyproject.toml`, a committed lockfile and `.venv/` in `.gitignore`.
- Each IDE window holds one repository, and its interpreter is that repository's `.venv`.
- CI and images install with the lock in frozen mode; training runs log it next to the model.
- A new team member runs the project with two commands: clone, then `uv sync`.

The whole clean-up, with backups and rollback, is the
[Python workstation audit runbook](../../runbooks/python-workstation-audit.md). Moving tools
before removing what they depend on is the one step not to skip.

Full case, written as an audit report: [Case 0003](../../cases/0003-python-environments/README.md).
