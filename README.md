# Lanternfall

An original turn-based tactics game in pixel art, for phones first. Two chapters are playable. Weapons wear out and break, heroes can be promoted, and there is a camp with a shop between chapters.

## Play it locally

```
npm install
npm start
```

Then open http://localhost:8080. `npm start` copies `data/` into `web/data/` and serves `web/` (it needs Python 3).

## Where things are

| Folder | What it holds |
| --- | --- |
| `data/` | All game values as XML keys: stats, items, chapters, text, colours, timings. Edit these, not `web/data/`, which is a copy. |
| `web/` | The game itself: plain JavaScript modules, a stylesheet and the drawn sprite sheets. |
| `art/` | The programs that draw every sprite, tile, portrait and icon. |
| `test/` | Rule tests, a campaign simulator and browser tests. |
| `archive/` | The art test and the first Chapter 1 release. The old-save test uses the latter. |

## Commands

| Command | What it does |
| --- | --- |
| `npm test` | Rule tests |
| `npm run check` | Code check. It rejects raw numbers and colours in the game code, so values stay in XML. |
| `npm run simulate -- 40 gentle` | Plays 40 campaigns with a simple bot and prints win rates (`gentle` or `classic`) |
| `npm run art:2d` | Redraws tiles, portraits, backdrops, icons and window frames |
| `npm run art` | Redraws everything, including the figures |

`npm run art:2d` needs `pip install numpy scipy scikit-image pillow OpenEXR`. `npm run art` also needs Blender 4 on the path. To redraw only some figures, use `art/build.sh wren sexton`.

## Browser tests

These play the real screens at phone and desktop sizes and save screenshots in `test/browser/shots/`. They need Playwright:

```
npm install --no-save playwright && npx playwright install chromium
npm run build
node test/browser/play.cjs phone      # Chapter 1 walkthrough: phone, small, land or desk
node test/browser/camp.cjs phone      # camp, promotion, shop, the new foes
node test/browser/end.cjs phone       # Chapter 2 events and ending
node test/browser/soak.cjs 1 5 off    # plays a whole chapter: chapter (0 or 1), seed, battle scenes (full, fast or off)
node test/browser/extra.cjs old       # old (first-release save), lose or input
```
