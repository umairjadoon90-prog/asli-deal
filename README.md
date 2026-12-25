# Asli Deal
Reads the public price lists of 44 Pakistani shops (clothes, shoes, watches, leather, electronics, export leftovers, used shoes) every three hours, remembers prices, and shows good things that are really below their usual price.

- `tools/check.py`: reads, remembers, judges. `tools/quality.py`: which deals are good enough to be top picks. `alerts.json`: phone alerts, switched off.
- `tools/shops.py`: electronics shops, item kinds, and matching the same model across shops.
- `web/`: the app. `.github/workflows/check.yml`: the schedule. Published from the `gh-pages` branch, which also holds the price memory (`state.json`).
- `tests/rules.py`: run before every change. `LEARNED.md`: standards and lessons so far.
