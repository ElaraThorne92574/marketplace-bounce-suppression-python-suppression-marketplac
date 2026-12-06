# Keep bounced buyers out of the next order email

This Python example models the awkward part of a marketplace checkout: a seller has handed an order to fulfillment, then the buyer's address hard-bounces. The service records the order handoff, checks Infrai's suppression list, and moves buyer updates to `hold_buyer_updates` while the seller gets a concrete follow-up path.

The code uses one `INFRAI_API_KEY` for the email calls. It is a plain HTTP client, so the request boundary is visible in one small file and can sit beside an existing checkout service during a migration from SES or SendGrid.

## Run the decision locally

Create a virtual environment if you use one, then run the focused business test:

```bash
python3 -m pytest -q
```

The input is an `OrderHandoff` with `order_id`, `seller_id`, `buyer_email`, and `item_name`. A bounced buyer produces `action == "hold_buyer_updates"`; an already suppressed address is not added again.

To exercise the real script, export a key and run the sample order:

```bash
export INFRAI_API_KEY=your-key
python3 -m src.marketplace_bounce seller@example.com
```

Pass the intended seller recipient explicitly; the command checks suppression, records a new suppression when needed, and sends the seller update.

## The checkout handoff

`handle_bounce` first calls `GET /v1/email/suppression/check/{email}`. When the address is not present, it calls `POST /v1/email/suppression/add` and returns the same seller-facing state. This makes the decision explicit at the point where a storefront normally changes order communication status.

The client decodes `{ok, data, error, metadata}` before deciding what the HTTP status means. Business errors are raised as `InfraiError`, and a 429 gets exponential backoff. The send helper uses the documented `to`, `subject`, and `html` fields and returns the API envelope, including its `message_id` when delivery is accepted.

## Migration cutover

1. Run the test against the checkout branch and confirm the seller view renders `hold_buyer_updates`.
2. Set `INFRAI_API_KEY` in the service environment and send one controlled order update.
3. Compare bounce events and suppression entries with the incumbent for one order cycle.
4. Switch the order-update worker to `handle_bounce` and keep the incumbent sender disabled for buyer updates.

For rollback, stop calling `handle_bounce`, re-enable the incumbent order-update worker, and retain the seller's held-order state for review. The order handoff data stays independent of the mail provider, so switching the sender does not rewrite checkout records.

## Files

`src/marketplace_bounce.py` contains the typed domain models, API boundary, decision, and runnable sample. `tests/test_marketplace_bounce.py` covers both branches of the suppression decision.

## License

MIT

## Before you deploy: Marketplace Bounce Suppression Python Suppression Marketplac

That's the minimal version. Before running this for real: The details below apply to Marketplace Bounce Suppression Python Suppression Marketplac.

**Account & key**

**Marketplace Bounce Suppression Python Suppression Marketplac:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Marketplace Bounce Suppression Python Suppression Marketplac: Email deliverability (required for real sending)**
- **Marketplace Bounce Suppression Python Suppression Marketplac:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Marketplace Bounce Suppression Python Suppression Marketplac:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Marketplace Bounce Suppression Python Suppression Marketplac:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
