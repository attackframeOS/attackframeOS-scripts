---
title: recce
description: Self-hosted recon framework with a bash core, Go hot paths and a FastAPI console.
---
# recce

A self-hosted recon framework. A web console and API queue the work, and
workers run it, so a long scan never blocks the interface.

- **bash** runs the modules
- **Go** normalises results and enforces scope
- **Python** handles the database, the API and the queue

Scope is checked in the worker rather than only in the interface, and it fails
closed.

## Start it

```bash
cd recce
make build                # Go helpers
make smoke                # offline check, no tools needed
cp .env.example .env      # set your secrets
make up                   # console on http://localhost:8000
```

## Get findings into Dossier

Each engagement exports two ways:

| Format | For |
| --- | --- |
| `?format=nuclei` | Nuclei JSONL, which Dossier already imports |
| `?format=dossier` | The full recce bundle, with every field |

Adding modules, the API and version notes are in the
[recce README](https://github.com/psibot/attackframeOS-scripts/tree/main/recce).
