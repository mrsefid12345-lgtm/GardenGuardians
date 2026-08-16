# Garden Guardians V5.8.1

## V5.8.1 (final pass for this project)
- Pause menu now has a SETTINGS button (RESUME / SETTINGS / QUIT TO MENU). Opening Settings from the pause menu returns you to your paused game when you hit BACK or ESC, instead of dumping you to the main menu - your game state is untouched while you are in there.
- Opening Settings from the main menu still behaves as before (BACK goes to the main menu).

# Garden Guardians V5.8.0

## V5.8.0 (this pass)

**Fusion rules loosened**
- Same-type fusions are now allowed too (e.g. Bomb + Bomb), not just different-type. Fusion type string no longer shows a silly doubled name like "bomb+bomb" for those.
- Password changed to matyar12345.

**Textures - a real second pass**
- Rewrote the generator (tools/gen_textures.py) with genuine per-plant variation: petal count/shape, barrel length, wall surface (smooth/brick/mossy), fuse count, spike count, size, and a hue-shifted accent color all randomized per individual plant - not just per category anymore. Regenerated all 30.
- Zombies got a real second pass too: shared sickly-green skin tone so they all read as "zombie" first, tattered clothing edges, a unique wound mark per individual, messy hair, and a distinct silhouette/prop per kind (Shield carries an actual shield, Armored has a helmet+chestplate, Flying has wings, Bomber has a blinking charge, Healer has a cross armband, Stealth is semi-transparent with a hood, Summoner has a robe+staff, Splitter has a visible seam, Tank/Giant/Boss have head spikes, Swarm shows extra small heads). Regenerated all 15.
- Fusion texture no longer splits parents left/right down the middle - it now layers both textures on top of each other (one at partial transparency) so the result reads as one creature with traits of both, ringed in gold to mark it as a fusion at a glance.

**Index search**
- Type to search by name or type/kind on any of the three Index tabs (Plants/Zombies/Fusions) - no need to click into a box first, just start typing while the Index is open. X button clears it.

**GOD MODE additions**
- KILL ALL ZOMBIES button - clears the field instantly.
- AUTO-SPAWN ON/OFF toggle - turns off the normal wave spawner entirely so only zombies you manually spawn appear.
- New right-side panel: search + scroll through every plant that exists (including any fusion youve made this run), click one, then click the board to place it for free - no cost, no cooldown.

Everything above was tested headlessly before packaging: all new textures render without errors for every plant/zombie/fusion, same-type fusion works and shows a clean type label, Index search filters correctly, all GOD MODE additions (kill all, auto-spawn toggle, free-placement picker with search) work end to end, and a combined ~100s simulation with the new textures active runs with zero errors.

# Garden Guardians V5.7.0

## V5.7.0 (huge pass - bugs + textures + fusion overhaul + God Mode)

**Bug fixes (the "huge bug" list)**
- Fusion cards were leaking into the deck-builder collection screen mid-run - fixed, they never show there now.
- Sun capped at 999 and silently discarded anything past it ("disappearing" sun) - raised to 99,999.
- Fusion cost was too cheap relative to that cap - raised significantly (5x combined base cost, was 3x).
- The pre-placement "square blob" you saw before a Sunflower became a Sunflower - traced to the card UI itself, which never drew real plant art, only a generic circle. Fixed - cards now show the actual texture.
- Plants were literally firing with no zombie anywhere in their row (blind spam). Fixed - they now require a real target, plus a brief "spotting" delay before their first shot on a newly-seen zombie so it doesnt feel instant.

**Real bitmap textures (not just vector shapes anymore)**
- Every one of the 30 base plants and 15 zombies now has its own procedurally-generated PNG texture (seeded per individual plant/zombie, not shared per category) - gradients, noise, category silhouette. Generator lives at tools/gen_textures.py if you ever want to regenerate or tweak the look.
- Fusion cards get a texture too, composited on the fly from their two parent textures (split down the middle with a gold seam) and cached, so this doesnt cost anything after the first render.
- Full honesty on two related asks: I dont have an image-generation tool, so this is procedural/generated art, not hand-drawn unique pieces - and the project is ~1MB, not 50MB. Real textures added real size (~440KB) as a side effect of better art; I didnt pad the build to hit an arbitrary number since that would add nothing to the game.

**Fusion system**
- Capped at 2 fusions per game, enforced (a 3rd attempt is blocked with a clear error).
- New Mythic rarity (red) for the strongest combos, Legendary (gold) for the rest - tuned against the actual power distribution of all 389 possible pairings so Mythic is genuinely the rare ~13%, not nearly everything (my first pass at this was wrong and I caught it before shipping).
- All 389 possible different-type fusion pairings are precomputed and browsable in a new INDEX tab (creating one in an actual match is still capped at 2/game and still costs real Sun - the catalog is for browsing only).

**Index / Codex**
- New FUSIONS tab alongside PLANTS and ZOMBIES.
- Mouse wheel scrolling now works on the Index (previously only the on-screen buttons did).
- Attack speed now shown on every plant card, in the deck builder, and in the Index.
- Type/kind label shown on deck cards (Shooter, Wall, Trap, Sunflower/Producer, etc).

**GOD MODE (new, hidden, password-gated)**
- On the main menu, type "godmode" (just type it, no Enter needed) to open a password prompt.
- Password: ADMIN2026 (change GOD_PASSWORD in src/game.py if you want a different one).
- Once unlocked for this session, press F1 during a match to open the dev panel: infinite Sun, freeze the game, skip to the next wave instantly, and spawn any of the 15 zombie types in any lane on demand. Meant for testing, not for players to stumble into.

**New abilities (6 -> 11)**
- FLOOD SURGE (drown): instantly damages and heavily slows every zombie on the field.
- KABOOM: instant heavy area damage to every zombie on the field.
- SUN MAGNET: instantly collects all Sun currently on the field, plus a bonus.
- HARDENED ROOTS: all current plants instantly gain bonus HP.
- BLOOM RUSH: every card cooldown is instantly cleared.
- (the original 6 - Solar Overdrive, Frozen World, Thorn Skin, Golden Harvest, Rapid Growth, Extra Tractor - are unchanged.)

**Desktop launcher + icon**
- Added icon.png / icon.ico (a sunflower matching the in-game art) and the game window itself now shows it, not just shortcuts.
- Double-click launchers included: "Garden Guardians.command" (macOS), "Garden Guardians.bat" (Windows), garden-guardians.desktop (Linux). Each auto-installs pygame on first run if its missing.
- Honest limitation: I dont have PyInstaller available offline in this environment, so I could not build you a real standalone .exe/.app. The launchers above get you the double-click experience without one. If you want a true standalone binary later: `pip install pyinstaller` then `pyinstaller --onefile --icon=icon.ico --windowed main.py` produces one.

Everything above was tested headlessly end-to-end before packaging (textures rendering for all plants/zombies/fusions, targeted-only shooting, sun cap, fusion cap and cost, GOD MODE login through every panel action, all 5 new abilities individually, and a combined ~150s simulation exercising all systems together) - zero errors. First run will be a little slower than usual while it generates and caches fusion textures the first time each is viewed; after that theyre cached for the rest of the session.

# Garden Guardians V5.6.1

## V5.6.1 (this pass)
- Added your 4 voice files as random hit-sound variants: `sounds/hit_1.wav` .. `sounds/hit_4.wav`. Every time a zombie takes damage, one of the 4 plays at random (confirmed via test: all 4 load into the pool and get selected).

# Garden Guardians V5.6.0

## V5.6.0 (this pass)

**Tractor - actually fixed this time**
- Previously it only killed the ONE zombie that triggered it and never moved. Now: triggering a tractor kills every zombie currently in that lane (a real full-lane sweep), and it visually drives across the board instead of just vanishing.

**Plant graphics overhaul**
- Every plant category now has its own shape instead of "colored circle, two dots": Producers are real multi-petal sunflowers, Shooters are pod-cannons with a muzzle, Walls are blocky trunks with bark lines, Bombs have a lit sparking fuse, Healers are soft glowing lotus shapes, Traps are low spiky shapes. All share a common stem+leaves base so they read as plants rather than blobs.

**Fusion system (new)**
- New FUSE button in the game HUD. Pick two DIFFERENT-type plants from your deck, pay a steep Sun cost (3x their combined base cost), and get one hybrid card for that run only - as agreed, it is not saved to your permanent collection. The hybrid runs BOTH parent plants abilities (e.g. Shooter+Wall fires AND has combined HP) and its combined stats (hp = sum of both, damage = sum of both, cost/cooldown = blended) are visibly stronger, matching "costs a lot but makes something strong."

**Plant & Zombie Index (new)**
- New INDEX button on the main menu. Browse all plants and all zombies with their full stats - cost, cooldown, hp, damage, speed, type/kind, and ability description - in a scrollable grid with PLANTS/ZOMBIES tabs.

**Audio (partial - waiting on you)**
- Random hit-sound-variant support is built: drop files named like `hit_1.wav`, `hit_2.wav`, `hit_3.wav`, `hit_4.wav` in `sounds/` and one will play at random each time a zombie takes damage - no code changes needed.
- The 4 files you sent (`KOSE_AMAAT`, `MADAR_JENDE`, `haroom_zade`, `kos_nane`) are NOT included in this build - the filenames are severe Persian profanity and I want an explicit yes before embedding them in a distributable game file. Confirm and I will drop them in as `hit_1.wav`..`hit_4.wav` and ship V5.6.1.

Everything above was tested headlessly end-to-end before packaging: a combined ~150-second simulation exercising placement, waves, tractor full-lane sweeps, fusion creation and placement, pause, delete/refund, and the new Index screen all running together, plus a full draw pass of every screen. Zero errors.

# Garden Guardians V5.5.0

## V5.5.0 (this pass — bigger feature round)

**Sound control**
- New SOUND EFFECTS on/off toggle and a VOLUME slider (-/+ buttons, 10% steps) in Settings, actually wired up and saved.
- Swapped in your second voice file as the shoot sound effect (converted .m4a -> .wav again), replacing the first one.

**Buttons that were broken/decorative, now working**
- Settings screen: SOUND EFFECTS, VOLUME, PARTICLES, and FULLSCREEN were previously just text labels with no click handling at all. All four are now real, working, saved toggles.
- Added a working PAUSE button in the top-right of the game HUD (ESC still works too).
- Added a working DELETE (shovel) button: click it, then click a placed plant to remove it for a 40% Sun refund. Click DELETE again or click empty ground to cancel.
- Added real PLAY AGAIN and MAIN MENU buttons on the Game Over screen (previously just "ENTER - MENU" text).
- Added RESUME and QUIT TO MENU buttons on the pause overlay (previously just instructional text).

**Sunflowers now drop collectible Sun**
- Producer plants (Sunflower and friends) no longer credit Sun instantly. They drop a glowing Sun orb that falls next to the plant and sits there (~8s) until you click it to collect - classic PvZ-style, and it visually shows you where your Sun income is coming from.

**Per-card cooldowns**
- Placing a card now starts ITS OWN cooldown (using each plant's `cooldown` value from plants.json, which existed in the data but was never actually enforced before). That card shows a dark rising overlay with a countdown number and can't be selected again until it expires.

**Deck saving**
- MAKE DECK -> SAVE & BACK now writes your deck to saves/deck.json and it's loaded automatically on next launch, so your build persists between sessions.

**Settings persistence**
- Sound on/off, volume, particle density, fullscreen, and difficulty are now all saved to saves/settings.json and restored on startup - "the way you want to play" carries over.

**Pace**
- speed_mult bumped from 1.0 to 1.15 (zombies + game feel ~15% faster). Wave-every-3-seconds from the last round is unchanged. Tell me if you want it faster/slower still - this is an easy number to tune.

Everything above was tested headlessly end-to-end before packaging (settings persistence across a fresh instance, deck save/load, sun-drop-and-collect, cooldown timing and UI block, pause/delete/restart button behavior, and a combined ~150-second simulation exercising all of it together plus a full draw pass of every screen) - zero errors.

# Garden Guardians V5.4.4

## V5.4.4 (this pass)
- Added your real shoot sound effect (converted from the .m4a you sent to a
  22050Hz mono .wav for broad pygame.mixer compatibility) at
  `sounds/shoot.wav`. It now plays instead of the placeholder beep every
  time a plant fires. Note: the clip is ~2.1s, and plants can fire faster
  than that (some every ~1-1.5s), so rapid shooters will overlap the sound
  on itself — trim it shorter if that sounds too busy in practice.

# Garden Guardians V5.4.3

## V5.4.3 (this pass)

Visual bugs:
- **Plants only had one eye.** `Plant.draw()` drew a single highlight+pupil
  pair at a fixed offset instead of one on each side. Now draws both.
- **Placement grid tiles were oversized** relative to the plant art
  (125x142 cells around a 62px-diameter plant). Shrank tiles to 100x112 and
  scaled plant/zombie art down to match, so lanes/cells read as proportional
  again instead of dominating the board. *(You mentioned this but I wasn't
  100% sure which specific thing looked wrong — flag it if this wasn't the
  issue and I'll take another pass.)*

Pacing:
- **Waves generate every 3 seconds now**, instead of waiting for a long
  timer *and* the board to be fully clear of zombies. Individual zombie
  spawn cadence within a wave is unchanged.

Sound:
- Wired up the **hit sound** (already existed as an unused placeholder tone)
  to actually play whenever a zombie takes damage — from projectiles, traps,
  and bomb explosions.
- Wired up a **shoot sound**, played every time a plant fires a projectile.
- `Audio` can now load real sound files: drop a `.wav`/`.ogg` into the
  `sounds/` folder named `hit.wav` or `shoot.wav` (etc.) and it automatically
  replaces the placeholder beep — no code changes needed. This is set up and
  waiting for the voice file you mentioned; send it whenever and I'll drop it
  in `sounds/shoot.wav` (or wherever fits) directly for you, or you can add
  it yourself with the same drop-in convention.

## V5.4.2

The real root cause of the `.row` crash that V5.4.1's sanitizers were
covering up: `src/entities/zombie.py` was looping over `self.g.plants`
(the plant **definitions** dict keyed by string, from `plants.json`)
instead of `self.g.plants_on` (the actual list of live `Plant` objects on
the board). One-line fix. The sanitize calls from V5.4.1 are left in place
as harmless defensive checks, but they were never fixing the real bug.

Other bugs fixed:
- **Tractor "ghost zombies"**: a zombie killed by a tractor was moved
  off-screen (`x=1900`) but its `hp` was never set to 0, so it stayed in
  `zombies_on` forever. Since wave-advance depends on `zombies_on` being
  empty, the game could get permanently stuck on one wave after the first
  tractor use. Now properly marked dead (and excluded from the "+12 sun per
  kill" reward, since the player didn't earn that one).
- **Difficulty screen showed the wrong numbers**: the UI displayed
  Easy/Hard/Nightmare multipliers that didn't match what was actually
  applied in gameplay. Numbers now match.
- **Frost/Ice shots did nothing extra**: `ice_plus` and `poison` projectiles
  were tagged `"slow": True` but nothing ever read that flag — the slow
  effect was dead code. Zombies now actually slow down (50% speed, ~1.6s)
  when hit by a frost-type shot.

Previously-inert content now implemented:
- **4 of 6 Abilities were no-ops** (`solar`, `frost`, `rapid`, `tractor`) —
  only `thorns` and `harvest` did anything. All six now work:
  `solar` = producers give 35% more Sun, `frost` = all zombies move 22%
  slower, `rapid` = plant cooldowns 18% shorter, `tractor` = restores one
  used mower immediately on pick.
- **11 of 30 plants (bomb/healer/trap types) had zero behavior** — placing
  them was cosmetic. Now: `bomb` types arm ~0.5s after placement and detonate
  in an area around themselves the moment a zombie enters range (single-use,
  like the classic Cherry Bomb); `healer` types pulse heal to damaged plants
  in the same row; `trap` types deal instant melee damage to zombies that
  get close, on a cooldown.

Known simplification: the `poison` plant's card text says "damage over
time" but currently behaves like the other frost-type plant (a slow on
hit) rather than a true poison DOT — a real poison-tick system would be
a bigger addition; flag if you want that built out too.

## V5.4.1

Persistent `.row` crash hardening:
- Sanitizes `plants_on` to Plant objects
- Sanitizes `zombies_on` to Zombie objects
- Sanitizes projectile dictionaries
- Safe before update/combat/tractor loops
- Keeps V5.3 placement fixes
- Keeps V5.2 Make Deck scrolling
