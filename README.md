# Asli Deal
Reads the public price lists of 17 Pakistani brands every three hours, remembers prices, and shows only what is really below its usual price.

- `tools/check.py`: reads, remembers, judges. `alerts.json`: which deals may send a phone alert (needs the `NTFY_TOPIC` secret).
- `web/`: the app. `.github/workflows/check.yml`: the schedule. Published from the `gh-pages` branch, which also holds the price memory (`state.json`).
