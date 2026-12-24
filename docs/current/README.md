# CommerceFlow today

This page describes the project as it is now. When something changes, change it here and add a line
to [the history](../history/2026-12.md).

## What it does

| Page | What people do there |
| --- | --- |
| Overview | See sales, open work and channels for 7, 30 or 90 days. Download it for Excel |
| Orders | Search, filter, add an order, move it to its next step |
| Customers, Products | Search, add, edit |
| Leads, Tasks | Follow up on possible sales and on work that is due |
| Imports | Upload a file, see which rows fail and why, then commit the good ones |
| Events | See what other systems sent, replay what failed, simulate a shop |

Four roles, each with more than the one before:

- **Analysts** see the overview and the products.
- **Agents** also work with orders, customers, leads and tasks.
- **Managers** also edit products, import files and export order lines.
- **Admins** also handle events.

## How it works

```mermaid
flowchart LR
  shop[Shop webhooks] --> intake[Check signature, store once]
  intake --> ledger[(inbound events)]
  ledger --> worker[Worker]
  file[CSV or Excel] --> preview[Dry run] --> service
  form[Order form] --> service
  worker --> service[Order service]
  service --> db[(PostgreSQL)]
  db --> views[reporting views] --> dashboard[Dashboard, Excel, lab]
```

1. A webhook is verified, stored and answered at once. The database refuses a second copy.
2. The worker takes one event at a time with `FOR UPDATE SKIP LOCKED`, so two workers never share
   one. It retries what may pass later. It quarantines what a person must fix.
3. Every source becomes the same `OrderInput` shape, and one function records it.
4. An import preview runs the real import inside a transaction and undoes it. The preview
   therefore cannot disagree with the result.

## Where things are

| Folder | Contents |
| --- | --- |
| `commerceflow/api` | Addresses, sign-in, roles, errors. No business rules |
| `commerceflow/domains` | Business rules, one folder per subject |
| `commerceflow/connectors` | One file per outside system |
| `commerceflow/models` | Tables |
| `commerceflow/worker.py` | The background process |
| `commerceflow/seed` | Demo data |
| `migrations` | Table changes and the `reporting` views |
| `web/src/pages`, `components`, `theme`, `scene` | Pages, shared parts, the six themes, the pixel street |
| `infra/monitoring` | Prometheus alerts and the Grafana dashboard |

**To add a shop system,** write a connector with the four functions described in `connectors/base.py` and list
it in `connectors/registry.py`. **To add a theme,** add its colours to `theme/themes.css` and its
name to `theme/themes.ts`.

## Decisions

| Decision | Reason |
| --- | --- |
| The queue is a PostgreSQL table. The plan named Redis | An event and its result are saved together. One service less to run |
| One company per installation. The plan had workspaces | No page needs more, and every query stays simpler |
| Customers are matched by exact email, phone or shop id only | A wrong merge is worse than a duplicate |
| Money is stored as decimals, times in UTC, days follow `APP_TIMEZONE` | Totals do not drift, and "today" means today in Dhaka |
| TypeScript types come from the API contract | A test fails when the two differ |
| The interface uses plain CSS variables | A theme is one block of colours |

## Work on it

You need [uv](https://docs.astral.sh/uv/), Node 24 and Docker.

```
docker compose up -d postgres
uv sync
uv run alembic upgrade head
uv run python -m commerceflow.seed
uv run uvicorn commerceflow.main:app --reload
npm --prefix web ci
npm --prefix web run dev
```

Run `uv run python -m commerceflow.worker` in another terminal, or set
`PROCESS_EVENTS_INLINE=true`.

Checks, the same as in CI:

```
uv run ruff check .
uv run mypy commerceflow
uv run pytest
npm --prefix web run lint
npm --prefix web test
```

After changing the API, run `uv run python -m commerceflow.contract` and
`npm --prefix web run types`.

## Running it

- **CI** (`.github/workflows/ci.yml`): backend checks with a real PostgreSQL, web checks, image build.
- **Monitoring**: Prometheus reads the API and the worker. Four alerts: a service is down, events
  are quarantined, events are piling up, more than 5% of requests fail.
- **Vercel**: `pyproject.toml` and `vercel.json` hold the settings. Each deployment builds the
  interface and updates the tables. There is no worker there, so events are handled during the
  request (`PROCESS_EVENTS_INLINE=true`), and `/metrics` is off.

## Progress

| Part | State |
| --- | --- |
| API, worker, interface, demo data | Done |
| Docker, CI, monitoring | Done |
| Live site | Waiting for a hosted PostgreSQL database |

## Known limits

- **No limit on sign-in attempts.** Add one before real customers' data goes in.
- On Vercel an event is tried once, during its request. One that should be retried stays pending,
  because no worker picks it up again.
- WooCommerce is tested with a sample order, not with a live shop.
- Not built, though the plan mentions them: social media connectors, payments, fulfilment, stock
  levels and marketing activations.
- Prometheus and Grafana run only with Docker, not for the live site.
