# RedPath

RedPath is a continuous, multi tenant attack path monitoring platform for Windows environments. A lightweight Go agent runs on endpoints, quietly enumerating the same things a human red teamer or pentester would check by hand (local admins, logged in users, shares, credentials on disk, services, scheduled tasks, firewall state, and more), and reports that data back to a central server. The server correlates everything into a graph and continuously recomputes the cheapest attack paths from any compromised machine to your high value targets, so you can see where you are exposed before someone else finds it for you.

Think of it as a always on version of the recon phase of an internal penetration test, wired up to a graph engine that tells you which findings actually chain together into something dangerous.

## Why this exists

Most vulnerability scanners report a flat list of findings per host. They rarely answer the question an attacker actually cares about: "starting from this one weak machine, what is the shortest, cheapest route to Domain Admin or to the finance server?" RedPath is built specifically to answer that question, continuously, across every machine that reports in.

## High level architecture

```
 ┌────────────┐        HTTPS / JSON        ┌────────────────┐
 │ Go Agent    │ ─────────────────────────▶ │ FastAPI Server │
 │ (per host)  │   register + telemetry     │ (multi tenant) │
 └────────────┘                             └───────┬────────┘
                                                      │ SQLAlchemy
                                                      ▼
                                              ┌────────────────┐
                                              │ SQLite database │
                                              └───────┬────────┘
                                                      │
                                    NetworkX graph build + Dijkstra
                                                      │
                                                      ▼
                                          ┌───────────────────────┐
                                          │ Attack path / choke    │
                                          │ point / simulation API │
                                          └───────────┬───────────┘
                                                      │ JWT auth
                                                      ▼
                                          ┌───────────────────────┐
                                          │ React + Electron       │
                                          │ Desktop Dashboard      │
                                          └───────────────────────┘

                                          ┌───────────────────────┐
                                          │ Admin console (FastAPI)│
                                          │ tenant provisioning    │
                                          └───────────────────────┘
```

RedPath is a multi tenant system. Every customer ("tenant") gets its own API key for agents and its own set of dashboard user accounts. All data in the database and in the attack graph is scoped by tenant, so one customer never sees another customer's machines, users, or findings.

## Components

### `agent/` — endpoint collector (Go)

A single binary that runs on each monitored Windows host. On a configurable interval (default every 3 hours) it:

1. Registers itself with the server (hostname, IP, OS, a persistent agent ID).
2. Runs a battery of discovery modules and posts the combined results to `/agent/environment`.
3. Sleeps, then repeats.

Discovery modules live in `agent/discovery/` and each cover one specific recon technique:

| Module | What it collects |
|---|---|
| `admins.go` | Local administrator group membership |
| `users.go` | Currently logged in users |
| `network.go` | Reachable hosts on the local subnet and open ports |
| `shares.go` | SMB shares and whether they are writable |
| `credentials.go` | Files on disk that look like they contain exposed credentials |
| `services.go` | Windows services, their run-as account, and unquoted service paths (privesc) |
| `registry.go` | Security relevant registry keys |
| `scheduled_tasks.go` | Scheduled tasks and the account they run as |
| `domain_groups.go` | Active Directory group membership |
| `installed_software.go` | Installed application inventory |
| `firewall.go` | Firewall profile status and rule list |
| `rdp_sessions.go` | Active and disconnected RDP sessions |
| `antivirus.go` | Installed AV / EDR products |
| `startup.go` | Startup / persistence items |
| `dns_cache.go` | Local DNS resolver cache |
| `env_vars.go` | Environment variables that look like they hold secrets |
| `patches.go` | Installed OS patches / hotfixes |

Configuration lives in `agent/config.json` (server URL, scan interval, agent ID, API key). A template without a real key is provided at `agent/config.example.json`, copy it and fill in your tenant's API key before running the agent.

Build with Go 1.26+:

```bash
cd agent
go build -o redpath-agent.exe .
```

### `server/` — API and attack graph engine (Python / FastAPI)

The brain of the system. Key modules:

- `main.py` — all FastAPI routes: tenant/auth endpoints, the agent ingestion endpoint, and the dashboard facing attack path / graph / stats endpoints.
- `database.py` — SQLAlchemy models (tenants, users, machines, credentials, services, registry findings, firewall state, and every other discovery data type, all scoped by `tenant_id`).
- `auth.py` — API key auth for agents (`X-API-Key` header) and a minimal stdlib only HS256 JWT implementation for dashboard users. Passwords are hashed with PBKDF2-SHA256.
- `graph.py` — builds a `networkx.DiGraph` out of everything in the database (machines, users, vulnerabilities, credentials, persistence items) and runs Dijkstra to rank the cheapest attack paths from any machine to high value targets. Also computes choke points (nodes whose removal breaks the most paths) and supports "what if" removal simulation.
- `correlation.py` — a correlation engine that derives lateral movement edges a single data source could never see on its own, for example "credential found on Host A, that account has an active session on Host B, and A can reach B over the network" becomes a derived `lateral_move_via_credential` edge.
- `exploitability.py` — scores each relationship type in the graph with a status (`exploitable` / `conditional` / `not_viable`), a list of preconditions, and a base cost used for path ranking.
- `narrative.py` — turns a raw path of graph nodes/edges into a human readable attack narrative.
- `primitives.py` — shared graph/attack primitive definitions used across the above modules.
- `schemas.py` — Pydantic request/response models.
- `fake_data.py` — seeds the database with a synthetic environment for local development and demos, useful when you don't have live agents reporting in yet.

Run the server:

```bash
cd server
python -m venv venv
venv\Scripts\activate        # or `source venv/bin/activate` on macOS/Linux
pip install fastapi "uvicorn[standard]" sqlalchemy networkx python-multipart passlib
uvicorn main:app --reload --port 8000
```

The database (`redpath.db`) is created automatically on first run via `database.init_db()`. It is intentionally not committed to source control, since it holds live or simulated tenant data rather than schema.

### `admin/` — internal admin console (FastAPI + server rendered HTML)

A separate, small FastAPI app used to provision and manage tenants: creating new customer accounts, generating their API key, activating/deactivating them, and viewing basic usage stats (endpoint count, user count) across every tenant. It reuses the same SQLAlchemy models as `server/` and writes into the same `redpath.db`.

Requires an admin username/password pair provided via environment variables loaded from `admin/.env`, which is intentionally gitignored since it holds real credentials. Copy `admin/.env.example` to `admin/.env` and set your own values before running it:

```bash
cd admin
pip install -r requirements.txt python-dotenv
copy .env.example .env    # then edit ADMIN_USERNAME / ADMIN_PASSWORD
python admin_server.py
```

The admin console listens on port 8001 by default and expects `server/redpath.db` to already exist (run the main server first).

### `dashboard/` — customer facing desktop app (React + TypeScript + Electron)

The UI analysts actually use day to day. Built with React 19, TypeScript, and Vite, and packaged as a cross platform desktop app with Electron.

- `src/pages/DashboardPage.tsx` — top level stats: machine count, users, credentials exposed, attack path counts by severity.
- `src/pages/AttackPathsPage.tsx` — ranked list of the cheapest attack paths into your environment, with the ability to simulate removing a node or fixing a vulnerability and see the risk reduction.
- `src/pages/GraphPage.tsx` — interactive Cytoscape.js graph visualization of machines, users, vulnerabilities, credentials, and the edges connecting them.
- `src/pages/AssetsPage.tsx` — per machine inventory and detail view (admins, shares, services, firewall status, AV, and more).
- `src/pages/LoginPage.tsx` — JWT based login against the server's `/api/auth/login` endpoint.
- `src/api.ts` — typed API client wrapping every server endpoint.

Run in development mode:

```bash
cd dashboard
npm install
npm run electron-dev
```

Or run just the web build without the Electron shell:

```bash
npm run dev
```

Build a distributable desktop package:

```bash
npm run dist
```

### `deploy/` — agent installer scripts

Scripts used to package and deploy the compiled agent binary onto target machines:

- `installer.ps1` — PowerShell installer that drops the agent binary and config onto a host and registers it as a scheduled task / service.
- `installer.nsi` — NSIS script for building a Windows installer package.
- `installer.go` — Go based installer helper.

These are source scripts only. Any compiled installer output (`.exe`, `.msi`) is intentionally not committed, since it is a build artifact that can always be regenerated from these scripts plus the current agent binary, and shipping compiled binaries in source control is both bloated and a poor security practice.

## Data flow, end to end

1. An operator provisions a new tenant through the admin console, which returns a one time API key.
2. That API key is placed into `agent/config.json` on every host that should be monitored, and the agent is installed via the scripts in `deploy/`.
3. Each agent registers itself and then periodically posts a full environment snapshot to the server.
4. The server stores the snapshot, scoped to that tenant, replacing per cycle data (services, registry findings, scheduled tasks, and so on) so the picture always reflects the current state of the host.
5. On demand, the dashboard asks the server for attack paths, choke points, or a full graph. The server rebuilds the `networkx` graph from the current database state, runs the correlation engine to add derived lateral movement edges, scores every edge with the exploitability engine, and returns Dijkstra ranked paths.
6. Analysts use the dashboard to explore the graph, read narrative explanations of each path, and simulate the effect of fixing specific vulnerabilities or isolating specific machines.

## Security notes for anyone extending this project

- Agent to server auth uses a per tenant API key, and dashboard auth uses a signed JWT. Neither of these should ever be logged or committed to source control.
- All server side JWTs are signed with `REDPATH_JWT_SECRET`, which defaults to a dev only placeholder in `auth.py`. Set a real secret via environment variable before deploying anywhere beyond your own machine.
- The admin console's default credentials come from `admin/.env`. Do not reuse the sample values from `admin/.env.example` in anything resembling production.
- This tool is designed to enumerate the same information a real attacker would look for (admin access, exposed credentials, weak services, and so on). Only run agents against hosts and networks you are authorized to assess.

## Repository hygiene

The following are intentionally excluded from version control via `.gitignore` and should never be committed:

- `.env` files and anything else holding real credentials or secrets
- `agent/config.json` once it holds a real, enrolled API key (use `agent/config.example.json` as the template)
- `*.db` / `*.sqlite` files, since they hold live or simulated tenant data rather than schema
- Compiled binaries (`agent/redpath-agent.exe`, any built installer `.exe`/`.msi`)
- `node_modules/`, `dist/`, `release/`, and other generated build output
- Python virtual environments (`venv/`) and `__pycache__/`

If you need a working local agent binary or a seeded database, build/generate them locally using the instructions above, they are cheap to recreate and do not belong in source control.
