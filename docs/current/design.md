# Design

Why CommerceFlow works the way it does, seen from four sides. The [overview](README.md) says where
everything is.

## Product: who needs what

| Person | Their morning question | Where it is answered |
| --- | --- | --- |
| Agent | Who wrote to us, and what must I send today? | Inbox, Orders, Tasks |
| Manager | Are we paid, are we late, are we running out? | Overview, Products, Activations |
| Admin | Did anything fail to arrive? | Events |
| Analyst | How is the month going? | Overview, reporting views |

The story the product must carry from start to end: someone asks a question on Instagram, an agent
turns it into a lead, the lead becomes an order, stock is set aside, a parcel goes out, the money
comes in, and the campaign that started it all gets the credit.

Rules that keep the figures honest:

| Subject | Rule |
| --- | --- |
| Stock | A confirmed order sets goods aside. A shipped order takes them off the shelf. A cancelled or returned order gives them back |
| Selling out | Staff cannot confirm more than is available. A web shop has already sold it, so its order is accepted and the shortage is shown |
| Payments | CommerceFlow records money, it never takes it. Nobody can record more than is due or refund more than was paid |
| Deliveries | One parcel per order. It is late when the promised day has passed and it has not arrived |
| Conversations | A message is never an order. A person decides. The sender is linked to a customer only by an exact id or phone number |
| Activations | Leads are credited to the activation chosen by staff. That is a record, not proof that the campaign caused the sale |

Left out on purpose: sending messages, taking payments, several warehouses.

## Engineering: how it fits together

```mermaid
flowchart LR
  meta[Messenger, Instagram, WhatsApp] --> events[(Event ledger)]
  shops[Shops] --> events
  events --> order[Orders] & chat[Conversations]
  chat --> lead[Leads] --> order
  activation[Activations] --> lead
  order --> stock[Stock] & delivery[Delivery] & payment[Payments]
```

- **One way in.** Every outside message goes through the same ledger: signature, stored once,
  retried or quarantined. A connector returns either an order or a message. Nothing else changes
  when a channel is added.
- **Stock follows from status.** One function says what an order holds in a given status. Any change
  is the difference between before and after, so no path can count twice.
- **Numbers that can be worked out are not stored.** What is due, whether a parcel is late and what
  a campaign brought in are calculated from the records.
- **The database has the last word.** Unique keys stop repeats, checks stop negative stock, and row
  locks stop two people from selling the last item.

## Operations: how it runs

| Concern | On your computer | Live site |
| --- | --- | --- |
| Start | `docker compose up` | A push to `main`, after the checks |
| Database | PostgreSQL in Docker | Neon, Singapore, beside the app |
| Events | A worker, within a second | During the request. Retries run with the next event and once a day |
| Watching | Prometheus and Grafana | Vercel logs |

- Tables change only through migrations, which run on every start and every deployment.
- Password guessing is slowed: 5 wrong tries per person and address, 30 per person or per address, in 15 minutes.
- Secrets live in environment variables. A channel without its secret refuses everything.

## Interface: how it feels

- **Quiet by default.** One text size for reading, one accent colour, no cards inside cards.
  Colour is spent on what needs attention.
- **Say it in a sentence.** "৳960 is still due" beats a badge and a number.
- **The picture means something.** The parcels in front of the pixel shop are the orders waiting to
  be shipped. The crates beside a product are its stock.
- **Four seconds, one hand.** The next step of an order is always the first button. Everything works
  on a phone.
- **Motion answers an action.** Rows open, markers slide, notices arrive. Reduced motion turns it off.
- **Six themes, one layout.** Pixel, minimalist, winter, spring, summer, autumn change colours,
  type and weather, never where things are.
