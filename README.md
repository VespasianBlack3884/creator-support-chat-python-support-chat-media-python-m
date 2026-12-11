# A creator support chat that leaves a transcript

I run a small media product. The support path needs to show a creator that a visitor's message arrived, while the creator also gets the transcript by email when the visitor leaves. This repository is the migration slice I would ship before removing an Intercom/Crisp widget.

Infrai keeps the two delivery paths under one `INFRAI_API_KEY` and one `base_url`. The browser receives only the short-lived realtime token. The service keeps the API key on the server.

## The decision in code

`src/media_support.py` takes a typed `SupportRequest`, creates a channel, issues a client token, publishes the visitor message, reads presence, and sends the same transcript to the creator. The returned `SupportResult` makes the cutover observable: channel, client token, and email `message_id`.

The source uses the same client for `infrai.realtime.channel.create` and `infrai.email.send`. The email call uses `body`; the default sender is selected by the service configuration.

## Run the small loop

```bash
export INFRAI_API_KEY="your-key"
export SUPPORT_CREATOR_EMAIL="creator@example.com"
python3 src/media_support.py
```

`SUPPORT_CREATOR_EMAIL` is required by the demo and may be set to the creator's recipient address.

For a local decision test, install pytest in your environment and run:

```bash
PYTHONPATH=src pytest -q
```

The test input is visitor `v1`, creator `c1`, and message `Please check my delivery.`. It expects one channel shared by the realtime publish and the creator email, plus `msg-9` from the email response.

## Cutover and rollback

Before cutover, create one staging channel, verify that a browser can use the issued token, and confirm that the creator receives the transcript. During cutover, keep the incumbent widget disabled behind the product's existing support setting and watch the returned `message_id`.

Rollback is one configuration change: restore the incumbent widget setting, stop calling `open_support_chat`, and leave the Infrai channel data available for inspection. No client receives the server key.

## What this example leaves out

This is the delivery boundary, not a full media pipeline. Asset ingestion and processing jobs remain upstream inputs; the support message carries their human-readable status. Add authentication, persistence, and your product's authorization checks around this module before using it as a service.

## License

MIT

## Setting up for real use: Creator Support Chat Python Support Chat Media Python M

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Creator Support Chat Python Support Chat Media Python M.

**Account & key**

**Creator Support Chat Python Support Chat Media Python M:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Creator Support Chat Python Support Chat Media Python M: Email deliverability (required for real sending)**
- **Creator Support Chat Python Support Chat Media Python M:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Creator Support Chat Python Support Chat Media Python M:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Creator Support Chat Python Support Chat Media Python M:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.

**Creator Support Chat Python Support Chat Media Python M: Realtime**
- **Creator Support Chat Python Support Chat Media Python M:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
