# Lanternfall: design for chapters 3 to 8

Everything here is original. Names, looks, monsters, music and story must not copy any existing game.

## Story
Wren keeps the lamps of the fen. Nine bells are ringing them out, one light per toll. Chapters 1 and 2 silenced two (Ossel, Threnn). Wren learned the trade from **Marl**, a keeper who walked off towards the Hollow Lamp three winters ago and never came back.

| Ch | Name | Theme id | Bell | Twist |
| --- | --- | --- | --- | --- |
| 3 | Too Many Lamps | `village` | 3rd, in the bell-house | Hold out till dawn and keep the hearth lamp lit. Some street lamps are monsters pretending. |
| 4 | Low Water | `shore` | 4th, on the wreck | The tide comes and goes every 3 turns. Mudflats turn into water. Foes swim. |
| 5 | Aye and Nay | `orchard` | 5th and 6th | Twin bosses. One gets back up unless the other is down too. |
| 6 | What the Moths Want | `mine` | 7th | Moths fly, are drawn to lit lamps, and can't see anyone who stands in the dark. |
| 7 | The House of Keepers | `hall` | 8th | The mirrors send out echoes of your own party. |
| 8 | The Hollow Lamp | `crown` | 9th | Marl rings the last bell. Then the lamp itself wakes up. Lit beacons strip its armour. |

## Look
GBA-era proportions, high detail, eerie storybook horror: wax, bells, drowned things, wrong faces. The monsters are the best-loved part of the game. Make them **unsettling in silhouette first**, then in detail. No gore. Heroes are warm and slightly shabby. Only colours in `data/palette.xml` (do not edit that file; new ramps for these chapters are already at the end). Light comes from the upper left. Every pixel is fully opaque or fully clear.

## Figures
Each needs five animations, same ids, sizes, views, `turns` and frame style as the existing cast: `<id>_map_idle`, `<id>_map_walk` (4 directions), `<id>_battle_idle`, `<id>_battle_attack` (one frame with `hit="1"`), `<id>_battle_hurt`. Heroes face right in battle, foes face left (see how `snuffer`, `sexton`, `wickshot` do it).

### Set A (`art/cast_a.py`, `data/sprites_a.xml`)
- `pell` hero. Young adult, apprentice of the village bell-house, defected to the lamps. Mustard (`amber`) short coat, oversized `moss` scarf, cropped pale hair (`straw`), carries a **chime staff**: a short pole with a brass hoop hung with five small hand bells. Fights by singing: the attack raises and shakes the staff, mouth open, a ring of light around the hoop; on the `hit` frame the game itself adds a flying orb, so the figure stays roughly in place.
- `pell2` promoted: longer coat with `brass` hem, `linen` cloak, a bigger double-hoop staff with a small flame in the middle.
- `dollop` hero. A **friendly** tallow giant (start from `hulk`): still huge, slumped and drippy, but a warm lit candle on the head, a knitted `coat`-red scarf, small bright flame eyes, carries a torn lamp post whose lantern still **burns**. Should be lovable and a bit alarming. Faces right in battle.
- `dollop2` promoted: a crown of five lit candles, a `scarf`-teal banner cloth over one shoulder, a bigger lamp post with two lanterns.
- `lampwight` foe. Chapter 3's monster. Folded up it passes for a street lamp. Unfolded: a body as thin as an iron post (`robe`/`steel`), far too many joints, arms that reach the ground with long glass fingers, a lantern for a head with a **pale human face pressed against the inside of the glass**, lit from behind. Attack: arms unfold and rake forward.
- `facewearer` boss of chapter 3, "The Borrowed Face". A bigger lampwight in a grey keeper's coat like Wren's, carrying a cluster of three or four lanterns on hooked poles from its back, **each with the same sleeping face**. Its own head is an empty lantern with the door swinging open. Attacks by holding a face-lantern forward (range 1 to 2, the game adds an orb).
- `drownling` foe. Chapter 4. Thin drowned thing on all fours, `brine`/`bone` skin, back-bent elbows, wet weed (`kelp`) for hair hiding everything but a round ring-toothed mouth. Low silhouette. Attack: springs and latches.
- `undertow` boss of chapter 4, "Mother Undertow". Tall, a bell-shaped skirt of fishing nets and shells with too many small hands holding its hem from the inside, long wet hair over the face, a rusted anchor (`rust`) on a chain. Attack: swings the anchor overhead (range 1 to 2).

### Set B (`art/cast_b.py`, `data/sprites_b.xml`)
- `grafter` foe. Chapter 5. An orchard scarecrow that grew: a trunk body (`umber`, `ash` bark), branches grafted on as arms with **wax seals at each joint**, pruning hooks for hands, a sack head with a stitched smile and one white blossom. Attack: scissors both hooks.
- `aye` and `nay`, twin bosses of chapter 5. Two very tall thin figures in bell-shaped hoods, mirror images: `aye` in `bone`/`brass` nodding forward with a **smile** cut into its mask, `nay` in `plum`/`steel` leaning back with a **frown**. Each holds a hand bell as big as a head. `aye` sings (range 1 to 2, game adds an orb), `nay` swings its bell like a hammer. They should look wrong when standing side by side.
- `gloamoth` foe. Chapter 6. A person-sized moth that flies (hover a little above the ground shadow, wings beating in idle and walk). Dusty `bone`/`umbra` wings whose pattern reads as a **pale, blank human face** when spread. Thin dangling legs. Attack: wings snap open to show the face, dust.
- `patient` boss of chapter 6, "The Patient One". A hanging cocoon-robed thing (`bone` silk, `umbra`) standing on the tips of folded wings, a serene porcelain mask, and a coiled proboscis tongue as long as it is tall. Attack: the tongue uncoils (range 1 to 2).
- `vesk` boss of chapter 7, "Marshal Vesk". Human, Corvin's old commander. Heavy `steel`/`shroud` plate, a cracked bell worn as a full helm with one eye-slit glowing `gloom`, a huge two-handed sword (range 1). Stiff parade-ground posture.
- `marl` boss of chapter 8, first form. Human, older, Wren's teacher: a long weathered keeper's coat (`robe` with `coat` lining), grey hair tied back, tired and kind face, a keeper's lantern burning **black flame** (`blackfire`) and a curved sabre like Wren's. Pose echoes Wren's own.
- `hollow` boss of chapter 8, last form, "The Hollow Lamp". As big as the battle frame allows (about 140 px tall), a colossal old lantern walking on its own bent iron legs, its glass broken outward like teeth, **a dark inside with one huge patient eye of `blackfire`**, chains and small dead lanterns dangling. On the map it fills its 48x56 frame. Attack: opens and exhales black light (range 1 to 3).

## Places
Six themes. Each has `web/assets/tiles<N>.png` in exactly the layout of `tiles2.png` (see `art/chapel.py`) and `web/assets/battle_bg<N>.png` in the size and ground line of `battle_bg2.png`. File: `art/places.py`. Layers: base, path, tall, water (4 frames, plus full variants), decor row, wall tops (row 13), wall faces (row 14).

| N | Theme | base | path | tall | water | walls | decor row, in this order |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3 | `village` | dark damp turf | cobbled street, warm wet stones | overgrown garden | canal | crooked timber-framed wall | leaves puddle crates cabbages papers |
| 4 | `shore` | rippled wet sand | slick mudflat, clearly darker and glossier than sand | marram grass | sea with foam edge | dark sea cliff | shells weed starfish planks bones |
| 5 | `orchard` | pale ash grass | trodden earth with wax drips | tall white grass | pool of milky wax | dry-stone wall | petals windfalls waxdrips roots stumps |
| 6 | `mine` | rough cave rock | worn stair slabs | cocoon silk and rubble | bottomless black drop with drifting dust | rock wall with timber props | moths cocoons rails lantern_bits dust |
| 7 | `hall` | dark floorboards | long red carpet with brass edge | broken mirror glass | black mirror floor, faint reflections | panelled wall with portraits whose faces are scratched out | shards books candles letters footprints |
| 8 | `crown` | pale weathered lighthouse stone | rings of brass inlay | rubble and chains | open night sky far below, stars and slow cloud | broken parapet | feathers chains oilstain cracks lenses |

Battle backdrops: village = crooked rooftops and one lit window, shore = wreck and a low huge moon, orchard = rows of dripping white trees, mine = shaft with hanging cocoons and a far stair, hall = long gallery with tall mirrors, crown = lighthouse gallery above the clouds with the first line of dawn.

Props (Blender, `art/props_places.py`, `data/sprites_places.xml`). `small` view = 40x72, `prop` = 112x104, `tower` = 112x176. Solid footprint in tiles is given as wide x deep.
- village: `house` prop 3x2 (tall, crooked, lit windows, different from `hut`), `house_dark` prop 3x2 (another shape, shutters closed), `bellhouse` tower 3x2 (small wooden bell tower), `well` small 1x1, `hearth` / `hearth_off` small 1x1 (**the** lamp of the village: a big old iron lamp on a stone foot, clearly grander than `post`)
- shore: `wreck` tower 3x2 (ribs and mast of a ship with a bell hung in it), `boat` prop 2x1 (upturned rowing boat), `netpole` small 1x1, `rock` small 1x1
- orchard: `waxtree` and `waxtree2` small 1x1 (white, dripping, about as tall as `oak`), `press` prop 3x2 (cider press shed), `hive` small 1x1
- mine: `cocoon` small 1x1 (hanging, person-shaped inside), `stalagmite` small 1x1, `winch` prop 3x2
- hall: `mirror` small 1x1 (tall standing mirror), `shelf` prop 3x1 (bookcase), `table` prop 3x1 (long dining table), `candelabra` / `candelabra_off` small 1x1
- crown: `greatlamp` tower 3x2 (the Hollow Lamp asleep: a giant dark lantern), `beacon` / `beacon_off` small 1x1, `statue` small 1x1 (kneeling stone keeper)

## Portraits (`art/portrait_deep.py`, drawn like `art/portrait.py`: 120x128, three frames: normal, blink, talk)
`pell`, `dollop` (melted wax face, warm flame eyes, shy smile), `facewearer` (an empty lantern; behind it the borrowed sleeping face), `undertow` (hair over the face, one white eye, wet), `aye` (smiling bell mask), `nay` (frowning bell mask), `patient` (porcelain mask, coiled tongue), `vesk` (cracked bell helm, one glowing slit), `marl` (older, tired, kind; black flame light from below), `hollow` (broken glass teeth round one huge eye).

## Icons (`art/icons.py`, 24x24, appended to the end of the order in `data/ui.xml`)
Hero gear: `sabre2` (keeper's sabre, brass guard), `fork` (tide fork), `stormaxe`, `pinbow`, `chimes` (hoop of hand bells), `carol` (songbook with a flame), `hearthkettle`, `comb` (honeycomb salve), `whetstone`, `spyglass`, `broth`.
Foe gear: `fingers` (glass claws), `facelamp`, `teeth` (ring of teeth), `anchor`, `shears`, `handbell`, `dust`, `tongue`, `greatsword`, `blackflame`, `eye2` (the hollow eye).
Interface: `note` (music), `sunrise`, `tide`, `twin` (two masks), `mothicon`, `echo` (a hollow double), `ward` (shield), `hearthicon`.
