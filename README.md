# CommerceFlow

A small shop sells through its website, WooCommerce, chat and spreadsheets. CommerceFlow brings
those orders and questions into one place, once each, and shows what needs doing next.

Live: <https://commerceflow-nu.vercel.app>

![The overview page in its six themes](docs/current/themes.png)

- **Orders from anywhere.** Signed webhooks, CSV or Excel files, or typed in by hand. All of them
  pass through the same rules.
- **Nothing twice, nothing lost.** A repeated event is ignored. An event that cannot be handled
  waits in a list with the reason, and can be replayed after the fix.
- **From question to cash.** A message becomes a lead, a lead an order. Stock is set aside, the
  parcel is followed, and what is still due is always clear.
- **Work, not only data.** Leads, tasks, campaigns, order steps, roles and an audit log.
- **Figures that agree.** The dashboard, the Excel report and the SQL views share one definition.

Built with FastAPI, PostgreSQL, React and TypeScript. The demo data is invented.

## Start it

You need Docker. Copy `.env.example` to `.env`, replace the `CHANGE-ME` values, then run:

```
docker compose up --build
```

| Address | What it is |
| --- | --- |
| http://127.0.0.1:8000 | The app. Sign in as `admin@example.com` with your `SEED_PASSWORD` |
| http://127.0.0.1:8000/docs | The API |
| http://127.0.0.1:3001 | Grafana |
| http://127.0.0.1:9091 | Prometheus |

Everything else is in [docs/current](docs/current/README.md): structure, decisions, progress and
known gaps, with the reasons in [the design](docs/current/design.md). Past milestones are in [docs/history](docs/history/2026-12.md).

Its orders can be analysed in the
[Commerce Intelligence Lab](https://github.com/beiged-kybou/commerce-intelligence-lab).
