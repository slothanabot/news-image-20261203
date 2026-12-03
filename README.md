[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/slothanabot/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/slothanabot/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

# news-image-20261203 — The World in One Day (account B)

make.fun entry for **news-image-20261203** — "Sum up 3 December's world
news in one image" — built for the Slothana account (**keen-panda-72**).

## What it is

A map-centric image of Thursday 3 December 2026: a large world map with
**45 numbered story callouts**, a three-column legend naming each event,
and a "Top of the Day" strip. 45 stories across 9 regions (Europe, Middle
East, East Asia, South Asia, North America, Latin America, Africa,
Oceania, Global), with 15 small drawn scene vignettes (missile burst over
Kyiv, tanker fire off Hormuz, a satellite, the yen coin, an elephant in
Botswana, and more).

## How it runs

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py   # writes out/entry.png
```

Pure Python standard library only — the PNG is encoded by hand
(`zlib` + `struct`) and all text uses an embedded 5x7 bitmap font, so it
runs with no network and installs nothing. Output is deterministic:
two runs write byte-identical files. The image is 1024x1024 and well
under the 1 MiB limit.

## Files

- `main.py` — the whole program: PNG encoder, canvas, font, world map,
  stories, vignettes, legend, and top-stories strip.
- `.makefun/owner.json` — claim file naming the entry wallet.

## License

MIT — see `LICENSE`.
