# Lanternfall

An original turn-based tactics game in pixel art, for phones first. Eight chapters tell a complete story, from the first dead lamp to the last bell. Weapons wear out and break, heroes can be promoted, there is a camp with a shop between chapters, and every chapter has its own twist: false lamps, a rescue against the tide, twins that won't stay down, an escape from the moths, mirrors. Heroes who fight side by side become friends: hear them out by the fire in camp, and they fight better together. The music and every sound are made in the browser from notes in an XML file.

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
| `app/` | The Android and iPhone app: a thin native shell around `web/`. See [docs/PHONE.md](docs/PHONE.md). |
| `art/` | The programs that draw every sprite, tile, portrait and icon. |
| `test/` | Rule tests, a campaign simulator and browser tests. |
| `archive/` | The art test and the first Chapter 1 release. The old-save test uses the latter. |

## Commands

| Command | What it does |
| --- | --- |
| `npm test` | Rule tests |
| `npm run check` | Code check. It rejects raw numbers and colours in the game code, so values stay in XML. |
| `npm run simulate -- 10 gentle` | Plays 10 campaigns with a simple bot and prints win rates (`gentle` or `classic`). `ONLY=5` tries one chapter by itself. |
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
node test/browser/soak.cjs 1 5 off    # plays a whole chapter: chapter (0 to 7), seed, battle scenes (full, fast or off)
node test/browser/bonds.cjs phone     # the fireside, friends in a fight, the rescue and the escape
node test/browser/tour.cjs 6 phone    # photographs a chapter and a fight with each of its foes
node test/browser/chain.cjs phone 1 8 # one party through every chapter and every camp
node test/browser/music.cjs           # measures every tune and plays every sound
node test/browser/extra.cjs old       # old (first-release save), lose or input
```

## Adding a chapter

Copy a `data/chapterN.xml`, give it a new `id`, and add its name to the `chapters` key in `data/ui.xml`. `npm test` checks that the map holds together: nothing buried in a wall, everything within reach, every name real.

A chapter is won by its `win` value: `boss` (defeat the boss), `bell` (reach the bell), `dawn` (hold out), `rescue` (cut every `<captive>` free; `grip` names a boss who holds one net shut until badly hurt) or `escape` (everyone climbs out at an `exits` tile, the lantern keeper last).

## Friendships and boss lines

Friendships live in `data/bonds.xml`: how fast they grow, what each rank gives, and the two talks for each pair. A scene called `meet.<boss>.<hero>` in a chapter plays the first time that hero fights that boss, and `half.<boss>` plays when the boss drops to half health.

## Font

Jersey 15, under the SIL Open Font License (`web/fonts/OFL.txt`).
