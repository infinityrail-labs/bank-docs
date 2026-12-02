# Operations: running it for real (`Dockerfile`, `docker-compose.yml`, `Caddyfile`, `ops/`, `scripts/`, `.github/`)

*Not a code layer: the **machinery around** the code. Files measured on 2026-12-02.*

## In one sentence
How the program is **built, started, protected, watched, backed up and tested** automatically.

## An everyday picture
The building around the bank: the **front door** (Caddy: only it faces the street), the **vault door** (the database, not reachable from outside), the **security cameras** (Prometheus, Alertmanager, Grafana), the **nightly courier** that takes copies of the books off-site (backups), and the **building inspector** (CI) who checks every change before it is accepted.

## Ramu, Somu and Hari
The building around the bank: one front door facing the street, a vault nobody outside can reach, cameras and dials on the wall, a nightly courier carrying copies of the books off-site, and an inspector who checks every change before it is accepted. Hari reads the runbook when an alarm rings.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 10.*

## The pieces
![The pieces](../../diagrams/layer-o1-operations-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Inet["Internet"] --> Caddy["caddy: HTTPS, admin paths limited to your office"]
  Caddy --> App["app: the Rust service (read-only, non-root)"]
  App --> DB[("db: PostgreSQL, not published")]
  subgraph Optional ["--profile ops"]
    Prom["prometheus"] --> Alert["alertmanager"]
    Graf["grafana"] --> Prom
    Back["backup (hourly dump + head file)"]
  end
  Prom --> App
  Back --> DB
```

</details>

## The files
**Container and server**

| File | Lines |
|---|---:|
| `Dockerfile` | 31 |
| `docker-compose.yml` | 176 |
| `Caddyfile` | 19 |

**Monitoring (`ops/`)**

| File | Lines |
|---|---:|
| `ops/alertmanager.yml` | 43 |
| `ops/alerts.yml` | 80 |
| `ops/grafana/dashboards/bank.json` | 404 |
| `ops/grafana/provisioning/dashboards/dashboards.yml` | 8 |
| `ops/grafana/provisioning/datasources/prometheus.yml` | 12 |
| `ops/loki.yml` | 29 |
| `ops/prometheus.yml` | 23 |
| `ops/promtail.yml` | 27 |
| `ops/slo.yml` | 39 |

**Scripts (`scripts/`)**

| File | Lines |
|---|---:|
| `scripts/backup.sh` | 25 |
| `scripts/backup_health.sh` | 8 |
| `scripts/backup_loop.sh` | 54 |
| `scripts/gen-secrets.sh` | 23 |
| `scripts/publish_anchors.py` | 105 |
| `scripts/restore_drill.sh` | 32 |
| `scripts/test_publish_anchors.py` | 37 |

**Automatic checks (CI)**

| File | Lines |
|---|---:|
| `.github/ISSUE_TEMPLATE/bug_report.md` | 12 |
| `.github/ISSUE_TEMPLATE/feature_request.md` | 8 |
| `.github/copilot-instructions.md` | 2 |
| `.github/dependabot.yml` | 15 |
| `.github/pull_request_template.md` | 10 |
| `.github/workflows/ci.yml` | 36 |
| `.github/workflows/release.yml` | 38 |

## The image (`Dockerfile`)
One build, **two images**:

- **`app`** (default): a small `debian:bookworm-slim` image with the compiled program, run as a **non-root** user, with a health check (`bank_backend healthcheck`).
- **`backup`**: PostgreSQL's tools plus the program (for `bank_backend verify`) and the `scripts/` folder.

The build compiles with `--locked` (exact dependency versions from `Cargo.lock`) and copies `ui/` in, because the web consoles are compiled **into** the program.

## The stack (`docker-compose.yml`)
| Service | Job | Notes |
|---|---|---|
| `db` | PostgreSQL 17 | **not published** to the network; only `app` can reach it; data in a named volume |
| `app` | the Rust service | `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges`; secrets come from **Docker secrets** (`NAME_FILE`), not the environment |
| `caddy` | the front door | automatic HTTPS certificate; answers `/admin/*`, `/dashboard`, `/metrics`, `/chain`, `/rates/*` only for `ADMIN_ALLOWED_CIDRS` (your office or VPN); everyone else gets a plain `404`; overwrites `X-Forwarded-For` |
| `prometheus`, `alertmanager`, `grafana`, `backup` | monitoring and backups | optional: `docker compose --profile ops up -d` |

Start: `scripts/gen-secrets.sh && cp .env.example .env && docker compose up -d --build`.

## Monitoring and alerts (`ops/`)
- **`alerts.yml`**: what should wake someone (critical) and what can wait. Each alert says what to do first, pointing at `docs/RUNBOOK.md`. Examples: `LedgerIntegrityFailed` (`bank_chain_valid == 0`, immediately, a security incident), `BankDown` (the service stops answering for 2 minutes), `HighServerErrorRate`.
- **`prometheus.yml`**: scrapes `/metrics` from the app.
- **`alertmanager.yml`**: where alerts go (a webhook address from a secret).
- **`grafana/`**: a ready-made dashboard (`dashboards/bank.json`) and its data-source setup.

## Backups (`scripts/`)
| Script | What it does |
|---|---|
| `backup.sh` | A consistent dump + a `.head` file (the ledger's last block and hash at that instant) + a checksum. Deletes backups older than 14 days. **Copy them off the machine and encrypt them**: they contain customer data. |
| `backup_loop.sh`, `backup_health.sh` | Run the backup on a timer inside the `backup` container; report whether the last one is recent. |
| `restore_drill.sh` | **Proves a backup works.** Restores into a scratch database, runs the integrity check, checks the last block matches the `.head` file, then drops the scratch database. Never touches the live one. Run it weekly. |
| `publish_anchors.py` | Copies the ledger's anchors **outside** the bank (so history cannot be rewritten unnoticed). |
| `gen-secrets.sh` | Makes strong random secrets for the first start. |

## Continuous integration (`.github/workflows/ci.yml`)
Every push runs, on GitHub's servers:
1. `cargo fmt --check`: formatting.
2. `cargo clippy --all-targets -- -D warnings`: common mistakes become errors.
3. `cargo test`: all the tests, against a real PostgreSQL service.
4. `cargo audit`: known vulnerabilities in dependencies. Two advisories are accepted, with reasons, in `.cargo/audit.toml` (crates that appear in `Cargo.lock` but are never compiled; re-check after upgrading `sqlx`). A **new** advisory fails the build.
5. `docker build`: the image must build.

The app (`bank-app`) CI runs `flutter analyze`, `flutter test` and a web build, with Flutter **pinned** to 3.47.9 (a newer one can add new warnings by itself). The SDK repo runs the offline tests of each language.

## Releases, supply chain and deployment (added later)
- **`release.yml`** (platform): push a tag like `v0.2.0` and GitHub builds the container image, publishes it to the GitHub container registry, makes a **software bill of materials** (what is inside the image) and a GitHub release. The app repo has its own `release.yml` that builds the Android APK. Until a real signing key is added the APK is **debug-signed: testing only**.
- **Dependabot** (all four repos) opens weekly pull requests for out-of-date dependencies. **Secret scanning** with push protection and vulnerability alerts are on.
- **Branch rules:** `main` cannot be force-pushed or deleted. Required checks are set on the code repos; a solo maintainer can still push as admin.
- **`deploy/kubernetes/app.yaml`:** three copies, rolling updates that never drop below two (`maxUnavailable: 0` and a disruption budget), autoscaling at 70% CPU, health probes, a read-only root file system, no privilege escalation, and a network policy. The database is **not** in it: use a managed PostgreSQL. Steps are in `docs/DEPLOY.md`.
- **`loadtest/k6.js`:** a k6 script that hammers transfers between two hot accounts. A laptop run measured about 50 transfers per second with a 95th-percentile answer of 37 ms and no errors. That is a smoke test, **not** a capacity plan.
- **Central logs:** the `ops` profile also starts **Loki** (keeps 31 days on local disk) and **Promtail** (reads the containers' log files read-only, never the Docker socket) with a Loki data source in Grafana. Search by `level` or by the `x-request-id` every response carries. Checked end to end with a test container.
- **Platform builds (app repo):** `platforms.yml` builds the Flutter app for Android, Linux, Windows (on Visual Studio 2022), macOS and iOS (unsigned) on every push. It proves the app compiles everywhere, not that it runs.
- **`AGENTS.md`** in every repo: one set of instructions for any coding agent or person (Claude, GPT, Gemini, Copilot); `CLAUDE.md` and `GEMINI.md` only point to it.

## The runbook
`docs/RUNBOOK.md` in `bank-platform` is the on-call guide: each alert, what it means and the first action; how to resolve every kind of review item; how to onboard, suspend and rotate a client; the restore drill; secret rotation. The [operator tutorial](../../guides/tutorial-operator.md) is the friendly version.

## Common mistakes
- Exposing the database port. It is deliberately not published.
- Keeping backups only on the same machine.
- Skipping the restore drill. An untested backup may be useless exactly when it is needed.
- Putting a secret in `docker-compose.yml` instead of a Docker secret.

**Previous:** [Layer 9: The database](b9-database.md) | **Back to** [the developer handbook](../README.md)
