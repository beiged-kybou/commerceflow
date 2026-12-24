# CommerceFlow today

This page describes the project as it is now. [Design](design.md) says why it works this way. When something changes, change it here and add a line
to [the history](../history/2026-12.md).

## What it does

| Page | What people do there |
| --- | --- |
| Overview | See sales, open work and channels for 7, 30 or 90 days. Download it for Excel |
| Inbox | Read questions from Messenger, Instagram and WhatsApp. Turn one into a customer or a lead |
| Orders | Filter, add an order, move it to its next step, record payments, plan the delivery |
| Products | See what is available and running out, count the shelf |
| Customers | Search, add |
| Leads, Tasks | Follow up on possible sales and on work that is due |
| Activations | Plan campaigns and fairs, note what they cost, see the leads they brought |
| Imports | Upload a file, see which rows fail and why, then commit the good ones |
| Events | See what other systems sent, replay what failed, simulate a shop or a message |

Four roles, each with more than the one before:

- **Analysts** see the overview and the products.
- **Agents** also work with the inbox, orders, customers, leads and tasks.
- **Managers** also edit products, count stock, plan activations, import files and export order lines.
- **Admins** also handle events.

## How it works

```mermaid
flowchart LR
  outside[Shops and social channels] --> intake[Check signature, store once]
  intake --> ledger[(inbound events)]
  ledger --> worker[Worker]
  file[CSV or Excel] --> preview[Dry run] --> service
  form[Order form] --> service
  worker --> service[Orders, stock, payments, parcels]
  worker --> inbox[Conversations] --> db
  service --> db[(PostgreSQL)]
  db --> views[reporting views] --> dashboard[Dashboard, Excel, lab]
```

1. A webhook is verified, stored and answered at once. The database refuses a second copy.
2. The worker takes one event at a time with `FOR UPDATE SKIP LOCKED`, so two workers never share
   one. It retries what may pass later. It quarantines what a person must fix.
3. Every shop order becomes the same `OrderInput` and every chat message the same `MessageInput`.
   One function records each. Stock, payments and the parcel follow from the order.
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
it in `connectors/registry.py`. **To connect Messenger, Instagram or WhatsApp,** create a Meta app,
set `META_APP_SECRET` and `META_VERIFY_TOKEN`, and give Meta the address `/api/v1/webhooks/meta`.
**To add a theme,** add its colours to `theme/themes.css` and its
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
  request (`PROCESS_EVENTS_INLINE=true`), once a day the scheduler calls
  `/api/v1/events/retry-due` to retry the rest, and `/metrics` is off. The database is Neon.

## Progress

| Part | State |
| --- | --- |
| API, worker, interface, demo data | Done |
| Docker, CI, monitoring | Done |
| Stock, payments, deliveries, inbox, activations | Done |
| Live site | <https://commerceflow-nu.vercel.app>, with demo data |
| Deployment on every push | Waiting: the Vercel GitHub App needs access to this repository. Until then: `vercel deploy --prod` |

## Known limits

- WooCommerce and Meta are tested with sample messages in their documented format, not with live
  accounts.
- Messages can be read, not sent. Staff answer in the channel's own app.
- Payments are written down, not taken. There is one warehouse.
- On Vercel, an event that must be retried may wait until the next day.
- Not built, though the plan mentions them: Shopify, Google Analytics, Google Sheets and Meta Ads
  connectors, merging customers, and managing staff accounts in the interface.
- Prometheus and Grafana run only with Docker, not for the live site.
