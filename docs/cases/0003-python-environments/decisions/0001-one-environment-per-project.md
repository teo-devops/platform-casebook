# ADR 0001 · One environment per project with uv; Jupyter and command-line tools installed once, isolated

- **Status:** accepted
- **Date:** 2026-12
- **Case:** [0003](../README.md)

## Context

- A notebook could not start its Jupyter server because the IDE used the operating system's Python, which Ubuntu 24.04 marks as externally managed (PEP 668).
- The workstation held 17 project environments, 7 packages in the system interpreter's user directory, one internal command-line tool that depended on them, one shared environment with no owner and 8 dead interpreter references.
- The same code has to run in a notebook, in CI, in a container image, in pipeline tasks and in training jobs, and give the same result in each.
- Course notebooks must also run in Google Colab without a local installation.

## Options

1. **Keep installing into the system interpreter** (`--user` or `--break-system-packages`). No effort today. Exposure: every project and tool on the machine breaks on the next OS Python upgrade; nothing can be rebuilt elsewhere.
2. **One shared environment for all work.** Low effort. Exposure: one upgrade affects every project; nobody knows what it must contain, so it cannot be rebuilt.
3. **One conda environment per project.** Isolation and non-Python binaries. Cost: larger environments and a second package ecosystem; licence terms to check for the default channel. Needed only for GPU or geospatial stacks.
4. **One `.venv` per project with pip and `requirements.txt`.** Isolation without a lock: versions drift between machines and over time.
5. **One `.venv` per project with uv, `pyproject.toml` and a committed lockfile; JupyterLab and command-line tools installed once with `uv tool`; one Jupyter kernel per project.** Isolation, reproducible versions, one tool for environments, Python versions and tools. Cost: a tool to learn and one kernel registration per project.

## Decision

Option 5. Conda (option 3) stays allowed for a project that needs non-Python binaries, with the same rules: one environment per project and an exported, committed specification.

## Consequences

- Positive: an upgrade can only break the project that makes it; any machine, CI job or image rebuilds the same versions from the lockfile; the system interpreter is left to the OS; tools survive OS upgrades.
- Negative: disk use per project (mitigated by uv's shared cache, not removed); one more command per project for notebook kernels; team members must learn `uv add`, `uv sync`, `uv run`, `uv tool install`.
- Required: nothing is installed into the system interpreter; every repository commits `pyproject.toml` and its lockfile and ignores `.venv/`; CI and images install with the lock in frozen mode; each IDE window holds one repository; workstations are audited with the [Python workstation audit runbook](../../../runbooks/python-workstation-audit.md).
