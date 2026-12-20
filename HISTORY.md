# Project History

<!-- AGENT INSTRUCTIONS: Add new entries below this comment. Use format: ## [YYYY-MM-DD] - [Brief Title] -->

## [2026-12-20] - Version Number in Released XEX File Names

- **Release workflow ([.github/workflows/release.yml](.github/workflows/release.yml))**: release assets are now `call_of_the_wintermon_pl-<version>.xex`, `call_of_the_wintermon_en-<version>.xex` and `call_of_the_wintermon-<version>.xex` (e.g. `call_of_the_wintermon_en-0.5.3.xex`). Local build names are unchanged.
- **Portal ([scripts/portal/export_releases.py](scripts/portal/export_releases.py))**: `classify_xex_asset` recognises PL / EN / default assets with or without the version suffix, so old and new releases both get download links. Tests: [tests/test_release_assets.py](tests/test_release_assets.py).

## [2026-12-20] - Move Runtime Buffers Below $2000 (+5,216 B for Music) and Harden Memory Checks

- **BSS relocation ([main.asm](main.asm))**: gameplay VRAM moved from `$3000` to `$1000-$1F5F` and the active PMG from `$6B00` (PMBASE `$68`) to `$0B00-$0FFF` (PMBASE `$08`), in the DOS area that the game only uses after the XEX has loaded. Frees `$3000-$3F5F` (3,936 B) and `$6B00-$6FFF` (1,280 B, next to the audio block at `$7000`). Free RAM in `$2000-$BFFF`: **2,389 B -> 7,582 B** (PL), largest block 1,533 B -> 3,953 B.
- **Start-up safety ([main.asm](main.asm), [hardware.asm](hardware.asm))**: `start` sets `COLDST = 1` (RESET reboots instead of warm-starting into the overwritten DOS) and resets both VBI vectors to the OS exits via `SETVBV`.
- **Address-independent code ([engine/render_tables.asm](engine/render_tables.asm))**: playfield row offset tables are generated from `GAME_VRAM` instead of hard-coded `$30..$3E` bytes; comments in engine/scene files no longer name absolute VRAM/PMG addresses.
- **Memory checker ([scripts/check_memory.py](scripts/check_memory.py), [scripts/memory_layout.py](scripts/memory_layout.py))**: reads BSS buffers and display lists from `gen/main.lab` / `gen/main_en.lab`; fails if a segment overlaps a BSS buffer, a display list crosses 1 KB or an LMS run crosses 4 KB; reports the largest free block. [scripts/generate_memory_map.py](scripts/generate_memory_map.py) no longer folds segments into the old BSS ranges.
- **Tests**: new [tests/test_check_memory.py](tests/test_check_memory.py); VRAM/PMG assertions use symbols. 807/807 pass. Checked in atari800 (AltirraOS): title, intro and gameplay render as before.

## [2026-12-20] - Project Audit: State, Fixes and Memory Budget for New Music Player

- **Audit report ([AUDIT_2026-12.md](AUDIT_2026-12.md))**: read-only audit of v0.5.0 (`4e36f6b`). Build PL/EN, 797/797 tests and `check_memory.py` pass.
  - Measured memory map: 2,389 B free (PL), largest block 1,533 B; the `$4000-$4FFF` block is 100 % full (intro music ends at `$4FFF`).
  - Fix list (FIX-01..08): full `$4000` block, BSS regions not protected by `check_memory.py`, documented-but-missing DL 1 KB check, stale address comments.
  - Memory plan for the new >2 KB DSL player: move BSS buffers (game VRAM, PMG) to `$0800-$1FFF` (+5,216 B), consolidate music into one block, then quick wins and music data compression.

## [2026-11-09] - Add Cthulhu Enemy and Update Scene Definitions

- **Sprites & Enemies ([sprites/objects.sprite.json](sprites/objects.sprite.json), [scenes/definitions.json](scenes/definitions.json))**:
  - Added new sprite definition `sprite_13` ("Cthulhu", 8x20, 2 frames) and enemy definition `id: 6` ("Cthulhu", sprite 13, Atari color 74).
  - Updated sprite 11 frame bitmaps and adjusted RGB / Atari color assignments for existing enemy definitions (Nyarlathotep, Yog-Sothoth, Azathoth).
  - Enabled blink flag for secret definitions `Mjolnir` (id: 4) and `Extra` (id: 7).
- **Scene Placement ([scenes/07-depths.json](scenes/07-depths.json))**:
  - Assigned enemy `id: 18` on `platform-020` in Scene 07 (Depths) to Cthulhu (`definition_id: 6`).

## [2026-11-09] - Reclaim ~1.95 KB User RAM and ~7.0 KB XEX File Size Under MADS

- **Sprite Frame Deduplication ([scripts/compile_sprites.py](scripts/compile_sprites.py))**:
  - Updated `generate_sprites_asm` to detect identical 16-byte sprite frame bitmaps (e.g., ping-pong animation frames in `sprite_6`, `sprite_8`, `sprite_10`) and emit MADS label aliases (`sprite_N_frame_M = sprite_X_frame_Y`), reclaiming **144 B** in the `$7A00–$7FFF` segment (increasing sprite headroom before `$8000` from 65 B to **209 B**).
- **Scene Table Compaction & Runtime Derivation ([scripts/compile_scenes.py](scripts/compile_scenes.py), [engine/secrets.asm](engine/secrets.asm), [engine/enemies.asm](engine/enemies.asm))**:
  - Eliminated 11 redundant per-secret SoA arrays (`active`, `pmg_y`, `height`, `frame_dur`, `frame_count`, `color`, `zone`, `blink`, `special`, `killer`, `extra_life`) and 9 per-enemy SoA arrays (`min_x`, `max_x`, `pmg_y`, `height`, `frame_dur`, `frame_count`, `dir`, `color`, `zone`) plus unused `scene_width_px` and `scene_height_lines` from `gen/scenes_data.asm`.
  - Added compact 1-based catalogue lookup tables (`secret_def_color`, `secret_def_blink`, `secret_def_special`, `secret_def_killer`, `secret_def_extra_life`, `enemy_def_color`) in `gen/scenes_data.asm`.
  - Updated `secrets_init` and `enemies_init` to derive sprite metadata from `sprite_height`/`sprite_frame_dur`/`sprite_frame_count`, catalogue properties from `secret_def_*`/`enemy_def_color`, initial `active`/`dir` flags from `dep_id == 0`/`strategy & 1`, and platform-relative geometry (`pmg_y`, `zone`, `min_x`, `max_x`) from `scene_plat_y`/`scene_plat_init_x`/`scene_plat_w`.
  - Reclaimed **1,482 B** in the critical `$9DFE–$BFFF` (`SCENE_TABLES`) segment (free headroom for additional scenes increased from 52 B PL / 33 B EN to **1,534 B PL / 1,515 B EN**) and **185 B** in the `$5000–$5BFF` (`SCENES_DATA`) runtime segment.
- **DLI Buffer & Scene Block Trimming ([scripts/compile_scenes.py](scripts/compile_scenes.py), [engine/dli.asm](engine/dli.asm), [engine/secrets.asm](engine/secrets.asm))**:
  - Removed unused `dli_zone_prior` and `dli_z0_prior` tables and redundant `dli_z0_colpf0..2` buffers (`dli_vblank_update` now reads upper background palette directly from pas 0 of `dli_bg_colpf0..2`), reducing `DLI_TABLE_COUNT` from 34 to 33, shrinking per-scene DLI blocks from 219 B to 209 B, and saving **48 B** in `$6100` (`DLI_BUFFERS`).
- **Game Over Display List Deduplication & Tileset Metadata Cleanup ([scenes/gameover.asm](scenes/gameover.asm), [scripts/convert_tiles.py](scripts/convert_tiles.py))**:
  - Aliased `dlist_gameover_success = dlist_gameover_failure` and removed `gameover_dlist_ptrs_lo/hi`, saving **81 B** in `$5C00` (`GAMEOVER_CODE`).
  - Removed unused `tileset_w_px_hi`, `tileset_size_lo`, and `tileset_size_hi` tables from `gen/tiles_data.asm`, saving **12 B** in `$2A30` (`TILES_META`).
- **XEX BSS Zero-Block Omission ([main.asm](main.asm), [scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Replaced zero-filled `:GAME_VRAM_SIZE .byte 0` (`$3000`, 3,936 B) and `:PMG_ACTIVE_SIZE .byte 0` (`$6B00`, 1,280 B) blocks with uninitialized symbol reservations while preserving full RAM region accounting in `check_memory.py` and `generate_memory_map.py`, reducing `.xex` binary size by **7,168 B** total (`33,375 B` PL / `33,394 B` EN).
- **Tests ([tests/test_compile_scenes.py](tests/test_compile_scenes.py), [tests/test_killer_mode.py](tests/test_killer_mode.py))**:
  - Updated ROM symbol assertions for `secret_def_special` and `secret_def_extra_life`; all 797 tests pass.

## [2026-11-03] - Fix Gallery Sprite Categorization for Secrets (Ghost & Phantom)

- **Gallery Page ([website/src/pages/gallery.astro](website/src/pages/gallery.astro))**:
  - Reclassified "Ghost" and "Phantom" sprites from "enemyNames" to "collectibleNames", matching [scenes/definitions.json](scenes/definitions.json) and [reports/portal/game_stats.json](reports/portal/game_stats.json).
  - Adjusted grid layout responsiveness: Bestiary updated to 5 columns (`md:grid-cols-5`) and Collectibles updated to 7 columns (`md:grid-cols-7`).
  - Verified static generation (`astro check` and `astro build`) with 5 enemy classes and 7 collectible types correctly rendered.

## [2026-11-03] - Add English Localization and Multi-Target Build Pipeline

- **Localization Assets & Translations**:
  - Added [texts/intro-en.txt](texts/intro-en.txt): English narrative text for intro crawl adhering to ANTIC Mode 2 constraints (exactly 12 lines, $\le 40$ chars).
  - Added [texts/failure-en.txt](texts/failure-en.txt): English failure game-over text (7 lines).
  - Added [texts/success-en.txt](texts/success-en.txt): English victory game-over text (18 lines, localized congratulatory header and metal albums list).
  - Added [scroll/title-en.txt](scroll/title-en.txt): English title screen scrolling text.
  - Updated [scroll/title.txt](scroll/title.txt): Polish title screen scrolling text ("GRA PLATFORMOWA ATARI 8-BIT", "NACIŚNIJ FIRE ABY ROZPOCZĄĆ").
- **MADS Conditional Assembly ([main.asm](main.asm))**:
  - Added `.ifdef LANG_EN` conditional inclusion for Intro narrative VRAM (`gen/intro_text_en.bin` vs `gen/intro_text.bin`).
  - Added `.ifdef LANG_EN` conditional inclusion for Title vertical scroller data (`gen/title_vscroll_data_en.asm` vs `gen/title_vscroll_data.asm`).
  - Added `.ifdef LANG_EN` conditional inclusion for Game Over include texts (`gen/gameover_texts_en.inc` vs `gen/gameover_texts.inc`).
- **Build Pipeline & Makefile ([Makefile](Makefile))**:
  - Configured multi-target build: `call_of_the_wintermon_pl.xex` (PL), `call_of_the_wintermon_en.xex` (EN), and backward-compatible alias `call_of_the_wintermon.xex`.
  - Added build targets for English asset compilation (`gen/intro_text_en.bin`, `gen/gameover_texts_en.inc`, `gen/title_vscroll_data_en.asm`).
  - Updated `xex` target to build both versions in a single invocation (`make all` / `make xex`).
  - Updated `check_memory` to validate segment boundaries and headroom on both binaries.
- **Tooling & Release Workflow**:
  - Updated [scripts/release_helper.py](scripts/release_helper.py) to automatically propagate version bumps to both `scroll/title.txt` and `scroll/title-en.txt`.
  - Updated [manifest.yaml](manifest.yaml) to declare both English and Polish narrative and scroll assets.
  - Updated [.github/workflows/release.yml](.github/workflows/release.yml) to assemble and release both PL and EN binaries as release assets.
- **Automated Verification**:
  - Added comprehensive test suite [tests/test_localization.py](tests/test_localization.py) testing ANTIC line constraints, character encodings, existence of both binaries, and py65 emulated VRAM verification.
  - All 797 automated tests pass. Both binaries verified under memory checker below `$C000`.

## [2026-11-03] - Implement GitHub Actions Portal Deployment Workflow (Phase 4)

- **GitHub Pages CI/CD Pipeline ([.github/workflows/portal-deploy.yml](.github/workflows/portal-deploy.yml))**:
  - Implemented automated multi-trigger workflow listening on `push` to `main`, published releases (`release: [published]`), manual execution (`workflow_dispatch`), and `pull_request` targeting `main`.
  - Configured minimal workflow permissions (`contents: read`) and deployment concurrency group (`group: pages`, `cancel-in-progress: false`).
  - Implemented decoupled 2-job pipeline: `build` (test, validate telemetry, compile SSG bundle, upload Pages artifact) and `deploy` (official `actions/deploy-pages@v4`).
  - Isolated Pull Request validation: PRs trigger full Python data generation, schema validation, pytest tests, `npm run check`, and `npm run build`, but strictly skip artifact upload and deployment via conditional `if: github.event_name != 'pull_request'`.
  - Configured standard GitHub token (`GITHUB_TOKEN`) with `pages: write` and `id-token: write` on the deployment job targeting the `github-pages` environment.


## [2026-11-03] - Implement Portal Technical Content Pages (Phase 3)

- **Technical Memory Explorer Page ([website/src/pages/memory.astro](website/src/pages/memory.astro))**:
  - Implemented interactive 64 KB Atari XL/XE address space overview ($0000–$FFFF) distinguishing OS ROM, hardware registers, and User RAM.
  - Built high-resolution 40 KB User RAM ($2000–$BFFF) segmented proportional visualizer with category color-coding and balance validation.
  - Built Zero Page inspector ([website/src/components/ZeroPageInspector.astro](website/src/components/ZeroPageInspector.astro)) detailing OS reserved space ($00–$7F), 8 subsystem allocations ($80–$E6), and unmapped free headroom ($E7–$FF).
  - Built multi-version historical trend visualizer ([website/src/components/HistoryTrendSvg.astro](website/src/components/HistoryTrendSvg.astro)) comparing User RAM allocated vs free headroom across releases.
  - Added comprehensive table of all 18 memory regions and free gaps with hex/dec addresses, sizes, and technical functions.
- **Game Telemetry Dashboard ([website/src/pages/stats.astro](website/src/pages/stats.astro))**:
  - Built telemetry dashboard extracting empirical data from `game_stats.json`: 7 stages, 140 platforms, 23 enemies, 87 secrets, 4 POKEY channels.
  - Implemented platform width distribution histogram using native styled bars.
  - Added complete stages directory detailing static vs moving platforms, enemy counts, and secret quotas per scene.
  - Created Eldritch enemy bestiary directory and collectible secrets catalogue.
- **Release Archive & Version Comparison ([website/src/pages/releases.astro](website/src/pages/releases.astro))**:
  - Built historical comparison matrix comparing `v0.1.0`, `v0.2.0`, and `v0.2.1` side by side (binary size, RAM allocated, headroom, stages, platforms, enemies).
  - Created version cards with direct XEX binary download buttons, verified SHA-256 checksum boxes, commit links, and changelog bodies.
- **Graphics & Sprite Gallery ([website/src/pages/gallery.astro](website/src/pages/gallery.astro), [website/src/components/SpriteRenderer.astro](website/src/components/SpriteRenderer.astro))**:
  - Created vector sprite renderer converting 1-bit Atari Player-Missile bit patterns into crisp SVG pixel art without image blur.
  - Displayed 4 ANTIC Mode E environment tilesets (`trees.png`, `castles.png`, `depths.png`, `hell.png`, 7,676 B total) with pixelated rendering.
  - Displayed player hero animation states (Player 0 PMG), 7 enemy classes, and 5 collectible secret artifacts.
- **Technical Architecture & Specifications ([website/src/pages/about.astro](website/src/pages/about.astro))**:
  - Documented Atari 8-bit XL/XE hardware architecture (MOS 6502 @ 1.77 MHz PAL, ANTIC, GTIA, POKEY, PIA 6520).
  - Documented deterministic 50 Hz frame pipeline (Input -> Update -> Collision -> State -> Buffers -> VBLANK).
  - Detailed modern MADS cross-assembler and Python SSOT toolchain integration.
- **Build System Integration ([Makefile](Makefile))**:
  - Updated `portal_data` in `Makefile` to automatically copy source PNG tiles to `website/public/tiles/`.
- **Validation**:
  - `npm ci`, `npm run check`, and `npm run build` completed with 0 errors and 0 warnings.
  - All 6 routes pre-rendered statically to `website/dist/` (0 bytes client JS bundle).
  - All existing py65 and unit tests pass.

## [2026-11-03] - Implement Portal Static Site Foundation & Retro Layout (Phase 2)

- **Static Site Tooling Setup ([website/package.json](website/package.json), [website/astro.config.mjs](website/astro.config.mjs), [website/tailwind.config.mjs](website/tailwind.config.mjs))**:
  - Initialized static portal package with Astro 4.16, `@astrojs/tailwind` (Tailwind CSS 3.4), and TypeScript 5.7.
  - Zero frontend framework runtime overhead: no React, no Chart.js, no external client bundles.
  - Configured custom Atari 8-bit color tokens (`atari-bg` `#06080e`, `atari-surface` `#0a0f1d`, `atari-green` `#00ff66`, `atari-amber` `#ffb000`, `atari-cyan` `#00e5ff`) and monospace typography.
  - Configured static base URL handling (`ASTRO_BASE_URL` with `/call-of-the-wintermon` fallback).
- **Design System & Shell Layout ([website/src/layouts/BaseLayout.astro](website/src/layouts/BaseLayout.astro))**:
  - Created master layout with dark retro aesthetic, metadata tags, and favicon.
  - Integrated header, CRT scanline overlay, main slot, and technical hardware footer.
- **Component Architecture ([website/src/components/](website/src/components/))**:
  - `Header.astro`: Atari Fuji vector brand mark, desktop and responsive mobile drawer navigation, live CRT toggle control, and repository links.
  - `Footer.astro`: Atari 800XL/65XE system specs banner (MOS 6502 @ 1.77 MHz, ANTIC/GTIA/POKEY/PIA, PORTB status), project links, and retro `READY.` prompt indicator.
  - `CrtOverlay.astro`: Toggleable CRT scanline layer using subtle CSS gradients, non-intrusive opacity (0.18), and `localStorage` persistence.
- **TypeScript Data Pipeline & Models ([website/src/types/](website/src/types/), [website/src/lib/data.ts](website/src/lib/data.ts))**:
  - Created strict TypeScript interfaces for `MemoryReport`, `GameStats`, `ReleasesData`, and `AssetManifest`.
  - Created build-time data reader [`website/src/lib/data.ts`](website/src/lib/data.ts) loading generated reports directly from `reports/portal/` with zero runtime API dependency.
  - Created baseline [`website/src/pages/index.astro`](website/src/pages/index.astro) displaying live telemetry cards (User RAM utilization, Zero Page footprint, stage statistics, official binary checksums).
- **Makefile Integration ([Makefile](Makefile))**:
  - Added phony targets `portal_data`, `portal_build`, and `portal_serve`.
  - Preserved all existing 6502 build, emulation, and testing targets.
- **Verification & Validation**:
  - `npm ci` completed cleanly in 58s with 0 errors.
  - `astro check` passed with 0 errors, 0 warnings, 0 hints.
  - `npm run build` and `make portal_build` compiled static routes in ~1s (0 bytes client JS bundle).
  - All existing 792 pytest tests and 8 portal invariant tests pass.

## [2026-11-03] - Implement Portal Telemetry Data Pipeline (Phase 0 & 1)

- **Memory Map Analyzer JSON Export & Splitting ([scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Added CLI options `--json PATH`, `--version STR`, and `--commit STR` to `scripts/generate_memory_map.py`.
  - Added segment split at boundary `$7000`: partitioned contiguous `$6B00`–`$79EF` block into active Player-Missile Graphics buffer (`$6B00`–`$6FFF`, 1,280 B) and POKEY audio/music buffer (`$7000`–`$79EF`, 2,544 B).
  - Added identification equate for Victory / Game Over module (`$5C00`–`$5FDD`, 990 B, category `DATA`).
  - Added `export_json_report(...)` generating full `MemoryReport` JSON matching Draft 2020-12 specification, enforcing conservation of memory ($\sum \text{allocated} + \text{free} = 40,960\text{ B}$).
  - Updated console text report and vector PDF sidebar to display exact 8-part Zero Page allocations (`$80`–`$E6` allocated, `$E7`–`$FF` free).
- **Historical Release Memory Snapshots ([scripts/portal/generate_snapshots.py](scripts/portal/generate_snapshots.py))**:
  - Implemented generator script that downloads exact GitHub release XEX binaries for `v0.1.0`, `v0.2.0`, and `v0.2.1`.
  - Computed and validated exact SHA-256 checksums (`865e62...`, `3d047b...`, `93038c...`) and binary sizes (40,554 B, 40,554 B, 40,543 B).
  - Extracted historical game statistics via git archive for each exact tag commit (`b680bdb`, `606da4a`, `f36d906`).
  - Generated historical snapshot files in `reports/portal/snapshots/v0.1.0.json`, `reports/portal/snapshots/v0.2.0.json`, and `reports/portal/snapshots/v0.2.1.json`.
  - Generated `reports/portal/latest.json` from the latest official release (`v0.2.1`).
- **Telemetry Data Exporters & Game Stats ([scripts/game_stats.py](scripts/game_stats.py), [scripts/portal/export_manifest.py](scripts/portal/export_manifest.py), [scripts/portal/export_releases.py](scripts/portal/export_releases.py))**:
  - Added `-o` / `--output PATH` option to `scripts/game_stats.py` to support programmatic JSON generation.
  - Created `scripts/portal/export_manifest.py` compiling `manifest.yaml` into `reports/portal/assets.json` with a robust line-based fallback parser for standalone environments.
  - Created `scripts/portal/export_releases.py` fetching release metadata and aggregating historical snapshot metrics into `reports/portal/releases.json`.
- **Zero Page Equate Manifest ([scripts/portal/zeropage_manifest.json](scripts/portal/zeropage_manifest.json))**:
  - Created controlled Zero Page manifest covering all 8 declared regions in `zeropage.asm` (`$80`–`$E6`, 103 B total) and unallocated free space (`$E7`–`$FF`, 25 B).
- **Validation Suite & Invariant Tests ([scripts/portal/validate_data.py](scripts/portal/validate_data.py), [tests/test_portal_data.py](tests/test_portal_data.py))**:
  - Created `scripts/portal/validate_data.py` enforcing strict JSON schemas (Draft 2020-12), memory conservation invariants, segment contiguity, zero overlaps, and exact synchronization between `zeropage.asm` and `zeropage_manifest.json`.
  - Added automated test suite `tests/test_portal_data.py` verifying all snapshots, error detection for corrupt memory ranges or overlaps, manifest exporter, and release exporter.

## [2026-10-30] - Fix Immediate Skip of Game Over Failure Screen on Player Death

- **Root Cause Analysis ([scenes/gameover.asm](scenes/gameover.asm), [scenes/game.asm](scenes/game.asm))**:
  - `gameover_init` did not disable NMIs (`sta NMIEN`, `sta NMIRES`), leaving ANTIC running with `NMIEN = $C0` and DMA off while generating screen text buffers.
  - `gameover_init` did not clear the Atari OS keyboard latch register `CH` ($02FC). If any key was pressed during gameplay, title, or scene transitions, `CH != $FF` persisted.
  - On frame 0 of `gameover_run`, releasing the joystick button set `fire_released = 1`.
  - On frame 1 of `gameover_run`, `fire_released == 1` caused immediate branch to `@can_press`, which evaluated `CH != $FF` and instantly branched to `@key_pressed` -> `@fire_pressed`, transitioning back to `STATE_TITLE` after exactly one frame (20 ms).
  - Additionally, there was zero hold delay / debounce timer on the Game Over screen: any button press or tap during the hero's death animation immediately skipped the Game Over screen.
- **Debounce Timer, Input Isolation & Display List Sequencing ([scenes/gameover.asm](scenes/gameover.asm))**:
  - Added `GAMEOVER_HOLD_FRAMES = 50` (1.0 second hold delay at 50 Hz PAL) and runtime variable `gameover_timer`.
  - Updated `gameover_init` to disable NMIs and reset NMI state immediately (`lda #0; sta SDMCTL; sta DMACTL; sta NMIEN; sta NMIRES`) to prevent recursive interrupts during buffer rebuild.
  - Repointed `SDLSTL`/`DLISTL` early to `dlist_gameover_failure` before text copying.
  - Cleared `CH` ($02FC) with `#$FF` and initialized `gameover_timer = GAMEOVER_HOLD_FRAMES` and `fire_released = 0`.
  - Updated `gameover_run` to count down `gameover_timer` while clearing `CH` each frame; during this 50-frame period, all button and keyboard inputs are ignored.
  - Once the timer expires, both joystick fire (`STRIG0 == 1`) and keyboard (`CH == $FF`) must be observed released before `fire_released` is set to 1.
  - Replaced 18 individual GTIA register clears with an indexed loop (`ldx #$1D; @clr: sta HPOSP0,x; dex; bpl @clr`), reducing module size by 17 bytes and increasing user RAM headroom below `$C000` to 487 bytes.
- **State Transition Guard ([scenes/game.asm](scenes/game.asm))**:
  - In `scenes/game.asm` (`@do_playing`), immediately stops frame execution if `player_update` transitioned `game_state` to `STATE_OVER`.
- **Automated Verification & AltirraSDL Integration ([tests/test_gameover_screen.py](tests/test_gameover_screen.py))**:
  - Updated unit tests in `tests/test_gameover_screen.py` to assert hold timer behavior, button release arming, fire press transition, and keyboard press transition.
  - Verified full build and automated test suite: 784/784 tests passing with 0 errors and valid memory map (`check_memory.py`).
  - Tested in AltirraSDL via `altirra_bridge`: verified player death with 0 lives remaining transitions to `STATE_OVER`, hold timer counts down from 50 to 0 while holding the screen, and subsequent fire button press cleanly returns to `STATE_TITLE`. Captured artifact screenshot.

## [2026-10-30] - Automate Version Bump in Title Scroll Text During Release Workflow

- **Release Helper & Scroll Text Substitution ([scripts/release_helper.py](scripts/release_helper.py))**:
  - Enhanced `update_scroll_version` to support both `vX.Y.Z` (e.g. `CALL OF THE WINTERMON v0.1.0`) and `version X.Y.Z` formats.
  - Added build-time length validation enforcing Atari ANTIC Mode 2 40-character limit per line (`ValueError` raised if any line exceeds 40 characters after version substitution).
- **GitHub Actions Release Pipeline ([.github/workflows/release.yml](.github/workflows/release.yml))**:
  - Added `--update-scroll` flag to `scripts/release_helper.py` step in GitHub Actions release workflow.
  - Updated manifest push step to stage and commit both `manifest.yaml` and `scroll/title.txt` to `main`.
  - The binary compilation step (`make all`) runs immediately after version bump, ensuring the released `.xex` binary embeds the exact new version number in `gen/title_vscroll_data.asm`.
- **Test Suite Updates ([tests/test_release_helper.py](tests/test_release_helper.py))**:
  - Added unit test `test_update_scroll_version_v_prefix` verifying `CALL OF THE WINTERMON v0.1.0` -> `v0.2.0` substitution.
  - Added unit test `test_update_scroll_version_line_too_long_rejected` verifying 40-character bounds protection.
  - Updated `test_cli_execution` to test simultaneous `--update-manifest` and `--update-scroll` invocation.
  - All 783 tests pass.

## [2026-10-30] - Fix Scene Transition Stack Overflow and Unexpected Return to Title

- **Root Cause Analysis ([scenes/game.asm](scenes/game.asm), [hardware.asm](hardware.asm))**:
  - When completing a scene (e.g., collecting the two special disc secrets in Scene 0), `game_victory_update` invoked `game_next_scene` -> `game_init`.
  - In `game_init`, DMA was disabled (`SDMCTL = 0`, `DMACTL = 0`) while ANTIC was still executing `dlist_game` with `NMIEN = $C0` (VBI + DLI active).
  - With instruction DMA disabled mid-display-list, ANTIC repeated the last latched 8-scanline DLI instruction every 8 scanlines.
  - Furthermore, `dli_init` re-armed `NMIEN` to `$C0` before the title card display list (`dlist_scene_title`) was installed, while `dli_handler` required 10 scanlines (`WSYNC`s) to run.
  - Every 8 scanlines, a new unmasked NMI pre-empted `dli_handler`, pushing 3 bytes to the 6502 stack recursively (~45 bytes per frame) until the hardware stack wrapped around to `$06`, crashing into `$D000` hardware registers and resetting into `title_init` (`$4186`).
- **Interrupt Isolation & Display List Sequencing ([scenes/game.asm](scenes/game.asm), [hardware.asm](hardware.asm))**:
  - Added `NMIRES = $D40F` (NMI reset register) equate in [hardware.asm](hardware.asm).
  - Updated `game_init` in [scenes/game.asm](scenes/game.asm) to immediately disable NMIs (`sta NMIEN`, `sta NMIRES`) alongside DMA at the very start of setup.
  - Immediately points `SDLSTL`/`DLISTL` to `dlist_scene_title` (which has 0 DLIs) before background blitting or DLI initialization runs.
  - Re-clears `NMIEN` and `NMIRES` immediately after `dli_init` during scene setup.
  - Enables only VBLANK NMI (`NMIEN = $40`) for the scene title card animation sequence (`GAME_PHASE_TITLE_IN`, `GAME_PHASE_TITLE_HOLD`, `GAME_PHASE_TITLE_OUT`).
  - Enables DLI NMIs (`NMIEN = $C0`) strictly upon entering active gameplay (`@do_title_out` -> `dlist_game` activation).
- **Verification ([scratch/verify_scene1.py](scratch/verify_scene1.py))**:
  - Verified 200 consecutive frames in AltirraSDL across victory fanfare, scene transition, 24-frame title card fade in, 100-frame title card hold, 24-frame title card fade out, and active gameplay on Scene 1 (`active_scene_id = 1`, `game_phase = 3`, `game_state = 2`).
  - Stack pointer `S` remains completely stable at `$F7` without any leakage or recursion.
  - Full test suite passed (781/781 tests) and memory verification validated.

## [2026-10-30] - Refactor In-Game HUD to ANTIC Mode D Narrow Playfield

- **Mode D In-Game HUD & Display List Reorganization ([main.asm](main.asm), [engine/hud_dli.asm](engine/hud_dli.asm), [engine/render.asm](engine/render.asm))**:
  - Removed old ANTIC Mode 2 40-byte status line (`status_line_vram`).
  - Implemented narrow ANTIC Mode D HUD (32 bytes x 8 lines = 256 bytes) directly mapped into `HUD_VRAM` ($3E60-$3F5F).
  - Configured `dlist_game` in segment `GAME_DLIST` ($3F60-$3FED): 92 lines of scene Mode D, 8 blank scanlines margin below lowest platform (Row 5) with DLI 7, 8 lines of Narrow Mode D HUD, and 8 blank scanlines bottom margin with DLI 8.
  - Clipped playfield element rendering in [engine/render.asm](engine/render.asm) at `SCENE_PLAYFIELD_LINES = 92` to protect the HUD margin from background tile bleeding.
- **HUD Renderer & Icon Counters ([engine/status_line.asm](engine/status_line.asm))**:
  - Redesigned status line to render 8x8 font glyphs (`intro_font`) directly into 2bpp Mode D bitmaps.
  - Left side: renders up to 8 player lives (`STATUS_MAX_LIVES = 8`) as red/orange heart glyphs (`STATUS_GLYPH_HEART = 64`, color %01, `COLPF0 = $28`) occupying columns 0..7 (up to 64 pixels).
  - Center area: columns 8..11 blank spacer columns with pure black background.
  - Right side: renders special secrets as a 4-character 2-digit counter across columns 12..15 (`"💿*14"`): gold disc glyph (`STATUS_GLYPH_SPECIAL = 61`, color %11, `COLPF2 = $18`, col 12), asterisk '*' (`STATUS_GLYPH_STAR = 10`, rendered in hearts color %01 `HUD_COLOR_HEART` / `COLPF0`, col 13), and two digits in white (`HUD_COLOR_TEXT` / `COLPF1`, cols 14..15) for values up to 14.
  - Fixed space-clearing bug in `hud_render_col` where address offsets leaked into VRAM for blank columns, ensuring clean black background in the middle area.
- **DLI Timing & Hardware Register Isolation ([engine/hud_dli.asm](engine/hud_dli.asm), [engine/dli.asm](engine/dli.asm), [scenes/game.asm](scenes/game.asm))**:
  - Extracted configurable HUD color constants (`HUD_COLOR_BK`, `HUD_COLOR_HEART`, `HUD_COLOR_TEXT`, `HUD_COLOR_DISC`) to the top of [engine/hud_dli.asm](engine/hud_dli.asm) for quick tuning.
  - DLI 7 (`dli_status_line`): switches to Narrow playfield (`DMACTL = $21`), sets black background and HUD palette, disables PMG latching (`GRACTL = 0`) and clears `HPOSP0..3` / `HPOSM0..3`.
  - DLI 8 (`dli_hud_restore`): cleanly restores normal playfield with PMG DMA (`DMACTL = $3E`), re-enables GTIA latching (`GRACTL = 3`), and chains back to `dli_handler`.
  - Removed mid-screen `DMACTL` writes from `@do_playing` in [scenes/game.asm](scenes/game.asm) and fixed `dli_vblank_update` to preserve PMG DMA (`$3E`), eliminating screen flickering.
- **Memory Optimization & Balancing ([main.asm](main.asm), [engine/status_line.asm](engine/status_line.asm), [engine/sfx_victory.asm](engine/sfx_victory.asm))**:
  - Optimized glyph blitter and color LUT routines in [engine/status_line.asm](engine/status_line.asm).
  - Relocated [engine/sfx_victory.asm](engine/sfx_victory.asm) to `RENDER_CODE` ($7A00, 67 B headroom before $8000), allowing `TILES_META` ($2A30-$2FD5) to stay within $3000 boundary with 42 bytes to spare.
- **Test Suite Updates**:
  - Updated [tests/test_convert_tiles.py](tests/test_convert_tiles.py), [tests/test_dli_system.py](tests/test_dli_system.py), [tests/test_status_line.py](tests/test_status_line.py), [tests/test_element_clipping.py](tests/test_element_clipping.py), [tests/tile_expectations.py](tests/tile_expectations.py), [tests/test_player_movement.py](tests/test_player_movement.py), [tests/test_killer_mode.py](tests/test_killer_mode.py), [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), [tests/test_memory_map.py](tests/test_memory_map.py), and [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py); decoupled test palette expectations in [tests/test_dli_system.py](tests/test_dli_system.py) to read `HUD_COLOR_*` symbols dynamically.
  - All 781 tests pass. Verified visual rendering with AltirraBridge.

## [2026-10-30] - Release Workflow Review Fixes
- [.github/workflows/release.yml](.github/workflows/release.yml): checkout now uses the PR base branch (not `refs/pull/N/merge`) so the manifest push to `main` is correct.
- Added `concurrency` group `release`; removed redundant `make test` (already in `make all`); fixed escaped `$(...)` in the build log.
- Release tag now targets the commit produced by the manifest bump (`target_commitish` from `push_manifest` step output).

## [2026-10-30] - Add GitHub Release Workflow and Conventional Commits Automation

- **GitHub Actions Release Workflow ([.github/workflows/release.yml](.github/workflows/release.yml))**:
  - Implemented automated release pipeline triggered on PR merge into `main` and manual `workflow_dispatch`.
  - Sets up Python 3.14, installs dependencies, derives SemVer bumps via conventional commits, downloads MADS 2.1.6, runs `make all` & `make test`, bumps version in [manifest.yaml](manifest.yaml), and creates GitHub Releases with attached binary [call_of_the_wintermon.xex](call_of_the_wintermon.xex).
- **Release Helper Tooling ([scripts/release_helper.py](scripts/release_helper.py))**:
  - Ported and tailored the release helper tool from the Jabberwocky project.
  - Implemented Conventional Commits message parser, SemVer bump calculator, Markdown changelog generator in Polish, and automated version updaters for [manifest.yaml](manifest.yaml) and scroll texts.
- **Build Pipeline Toolchain & Alias Updates ([Makefile](Makefile))**:
  - Added portable Python detection (`ifeq ($(wildcard ...))`), ensuring seamless execution in both local `.venv` environments and CI runners.
  - Added `test` alias forwarding to `tests` target.
- **Unit and Integration Tests ([tests/test_release_helper.py](tests/test_release_helper.py))**:
  - Added unit test suite covering commit parsing, bump determination, changelog synthesis, manifest/scroll version patching, and CLI exit paths (17 new tests, 781 total passing).

## [2026-10-29] - Decouple Physics Gap Jump Test from Scene Layout Constraints

- **Test Fixture Independence and Agnosticism ([tests/scene_expectations.py](tests/scene_expectations.py), [tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Removed brittle `missile_left` requirement from `scene_platform_roles` in [tests/scene_expectations.py](tests/scene_expectations.py), which previously failed collection when `scenes/01-forest.json` was edited and row 88 was merged into a single platform.
  - Refactored `test_player_jump_short_crosses_gap` in [tests/test_player_movement.py](tests/test_player_movement.py) to synthesize a 16px gap across platforms in RAM using `PLAT_SCRATCH_IDX` and `PLAT_FLOOR` on `PLAT_FLOOR["y"]` per Rule 05.
  - Test suite now executes independently of specific static platform layout in production scene files.

## [2026-10-29] - Relocate Platform Helpers and Reclaim Headroom in Scene Tables

- **Relocation of Platform and Scene Object Helpers ([engine/platforms.asm](engine/platforms.asm), [engine/platforms_init_helpers.asm](engine/platforms_init_helpers.asm), [engine/platforms_carry.asm](engine/platforms_carry.asm), [main.asm](main.asm))**:
  - Extracted `secrets_copy_plat_idx` and `enemies_copy_plat_idx` (111 bytes) into [engine/platforms_init_helpers.asm](engine/platforms_init_helpers.asm) and placed them in the unused tail of the Title Display List segment ($6000, `$607A-$60E8 < $6100`).
  - Extracted `platforms_carry_objects` (118 bytes) into [engine/platforms_carry.asm](engine/platforms_carry.asm) and placed it in the unused headroom between Intro Screen Handler and PMG active memory ($6800, `$6A6A-$6ADF < $6B00`).
  - Freed 229 bytes directly from `SCENE_TABLES` ($9DFE).
- **Headroom Expansion and Boundary Compliance**:
  - `SCENE_TABLES` shrunk from `$9DFE-$C00A` (8,717 bytes, 11 bytes into OS ROM) to `$9DFE-$BF25` (8,488 bytes), providing 218 bytes of headroom before `$C000`.
  - Resolves `AssertionError` in [tests/test_memory_map.py](tests/test_memory_map.py) (`test_build_memory_map_bounds_and_continuity`).
  - All 764 unit and py65 integration tests pass with zero regressions.

## [2026-10-29] - Integrate Game Over and Victory Music with Memory Rebalancing

- **Game Over & Victory Audio Tracks ([music/game_over.dsl](music/game_over.dsl), [music/victory.dsl](music/victory.dsl), [Makefile](Makefile))**:
  - Added build targets and dependency graph rules compiling `music/game_over.dsl` into `gen/game_over_music.asm` (343 bytes) and `music/victory.dsl` into `gen/victory_music.asm` (754 bytes).
- **Audio Driver Expansion ([lib/audio.asm](lib/audio.asm))**:
  - Added `audio_play_gameover` and `audio_play_victory` entry points in the audio driver interface, cleanly initiating the respective tracks into POKEY channels.
- **Game Over Scene Audio Dispatch ([scenes/gameover.asm](scenes/gameover.asm))**:
  - Updated `gameover_init` to inspect `gameover_result` and trigger `audio_play_victory` on `GAMEOVER_SUCCESS` or `audio_play_gameover` on `GAMEOVER_FAILURE`.
  - Added `jsr audio_update` after `@sync_vblank` in `gameover_run` loop to advance music frames.
  - Added `jsr audio_stop` upon fire button press before transitioning back to `STATE_TITLE`.
- **Memory Optimization and Segment Alignment ([main.asm](main.asm), [scenes/title.asm](scenes/title.asm), [engine/platforms.asm](engine/platforms.asm), [scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Leveraged tile reduction in `tiles/depths.png` (saving 1,040 bytes, placing `tiles_data_end` at `$9DFB`).
  - Relocated `SCENE_TABLES` to `$9DFE` (preserving a 2-byte gap for XEX segment separation) and included both `gen/game_over_music.asm` and `gen/victory_music.asm`.
  - Optimized title screen initialization in `scenes/title.asm` (saved 4 bytes) and platform collision/timer logic in `engine/platforms.asm` (saved 28 bytes), fitting `SCENE_TABLES` at `$9DFE-$BFF9` (8,700 bytes) strictly within the `$C000` OS ROM boundary with 6 bytes segment margin and 887 bytes total headroom.
  - Updated memory checker and map generator scripts to recognize the new segment start addresses.
- **Unit and py65 Emulation Tests ([tests/test_gameover_music.py](tests/test_gameover_music.py))**:
  - Created test suite asserting symbol exports, initialization routines, and proper track selection in `gameover_init` for both failure and victory outcomes.

## [2026-10-29] - Fix YAML Frontmatter Structure in Atari Music Composer Skill

- **Skill Specification Conformance ([.agents/skills/atari-music-composer/SKILL.md](.agents/skills/atari-music-composer/SKILL.md))**:
  - Added required YAML frontmatter (`name: atari-music-composer`, `description: ...`) at the top of the file, allowing Antigravity and agent runtime to discover and register the skill.
  - Normalized line endings across the file.
- **Project Documentation ([.agents/AGENTS.md](.agents/AGENTS.md))**:
  - Registered `atari-music-composer` in Section 8 (Available Agent Skills table).


## [2026-10-29] - Add Game Statistics Tool and Per-Scene Metrics Reporting

- **Game Statistics Tool ([scripts/game_stats.py](scripts/game_stats.py))**:
  - Implemented standalone CLI utility reporting total and per-scene statistics for platforms (static vs. moving, widths breakdown), enemies, and secrets.
  - Generates detailed listings of enemy and secret types/names per scene and globally across the game, with support for plain text, Markdown, and JSON export formats.
  - Added `stats` target to [Makefile](Makefile).
- **Unit and Integration Tests ([tests/test_game_stats.py](tests/test_game_stats.py))**:
  - Added unit test suite verifying definitions parsing, single-scene metrics extraction, aggregated game totals, and compatibility with the live scene manifest.


## [2026-10-29] - Increase Per-Scene Secret Capacity to 20 and Relocate Secret Arrays

- **Capacity Increase ([scripts/sprite_roles.py](scripts/sprite_roles.py), [engine/secrets.asm](engine/secrets.asm))**:
  - Increased `MAX_SECRETS_TOTAL` and `MAX_SECRETS` from `16` to `20`, allowing scenes like `07-depths.json` (17 secrets) to build and validate cleanly without exceeding engine arrays.
- **Memory Balancing ([engine/secrets.asm](engine/secrets.asm), [engine/secrets_channel.asm](engine/secrets_channel.asm), [main.asm](main.asm))**:
  - Relocated `secrets_special`, `secrets_killer`, `secrets_extra_life`, and `secrets_channel` arrays from `SCENES_DATA` ($5000) to the unused tail of the `GAMEOVER_CODE` segment ($5C00, `$5F0A-$5FDB < $6000`).
  - Preserves headroom in both segments: `SCENES_DATA` ends at `$5BBD` (67 bytes free before `$5C00`), and `GAMEOVER_CODE` ends at `$5FDB` (37 bytes free before `$6000`).

## [2026-10-29] - Eliminate Irregular Gameplay Screen Flickering and Frame Overruns

- **Root Cause**:
  - On scenes with many platforms, moving platforms, and scrolling platform profiles (such as `scenes/07-depths.json` with 28 platforms, 9 moving platforms, and 6 scrolling rows), frames where multiple moving platforms stepped simultaneously alongside colour-scroll ticks exceeded the single-frame CPU cycle budget (`~16,126` cycles in `platforms_update` + `~3,149` cycles in `scroll_update`).
  - When `game_run` missed the VBLANK tick (`RTCLOK+2`), `dli_vblank_update` did not run before DLI 1 of the next frame, leaving `dli_pas_idx` at `6` (or `14`) from the previous frame. DLI 1..6 then indexed into buffer padding/inactive zeros (`6..11` or `14..19`) and failed to hook `dli_status_line` (`(dli_pas_idx & 7) != 6`), blanking out the playfield, platforms, sprites, and status bar for an entire frame.
- **CPU Cycle Optimizations & DLI Hardening ([engine/platforms.asm](engine/platforms.asm), [engine/scroll.asm](engine/scroll.asm), [engine/dli.asm](engine/dli.asm))**:
  - Optimized the inner inter-platform collision loop (`@inter_loop` in `platforms_update`, [engine/platforms.asm](engine/platforms.asm)) to preload `plat_cur_w` once and iterate in `Y` (`lda plat_pas,y / cmp plat_pas,x / beq @check_this_j / dey / bpl @inter_loop`), reducing non-matching platform checks from 40 CPU cycles to 15 CPU cycles per iteration and trimming `platforms_carry_objects` loops.
  - Replaced the indirect `(zp_ptr_src),y` loop in `scroll_rotate_row` ([engine/scroll.asm](engine/scroll.asm)) with direct `abs,Y` unrolled shifts across `dli_pas_color_sl0..sl7,y`, cutting per-call rotation cost from 267 cycles to 78 cycles.
  - Fixed a missing `txa / tay` before `lda (zp_plat_ptr_w),y` in `platforms_update_dli_hpos` (`@do_seg1`, [engine/platforms.asm](engine/platforms.asm)) so moving `48 px` platforms read their own width instead of indexing by channel `0..2`.
  - Hardened `dli_status_line` and `dli_vblank_update` ([engine/dli.asm](engine/dli.asm)): reset `dli_pas_idx` to `dli_active_offset` inside `dli_status_line` (DLI 7), synced Zone 0 shadow registers (`PCOLR1..3`, `COLOR3`), and moved `jsr scroll_update` to the end of `dli_vblank_update` after all hardware registers are committed.

## [2026-10-29] - Expand Runtime Platform Capacity to 42 and Refine Physics Test Scene Selection

- **Runtime Platform Capacity ([engine/platforms.asm](engine/platforms.asm), [main.asm](main.asm))**:
  - Increased `MAX_PLATFORMS` from `24` to the hardware maximum of `42` (`6 rows * 7 PMG objects/row`), preventing `platforms_init` from overflowing `plat_movement`, `plat_dir`, `plat_speed`, `plat_speed_timer`, and `plat_pause_timer` into `plat_pas` when a scene contains more than 24 platforms (e.g., `07-depths.json` with 28 platforms).
  - Placed `plat_pas..enemies_plat_idx` (`122 B`) in the unused tail of the `$5C00` `GAMEOVER_CODE` segment (`$5F0A-$5F83 < $6000`) while keeping `plat_count..plat_cur_x` (`218 B`) in the tail of the `$6100` `DLI_BUFFERS` segment (`$6706-$67DF < $6800`).
- **Physics Fixture Selection & Auto-Allocated Platform Types ([tests/scene_expectations.py](tests/scene_expectations.py))**:
  - Updated `scene_platforms` to derive `type_code` via `_solve_pas_platform_kinds` so hardware-agnostic and auto-allocated platforms match the compiler's output.
  - Refined `scene_platform_roles` (`upper`, `missile_left`, `top`) to verify the geometric preconditions required by `tests/test_player_movement.py` (`upper` width >= 20 overlapping `floor`, unobstructed gap for `missile_left`, and `top` at `y >= 20`) regardless of scene ordering in `scenes/scenes.json`.

## [2026-10-29] - Expand Scene Tables Memory Headroom and Consolidate Game Over Text Segment

- **Memory Map & Segment Consolidation ([main.asm](main.asm), [engine/platforms.asm](engine/platforms.asm), [scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Moved `SCENE_TABLES` base address from `$A300` to `$A220` (reclaiming 224 bytes directly above `tiles_data_end` at `$A20B`).
  - Relocated the 215-byte platform runtime state SoA arrays (`plat_count`..`enemies_plat_idx`) into the unused tail of the `$6100` `DLI_BUFFERS` segment (`$6706-$67DB`, strictly below `$6800`).
  - Consolidated `gen/gameover_texts.inc` into the end of the `SCENE_TABLES` segment (after `gen/scenes_dli_data.asm`) instead of a separate fixed `org $BD00` segment, preventing growing scene tables from colliding with or overwriting `gameover_failure_text` and expanding contiguous scene headroom below `$C000` to 478 bytes.

## [2026-10-29] - Hardware-Agnostic Platform Widths (8..128 px) and Automatic Build-Time PMG Allocation

- **Atari Scene Editor Model & UI ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py), [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py), [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py))**:
  - Removed hardware-specific `Resource Type: Sprite / Missile` selectors and labels from the Scene Editor UI, replacing them with a unified `Width` combobox offering `8 px`, `16 px`, `24 px`, `32 px`, `48 px`, `64 px`, `96 px`, and `128 px` (`PLATFORM_WIDTHS`).
  - Added `solve_row_platform_allocation` and `get_available_platform_widths_for_row` to validate per-row PMG capacity (`max 3 Players + 4 Missiles`, `max 128 px` per row) and dynamically enable/filter widths that fit in the target row.
  - Updated `PlatformElement` and `Scene` validation (`add_platform`, `move_platform`, `resize_platform`, `validate`) to support hardware-agnostic platform definitions while maintaining backward compatibility with existing scene JSON files.
- **Build Pipeline & 6502 Engine ([scripts/compile_scenes.py](scripts/compile_scenes.py), [engine/platforms.asm](engine/platforms.asm))**:
  - Added `_solve_pas_platform_kinds` in [scripts/compile_scenes.py](scripts/compile_scenes.py) to automatically assign platforms in each row (`pas`) to Player channels (`P1..P3`), Missile channels (`M0..M3`), or hybrid `128 px` allocation (`3 Players + 4 Missiles` at `+0, +32, +64, +96, +104, +112, +120`, `SIZEP = 3`, `SIZEM = $FF`, `ch_count = 4`).
  - Extended `platforms_update_dli_hpos` (`@do_seg3`) in [engine/platforms.asm](engine/platforms.asm) to update `dli_hpos_m0..m3` (at `+96, +104, +112, +120` in both double buffers) alongside `dli_hpos_p1..p3` when a `128 px` platform moves.
- **Testing & Verification ([tests/test_platform_editor.py](tests/test_platform_editor.py), [tests/test_gui_integration.py](tests/test_gui_integration.py), [tests/test_compile_scenes.py](tests/test_compile_scenes.py), [tests/test_platforms_runtime.py](tests/test_platforms_runtime.py))**:
  - Added `TestHardwareAgnosticPlatforms`, `test_compile_128px_hybrid_platform_and_auto_allocation`, and `test_platform_128px_dli_hardware_hpos_sync`, and updated GUI integration assertions for the hardware-agnostic `Platforms` tab.

## [2026-10-29] - Carry Secrets and Enemies on Moving Platforms

- **Scene Compiler & SoA Tables ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Added `platform_idx` to `SceneSecretData` and emitted per-scene `scene_<sym>_secret_plat_idx` and `scene_<sym>_enemy_plat_idx` tables along with master pointer tables `scene_secret_plat_idx_lo/hi` and `scene_enemy_plat_idx_lo/hi` in [gen/scenes_data.asm](gen/scenes_data.asm).
- **Platform Object Carrier Engine ([engine/platforms.asm](engine/platforms.asm), [engine/secrets_channel.asm](engine/secrets_channel.asm), [engine/enemies.asm](engine/enemies.asm), [main.asm](main.asm))**:
  - Added runtime SoA arrays `secrets_plat_idx`, `secrets_rel_x` (`scene_secret_x[i] - scene_plat_init_x[p]`), and `enemies_plat_idx` populated by `secrets_copy_plat_idx` and `enemies_copy_plat_idx` during `platforms_init`, `secrets_init`, and `enemies_init`.
  - Added `platforms_carry_objects` called from `platforms_update` and `platforms_init` (including upon Hero respawn after death via `player_init -> platforms_init`) to tie object coordinates directly to their platform's current X position:
    - Uncollected secrets assigned to platform `X` set `secrets_x[i] = plat_x[X] + secrets_rel_x[i]` (both active and dependency-locked secrets) and active secrets immediately update their DLI horizontal position buffers via `update_secret_hpos`.
    - Active enemies assigned to platform `X` shift `enemies_x`, `enemies_min_x`, and `enemies_max_x` directly from `plat_x[X]` (`delta = plat_x[X] - enemies_min_x[i]`) and update their DLI horizontal position buffers via `update_enemy_hpos`.
    - `platforms_init` also re-synchronizes `platforms_update_dli_hpos` and `platforms_carry_objects` for all moving platforms so Hero death/respawn never desynchronizes platform and object positions.
  - Adjusted `SCENE_TABLES` base address from `$A400` to `$A300` and `GAMEOVER_TEXT` from `$BC00` to `$BD00` in [main.asm](main.asm), [scripts/check_memory.py](scripts/check_memory.py), and [scripts/generate_memory_map.py](scripts/generate_memory_map.py).
- **Testing & Verification ([tests/test_platforms_runtime.py](tests/test_platforms_runtime.py))**:
  - Added `test_scene_object_platform_indices_initialized`, `test_secret_carrier_on_moving_platform`, `test_enemy_carrier_on_moving_platform`, and `test_hero_death_and_respawn_keeps_secrets_and_enemies_bound_to_moving_platforms`, and verified live secret movement on moving platforms in AltirraSDL via AltirraBridge.

## [2026-10-29] - Eliminate Missile-Platform Top-Scanline Streak Under Secrets (DLI Faza A2 HPOSM Commit)

- **Root Cause ([engine/dli.asm](engine/dli.asm))**:
  - In `dli_handler`, `SIZEM` was committed in Faza A2 (on scanline 1 of pre-pas Mode D line `2L-1`, PMG row `p_base - 1`), whereas platform missile positions `HPOSM0..HPOSM3` were deferred to Faza B Iteration 0 (scanline 0 of the platform pas `2L`, PMG row `p_base`), after the four colour register writes (`COLPF3`, `COLPM1..3`) and Mode D scanline-0 playfield DMA steals.
  - Because `PMG_MISSILES[p_base]` is `$FF` and `SIZEM` was already set to quad width (`$3F`/`$FF`) at cycle 0 of scanline `2L`, the raster beam crossed the left/middle of the playfield before `HPOSM0..HPOSM3` were updated. Missiles `M0..M3` therefore rendered on scanline `p_base` at the stale zone-secret positions (`x, x+2, x+4, x+6`) with 8 px quad width in the platform's `sl0` colour — producing a 12 px wide coloured bar directly underneath secrets such as `Gold Key 2 @ platform-020` in [scenes/04-castle-hell.json](scenes/04-castle-hell.json) and dropping scanline 0 of missile platforms to their right.
- **Fix ([engine/dli.asm](engine/dli.asm), [tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Moved the `HPOSM0..HPOSM3` platform commits from Faza B Iteration 0 into Faza A2 (`2L-1` scanline 1, where `PMG_MISSILES` and `PMG_PLAYER1..3` are `$00` and Mode D repeat-scanline DMA leaves ~100 CPU cycles; Faza A2 uses 78 cycles + 4 for `WSYNC` = 82 cycles).
  - Reduced Faza B Iteration 0 on badline `2L` from 56 cycles to 24 cycles (`COLPF3` + `COLPM1..3` + `WSYNC`), matching iterations 1..7.
  - Updated [tests/test_dli_system.py](tests/test_dli_system.py) (`test_dli_faza_a_cycle_budget_and_faza_b_iter0`, `test_dli_missile_platform_first_scanline_color`) and verified pixel-exact rendering in AltirraSDL via AltirraBridge.

## [2026-10-28] - Fix Secret Progression Blip Assertion for Optional Secrets

- **Testing & Asset Agnosticism**:
  - In [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), updated `test_secret_collect_blip_variant_and_final_secret_silence` assertion to compare `played` against `sum(model.collected) - 1` instead of `required_count - 1`.
  - Resolved assertion failure occurring when scenes contain optional secrets (e.g. `killer` or `extra_life`, such as `04-castle-hell.json` with Mjolnir) that are collected along the dependency chain prior to scene advancement.
  - Aligned `scene_special_secret_count` lookup to use `SCENE_SPECIAL` rather than hardcoded scene 0.

## [2026-10-28] - Expand HUD Lives Display Limit to 20

- **HUD & Status Line Engine**:
  - In [engine/status_line.asm](engine/status_line.asm), added `STATUS_MAX_LIVES = 20` and expanded the heart glyph rendering loop in `status_line_refresh_lives` from 3 to 20 columns (`0..19`).
  - Corrected display truncation where extra lives collected beyond 3 remained invisible on the status line.
  - In [scenes/game.asm](scenes/game.asm), capped `player_lives` increment upon collecting an Extra Life secret at `STATUS_MAX_LIVES` (20), keeping internal state synchronized with HUD rendering capacity.
- **Testing & Verification**:
  - In [tests/test_status_line.py](tests/test_status_line.py), added `test_status_line_lives_up_to_max_limit_20` verifying 4, 10, and 20 lives display, clearing unused columns, and strict capping at 20 hearts.
  - In [tests/test_killer_mode.py](tests/test_killer_mode.py), added `test_secret_collect_extra_life_caps_at_max_lives` verifying that collecting an Extra Life secret at 20 lives maintains the cap.

## [2026-10-28] - Fix Hero Fall Sound Playing During Scene Title Card

- **Sound Engine & Gameplay Loop**:
  - In [scenes/07-depths.json](scenes/07-depths.json), aligned `player_spawn.y` from 67 to 68 so the hero spawns standing directly on the platform ($Y=88$).
  - In [scenes/game.asm](scenes/game.asm), removed unconditional `jsr sfx_update` call from `game_run` which was advancing sound effects across every sub-phase, including scene title card transitions (`GAME_PHASE_TITLE_IN`, `GAME_PHASE_TITLE_HOLD`, `GAME_PHASE_TITLE_OUT`).
  - Moved `jsr sfx_update` to run strictly in `@do_playing` (after player physics and landing resolution) and `@do_victory` (to advance the level-complete victory fanfare), ensuring that scene title cards remain completely silent.
  - Resolved issue where airborne player spawns (such as scene 7 "The Call of Ktulu", where spawn $Y=67$ initially sets `PLAYER_STATE_FALL` before landing at $Y=68$ on frame 1) erroneously triggered continuous free-fall wind noise (`sfx_fall_active` on POKEY Channel 2) throughout the title card display.
- **Testing & Verification**:
  - In [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py), added `test_scene_title_card_suppresses_gameplay_sfx` verifying that `sfx_fall_active` and `AUDC2` remain strictly 0 during title card fade and hold phases even when `player_state == PLAYER_STATE_FALL`.
  - Ran `make all`: 745 unit/integration tests passing (100%), binary assembled, memory map validated with 3,063 bytes headroom.

## [2026-10-27] - Remove Scene Name from HUD Status Line

- **Engine & Display**:
  - In [engine/status_line.asm](engine/status_line.asm), refactored `status_line_init` to clear all 40 characters of `status_line_vram` with `STATUS_GLYPH_SPACE` (0) before rendering player lives (columns 0..2) and special icons (columns 39 leftwards). Removed copying of `scene_hud_line`, leaving the center area empty.
  - Centered scene title cards during screen transitions (`scene_<scene>_name_line`, `dlist_scene_title`) remain active and unaffected.
- **Data Compiler**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), removed generation of `scene_<scene>_hud_line` tables and master index tables `scene_hud_line_lo` / `scene_hud_line_hi`, reclaiming RAM/ROM in segment `$A400-$BFFF`.
- **Testing & Verification**:
  - Updated [tests/test_status_line.py](tests/test_status_line.py) to assert that middle columns remain blank spaces across initialisation and special secret collection.
  - Updated [tests/test_compile_scenes.py](tests/test_compile_scenes.py) to ensure `scene_hud_line` tables are omitted from generated ASM and symbol tables.
  - In [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), updated `test_secret_collection_and_stage_progression_scene0` to account for extra lives collected when verifying surviving lives across scene transitions.
  - In [tests/test_player_movement.py](tests/test_player_movement.py), adjusted jumping fixture start position to cleanly land on platform-012 after geometry adjustments.
  - Full suite passed: 744 tests in 119s; memory validation passed.


- **Architecture & Hardware Invariants**:
  - Because Extra Life and Killer secrets can remain uncollected until the level completes, they cannot share their platform row/DLI zone with secrets that could appear concurrently or subsequently, preventing PMG channel and hardware register conflicts.
  - Rule 1 (Root optional secret): When placed without dependencies, no other secret may share its platform row.
  - Rule 2 (Dependent optional secret): When placed with dependency $D_{opt}$, no secret with the same dependency or any derived dependency (descendant in the dependency graph) may share its platform row. Secrets that are ancestors of $D_{opt}$ remain permitted.
- **Scene Editor Model & Validation**:
  - In [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
    - Added helper methods `is_secret_optional` and `get_descendant_dependencies` traversing the scene dependency graph.
    - Updated `can_add_object_to_platform`: blocks adding, dragging, or reassigning secrets to rows violating Rule 1 or Rule 2, returning descriptive user-facing explanations.
    - Updated `SceneData.validate()`: validates optional secret row constraints across all scene platforms, raising `ModelValidationError` upon conflict.
- **Data Compiler**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), integrated row-level optional secret placement validation prior to sprite channel assignment, raising descriptive `ValueError` on any violation in `scenes/*.json`.
- **Testing**:
  - In [tests/test_secret_row_constraints.py](tests/test_secret_row_constraints.py), added test suite `TestOptionalSecretRowConstraints` covering:
    - Blocking placement of any other secret in a row containing a root Extra Life / Killer.
    - Blocking placement of root Killer in a row containing an existing secret.
    - Rejecting secrets sharing the same dependency in a row with a dependent Killer.
    - Rejecting secrets with derived dependencies in a row with a dependent Killer.
    - Permitting ancestor secrets in the same row as a dependent Killer.
    - Verifying `scene.validate()` rejects row constraint violations.
  - Full test suite passing with 744 tests. All memory segments validated below `$C000`.

## [2026-10-27] - Make Extra Life and Killer Secrets Optional for Level Progression

- **Architecture & Rules**:
  - Secrets marked with `extra_life: true` or `killer: true` are treated as optional bonus secrets. They can participate in the dependency chain (determining when they appear on screen), but collecting them is not required to advance stages or finish the scene.
  - Implemented anti-softlock validation: required secrets cannot depend on optional secrets (verified in both compiler and scene editor).
- **Engine State & Runtime**:
  - In [scenes/game.asm](scenes/game.asm), modified `secret_collect`:
    - `@chk_act`: checks only active required secrets (`secrets_killer | secrets_extra_life == 0`); advances to `@stage_cleared` when all required active secrets are collected, leaving active optional secrets on screen.
    - `@unl_loop`: skips re-unlocking secrets already active on screen (`secrets_active != 0`).
    - `@chk_all`: only requires completion of non-optional secrets (`secrets_killer | secrets_extra_life == 0`), transitioning to `@all_cleared` even if uncollected optional secrets remain active.
    - Replaced long conditional branches with unconditional `jmp` to prevent branch-out-of-range errors.
- **Data Pipeline & Tooling**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), added validation enforcing that required secrets never depend on optional secrets (Extra Life / Killer).
  - In [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py), added model validation detecting and rejecting required secrets depending on optional secrets.
- **Testing & Expectations**:
  - In [tests/scene_expectations.py](tests/scene_expectations.py), updated `scene_objects` to include `extra_life` and `killer`. Updated `SecretProgressionModel` and `drive_secret_progression` to track optional secrets and advance stages/scenes upon completing required secrets.
  - In [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), added `test_optional_secrets_do_not_block_stage_or_scene_progression` py65 integration test covering stage advancement with uncollected root Extra Life and scene completion with uncollected optional secrets.
  - Updated `test_secret_collect_blip_variant_and_final_secret_silence` to assert scene completion against required secret count. All 737 tests pass.

## [2026-10-27] - Implement Extra Life Secret In-Game Mechanics

- **Feature**: Implemented in-game Extra Life functionality when collecting a secret with `extra_life: true`. Upon collection, the player's life count increases by 1 and the status line hearts display refreshes.
- **Data Pipeline**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), emitted per-scene `scene_<scene>_secret_extra_life` SoA tables and master pointer tables `scene_secret_extra_life_lo/hi`.
- **Engine State & Runtime**:
  - In [engine/secrets.asm](engine/secrets.asm), allocated `secrets_extra_life: :MAX_SECRETS .byte 0` in RAM and copied scene flags in `secrets_init`.
  - In [scenes/game.asm](scenes/game.asm), updated `secret_collect` to check `secrets_extra_life,x`, increment `player_lives`, and refresh the HUD hearts via `status_line_refresh_lives`.
- **Testing**:
  - Added py65 integration tests in [tests/test_killer_mode.py](tests/test_killer_mode.py) validating life increment, heart restoration on the status line upon collection, and ROM table loading. All 736 tests pass.

## [2026-10-27] - Implement 5-Second Killer Mode and Enemy Elimination Mechanics

- **Feature**: Implemented the in-game Killer Mode activated upon collecting a secret with `killer: true`. The hero gains temporary invincibility and the ability to eliminate enemies on contact for 5 seconds (250 frames at 50 Hz PAL), while character luminance pulsates.
- **Data Pipeline & Memory Layout**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), compiled per-scene `scene_<scene>_secret_killer` SoA tables and master pointer tables `scene_secret_killer_lo/hi`.
  - In [main.asm](main.asm), relocated `engine/scroll.asm` from `SCENES_DATA` ($5000) to `TILES_META` ($2A30), reclaiming 178 bytes of headroom in segment $5000 (ends at $5B4D, 178 B free before $5C00).
- **Engine State & Mechanics**:
  - In [zeropage.asm](zeropage.asm), allocated `player_killer_timer = $E6` and constant `KILLER_MODE_DURATION = 250`.
  - In [engine/secrets.asm](engine/secrets.asm), allocated `secrets_killer: :MAX_SECRETS .byte 0` and copied scene flags in `secrets_init`.
  - In [scenes/game.asm](scenes/game.asm), updated `secret_collect` to set `player_killer_timer = KILLER_MODE_DURATION` when collecting a secret with `secrets_killer` set.
  - In [engine/player.asm](engine/player.asm), zero-initialized `player_killer_timer` in `player_init` and reset upon death in `player_handle_death`. In `player_update`, decremented the timer once per frame and modulated `COLPM0`/`PCOLR0` luminance using a 2-frame divider; fully restored `player_color` on timer expiry.
  - In [engine/enemies.asm](engine/enemies.asm), updated `enemies_check_player_collision` to branch on `player_killer_timer`: if active, calls `enemy_eliminate` (erases enemy PMG scanlines via `clear_enemy_rows`, zeroes DLI horizontal position via new `clear_enemy_hpos`, and clears `enemies_active,x`), bypassing player damage.
- **Testing & Documentation**:
  - Updated [atari-scene-editor/README.md](atari-scene-editor/README.md) and [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py) with Killer mode documentation and tooltips.
  - Created automated py65 integration test suite in [tests/test_killer_mode.py](tests/test_killer_mode.py) testing activation upon secret collect, timer countdown and color modulation, enemy collision killing player when inactive, and enemy elimination while active. All 734 tests pass.

## [2026-10-27] - Add Extra Life and Killer Flags to Secret Definitions in Atari Scene Editor

- **Feature**: Added `extra_life` and `killer` flags to Secret definitions in Atari Scene Editor, matching the architecture and data contract of the existing `special` flag.
- **Model & Validation**:
  - In [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py), added `extra_life: bool = False` and `killer: bool = False` to `SecretDefinition`.
  - Added strict boolean type validation in `SecretDefinition.validate()` and deserialization in `SecretDefinition.from_dict()`.
  - Updated `to_dict()` serialization to omit `extra_life` and `killer` when `False`, and serialize `"extra_life": true` / `"killer": true` only when enabled, maintaining backwards compatibility with existing definitions files.
- **GUI Editor**:
  - In [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py), added `Extra Life (dodatkowe życie)` and `Killer (zabójczy sekret / pułapka)` check boxes to the Secrets tab form layout.
  - Linked them to `self.secret_extra_life_check` and `self.secret_killer_check`, populating them upon secret selection, resetting them on "+ New Entry", and saving them to the definition.
- **Tooling & Data Compiler**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), updated `CatalogueItem` and `SceneSecretData` models to include `extra_life` and `killer`.
  - In [scripts/migrate_sprite_links.py](scripts/migrate_sprite_links.py), preserved key order during secret dictionary serialization.
- **Documentation & Tests**:
  - Updated [atari-scene-editor/README.md](atari-scene-editor/README.md) with documentation for both flags.
  - Added test suite `TestSecretExtraLifeAndKillerFlags` in [tests/test_catalogues.py](tests/test_catalogues.py) covering validation, omission of defaults, JSON roundtrip, persistence, and GUI state synchronization. All 730 tests pass.

## [2026-10-27] - Synthesize Adjacent Platforms in RAM for Movement Integration Test

- **Bug**: In [tests/test_player_movement.py](tests/test_player_movement.py), `test_player_walks_across_adjacent_platforms` failed with `AssertionError: At least one scene must have adjacent touching platforms` after reordering scenes in [scenes/scenes.json](scenes/scenes.json) and modifying platform positions in `03-castle.json`.
- **Cause**: The test previously scanned production scene JSON files expecting at least one live scene to contain touching platforms. When scenes were reordered and platforms in `03-castle` were edited in the scene editor (moving `platform-015` and `platform-014` apart), no live scene fulfilled the assumption, violating Rule 05 (resource independence).
- **Fix**: Refactored `test_player_walks_across_adjacent_platforms` in [tests/test_player_movement.py](tests/test_player_movement.py) to synthesize two contiguous touching platforms directly in emulated RAM using `PLAT_FLOOR_IDX` and `PLAT_SCRATCH_IDX` on `SCENE0`. The test is now fully self-contained and immune to scene reordering and level design edits. All 716 tests pass.


## [2026-10-27] - Fix Sprite Studio H Mirror Double-Execution Bug

- **Bug**: Clicking the "H Mirror" button in Sprite Studio did nothing (the frame appeared unchanged).
- **Cause**: In [sprite_studio/main.py](sprite_studio/main.py), both `self.timeline.mirror_requested` and `self.timeline.mirror_h_requested` were connected to `self._on_mirror_h_frame`. In [sprite_studio/widgets/timeline.py](sprite_studio/widgets/timeline.py), clicking `btn_mirror_h` emitted both signals sequentially for backward compatibility. This resulted in `_on_mirror_h_frame` executing twice in immediate succession on a single click, mirroring the pixels and immediately mirroring them back to the original layout.
- **Fix**:
  - Removed duplicate `self.timeline.mirror_requested.connect(...)` in [sprite_studio/main.py](sprite_studio/main.py), keeping the explicit connection to `mirror_h_requested`.
  - Added unit test `test_timeline_mirror_buttons_click_flip_frame` in [tests/test_sprite_studio.py](tests/test_sprite_studio.py) verifying that clicking `btn_mirror_h` and `btn_mirror_v` flips the active sprite frame pixels exactly once. All 716 tests pass.


## [2026-10-27] - Seamless Walking Across Adjacent Platforms

- **Bug**: In [engine/player.asm](engine/player.asm), hero walking across touching platforms on the same row (e.g. `platform-015` [76..108) and `platform-014` [108..140) at $y=8$ in `03-castle`) fell off into the void the moment their midpoint crossed the first platform's boundary.
- **Cause**: `@finish_update` in [engine/player.asm](engine/player.asm) only checked the bounds of the currently standing platform (`player_plat_idx`). When `mid_x >= plat_x + plat_w` or `mid_x < plat_x`, it immediately jumped to `@walked_off_edge`, zeroing speed and transitioning to `PLAYER_STATE_FALL`. On the very next frame, `player_fall_update` decremented player Y (feet descended to $y+1$), missing the adjacent platform at $y$ due to exact equality checks.
- **Fix**:
  - In [engine/player.asm](engine/player.asm), replaced the immediate jump to `@walked_off_edge` with `@check_adjacent_platform`. When leaving the current platform's horizontal span, the engine preserves the current platform's $y$ coordinate in `zp_temp_x` and searches active scene platforms for one on the same $y$ supporting `mid_x` (`plat_x <= mid_x < plat_x + plat_w`).
  - If a supporting adjacent or overlapping platform is found, `player_plat_idx` transitions seamlessly to the new platform and the hero remains in `IDLE`/`WALK` without falling or dropping frames. If no platform is found, the engine executes `@walked_off_edge` as before.
  - Added py65 integration test `test_player_walks_across_adjacent_platforms` in [tests/test_player_movement.py](tests/test_player_movement.py) verifying bidirectional seamless walking across touching platforms. All 715 tests pass.


## [2026-10-26] - Dynamic Active Secret Selection in Animation Progression Test

- **Bug**: In [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), `test_secrets_animation_progression` hardcoded secret index 0 when testing timer decrement and frame advancing (`key_dur = mem[dur_addr + 0]`).
- **Cause**: After reordering scenes in [scenes/scenes.json](scenes/scenes.json), the fixture scene became `03-castle.json`. In this scene, secret index 0 is inactive at init time due to an authored dependency (`dependency: 2`). Because `secrets_update` skips inactive secrets, `secrets_timer[0]` remained un-decremented at 4 (`assert mem[timer_addr + 0] == 3` failed with `assert 4 == 3`).
- **Fix**: Made the test dynamically locate the first active secret in the scene that has multiple animation frames (`secrets_active[i] == 1` and `secrets_frame_count[i] > 1`) per Rule 05. All 714 tests pass.

## [2026-10-26] - Fix Status Line Special Icons Test Boundary Assertion

- **Bug**: In [tests/test_status_line.py](tests/test_status_line.py), `test_status_line_special_icons_fill_right_to_left` asserted that the column immediately left of the icon row was blank (`mem[vram + STATUS_LINE_WIDTH - count - 1] == 0`) on every iteration up to `capacity`.
- **Cause**: When `count == capacity` (all special icons collected), the icon block reaches the reserved boundary `name_end = STATUS_LINE_WIDTH - capacity`. The column immediately to its left (`name_end - 1`) is the final column of the scene name. When scene 0 was switched to `01-forest.json` ("The Forest Whispers My Name", length 27 = `name_max`), this column held the ASCII/screencode for 'e' (`101 != 0`), causing an assertion failure.
- **Fix**: Restricted the blank-slot assertion to `count < capacity` (when uncollected icon slots remain). Verified that the entire scene name slice `[STATUS_NAME_COL:name_end]` continues to be asserted as untouched across all collections. Used fixture `SCENE` instead of hardcoded 0. All 714 tests pass.

## [2026-10-26] - Platform Movement Speed in Editor and 6502 Engine

- **Feature**: Added "Movement Speed" configuration to platforms in the Atari Scene Editor and implemented multi-speed cadence support in the 6502 game engine.
- **Speed Calibration**:
  - `Slow`: 1 pixel every 4 frames (divider reload = 3) $\approx$ 12.5 px/s PAL.
  - `Medium` (default / previous baseline): 1 pixel every 2 frames (divider reload = 1) $\approx$ 25 px/s PAL.
  - `Fast`: 1 pixel every 1 frame (divider reload = 0) $\approx$ 50 px/s PAL.
- **Atari Scene Editor**:
  - [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py): Added speed constants (`PLATFORM_SPEED_SLOW`, `PLATFORM_SPEED_MEDIUM`, `PLATFORM_SPEED_FAST`), list `PLATFORM_SPEEDS`, labels `PLATFORM_SPEED_LABELS`, and normalization function `normalize_platform_speed`.
  - [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py): Added `movement_speed: str = "medium"` to `PlatformElement`, with validation, JSON serialization (`to_dict` omits default `"medium"`), and deserialization (`from_dict` accepts `"movement_speed"` or `"speed"`).
  - [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py): Added `ChangePlatformMovementSpeedCommand` for full Undo/Redo support.
  - [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py): Added `new_plat_movement_speed_combo` under Movement in Platform Creator and `plat_prop_movement_speed_combo` in Selected Platform Properties.
- **Compiler Pipeline ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Added `PLAT_SPEED_RELOAD_MAP` (`slow` -> 3, `medium` -> 1, `fast` -> 0).
  - Extended `PlatformData` with `speed` and `speed_reload`.
  - Generated `scene_{sym}_plat_speed` reload tables and pointer tables `scene_plat_speed_lo` and `scene_plat_speed_hi`.
- **6502 Engine ([engine/platforms.asm](engine/platforms.asm))**:
  - Added `plat_speed` runtime array.
  - `platforms_init`: Copies `scene_plat_speed` into `plat_speed` alongside positions, directions, and hardware info.
  - `platforms_update`: Resets `plat_speed_timer,x` from `plat_speed,x` dynamically on step execution.
- **Tests & Verification**:
  - [tests/test_platform_editor.py](tests/test_platform_editor.py): Added `TestPlatformMovementSpeed` suite covering defaults, validation, normalization, error handling, serialization roundtrips, and undo/redo.
  - [tests/test_gui_integration.py](tests/test_gui_integration.py): Added `test_platform_movement_speed_gui_combos` covering creation, selection update, and property panel synchronization.
  - [tests/test_platforms_runtime.py](tests/test_platforms_runtime.py): Updated initialization assertions and added py65 speed cadence tests (`test_platform_speed_slow`, `test_platform_speed_medium`, `test_platform_speed_fast`).
  - Full test suite passed (714 tests), `make all` clean, 3,449 B headroom below `$C000`.

## [2026-10-26] - Dynamic Moving Platforms Engine Implementation

- **Feature**: Implemented full dynamic moving platform mechanics in the 6502 engine driven by scene JSON definitions.
- **Engine Core ([engine/platforms.asm](engine/platforms.asm))**:
  - `platforms_init`: Restores initial positions from `scene_plat_init_x` to `scene_plat_x`, derives initial direction (`movement & 1`) and row pas index (`(y - 8) >> 4`), copies packed hardware info, and zeroes runtime speed and pause timers.
  - `platforms_update`: Evaluates speed cadence (1 px every 2 frames = 25 px/s PAL), screen boundary bounces ($X \le 0$ reverses right, $X + W \ge 160$ reverses left), 50-frame pause countdown for pause strategies, symmetric inter-platform collision detection and bounce in the same pas, immediate DLI hardware position double-buffer synchronization, and Hero carrier physics ($dx$ carry for standing player in IDLE/WALK respecting $[0, 152]$ screen bounds).
  - `platforms_update_dli_hpos`: Dynamically updates `dli_hpos_p1..3` and `dli_hpos_m0..3` in both active and inactive double buffers for 1-to-3 segment sprite platforms and single/quad missile platforms.
- **Compiler Pipeline ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Added `PLAT_MOVEMENT_MAP` and initial direction resolution.
  - Tracked platform row `pas_idx` and assigned hardware channels (`ch_start`, `ch_count`).
  - Emitted `scene_{sym}_plat_init_x`, `scene_{sym}_plat_movement`, and packed `scene_{sym}_plat_hw_info` along with LO/HI pointer tables (`scene_plat_init_x_lo/hi`, `scene_plat_movement_lo/hi`, `scene_plat_hw_info_lo/hi`).
- **Integration**:
  - [main.asm](main.asm): Shifted `SCENE_TABLES` base from `$A800` down to `$A400` to utilize the gap above tilesets (ending at `$A20B`), expanding headroom to 6,144 B before `$BC00`. Included [engine/platforms.asm](engine/platforms.asm).
  - [engine/player.asm](engine/player.asm): Called `platforms_init` inside `player_init` to guarantee platform runtime tables and pointers are staged.
  - [scenes/game.asm](scenes/game.asm): Added `jsr platforms_update` in the active gameplay frame loop `@do_playing`.
  - [Makefile](Makefile): Added `engine/platforms.asm` to `ASM_SRCS`.
  - [scripts/check_memory.py](scripts/check_memory.py) & [scripts/generate_memory_map.py](scripts/generate_memory_map.py): Updated segment bounds validation to support `$A400`.
- **Tests & Verification**:
  - Created automated py65 emulation test suite [tests/test_platforms_runtime.py](tests/test_platforms_runtime.py) with 12 tests covering SoA initialization, speed interval cadence, screen edge bouncing, 50-frame pause countdown, inter-platform collision bounce, DLI hardware register synchronization across both buffers, and Hero carrier mechanics.
  - Verified full build pipeline (`make all`): 703 tests passing, memory check passing with 3,602 B free headroom below `$C000`.

## [2026-10-26] - Platform Movement Property in Atari Scene Editor

- **Feature**: Added "Movement" property to hardware platforms in the Atari Scene Editor, allowing per-platform horizontal movement patterns.
- **Values**: QComboBox with 5 modes: `None (default)` (`"none"`), `Left-right` (`"left-right"`), `Right-left` (`"right-left"`), `Left-pause-right` (`"left-pause-right"`), `Right-pause-left` (`"right-pause-left"`). Normalization in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py) automatically handles typos and aliases such as `Left-rigth` and snake_case equivalents.
- **Model & Persistence**: [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py) `PlatformElement` gained `movement: str = "none"`, validation against `PLATFORM_MOVEMENTS`, and serialization/deserialization in `to_dict()` (omitted when default `"none"`) and `from_dict()`.
- **Editor GUI & Undo/Redo**: [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py) added `new_plat_movement_combo` in platform creation controls and `plat_prop_movement_combo` in selected platform properties, backed by `ChangePlatformMovementCommand` in [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py).
- **Compiler Compatibility**: [scripts/compile_scenes.py](scripts/compile_scenes.py) `PlatformData` updated to parse and store `movement`.
- **Tests**: [tests/test_platform_editor.py](tests/test_platform_editor.py) added `TestPlatformMovement` suite; [tests/test_gui_integration.py](tests/test_gui_integration.py) added `test_platform_movement_gui_combos`. All 691 tests passed (`make all`).

## [2026-10-24] - Lower Background Palette Owns the Whole Bottom of the Screen

- **Reported** (scene `04-castle-hell.json`, "Hell Awaits"): the colours in the lower part of the screen did not match the authored `background_palette` (`lower` = `$32, $36, $FC`) and below the lowest platform row (row 5, y=88) the *upper* scheme came back.
- **Cause**: the compiler deliberately restored the upper palette for the last zone - `scripts/compile_scenes.py` emitted `bg_colpf*` as `upper, upper, lower, lower, lower, **upper**` ("Pas 5 (line 88): upper (restored in Faza C at line 92)"), so playfield lines 80-95 (everything below the y=88 platform row) were drawn with the upper triple. The authored palette itself was in the ROM correctly; only that one zone was wrong.
- **Fix**: pas 5 now keeps the lower palette (`upper, upper, lower, lower, lower, lower`), i.e. the lower zone owns everything below line 44 down to the status line - which is drawn separately with its own black background (`dli_status_line`), so nothing depended on the restore.
- **Tests**: [tests/scene_expectations.py](tests/scene_expectations.py) `BG_ZONE_ORDER` mirror updated; [tests/test_dli_system.py](tests/test_dli_system.py) `test_dli_handler_full_execution_and_palette_transition` now asserts pas 5 keeps the lower palette instead of restoring the upper one.
- **Verified**: `make data xex` regenerates the scene DLI data as `$D2,$D2,$32,$32,$32,$32` / `$D6,$D6,$36,$36,$36,$36` / `$DC,$DC,$FC,$FC,$FC,$FC` for scene 04 (was `...,$D2` / `...,$D6` / `...,$DC` in the last zone), and `pytest` - **677 passed**. Not verified visually (no emulator run).


## [2026-10-24] - Scene Data Tables Moved Down to $A800 (Reclaims the Tileset Gap)

- **Trigger**: the tileset sheets were shrunk, which freed 4,156 B (`$8000-$A1E3` = 8,676 B instead of `$8000-$B21F` = 12,832 B) and left a 4,380 B hole (`$A1E4-$B2FF`) unused right below the scene tables, while those tables (`$B300-$BBFF`, 2,304 B window) had only **898 B** of room left - roughly one more scene (a scene costs ~241 B of DLI blocks plus ~600 B of SoA tables).
- **Change**: `SCENE_TABLES` moved `$B300` -> **`$A800`** ([main.asm](main.asm)). The window is now `$A800-$BBFF` = **5,120 B**, the tilesets keep a **1,564 B** margin below it (`$A1E4-$A7FF`), and the Game Over texts keep `$BC00-$BFFF`. No other segment had to move - nothing lived in the reclaimed gap.
- **Address knowledge updated in all three places** (the duplication the audit flagged): `main.asm` (equate + the tileset/scene-table/game-over comments, tileset sizes and addresses re-derived: castles `$8000-$878F`, depths `$8790-$93AB`, hell `$93AC-$9B53`, trees `$9B54-$A1E3`), `scripts/check_memory.py` (segment name, `$A800` lookup and the scene headroom line, now "Scene Data Tables ($A800-$BFFF)") and `scripts/generate_memory_map.py` (segment name, tile-headroom gap description, Y-axis ticks).
- **Result**: scene tables used 1,804 B of the 5,120 B window -> **3,714 B left for additional scenes** (was 898 B, i.e. ~1 scene; now ~4-5 more at ~841 B/scene). Total user RAM unchanged at 33,624 B; headroom below `$C000` 7,336 B; XEX 33,702 B.
- **Verified**: `make all` - **676 passed** + `check_memory` SUCCESS (segments `$8000-$A1E3` and `$A800-$AF0B`, no overlaps); `generate_memory_map.py` runs with the new base; grep confirms no stale `$B300`/`$B21F` references remain in `main.asm`, `scripts/` or `tests/`.


## [2026-10-24] - Engine Tests Pick Their Scene by Content + Right-Edge Clipping of Flipped Tiles

- **Reported**: after `03-castle.json` was added as the **first** entry of `scenes/scenes.json`, `pytest`/`make all` broke (collection error `scene 0 (03-castle.json) has no platform 'platform-004'` plus 12 failures), and one element of the new scene rendered differently in game than in the editor.
- **Scene-content coupling removed** ([tests/scene_expectations.py](tests/scene_expectations.py)): new selectors pick a fixture by *content* instead of by index - `scene_index_with_enemies(min)`, `scene_index_with_secrets(min, special=, static=, with_dependency=, require_next=, exclude=)`, `scene_index_with_platforms(min, exclude=)`, `scene_index_with_missile_platform(exclude=)`, `scene_platform_roles()`/`physics_fixture_scene()` (platform roles: floor/upper/ceiling/edges/top/missile_left/jump_from/jump_to/spare) and `scene_symbol()`; each fails loudly with the missing requirements when nothing qualifies. Wired into [tests/test_player_movement.py](tests/test_player_movement.py), [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py), [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), [tests/test_status_line.py](tests/test_status_line.py), [tests/test_dli_system.py](tests/test_dli_system.py), [tests/test_convert_tiles.py](tests/test_convert_tiles.py) and [tests/test_compile_scenes.py](tests/test_compile_scenes.py) (scene count, scene ids and name-line labels now derived from the manifest; engine staging uses the selected index).
- **Right-edge clipping of flipped elements** ([scripts/compile_scenes.py](scripts/compile_scenes.py)): tiles may legitimately sit at negative x/y or run past the visible screen, and the engine renders only the visible part - that is the design. The mismatch was *which* part: `engine/render.asm` shrinks the width to `40 - dst_x_byte` but always reads the source range from its start, and its flipped blit walks that range right-to-left, so a flipped tile overflowing the right edge had its source pointer off by `w_full - w_clipped` bytes (4 bytes in the reported case). The compiler now clips the right edge itself and, for `flip_x` elements, advances `src_x_byte` by the dropped amount, so the emitted range starts at the byte that must appear leftmost. `tests/tile_expectations.element_geometry` mirrors the same rule (the model is the editor's WYSIWYG contract).
- **Verified**: `make all` - **676 passed** (was 13 failed + 1 collection error) and `check_memory` SUCCESS. [tests/test_element_clipping.py](tests/test_element_clipping.py) now passes for every scene in the manifest, including a flipped element overflowing the right edge and elements with negative y.
- **Follow-up**: [tests/test_player_movement.py](tests/test_player_movement.py) `test_player_init_scene1_custom_color` still pinned scene indices 0/1 and asserted their player colours differ - after the manifest grew to five scenes (05-hell and 04-castle-hell both use `$98`) it failed with `assert 152 != 152`. It is now `test_player_init_uses_the_scene_player_color`: it picks the fixture scene plus the first *other* scene with a different player colour, stages it (DLI + player init) and derives the platform-count/pointer checks from that scene's index.
- **Follow-up 2**: [tests/test_dli_system.py](tests/test_dli_system.py) still pinned scene indices 0/1 and asserted their PMG platform pattern sets differ - with seven scenes in the manifest the first two share a layout, so `test_dli_init_scene1_patterns` and `test_pmg_patterns_are_applied_on_scene_change` failed. Both now use the new `scene_pair_with_different_patterns()` (first scene that compiles any pattern + the first other scene whose set differs) and stage those indices, so the checks stay meaningful whatever the scene order or count.
- **Not changed**: no engine/kernel change was needed; off-canvas tiles and clipping stay as designed.


## [2026-10-24] - Editor Default Scene Size = ANTIC D Playfield (Landscape "Fit Scene to View")

- **Reported**: "Fit Scene to View" showed the scene in portrait and **Scene Settings** read `160 × 192`, although the game renders the scene in ANTIC Mode D (`160 × 96`).
- **Cause**: the editor still defaulted to the old full-screen ANTIC E size - `DEFAULT_SCENE_HEIGHT = 192`, the `SceneCanvas` scene rect `160 × 192` and the first **New Scene** preset "Atari Standard (160 × 192)" - while the shipped scenes (and the compiler default, `scripts/compile_scenes.py`) are `160 × 96` (`main.asm` `GAME_VRAM_SIZE`/`GAME_VRAM_LINES`). Fitting a 160 × 192 canvas in a landscape viewport therefore produced a portrait result with 96 rows the game never displays.
- **Fix** ([atari-scene-editor](atari-scene-editor)): new `ANTIC_D_PLAYFIELD_WIDTH/HEIGHT` (160 × 96) constants drive `DEFAULT_SCENE_WIDTH/HEIGHT`, the canvas default rect and the New Scene dialog (the ANTIC D preset is now first, i.e. the default). `playfield_rows_overflow()` reports rows below the visible playfield: the **Scene Settings** group title now flags them (`— N px below the visible ANTIC D playfield (96 px)`) and raising the height above 96 px shows a warning (data is kept, the engine just will not draw it). The New Scene dialog and the resolution tooltip state the playfield size.
- **Fit Scene to View** now fits the **whole canvas** at the **largest integer zoom level** that still fits (it used `fitInView`, which left a fractional scale such as 4.37x and blurred the pixel art), then centres the canvas. A 160 × 96 scene in a landscape window gives a landscape view with the whole playfield in frame.
- **Tests** (+6, 675 total): default resolution/creation/canvas = ANTIC D playfield (and still landscape), the fit picks the largest fitting integer zoom with the canvas fully visible, the Settings title flags playfield overflow, the New Scene dialog default preset, plus a guard that the editor default, the compiler default (`scene_meta.get("height", …)`) and the engine playfield (`GAME_VRAM_LINES`) all agree and that every shipped scene is 160 × 96.
- **Docs**: [atari-scene-editor/README.md](atari-scene-editor/README.md) - default resolution, the JSON example, the `scene` metadata rule, and the canvas/zoom/`Fit Scene to View` behaviour in section 8.
- **Not verified visually**: no emulator/GUI screenshot check - the fit was verified through the Qt viewport transform in tests.


## [2026-10-24] - Secret Sprite Channel per Definition (Players 1..3 vs the 5th Player)

- **Feature**: a secret definition in `scenes/definitions.json` now chooses its rendering channel with `"channel": "player"` (one of Players 1..3, own `COLPM` colour, bitmap in `PMG_PLAYER1..3`) or `"missiles"` (default, the 5th player built from M0..M3, `COLPF3`, `PMG_MISSILES`). A missing field means `"missiles"`, so every existing catalogue, scene and build behaves exactly as before.
- **New row rule** (replaces "one secret per unique dependency per row"): every platform row and dependency stage provides **four** sprite channels (P1..P3 + the 5th player), so `enemies_in_row + secrets_of_stage_in_row <= 4`. Enemies claim Players 1..3 first, a `player` secret takes the next free Player channel and a `missiles` secret needs the single 5th-player channel (at most one per stage and row). Two secrets of the *same* dependency now fit one row when their channels differ - that is the point of the feature. `MAX_ENEMIES_PER_ROW = 3` is unchanged.
- **Compiler** ([scripts/sprite_roles.py](scripts/sprite_roles.py), [scripts/compile_scenes.py](scripts/compile_scenes.py)): `MAX_CHANNELS_PER_ROW = 4`, `secret_channel_of()` (validates the field), a new `SpriteRoleConflictError` when one sprite would need both packing formats, channel-aware sprite formats (a `player` secret is packed as a player bitmap, **0 extra bytes**), per-row/stage channel assignment after all objects are parsed, the budget error with the offending row/stage, `SceneSecretData.channel` (0..2 = P1..P3, 3 = 5P) and the new `scene_<scena>_secret_channel` SoA table + `scene_secret_channel_lo/hi` pointers. The DLI zone tables now take each channel's occupant (enemy first, else the initially active secret); the missile tables only carry channel-3 secrets.
- **Engine** ([engine/secrets_channel.asm](engine/secrets_channel.asm), new): `secrets_channel` state + `secrets_copy_channels` (scene table -> state), `secret_pmg_dst` (PMG page per channel), `secret_write_player` / `secret_clear_player` (HPOSP<ch>/COLPM<ch> and the zone 0 pair) - all offset-table driven, with `.if`/`.error` guards on the `dli_zone_*` layout so a table reshuffle fails the build instead of drawing into the wrong table. [engine/secrets.asm](engine/secrets.asm) dispatches to it and the blink loop now re-commits through `update_secret_hpos` (one shared code path instead of a second copy). [scenes/game.asm](scenes/game.asm): the collect gate also accepts `P1PL..P3PL` (P0 vs P1..P3), because a player-channel secret collides as a *player*.
- **Memory**: the scene DLI blocks (241 B/scene) moved from the `$5000` runtime block to the scene data segment `$B300` (they grow with the scene count, exactly like the SoA tables). `$5000-$5BFF` had **1 byte** of slack, so this was required for any engine growth; the runtime block now ends at `$5B0B` (244 B free) and the scene segment at `$B7FF` (1,422 B left for scenes). Headroom below `$C000`: 3,921 -> 3,644 bytes; `check_memory.py` + `generate_memory_map.py` names updated.
- **Editor** ([atari-scene-editor](atari-scene-editor)): `SecretDefinition.channel` (validated, written only when != `"missiles"`), a **Sprite channel (PMG)** combo in the Secrets tab of the catalogue dialog (`Ctrl+K`), and the new budget rule in `Scene.validate()`, `can_add_object_to_platform()`, the platform-move path and `ProjectCatalogues.check_scene_secret_dependency_conflict()`, all driven by the new `Scene.get_row_channel_usage()` (enemies -> P1..P3, then each stage's secrets by kind). `MAX_SECRETS_PER_STAGE` is now an alias of `MAX_CHANNELS_PER_ROW`.
- **Tests** (+20, 667 total): compiler channel assignment/budget/format checks and the emitted tables ([tests/test_compile_scenes.py](tests/test_compile_scenes.py)), role selection + the both-formats conflict ([tests/test_sprite_links.py](tests/test_sprite_links.py)), the py65 runtime paths - scene->state copy, HPOSP/COLPM writes, zone 0, `PMG_PLAYER<ch>` rendering, `$FF` clear and the P1PL collect gate ([tests/test_secret_channel_runtime.py](tests/test_secret_channel_runtime.py)), the editor budget/round-trip criteria ([tests/test_secret_row_constraints.py](tests/test_secret_row_constraints.py)) and the editor<->compiler constant sync ([tests/test_catalogues.py](tests/test_catalogues.py)). Tests that pinned the old message were updated, not deleted.
- **Not changed on purpose**: `MAX_SECRETS` stays 12 (no scene needs more), and two *identical* secret definitions in one row stay allowed - with different channels they are two valid secrets, which is what the new rule intends.
- **Not verified visually**: no emulator run - a `player`-channel secret in a real scene (colour/priority on hardware) is still pending.


## [2026-10-24] - Player/Enemy Physics Tests Follow the Scene JSON (Platform Moves No Longer Break Them)

- **Follow-up from the DLI entry below**: that change closed the hardcoded DLI platform expectations but listed two more files of the same class - [tests/test_player_movement.py](tests/test_player_movement.py) (platform geometry plus ~30 absolute player positions) and [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py) (`ENEMIES_X[0] == 96`). Moving platforms in the scene editor kept invalidating the physics suite.
- **New scene fixtures** ([tests/scene_expectations.py](tests/scene_expectations.py)): `scene_platforms()` / `scene_platform()` / `scene_platform_index()` (platforms in compiler order, addressable by id), `platform_supporting()` (what holds a sprite at a given x/y), `free_x_on_row()` (a fall-through column), `player_spawn_pmg_y()`, and jump-table accessors `jump_dy_total()` / `jump_apex_dy()` / `jump_dx_total()` so jump height and travel come from the ROM tables the engine actually reads.
- **Player tests rewritten** ([tests/test_player_movement.py](tests/test_player_movement.py)): module-level fixtures derive the spawn (`SPAWN0_X/Y`, `SPAWN0_PMG_Y`), the floor platform the hero spawns on, and every platform a scenario uses (upper row, screen-edge platforms, ceiling, top row, gap platform, jump from/to). Scene literals are gone: `PLAYER_X == 96` -> `SPAWN0_X`, `48 + 96` -> `PLAYER_HPOS_OFFSET + SPAWN0_X`, PMG scanlines 188/207/224 -> derived from the spawn plus `PMG_STATUS_LINE_TOP`, edge-fall thresholds -> `plat.x + plat.width - 5`, jump length/apex/travel -> `JUMP_*_LEN` / `JUMP_UP_DY` / `JUMP_SHORT_DX`. Scenarios that need a specific shape (ceiling two rows above, blocked jump, gap) either build it in RAM through a scratch platform slot or assert their premise with a descriptive message.
- **Enemy tests** ([tests/test_enemies_runtime.py](tests/test_enemies_runtime.py)): the non-collision fixture now derives its position from the enemy runtime tables (24 px away, same scanline) instead of `x=20, pmg_y=188`, and a stale comment ("stays 110") was corrected. The speed/strategy tests already used explicit RAM fixtures, so they stay unchanged.
- **Verified**: `pytest` - 647 passed. Non-vacuity probed by mutating the scene *in memory* (no file touched): spawn +10, `platform-004` x +40 and floor width -40 each make the corresponding test fail; shifting the gap platform is an invariance because the test derives both the start and the target from it.
- **Still literal (engine tuning, not scene data)**: jump step counts (`range(10)`, `range(19)`), death/emergence frame counts (10/60/80) and speed-table values - they only change when the engine tables are retuned.

## [2026-10-24] - DLI Platform Channel Test Follows the Scene JSON (Platform Move No Longer Breaks It)

- **Reported**: after moving platforms in Scene 01, `tests/test_compile_scenes.py::test_scene_dli_data_matches_json` failed with `assert 65 == (48 + 15)` - the pas-1 (y=24) block pinned the old layout as literals (`platform-013` x=15, `platform-011` x=63, `platform-010` x=96), and the pas-5 block did the same for the y=88 row.
- **Fixed by deriving the expectations** ([tests/test_compile_scenes.py](tests/test_compile_scenes.py)): the "no platform was overwritten" check is now an independent model of the documented compiler rule - sprite platforms sorted by x, split into `SUPPORTED_SPRITE_WIDTHS` segments on P1..P3, missile platforms on M0..M3 (32 px = four 8-px missiles, 8 px = one) - and compares the whole per-pas channel vector against `dli.hpos_p*` / `dli.hpos_m*`. The assertion message lists the offending platforms as `id@x,w`, so a real regression (dropped platform, wrong segment/channel, overwrite) is still caught, while moving or resizing a platform in the editor no longer invalidates the test. Same class as the 2026-10-23 PMG-pattern rewrite.
- **Stale comment corrected** ([tests/test_dli_system.py](tests/test_dli_system.py), staging test): it claimed pas 1 is `platform-010 at x=96 -> HPOS 144`; it now points at the data-driven test instead of restating coordinates.
- **Verified**: `pytest` - 647 passed. Spot check of the derived vectors: scene 01 pas 1 = P[65, 113, 144], pas 5 = P[96, 128, 160] M[55, 63, 71, 79]; scene 02 pas 0 = P[112, 159, 0] M[139, 188, 255, 255].
- **Still hardcoded (same class, follow-up)**: [tests/test_player_movement.py](tests/test_player_movement.py) (platform geometry such as `plat_x=32, plat_w=48` plus ~30 absolute player positions) and [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py) (`ENEMIES_X[0] == 96`).

## [2026-10-24] - Catalogue Colour Entry: One-Way Atari (GTIA) -> RGB Conversion

- **Added** ([atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py)): entering (or changing) an Atari colour in the Enemies/Secrets form now derives the matching RGB triplet with `atari_color_to_rgb()` from the GTIA palette - new handler `_on_atari_color_changed()`, wired to both `enemy_atari_spin` and `secret_atari_spin` (it also keeps the `Hex: $XX` label in sync, replacing the old lambda). The RGB spin boxes and the swatch follow the register value, and the *Enable RGB Color* box is ticked so the derived triplet is persisted with the entry.
- **One-way by design**: the reverse direction stays unimplemented - editing the RGB spin boxes (or picking a colour in the RGB dialog) never modifies `atari_color`, which remains the author's explicit hardware-palette choice. Loading an entry is guarded with `QSignalBlocker` in `_on_enemy_selected` / `_on_secret_selected`, so opening a catalogue does not silently rewrite the stored `rgb_color` of an entry whose two colours differ (e.g. Skull: `rgb_color` = (170,255,255), `atari_color` = 252).
- **Why**: the two fields are independent (the editor renders `rgb_color`, the game renders `atari_color`), so one catalogue entry could look cyan in the editor and gold on the Atari. Entering the hardware colour is now the single action that also fixes the editor preview; the small shared helper `_color_widgets()` removes the duplicated widget lookups in `_update_swatch_color` / `_on_pick_color`.
- **Tests** ([tests/test_catalogues.py](tests/test_catalogues.py), +5): enemy and secret entry derive the palette RGB and enable the RGB group; RGB edits leave the Atari value untouched; selecting an entry preserves its authored RGB; a saved entry round-trips the derived triplet through `scenes/definitions.json`.
- **Docs** ([atari-scene-editor/README.md](atari-scene-editor/README.md)): the `atari_color` field description now documents the one-way rule (entering Atari -> RGB; RGB never changes Atari; loading never overwrites RGB).
- **Verified**: `pytest tests/test_catalogues.py tests/test_gui_integration.py tests/test_platform_profiles.py` - 126 passed.

## [2026-10-23] - Game Over Screens (FAILURE / SUCCESS) with Two Display Lists and DLI Colours

- **Added**: two full Game Over screens replacing the blank stub. `gameover_init` picks the variant from the *existing* `game_result` value (GAME_FAILED -> FAILURE, GAME_SUCCESS -> SUCCESS, anything else -> FAILURE), so no new gameplay rule was invented; `player.asm` (last life lost) and `game.asm` (final scene cleared) already set it before switching to `STATE_OVER`.
- **Header** ([scenes/gameover.asm](scenes/gameover.asm)): "GAME OVER" (9 chars) / "VICTORY!" (8 chars) are rendered into `gameover_header_buf` by the *existing* `title_text_generate` (title screen 2bpp generator, three column bands) - offsets 11 and 12, 16 ANTIC D lines (2 scanlines each), every glyph row shown twice.
- **Text**: 18 ANTIC 2 lines from `texts/failure.txt` (7 lines) / `texts/success.txt` (18 lines) via the new converter [scripts/convert_gameover_texts.py](scripts/convert_gameover_texts.py) -> `gen/gameover_texts.inc` (compact: line count, then len + codes per line). The 6502 code centres every line with `(40 - len) / 2` while copying; blank lines keep their position and lines beyond the file stay blank. The converter uses the *same* character mapping as the scroll converter, rejects >18 lines / >40 columns / unknown glyphs / missing files with a precise message, and normalises typographic dashes and quotes to ASCII (documented).
- **Display lists**: two identical-structure lists (`dlist_gameover_failure` / `dlist_gameover_success`) - 3 x DL_BLANK8 (last one with DLI), 16 x (DL_MODE_D | DL_LMS) with per-line addresses, DL_BLANK8 | DL_DLI, DL_MODE_2 | DL_LMS + 17 x DL_MODE_2, DL_JVB to their own start. 39 instructions, 208 of the 240 PAL scanlines, exactly 2 DLI bits, no 1 KB boundary crossing.
- **DLI**: two chained self-resetting handlers reading `gameover_colors` (6 bytes: header COLPF0/1/2, text COLPF1/2, COLBK) - header -> text -> header. Both preserve X and Y, write only the colour registers plus VDSLST and take 53 cycles.
- **Memory**: new segments `GAMEOVER_CODE` ($5C00-$5F09, 778 B - the module fits one 1 KB page, which is what keeps the display lists from crossing a boundary) and `GAMEOVER_TEXT` ($BC00-$BE71, 626 B). The old $6710 stub segment is gone; the scene table window still has ~2.5 KB (minus the 626 B text reservation, now reported by `check_memory.py`). Headroom below `$C000`: 5,173 -> 3,921 bytes.
- **Tests** (642 total, +16): [tests/test_gameover_screen.py](tests/test_gameover_screen.py) covers the converter (0/1/18 lines, blank lines at start/middle/end, trailing newline, 19 lines, 41 columns, unknown character, missing file, independent reference conversion), both header buffers against an independent three-band reference, both text buffers against an independent centring reference (plus sentinels before `$3000` and at `$3410`), variant re-entry clearing, the exact display-list byte sequence/height/page rule, the DLI register writes with register preservation and cycle count, the full `gameover_init` contract and the fire-to-title exit.
- **Not verified visually**: no emulator (Altirra) run - colour/centring confirmation on real hardware or an emulator is still pending.
- **Note**: `texts/success.txt` exceeded the 40-column limit on two lines (42 and 41 characters); the leading "- " was removed from the 14 list lines so the file fits the screen area without touching the band/album names.

## [2026-10-23] - DLI PMG Pattern Tests Follow the Scene Data

- **Reported**: `tests/test_dli_system.py::test_dli_init_scene1_patterns` failed with `Player 2 pas 0 row 48 must be $FF, got $F0` after scene edits - the DLI tests pinned the PMG platform pattern bytes as literals (`Pas 0: $F0, $FF, $FF`), so any platform change invalidated them.
- **Fixed by deriving the expectations** (Rule 05): [tests/test_dli_system.py](tests/test_dli_system.py) gained `expected_scene_patterns(scene_index)` (the compiler's `dli_data.pmg_patterns`, i.e. exactly what the engine must load), the `assert_pmg_patterns()` / `assert_pmg_guard_lines()` helpers and `PAS_SCANLINE_STARTS`. `test_dli_init_execution`, `test_dli_init_scene1_patterns` and `test_pmg_patterns_are_applied_on_scene_change` now compare the PMG rows against that, keeping their original intent (scene 1 loads its own pattern set; staging swaps it back and forth).
- **Compiler-side test rewritten as an independent model** ([tests/test_compile_scenes.py](tests/test_compile_scenes.py), `test_pmg_patterns_match_platform_widths`): it walks every scene, computes each pas's three channel patterns from the sprite platforms (`SUPPORTED_SPRITE_WIDTHS` segments -> `WIDTH_TO_PMG_PATTERN`, channels assigned left to right like the compiler) and compares them with the compiled table - instead of comparing against scene 01's literal bytes.
- **Verified**: `make all` green - 626 tests passing, `check_memory.py` SUCCESS, 5,173 bytes of headroom below `$C000`.
- **Still hardcoded (known risk, same class)**: [tests/test_player_movement.py](tests/test_player_movement.py) (~30 absolute player positions such as `PLAYER_X == 96`, `PLAYER_Y == 68`, `== 152`), [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py) (`ENEMIES_X[0] == 96` in three places) and a few engine-internal `DLI_PAS_IDX == 11/14` checks. They pass today, but moving a spawn point, platform row or enemy start breaks them - converting them to data-driven expectations is the follow-up.

## [2026-10-23] - Secret Capacity Raised to 12 and Stage Unlock Fixed (Scene 02 Was Uncompletable)

- **Reported**: `make all` failed with `liczba sekretów (7) przekracza dopuszczalny limit MAX_SECRETS=6` for scene 02, and the limit looked artificial - only "one secret per unique dependency per row" should constrain a scene.
- **Capacity** ([engine/secrets.asm](engine/secrets.asm), [scripts/sprite_roles.py](scripts/sprite_roles.py)): `MAX_SECRETS` / `MAX_SECRETS_TOTAL` 6 -> 12. The constant only sizes the engine's SoA arrays (16 bytes per slot), so the design limit stays the per-row dependency rule; both copies now carry a comment pointing at each other and `tests/test_compile_scenes.py` asserts they are equal (a drift would let a scene compile into overflowing RAM).
- **Clearer failure** ([scripts/compile_scenes.py](scripts/compile_scenes.py)): the error now says it is the engine array capacity, that the design limit is the per-row rule, and which two constants to raise.
- **Real bug found while re-enabling the scene** ([scenes/game.asm](scenes/game.asm)): the stage unlock compared `secrets_dep_id` with the definition id of the **last collected** secret only, so a stage mixing definitions (scene 02 now has four def-1 roots plus one def-2 root) never unlocked its dependents - the scene could not be finished (a soft-lock). `secret_collect` now scans the collected secrets and unlocks every secret whose dependency definition has been collected at all; `secret_coll_def` became unused and was removed. Behaviour for the pure chain in scene 01 is unchanged.
- **Tests** (626 total, +2): [tests/scene_expectations.py](tests/scene_expectations.py) `SecretProgressionModel` mirrors the new rule and can describe the uncollected secrets; [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py) reports exactly which secrets the chain left behind instead of a bare assertion; [tests/test_compile_scenes.py](tests/test_compile_scenes.py) adds `test_secret_capacity_matches_engine_arrays` (engine symbol vs. compiler constant) and `test_every_scene_fits_the_secret_capacity`.
- **Docs**: [atari-scene-editor/README.md](atari-scene-editor/README.md) documents the stage unlock rule and the per-scene capacity.
- **Verification**: `make all` green - 626 tests passing, `check_memory.py` SUCCESS, 5,202 bytes of headroom below `$C000`. Both scenes' chains were replayed through the model: scene 01 finishes after 6 collections, scene 02 after 7.

## [2026-10-23] - Collected Special Secrets Shown as HUD Icons (Numeric CD Counter Removed)

- **Change**: the two-digit CD counter at the right end of the status line is gone. Each collected secret whose catalogue definition carries `"special": true` now adds one disc glyph (screen code 61 - the CD icon in `fonts/font.fnt`) to the right end of the HUD, filled from column 39 leftwards, so the first one collected ends up rightmost.
- **Engine** ([engine/status_line.asm](engine/status_line.asm)): `status_line_refresh_cds` / `status_line_add_cd` (divide-by-ten, `STATUS_DIGIT_BASE`, `STATUS_MAX_CDS`) were replaced by `status_line_refresh_specials` / `status_line_add_special`; both preserve X and Y. `status_line_init` and `status_line_update` refresh the icons, while `status_line_reset` (a new game) clears the counter - so icons collected earlier stay visible in every later scene. The zero-page counter was renamed `player_cds` -> `player_specials` ([zeropage.asm](zeropage.asm)).
- **Wiring** ([scenes/game.asm](scenes/game.asm)): `secret_collect` calls `status_line_add_special` only when `secrets_special,x` is set - the same flag that selects the special collect blip.
- **Data-driven layout** ([scripts/compile_scenes.py](scripts/compile_scenes.py)): `status_special_total(scenes)` counts the special secrets placed in all scenes and `status_name_max()` reserves exactly that many columns on the right, truncating the scene name before them; the compiler emits `SCENE_SPECIAL_TOTAL` and `STATUS_NAME_MAX` and fails with a clear error if the icon row would leave no room for the name. With the current data (2 CDs in scene 01) the row is 2 columns wide, so the HUD looks unchanged until an icon is collected.
- **Tests** (624 total, +2 net): [tests/test_status_line.py](tests/test_status_line.py) covers the blank icon row, the right-to-left fill, persistence across a scene change, the reset on a new game and the X/Y preservation contract; [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py) asserts the counter and the glyphs while walking a full secret chain; [tests/test_compile_scenes.py](tests/test_compile_scenes.py) checks the compiler/JSON agreement and that every compiled HUD line leaves the icon row blank; the `scene_special_secret_count()` / `special_secret_total()` helpers live in [tests/scene_expectations.py](tests/scene_expectations.py).
- **Docs**: [README.md](README.md) HUD section updated.
- **Verification**: 624 tests passing, `check_memory.py` SUCCESS, 5,338 bytes of headroom below `$C000`; the status line was rendered in py65 for 0/1/2 collected icons and after a scene change (`|♥♥♥ The Forest Whispers My Name       ●●|`).

## [2026-10-23] - Tests Follow the Scene Data Again (No Hardcoded Catalogue/Scene Values)

- **Reported**: after editing scenes and definitions, 4 tests failed - the suite had hardcoded values that the edits invalidated: enemy 1's colour (66 -> 74), secret 2's blink flag (true -> false), the new `"special": true` on the CD secret, and scene 02's platform count (14 -> 15).
- **Fixed by deriving the expectations from the data** (Rule 05) instead of patching the numbers:
  - [tests/test_compile_scenes.py](tests/test_compile_scenes.py): `test_load_catalogues` now walks `scenes/definitions.json` and compares every field the loader reads (name, blink, sprite_id, atari_color, dependency, special) for every enemy and secret; `test_parse_01_forest_scene` takes the enemy colour from the catalogue and checks blink/colour for *all* compiled secrets instead of one hardcoded definition id.
  - [tests/test_player_movement.py](tests/test_player_movement.py): the spawn point and the platform count come from the new `player_spawn()` / `scene_platform_count()` helpers in [tests/scene_expectations.py](tests/scene_expectations.py); the compiled platform table is asserted against the scene JSON instead of against `14`.
  - [tests/test_catalogues.py](tests/test_catalogues.py): `test_project_definitions_are_not_rewritten_by_the_new_flag` compares each secret's `special` flag with the file instead of asserting that no secret is flagged.
- **Verified**: `make all` green again - 622 tests passing, `check_memory.py` SUCCESS, 5,334 bytes of headroom below `$C000`.
- **Still hardcoded (known risk)**: [tests/test_player_movement.py](tests/test_player_movement.py) keeps ~30 absolute player positions (`PLAYER_X == 96`, `PLAYER_Y == 68`, `== 152`, ...) that encode "scene 0 spawn" or movement results. They pass today, but moving a spawn point or a platform row will break them; converting them to spawn-relative expectations is a follow-up.

## [2026-10-23] - Intro Screen Extended to 12 Lines

- **Change**: the intro screen shows 12 text lines instead of 10 (the intro text was already written for 12), so `texts/intro.txt` and the display list agree again - `make all` and `tests/test_intro_screen.py` were failing on the 10-line limit.
- **Generator** ([scripts/gen_intro_text.py](scripts/gen_intro_text.py)): the magic numbers are gone - `INTRO_TEXT_LINES = 12`, `INTRO_TEXT_COLS = 40`, `INTRO_TEXT_SIZE = 480`, used by the line-count check, the 40-column check, the buffer assertion and the log message.
- **Display list** ([main.asm](main.asm)): `dlist_intro` gained lines 11 and 12, keeping the existing rhythm (3 x `DL_BLANK8` top margin, 8 empty scanlines between lines, 3 x `DL_BLANK8` bottom margin). The block is now 232 of the 240 PAL scanlines, so the text stays vertically centred with 8 scanlines of slack. The VRAM segment comment documents `$2800-$29DF` (480 bytes).
- **Memory**: the font + intro text segment grows from $2400-$298F to $2400-$29DF, still well below the intro display list at $2A00 (the DLIST itself is unchanged at 30 bytes). Headroom below `$C000`: 5,436 -> 5,352 bytes.
- **Tests** ([tests/test_intro_screen.py](tests/test_intro_screen.py)): the generator test now derives the expected size from `INTRO_TEXT_SIZE`, asserts that the source text holds exactly `INTRO_TEXT_LINES` non-empty lines and that every source line appears in the generated binary (Rule 05); a new test walks `dlist_intro` in the built ROM and asserts 12 ANTIC Mode 2 instructions, a single LMS pointing at `intro_text`, `height <= 240` with at most 16 scanlines of slack and at least `INTRO_TEXT_LINES - 1` blank separators - so growing the text without growing the display list now fails in CI instead of on screen.
- **Docs**: [README.md](README.md) describes the intro as 12-line; [scenes/intro.asm](scenes/intro.asm) header comment updated.
- **Verification**: `make all` green again - 622 tests passing, `check_memory.py` SUCCESS, 5,352 bytes of headroom below `$C000`.

## [2026-10-23] - Status Line: Scene Name Fixed at Column 4

- **Change**: the bottom HUD (ANTIC Mode 2) no longer centres the scene name - it is always printed from column 4, right after the three life hearts and one spacer.
- **Two compiled variants, one per use** ([scripts/compile_scenes.py](scripts/compile_scenes.py)): `scene_<scene>_name_line` stays **centred** (it is the scene title card's LMS operand, `dlist_scene_title`), while the new `scene_<scene>_hud_line` is left-aligned at `STATUS_NAME_COL = 4` and truncated to `STATUS_NAME_MAX = 34` characters so a long name can never overwrite the CD counter at columns 38..39. Added the `text_to_screencodes_line_at()` helper and the `scene_hud_line_lo/hi` pointer pair next to `scene_name_line_lo/hi`.
- **Engine** ([engine/status_line.asm](engine/status_line.asm)): `status_line_init` now blits the HUD line (`scene_hud_line_*`) instead of the centred name line - the layout is still pre-formatted by the compiler, so no runtime shift or scan is needed. The header comment documents the column layout.
- **Why not one shared line**: `game_run` points the title card's LMS operand at the same `scene_name_line_*` table, so re-aligning that line would have moved the big centred scene title as well.
- **Memory**: scene SoA tables 622 -> 706 bytes (+84: two 40-byte lines and two pointer pairs), headroom below `$C000` 5,520 -> 5,436 bytes.
- **Tests** (621 total, +1): [tests/test_status_line.py](tests/test_status_line.py) derives both lines from the scene JSON (Rule 05), asserts that the name starts exactly at column 4 and that the title-card line is still centred; [tests/test_compile_scenes.py](tests/test_compile_scenes.py) covers the new helper (start column, truncation, blank tail) plus the new symbols in the generated ASM, in the full pipeline and in the built XEX.
- **Verification**: 620 passed, 1 pre-existing failure unrelated to this change - `tests/test_intro_screen.py::test_generate_intro_text_from_file` (and `make all`) fail because `texts/intro.txt` currently has 12 lines while the 10-line intro screen and its generator require exactly 10. `check_memory.py` SUCCESS.

## [2026-10-22] - Secret-Collect Sound (Normal vs "Special" Secrets, Silent on the Last One)

- **Added**: a short POKEY blip played when the hero collects a secret, with two variants and one deliberate exception.
- **Requirement 1 - special secrets sound different**: a secret whose catalogue definition carries `"special": true` plays a *different* blip. Normal: 2 notes (C5 -> F5), 6 frames (~0.12 s). Special: 3 notes an octave above (G5 -> C6 -> E6), 9 frames (~0.18 s) - different length *and* pitch, same pure-tone timbre.
- **Requirement 2 - no blip for the scene-finishing secret**: `secret_collect` ([scenes/game.asm](scenes/game.asm)) arms the blip in `secret_coll_sfx`, and the `@all_cleared` path - the one that starts the victory fanfare - clears it again, so the last secret of a scene only triggers the fanfare. Every other collection, including the one that unlocks the next stage, plays the blip.
- **New module** ([engine/sfx_secret.asm](engine/sfx_secret.asm), TILES_META segment `$2A30` next to `sfx_victory.asm`, because `$5000` has no headroom left): `sfx_secret_timer` / `sfx_secret_special` state, per-variant AUDF/AUDC tables, `sfx_play_secret_collect` (A = 0 normal / 1 special) and the per-frame `sfx_secret_tick`.
- **Channel 3 - the only POKEY channel free during gameplay**: footstep/jump/death/fanfare use Channel 1 and the free-fall wind uses Channel 2, so the blip cannot cut them. Unlike the fanfare it does *not* take the frame exclusively: `sfx_update` falls through to the remaining sounds, so walking and falling keep their channels while the blip plays. `sfx_play_death` and `sfx_stop_all` stop the blip and silence Channel 3 (death keeps the highest priority).
- **Data path**: the editor flag now reaches the ROM - `CatalogueItem.special` / `SceneSecretData.special` in [scripts/compile_scenes.py](scripts/compile_scenes.py), the emitted SoA table `scene_<scene>_secret_special` plus the `scene_secret_special_lo/hi` pointer pair, and the RAM copy `secrets_special` filled by `secrets_init` ([engine/secrets.asm](engine/secrets.asm)). `scenes/definitions.json` is untouched (no secret is flagged yet), so every current secret plays the normal blip until one is ticked in the editor.
- **Memory**: scene SoA tables 607 -> 622 bytes, `$2A30` block 1,295 bytes, headroom below `$C000` 5,757 -> 5,529 bytes.
- **Tests** (620 total, +5): [tests/test_sfx.py](tests/test_sfx.py) - both variants walk their own tables, differ in length and pitch, end by silencing Channel 3, keep the free-fall wind playing and are cancelled by death / `sfx_stop_all`; [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py) - a full chain walk asserts the ROM flag table mirrors the catalogue and that exactly the last secret leaves `sfx_secret_timer == 0` with the fanfare armed; [tests/test_compile_scenes.py](tests/test_compile_scenes.py) - the compiled flag matches the catalogue and the generated ASM carries the table for every scene.
- **Docs**: [atari-scene-editor/README.md](atari-scene-editor/README.md) (sections 6 and 8) and the checkbox tooltip now describe the audible effect instead of "implemented in a later stage".
- **Verification**: 620 tests passing, `check_memory.py` SUCCESS, all segments within limits. Audio confirmation on emulator/hardware pending.

## [2026-10-22] - "Special" Flag for Secrets in the Scene Editor

- **Added**: a per-secret `special` flag in the Atari Scene Editor, requested as preparation for a later stage - the in-game behaviour is deliberately not implemented yet, so the flag is data-only for now.
- **Model** ([atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py)): `SecretDefinition.special: bool = False`, validated as a strict boolean (any other type is rejected), serialized as `"special": true` **only when enabled** (an absent key means `false`, mirroring how the optional `dependency` is written), and accepted by `from_dict` for legacy files.
- **UI** ([atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py)): the **Secrets** tab of the Project Catalogues dialog (`Ctrl+K`) gained a **"Special (specjalny sekret)"** checkbox - unchecked by default, cleared by *+ New Entry*, restored when an entry is selected, and written on *Add/Update Entry*. The Enemies tab is untouched (no `enemy_special_check`), since the flag is secret-specific.
- **No compiler/ROM change**: `scripts/compile_scenes.py` ignores the key, and `scenes/definitions.json` stays byte-identical (no `special` keys added) until an entry is flagged in the editor - pinned by a test.
- **Toolchain fix found on the way** ([scripts/migrate_sprite_links.py](scripts/migrate_sprite_links.py)): `order_definition_keys()` rebuilds every catalogue entry from an explicit key list, so `migrate_sprite_links.py --apply` would have silently dropped the new flag; it now carries `"special": true` for secrets (only when enabled, mirroring `SecretDefinition.to_dict()`). `scripts/sprite_links.py` mutates entries in place and already preserved unknown keys.
- **Tests**: [tests/test_catalogues.py](tests/test_catalogues.py) - new `TestSecretSpecialFlag`: default off with the key omitted, round-trip when enabled, rejection of non-boolean values (model *and* `from_dict`), enemies without the field, persistence (the key appears only for the flagged entry), an asset-agnostic check that the project catalogue still round-trips unchanged, and two GUI tests (default unchecked; save -> re-select -> untick cycle verified against `definitions.json`). [tests/test_sprite_links.py](tests/test_sprite_links.py) - two regression tests that the migration and the resolver keep the flag and never invent it.
- **Docs**: [atari-scene-editor/README.md](atari-scene-editor/README.md) documents the flag in section 6 (catalogue format) and the checkbox in section 8 (Objects tab / catalogue dialog).
- **Verification**: full suite green (615 tests), `check_memory.py` SUCCESS.

## [2026-10-22] - Platform PMG Commits Moved to the Last Pre-Pas Scanline (Sprites Stand on Their Platform)

- **Goal**: let a sprite stand directly on its platform (no flickering feet) without the 3-scanline margin.
- **Cause of the flicker**: `engine/dli.asm` committed the platform's `SIZEM` / `SIZEP1..3` / `HPOSP1..3` on the DLI trigger line - three scanlines before the platform's first visible scanline - while the enemy/secret sprites share those player channels and stand *above* the platform. Their tail rows were therefore drawn with the platform's position/size (4x wide), which showed up as flickering lines at the feet.
- **Change ([engine/dli.asm](engine/dli.asm))**: the platform commits now happen in the *last* scanline of the pre-pas line, so they become active exactly on the platform's first visible scanline (`p_base`):
  - Faza A (on the DLI trigger line) = register save + pas index only;
  - two `WSYNC`s skip the trigger line and the first half of the pre-pas line;
  - Faza A2 (second half of the pre-pas line, 46 cycles + WSYNC = 50, inside the ~57-cycle Mode D DMA budget) commits `SIZEP1..3 = 3`, `SIZEM` and `HPOSP1..3`.
  The first attempt split this into two phases (widths in the first half, positions in the second); on real hardware that still left `SIZEP = 3` active on the sprite's last row, which showed up as a single 4x-wide line at the feet spanning the platform. Committing everything in the last scanline removes it.
- **`SPRITE_TAIL_MARGIN` = 1** ([scripts/compile_scenes.py](scripts/compile_scenes.py)): one scanline of clearance above the platform's first row, i.e. the sprite visually stands on the platform (scene 02 enemies: `pmg_y` 57/89 -> 59/91).
- **No channel separation needed**: because the platform's commits are late, an enemy may keep sharing a player channel with a platform on its row. (The alternative - assigning enemies only free channels - was implemented and dropped: it would have rejected crowded rows such as scene 01's row y=24, which carries three platform segments.)
- **Test updates**: `tests/test_dli_system.py::test_dli_faza_a_cycle_budget_and_faza_b_iter0` now measures Faza A, A2 and A3 separately against the DMA budget; `tests/test_scanline_pmg_invariants.py` allows the DLI transition window to hold rows of a sprite that actually stands on that platform (everything else must still be zero).
- **Verification**: 599 tests passing, `check_memory.py` SUCCESS, 5,750 bytes of headroom below `$C000`. Visual confirmation on emulator/hardware pending.

## [2026-10-22] - SPRITE_TAIL_MARGIN Back to 3 (The DLI Commits Platform PMG Values on the Guard Line)

- **Reported**: with `SPRITE_TAIL_MARGIN = 1` the enemies were visible again but showed flickering lines at their feet.
- **Cause**: `engine/dli.asm` commits the platform's HPOSP/SIZEP/colour profile on the guard line before each pas (two scanlines above the platform's pas base), and enemies share the player channels P1..P3 with the platforms. A sprite whose tail reaches that line is drawn there with the platform's values, which shows up as flickering rows at the feet (they change as the enemy patrols).
- **Change**: `SPRITE_TAIL_MARGIN` is back to 3 ([scripts/compile_scenes.py](scripts/compile_scenes.py)) - sprites end three scanlines above the platform pas base again (scene 02 enemies: `pmg_y` 59/91 -> 57/89).
- **Guard against regression** ([tests/test_scanline_pmg_invariants.py](tests/test_scanline_pmg_invariants.py)): the strict PMG invariant (the three transition scanlines and the guard lines must be 0x00) is restored, and it now asserts `SPRITE_TAIL_MARGIN >= 3` with an explanation, so lowering the margin fails the suite instead of only showing up on screen.
- **Verification**: 599 tests passing, `check_memory.py` SUCCESS, 5,757 bytes of headroom below `$C000`.

## [2026-10-22] - Revert Zone Slot Change (Enemies/Secrets Invisible on Scene 1)

- **Reported**: after the enemy-placement change, enemies and secrets were invisible on scene 1 - only flickering black lines appeared near the platform floors.
- **Cause**: the "zone table slot off-by-one" change from the previous entry was wrong. `engine/dli.asm` applies zone slot `s` on the guard line of pas `s`, i.e. one platform row *before* the row whose sprites stand on it - and a sprite stands *above* its platform. The original `slot = zone - 1` (in the compiler's DLI block and in both runtimes) deliberately sets HPOS/colour about 13 scanlines before the sprite's first row. Aligning the slots with the platform row moved every value one zone too late, so sprites were drawn with the previous zone's values (HPOS 0 + colour $00 = black): invisible sprites plus black rows over the platforms.
- **Revert**: `get_zone_idx` / `target_zone` / the `z0_*` grouping restored in [scripts/compile_scenes.py](scripts/compile_scenes.py); `slot = zone - 1` and the zone-0 branches restored in [engine/enemies.asm](engine/enemies.asm) and [engine/secrets.asm](engine/secrets.asm); the `dli_*_slots` helpers in [tests/scene_expectations.py](tests/scene_expectations.py) restored.
- **Kept**: the real fix from that entry - `enemies_init` remembers the requested scene (`sta active_scene_id`) instead of indexing scene 0's tables after the clear loop clobbered A.
- **Regression test** ([tests/test_enemies_runtime.py](tests/test_enemies_runtime.py)): `test_enemy_zone_slot_matches_its_platform_row` now encodes the *design* - slot `pas - 1` (with the pre-frame `z0_*` values for the first platform row), the runtime zone/x taken from the requested scene's tables, and the HPOS present in the slot the DLI applies in time.
- **Verified with a py65 probe**: for scene 0 the DLI applies HPOSP1=168/COLPM1=$42 at pas 0 (enemy 1 sprite rows 59-78) and HPOSP1=53/HPOSP2=126/COLPM=$84 at pas 2 (sprites at 123-142) - about 13 scanlines of lead.
- **Verification**: 599 tests passing, `check_memory.py` SUCCESS.

## [2026-10-22] - SPRITE_TAIL_MARGIN Constant (Sprite-to-Platform Gap)

- **Change**: the vertical gap between a standing sprite (enemy/secret) and its platform's first visible scanline is now a single named constant, `SPRITE_TAIL_MARGIN = 1` ([scripts/compile_scenes.py](scripts/compile_scenes.py)), down from a hardcoded 3 in two places. `pmg_y = 32 + platform_y * 2 - sprite_height - SPRITE_TAIL_MARGIN`.
- **Effect**: enemies and secrets now end 1 scanline above the platform pas base instead of 3 (scene 02 enemies: `pmg_y` 57/89 -> 59/91).
- **Test model** ([tests/scene_expectations.py](tests/scene_expectations.py)): imports `SPRITE_TAIL_MARGIN` from the compiler instead of duplicating the value.
- **Test updates**:
  - `tests/test_secrets_runtime.py` asserts the exact margin (`== SPRITE_TAIL_MARGIN`) instead of a hardcoded `>= 3`.
  - `tests/test_scanline_pmg_invariants.py`: the DLI pre-pas window (`p_base - 3 .. p_base - 1`) may now hold rows of sprites that actually stand on that platform (`sprite_scanlines()` collects them from the runtime state); the top guard line (`p_base - 24`) must still be empty, so stray PMG data is still caught.
- **Verification**: 599 tests passing, `check_memory.py` SUCCESS, 5,907 bytes of headroom below `$C000`.

## [2026-10-22] - Enemy Placement Fixed: Scene Selection + Zone Table Slot Off-By-One

- **Reported**: in scene 02 the enemies appeared at positions that did not match the Scene Editor JSON, and some did not stand on any platform.
- **Root cause 1 - `enemies_init` always loaded scene 0** ([engine/enemies.asm](engine/enemies.asm)): the "clear previous enemies" loop clobbers A (`lda enemies_active,x`, `lda #0`), and the code then used `tax` to index the SoA tables. Every scene therefore initialised scene 0's enemies (count, definition ids, x, pmg_y, zone), so on scene 02 the player saw scene 01's enemies - with scene 01's zone rows - which is exactly "wrong positions, not on platforms".
  - Fix: remember the requested scene first (`sta active_scene_id`) and index with `ldx active_scene_id`.
- **Root cause 2 - zone table slot off by one**: `engine/dli.asm` reads the enemy/secret zone tables with the pas index (0..5, `lda dli_zone_hpos_p1,y`), the compiler grouped objects by `(platform_y - 8) // 16` (0-based) but wrote them into `zone_hpos_p*[key - 1]`, and both runtimes (`update_enemy_hpos`, `update_secret_hpos`, `clear_secret_hpos`, the secret blink pulse) also wrote `slot = zone - 1`. Everything landed one platform row too high, and the old "zone 0" special cases wrote the pre-frame values instead.
  - Fix ([scripts/compile_scenes.py](scripts/compile_scenes.py)): `object_zone()` derives the pas index from the object's platform and the DLI block is filled slot by slot; the `z0_*` initial values are now neutral (nothing can stand above the first platform row).
  - Fix ([engine/enemies.asm](engine/enemies.asm), [engine/secrets.asm](engine/secrets.asm)): the zone field is used directly as the table index (with a `>= 6` guard) and the zone-0 special cases are gone.
- **Test model** ([tests/scene_expectations.py](tests/scene_expectations.py)): `dli_enemy_hpos_slots`, `dli_secret_hpos_slots` and `dli_secret_color_slots` now take the pas index directly instead of mirroring the old `zone - 1`.
- **New regression test** ([tests/test_enemies_runtime.py](tests/test_enemies_runtime.py)): `test_enemy_zone_slot_matches_its_platform_row` derives everything from the scene JSONs - compiled slot/channel/HPOS, the enemy x staying inside its platform bounds, the runtime `ENEMIES_ZONE` field and the staged DLI HPOS slots for every game scene (it fails on both bugs above).
- **Verification**: 599 tests passing, `check_memory.py` SUCCESS, 5,907 bytes of headroom below `$C000`.

## [2026-10-22] - Scene Data Relocation Above the Tilesets + Dead Table Cleanup (Room for 7+ Scenes)

- **Motivation**: the scene data shared the $5000 block with the DLI data and the scene runtime engine (secrets/enemies/SFX). The block had 4 bytes *less* than it needed and overlapped the title display list at $6000, and only 2 scenes fitted. Seven scenes are planned.
- **Measured cost per scene**: SoA tables 579 B, pointer tables 120 B, DLI block 241 B; scene runtime engine is a fixed 2,435 B.
- **Segment split ([main.asm](main.asm))**:
  - `SCENES_DATA = $5000` now holds only the per-scene DLI blocks plus the runtime engine (secrets/enemies/SFX), keeping its 4 KB budget ($6000 is the title DL).
  - `SCENE_TABLES = $B300` is new: it holds `gen/scenes_data.asm` (SoA tables + pointer tables) in the RAM freed by the smaller tilesets (they end at $B21F, so 224 B of tile headroom is kept). It sits after the tileset `org` so the XEX segment order stays ascending.
- **Dead table cleanup ([scripts/compile_scenes.py](scripts/compile_scenes.py))** - every table below was verified to have zero readers across `engine/*.asm`, `scenes/*.asm` and `main.asm`:
  - Removed `scene_*_name` (raw name string; the title card uses `scene_*_name_line`), `scene_*_plat_type`, `scene_*_plat_h`, `scene_*_plat_color_sl1..8` (the DLI reads the row profiles from `gen/scenes_dli_data.asm`) and all ten `scene_*_obj_*` mirrors (the `enemy_*`/`secret_*` tables carry what the engine reads), together with their pointer-table pairs.
  - Result: the tables block dropped from 1,159 B to **607 B for two scenes** (~304 B/scene, was ~700 B/scene).
- **Memory validation ([scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - The overlap rule now compares segments in *address* order instead of XEX order (the tables segment is emitted above the tilesets).
  - `check_memory.py` reports the new segment and prints the remaining room for additional scenes.
- **Budget after the change**: tables block 607 B used / 2,721 B free (~8 more scenes), $5000 block 2,917 B used / 1,179 B free (~4 more scenes, i.e. 6 total today; a 7th needs 26 B, which the DLI pointer tables would free if moved into the tables block).
- **Test updates (asset-agnostic)**: `tests/test_compile_scenes.py` (symbol list + `name_line` assertions), `tests/test_platform_profiles.py::test_export_eight_scanline_values_in_order` now checks the row colours in the *DLI* block (the real runtime contract) instead of the removed SoA mirror.
- **Verification**: 598 tests passing, `check_memory.py` SUCCESS with 5,760 bytes of headroom below `$C000`.

## [2026-10-22] - Element Clipping (Negative Positions) + Scene Data Segment Overflow Fix

- **Bug reported**: the upper tileset of `scenes/02-forest-castle.json` (castles, `element-003`/`element-004` at `y = -2` / `-1`) was invisible in game.
- **Root cause**: `engine/render.asm` skips - rather than clips - an element whose destination byte column is >= 40 or destination line >= 96. A negative `y` is stored as `$FE`/`$FF`, so those elements were silently dropped. Elements bleeding off the top/left edge are legitimate background authoring, so they must be clipped.
- **Fix ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Elements are now clipped in the compiler, so the renderer stays untouched (no DLI cycle-budget risk): a negative `y` advances `src_y`, shrinks `h_lines` and clamps `dst_y` to 0; a negative `x` drops whole byte-aligned columns (4 px each), shrinks `w_bytes` and clamps `dst_x_byte` to 0.
  - A flipped element is drawn from the high end of its source range, so its left clip shrinks the range instead of advancing `src_x_byte`.
  - An element entirely off the playfield compiles to a zero extent, which is exactly what the renderer's `beq @do_skip` tests.
- **Reference model ([tests/tile_expectations.py](tests/tile_expectations.py))**:
  - Added `element_geometry()` implementing the same clipping; `element_dst_rect()`, `element_is_rendered()` and `element_reference_bytes()` now use it (the latter also slices each row to the clipped byte count, mirroring the renderer's right-edge clip).
- **Scene data segment overflow (build breaker, found while verifying)**:
  - `SCENES_DATA` ($5000) had grown to $6003 and overlapped `TITLE_DLIST` at $6000, so the title display list clobbered the tail of `engine/sfx.asm` - `sfx_update` ($5EF6) ran into `$0000` and `test_sfx.py` plus `test_scene_title_card_frame_progression` timed out.
  - Removed the unused `scene_*_elem_src_x_px`, `scene_*_elem_w_px` and `scene_*_elem_dst_x_px` mirrors (never read by any engine module - verified by grep), freeing 24 bytes and restoring `check_memory.py` to SUCCESS ($5000 segment now ends well before $6000).
  - Also cleared a stale `sprite_id: 8` on the enemy object of `02-forest-castle.json` that made `compile_sprites.py` reject the build (sprite 8 = Gold Key is a secret, the project forbids sharing one sprite between enemy and secret roles).
- **Asset-agnostic test refactors**:
  - `tests/test_compile_scenes.py::test_parse_02_forest_castle_scene` no longer hardcodes scene 2's name/element/platform/object counts; it derives them from the scene JSON.
- **New tests ([tests/test_element_clipping.py](tests/test_element_clipping.py))**:
  - Compiler clipping (top clip, left clip, flipped left clip, fully off-screen -> zero extent), compiled geometry vs the reference model for every game scene, "no element is silently dropped", and an end-to-end py65 test that renders each scene and compares the whole 40x96 playfield byte for byte (which is what proves the castles now reach VRAM).
- **Verification**: 598 tests passing, `check_memory.py` SUCCESS with 5,208 bytes of headroom below `$C000`.

## [2026-10-22] - Editable Per-Scene Background Palettes (Upper / Lower Zone COLPF0..2)

- **Requirement**: A scene background (tile elements) already had two colour sets - one for the upper screen zone and one for the lower one, swapped by the DLI - but those colours were derived from the tilesets in the compiler and could not be edited per scene.
- **Model ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py))**:
  - New `BackgroundPalette` dataclass (`upper` / `lower`, three Atari colour codes each) with `validate()`, `set_color()`, `get_colors()`, `clone()`, `to_dict()` and `from_dict()` (accepts ints and `$C4` / `0xC4` / `C4` hex strings, masks bit 0 because GTIA ignores it).
  - `BG_PALETTE_ZONES`, `BG_PALETTE_COLORS_PER_ZONE` and `DEFAULT_BACKGROUND_PALETTE_COLORS` (the compiler's fallback) plus the shared `parse_atari_color_value()` helper.
  - `Scene.background_palette: Optional[BackgroundPalette] = None` (None keeps the legacy "derive from tilesets" behaviour), `Scene.effective_background_palette()` / `get_background_colors(zone)`, and palette validation inside `Scene.validate()`.
- **Serialization ([atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py))**:
  - New optional root key `background_palette` (also accepted nested inside `scene`), written only when a palette is stored, so scenes without one keep the previous format byte for byte.
- **Undo/Redo ([atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py))**:
  - New `SetBackgroundPaletteCommand` (set and clear, with `undo()` restoring the previous palette or `None`).
- **Editor UI ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - New right-panel tab **"Background Colors"** with two groups (Upper zone lines 0-43, Lower zone lines 44-95) and, per colour, an Atari code spinbox (0-254, step 2, odd input snapped to even), a `$XX` label and a swatch button that opens `AtariColorPickerDialog` (16 hues x 8 luminances). Status line reports whether the palette is stored or still derived, and *Clear* drops it.
  - All edits go through the undo stack and refresh the panel from the model, so `Ctrl+Z` / `Ctrl+Y` and scene load/new stay consistent.
- **Compiler ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - `parse_scene_background_palette()` reads and strictly validates the new key (exactly 3 colours per zone, in range, even) and `compile_scene_dli_data()` now prefers the explicit scene palette over `TILESET_PALETTES`, which stays the fallback (with `DEFAULT_BACKGROUND_PALETTE` as the last resort).
- **Scenes**: `scenes/01-forest.json` and `scenes/02-forest-castle.json` now store the palettes they were already using ($C4/$C8/$DC for both forest zones; $94/$D6/$EA upper + $C4/$C8/$DC lower for the castle scene). `gen/scenes_dli_data.asm` is byte-identical to before the change, proving the explicit values reproduce the previous on-screen colours exactly.
- **Automated Verification ([tests/test_scene_background_palette.py](tests/test_scene_background_palette.py))**:
  - 39 new tests: model validation and hex parsing, serializer round-trip / absent key / corrupted palette, command undo-redo, compiler parsing and the JSON -> DLI table mapping (`[upper, upper, lower, lower, lower, upper]` per pas, zone 0 = upper), tileset fallback, an asset-agnostic check that every game scene stores the palette its DLI uses, and GUI flows (tab defaults, spinbox -> command, odd-value snapping, palette picker incl. cancel, clear button, save/reopen).
  - Full suite: 590 tests passing, `check_memory.py` SUCCESS with 5,253 bytes of headroom below `$C000`.
- **Asset-agnostic DLI tests ([tests/test_dli_system.py](tests/test_dli_system.py), [tests/scene_expectations.py](tests/scene_expectations.py))**:
  - `test_dli_vblank_update_and_zone0` and `test_dli_handler_full_execution_and_palette_transition` hardcoded the staged scene's colours (`$94/$D6/$EA` upper, `$C4/$C8/$DC` lower), so editing the palette in the editor broke them (rule 05 violation).
  - Added `BG_ZONE_ORDER`, `scene_engine_index()` and `scene_background_palette(scene_index)` to `tests/scene_expectations.py`; the DLI tests now read the expected upper/lower triples from the scene JSON selected by `DLI_TEST_SCENE_INDEX`, so any palette edit in the editor keeps the suite green.

## [2026-10-22] - Snap Scene Editor Crops to the ANTIC Mode E Byte Grid (x and width)

- **Canonical Rule ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py))**:
  - Added `SOURCE_X_ALIGN = 4`, `align_source_x()` (rounds down) and `align_crop_width()` (rounds **up**, never below one byte) plus `SceneElement.normalize_crop()`: ANTIC Mode E packs 4 pixels per byte and the game renderer reads tileset bitmaps in whole bytes (`src_x_byte = src_x // 4`, `w_bytes = (w + 3) // 4`), so an off-grid crop is drawn shifted (`x = 79` renders from pixel 76) or wider (a 77 px crop is drawn 80 px wide) than the editor previews. Rounding the width up never drops a selected pixel.
- **Crop Editor ([atari-scene-editor/src/scene_editor/crop_editor.py](atari-scene-editor/src/scene_editor/crop_editor.py))**:
  - `CropSelectionItem._clamp_rect` and `to_rect` align both values (x down, width up) so mouse drags, handle resizes and the rect emitted by "Add to Scene" are always on the grid; image-bounds clamping still wins over the grid.
  - `CropEditorWidget._on_spinbox_changed` snaps the `X:` and `W:` values and writes them back into the fields; both spinboxes step by 4 and carry a tooltip documenting the rule (helpers imported from the model).
  - `load_image` starts from a byte-aligned 16x16 selection (or the image size, rounded down) instead of a raw `min(16, width)`.
- **Load/Save Normalization ([atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py))**:
  - `from_dict` realigns every element crop and logs a warning listing the affected element ids, so opening an older scene reports the fix instead of silently shifting it.
  - `to_dict` normalizes again before writing, guaranteeing saved scenes stay on the grid.
  - Applied to the existing scenes: `01-forest.json` (x 79 -> 76, w 77 -> 80 / 81 -> 84) and `02-forest-castle.json` (x 77 -> 76, w 77 -> 80 / 83 -> 84). Verified visually neutral: the compiled `w_byte`/`src_x_byte` tables in `gen/scenes_data.asm` are byte-identical, only the unused `scene_*_elem_w_px` mirrors changed.
- **Documentation ([atari-scene-editor/README.md](atari-scene-editor/README.md))**:
  - Section 8 documents the byte grid for x (down) and width (up), the image-bounds precedence, and the automatic realignment on load/save.
- **Automated Verification ([tests/test_gui_integration.py](tests/test_gui_integration.py), [tests/test_json_serializer.py](tests/test_json_serializer.py))**:
  - Added `test_crop_snaps_to_byte_grid` (helper boundaries 0/1/4/5/77/81 and 0/3/4/79/-5, both spinbox steps, snapping with write-back, snapped mouse selections) and `test_off_grid_crop_is_realigned_on_load_and_save` (79 -> 76, 81 -> 84 on load, aligned values written back, other fields untouched).
  - Full suite: 551 tests passing, `check_memory.py` SUCCESS with 5,253 bytes of headroom below `$C000`.


## [2026-10-22] - Make Tile/Background Tests Asset-Agnostic (Rule 05 Refactor)

- **Shared Test Helpers ([tests/tile_expectations.py](tests/tile_expectations.py))** (new module):
  - `tileset_files` / `expected_tileset_metrics` derive every tileset's `w_px`, `w_bytes = (w+3)//4`, `h_lines` and packed size straight from `tiles/*.png`, in the converter's emission order.
  - `element_dst_rect`, `element_is_rendered`, `element_reference_bytes` and `topmost_visible_element` mirror the exact compiler/renderer contract: `src_x_byte = src_x // 4` (byte-aligned source reads), `dst_x_byte = max(0, dst_x) // 4`, elements with `dst_y >= 96` are skipped (not clipped), widths/heights are clipped to the playfield, and `flip_x` reverses the byte order of a scanline while swapping pixels through the ROM `FLIP_BYTE_2BPP` table.
- **Tile Conversion Tests ([tests/test_convert_tiles.py](tests/test_convert_tiles.py))**:
  - `test_convert_tiles_integration` asserts each `gen/tiles_*.bin` size against the derived PNG dimensions instead of hardcoded 2992/6480/4161/2604.
  - `test_compiled_xex_tiles_layout` derives the total payload size and end address from the PNGs instead of hardcoding 16237 / `$BF6C`.
  - `test_py65_tiles_metadata_and_tables` verifies `tileset_w_bytes`, `tileset_h_lines`, the cumulative data pointers and the row-offset tables (`line * stride`) for every tileset dynamically.
- **Background Render Tests ([tests/test_render_scene.py](tests/test_render_scene.py))**:
  - Both scene tests derive the expected palette from the scene's `scene_primary_tileset` entry plus the ROM `tileset_colpf0/1/2` and `tileset_colbk` tables instead of hardcoding the castle/forest colours.
  - Replaced the hardcoded element crop (`line2[9:30]`) and the `>1000` non-zero-byte thresholds with a byte-exact comparison of the topmost fully visible element (source bitmap -> pack -> compare against VRAM).
- **Verification**:
  - Red/green validated by mirroring `tiles/castles.png`, `tiles/hell.png` and `tiles/trees.png` (every packed byte changes): the full 549-test suite passes unchanged; the artwork was then restored byte-identically (SHA-256 verified) and `make all` passes with 5,253 bytes of headroom below `$C000`.


## [2026-10-22] - Rebalance Memory: Relocate Intro Screen Handler Out of the Tight $2000 Block

- **Motivation**: after the victory-hold phase and the PMG-latch fix, the `$2000` CODE block ended at `$23EA`, i.e. only **21 bytes** before the intro font at `$2400` - no room left for further gameplay logic.
- **Relocation ([main.asm](main.asm))**:
  - Added `INTRO_CODE_ADDR = $69C0` and moved `icl 'scenes/intro.asm'` out of the `$2000` block into the free PMG headroom between the render lookup tables (`$69BF`) and the active PMG buffer (`$6B00`), an area single-line PMG DMA (`PBASE=$68`, active `$6B00-$6FFF`) never touches.
  - `$2000` CODE block: `$2000-$23EA` -> `$2000-$2340` (833 bytes); headroom before the font **21 -> 191 bytes**.
  - Render tables + intro segment now spans `$6800-$6A69` (618 bytes) with 150 bytes free before `$6B00`.
- **Tooling ([scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Segment labels/descriptions updated for `$6800` (render tables + intro handler) plus a dedicated `$69C0` entry for the relocated handler.
- **Verification**: full suite 549 tests passing (the intro screen/music harnesses resolve everything through labels, so the relocation is transparent), `check_memory.py` SUCCESS, total user RAM unchanged (39,123 bytes, 1,837 bytes headroom below `$C000`).
- **Remaining tight spots for future growth**: `$5000` scene data (54 B free), `$6100` DLI engine (13 B), `$6B00` PMG+audio (38 B), `$7A00` render+sprites (386 B), `$2A30` metadata/status/SFX (332 B).


## [2026-10-22] - Fix Full-Height Garbage Bar Behind the Scene Title Card (Stale PMG Latch)

- **Root Cause ([scenes/game.asm](scenes/game.asm))**:
  - The scene title card phases set `SDMCTL = $22`, which turns PMG DMA off, but `GRACTL` was never cleared when entering the card. GTIA therefore kept latching and re-dispatching the last hero scanline (`GRAFP0` at `HPOSP0`), painting a full-height vertical bar of garbage behind the scene name.
  - `dlist_scene_title` contains no DLI bits, so nothing re-staged the sprite registers while the card was displayed.
- **Fix ([scenes/game.asm](scenes/game.asm))**:
  - `game_init` step 9 disables PMG latching (`GRACTL = 0`) and clears `HPOSP0..3` / `HPOSM0..3` with a compact loop (`sta HPOSP0,x`, X = 7..0), so the title card shows only the scene name.
  - Gameplay restores the state: `@do_playing` re-enables `GRACTL = $03`, `dli_vblank_update` restores `HPOSP0`/`SIZEP0`, and the DLI Faza A/C re-stages the platform and enemy positions.
- **Automated Verification ([tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py))**:
  - Added `test_scene_title_card_disables_pmg_latching`: after `game_init` the latch must be off and all player/missile positions cleared, and `dli_vblank_update` must bring the hero position back.
  - `test_scene_title_card_frame_progression` now also asserts `GRACTL == $03` once gameplay resumes.
  - Full suite: 549 tests passing, `check_memory.py` SUCCESS with 1,837 bytes of headroom below `$C000`.


## [2026-10-22] - Add Level-Complete Victory Fanfare (Rising Arpeggio, Played Before the Scene Change)

- **Victory Fanfare Module ([engine/sfx_victory.asm](engine/sfx_victory.asm))** (new file):
  - Rising C major arpeggio `C4 -> E4 -> G4 -> C5` (AUDF `$79, $60, $51, $3C`) on POKEY Channel 1: 4 notes x 16 frames = 64 frames (~1.28 s at 50 Hz PAL) with a per-note crescendo (`AUDC1 = $A4..$A7`, pure tone `$A0`).
  - `sfx_play_victory` arms the fanfare and silences walk/jump/free-fall sounds; `sfx_victory_tick` is the per-frame driver and returns Z=1/A=0 while inactive, so `sfx_update` can continue with the remaining channels.
- **SFX Engine Hook ([engine/sfx.asm](engine/sfx.asm))**:
  - `sfx_update` calls `sfx_victory_tick` right after the death branch (priority: death > victory > fall/jump/walk).
  - `sfx_stop_all` and `sfx_play_death` clear `sfx_victory_timer`.
- **Victory Hold Phase ([scenes/game.asm](scenes/game.asm))**:
  - New `GAME_PHASE_VICTORY = 4` plus `scene_victory_timer`: `secret_collect`'s `@all_cleared` now starts the fanfare and enters the hold instead of switching scenes immediately, so the fanfare is played **in the finished scene** and the transition happens only after it ends.
  - New `game_victory_update` counts the fanfare down and calls `game_next_scene` exactly `SFX_VICTORY_DURATION` frames later (the final scene now also gets the fanfare, right before `GAME_SUCCESS`).
  - `game_run` treats `GAME_PHASE_VICTORY` like gameplay for the DLI VBLANK commit and secret animation (the finished playfield stays on screen), and advances `sfx_update` in every phase so the fanfare keeps playing.
  - `@do_playing` stops the frame right after `secrets_check_player_collision` when the phase has switched, so a same-frame enemy contact can no longer kill the hero during the fanfare (the hero and enemies are frozen for the hold).
- **Memory Layout ([main.asm](main.asm), [Makefile](Makefile), [manifest.yaml](manifest.yaml))**:
  - The fanfare module lives in the `TILES_META` segment ($2A30-$2EB3, 332 bytes free before $3000) because the `SCENES_DATA` block ($5000-$5FC9, 54 bytes free) has no headroom left; `engine/sfx.asm` stays in `$5000` and reaches the fanfare through `sfx_victory_tick`.
  - Registered `engine/sfx_victory.asm` in `ASM_SRCS` and in the resource manifest; updated the segment descriptions in [scripts/check_memory.py](scripts/check_memory.py) and [scripts/generate_memory_map.py](scripts/generate_memory_map.py).
- **Automated Verification ([tests/test_sfx.py](tests/test_sfx.py), [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), [tests/scene_expectations.py](tests/scene_expectations.py))**:
  - Added `test_sfx_victory_fanfare_sequence_and_priority`: the note table must be ordered so the pitch rises, the fanfare clears walk/jump/fall, consumes the frame while active (no free-fall wind), walks all four notes with a pure tone, silences Channel 1 at the end, and is cancelled by both death and `sfx_stop_all`.
  - Added `complete_victory_hold` helper: asserts that collecting the last secret enters the hold with the fanfare armed, that the scene does **not** change before the fanfare ends, and that the transition/`GAME_SUCCESS` happens exactly `SFX_VICTORY_DURATION` frames later.
  - Full suite: 548 tests passing, `check_memory.py` SUCCESS with 1,850 bytes of headroom below `$C000`.


## [2026-10-22] - Make Scene Runtime Tests Asset-Agnostic (Rule 05 Refactor)

- **Shared Test Helpers ([tests/scene_expectations.py](tests/scene_expectations.py))** (new module):
  - `scene_files`, `load_scene`, `scene_objects(kind)` derive the engine's object order plus resolved `sprite_id`/`atari_color`/`blink`/`dependency`, platform row and DLI zone straight from `scenes/*.json` + `scenes/definitions.json`; speed/strategy codes come from the compiler's own maps (`OBJ_SPEED_MAP`, `OBJ_STRATEGY_MAP`).
  - Geometry helpers mirror the compiler: `expected_pmg_y(platform_y, height) = max(0, 32 + y*2 - h - 3)`, `zone_index(y)` and `sprite_height(mem, labels, sprite_id)` from the compiled ROM table, plus runtime accessors (`secret_pmg_rows`, `secret_frame_bytes`, `enemy_pmg_rows`, `enemy_frame_bytes`, `dli_*_hpos_slots`, `dli_secret_color_slots`).
  - `SecretProgressionModel` mirrors `secret_collect` ([scenes/game.asm](scenes/game.asm)): per-step collection, dependency-based stage unlocking and scene-completion detection; `engine_colliding_secrets` reproduces the bounding-box rule; `drive_secret_progression` walks the hero through the whole chain and compares engine vs model after every step.
- **Enemy Tests ([tests/test_enemies_runtime.py](tests/test_enemies_runtime.py))**:
  - `test_enemies_init_scene0` now derives count, sprite ids, speeds, strategies, coordinates, zones, PMG scanlines, frame-0 bytes and per-(zone, channel) DLI HPOS from the scene data instead of a partial hardcoded strategy map (which broke as soon as a scene used `right_pause_left`).
  - Movement/pause fixtures set `ENEMIES_MIN_X`/`ENEMIES_MAX_X` explicitly so they no longer depend on scene geometry.
- **Secret Tests ([tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - `test_secrets_init_scene0` / `test_secrets_init_scene1`: count, order, x, zone, sprite id, colour, height, pmg_y, the 3-scanline DLI window and the initial active stage are all derived from the JSON; inactive secrets must stay cleared only where no active sprite shares their scanlines.
  - `test_secret_collection_and_stage_progression_scene0`: rewritten as a model-driven walk (works for any secret count/stage graph), verifying after every collection the collected/unlocked flags, PMG erasure (excluding scanlines taken over by newly unlocked sprites), DLI HPOS clearing/updating and the final scene transition.
  - `test_game_success_on_final_scene_completion`: drives the last scene from `scenes/scenes.json` instead of hardcoded key/ladder coordinates.
  - `test_secrets_animation_progression`: frame-1 comparison uses the sprite id read from the engine table instead of sprite 8.
  - `test_secrets_blinking_cd_and_skull` -> `test_secrets_blink_cadence_and_static_colors`: blink flags/colours are cross-checked against the catalogue, the pulsed secret is chosen dynamically, and both the cadence contract (`SECRETS_BLINK_STEP_FRAMES`) and static-colour stability are verified across both DLI double buffers.
- **Verification**:
  - Red/green validated by mutating `scenes/01-forest.json` (enemy #3 -> `left_right`/`fast`) and `scenes/definitions.json` (CD `blink: false`): the full 547-test suite passes unchanged; the originals were then restored (byte-identical SHA-256) and `make all` passes with 1,985 bytes of headroom below `$C000`.


## [2026-10-22] - Correct Per-Scanline DMA/CPU Budget in Atari Skills (DLI Timing)

- **Documentation Fix ([.agents/skills/atari8bit/hardware/antic/dli-wsync.md](.agents/skills/atari8bit/hardware/antic/dli-wsync.md))**:
  - §3.9 previously claimed a DLI leaves "~85 cycles" for the handler; that number counts CPU *slots*, not usable cycles. Replaced it with a DMA-aware accounting rule (`114 - refresh 9 - PMG 5 - DL 1..3 - playfield 0..48`, minus the ~29 slots before the handler starts), a per-scanline budget table, measured evidence from this project (a 55-cycle phase fits, the same phase at 79 cycles slips the kernel one scanline), and a new "phase overrun" gotcha describing the one-line-late colour symptom.
  - §3.7 practical rules: added rule 3 "budget the phase, not the line" (keep a single DLI phase <= ~55 CPU cycles while playfield + PMG DMA are active).
- **DMA Reference ([.agents/skills/atari8bit/hardware/antic/dma-timing.md](.agents/skills/atari8bit/hardware/antic/dma-timing.md))**:
  - Added a "Per-scanline CPU budget (what is left for the 6502)" section: stolen-byte table (refresh 9, PMG 5/10, DL fetch 1..3, playfield 20/40/48, character glyphs) plus a worked Mode D example (`SDMCTL = $3E`, normal width → ~57 usable cycles on a playfield-fetch scanline, ~100 on a repeat scanline).
- **PMG Multiplexing Rules ([.agents/skills/atari8bit/graphics/display-lists/multi-zone-patterns.md](.agents/skills/atari8bit/graphics/display-lists/multi-zone-patterns.md))**:
  - §4.3 defensive rules: added rule 4 requiring every DLI phase to fit the per-scanline DMA budget, including the "profile shifted one scanline down" symptom and the measured 55/79 cycle data points.
- **Test Harness ([tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Updated the `MODE_D_DMA_CYCLE_BUDGET` comment so it points at the corrected budget tables instead of the misleading "~85 cycles" figure.


## [2026-10-22] - Fix Blinking First Scanline of Missile (5th Player) Platforms

- **Root Cause ([engine/dli.asm](engine/dli.asm))**:
  - Faza B iteration 0 (scanline 0 of every platform pas) committed the row colour only to `COLPM1..3` (player platforms), never to `COLPF3`. Missile platforms are rendered as the GTIA 5th player, which is coloured by `COLPF3`, so their first scanline kept the value left by Faza C of the previous pas (`dli_zone_secret_col` = the zone-secret colour). With a blinking secret in that zone (Skull/CD) the stale colour pulsed, so the first line of the missile platform blinked while all other platforms on the row shared the correct profile.
- **Per-Scanline CPU Budget Correction ([.agents/skills/atari8bit/hardware/antic/dli-wsync.md](.agents/skills/atari8bit/hardware/antic/dli-wsync.md))**:
  - The "~85 cycles remain after a DLI trigger" figure in §3.9 applies to lines *without* playfield/PMG DMA. On a Mode D line with `SDMCTL = $3E` ANTIC steals 3 (DL fetch) + 40 (playfield) + 5 (PMG) + 9 (refresh) = 57 of the 114 CPU slots, leaving only ~57 cycles for the CPU per scanline.
  - An intermediate implementation moved the platform missile position commits (`HPOSM0..HPOSM2`) into Faza A (55 → 79 cycles). That overran the real budget, pushing the first `WSYNC` past the end of the trigger scanline and slipping the whole kernel by one scanline (platform profiles then appeared one line late: stale enemy/secret colour on top, `sl0`+`sl1` black pair). It was reverted.
- **DLI Engine Fix ([engine/dli.asm](engine/dli.asm))**:
  - Faza A is unchanged at 55 cycles and now documents the ~57-cycle DMA budget so it is not extended again.
  - Iteration 0 commits `COLPF3 = dli_pas_color_sl0,y` (the row scanline 0 colour for 5th-player missile platforms) first, followed by `COLPM1..3` and the four platform missile positions `HPOSM0..M3`: 48 → 52 cycles, still inside the ~57-cycle budget, with all four colour commits completed by cycle 20.
- **Automated Verification ([tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Added `test_dli_missile_platform_first_scanline_color` using py65 `ObservableMemory` write tracing: for both scenes and all 6 pas it asserts that the `COLPF3` commit sequence equals the full 8-entry row profile followed by the zone-secret colour, that `COLPF3`/`COLPM1..3` are committed first on scanline `2L` (in that order, within 20 cycles) carrying the row's `sl0` value, and that `HPOSM0..M3` follow on the same scanline.
  - Reworked `test_dli_faza_a_cycle_budget_and_faza_b_iter0` to measure real CPU cycles (`mpu.processorCycles`) against `MODE_D_DMA_CYCLE_BUDGET = 57` (Faza A = 55 cycles, iteration 0 = 52 cycles).
  - Verified red/green: removing the `COLPF3` commit makes the new test fail on the stale-colour commit sequence.


## [2026-10-22] - Halve Secret Blink Pulse Rate (2-Frame Luminance Hold)

- **Zero Page Allocation ([zeropage.asm](zeropage.asm))**:
  - Allocated `secrets_blink_timer = $E5` as a dedicated frame divider holding each blink luminance step.
- **Secret Engine ([engine/secrets.asm](engine/secrets.asm))**:
  - Added design constant `SECRETS_BLINK_STEP_FRAMES = 2` (frames each luminance step is held; 2 = 2x slower pulse).
  - In `secrets_init`: armed the divider with `SECRETS_BLINK_STEP_FRAMES` next to the `secrets_blink_lum = 0` reset.
  - In `secrets_update` (`@advance_blink_lum`): replaced the per-frame `secrets_blink_lum += 2` increment with a `dec secrets_blink_timer` / `bne @blink_anim` down-counter that advances luminance only once every `SECRETS_BLINK_STEP_FRAMES` frames, extending the full luminance cycle (`$00..$0E`) from 8 to 16 frames (0.32 s at 50 Hz PAL).
- **Integration Tests ([tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - Updated `test_secrets_blinking_cd_and_skull` to assert the slowed cadence: the CD ($80 hue) color now holds each luminance for two frames (`$80, $80, $82, $82, ... $8E, $8E -> $80, $80`) across two full 16-frame cycles, `SECRETS_BLINK_TIMER` is armed with `SECRETS_BLINK_STEP_FRAMES == 2`, and `SECRETS_BLINK_LUM` advances only every other frame.

## [2026-10-22] - Implement Pulsing Color Blinking for Secrets (CD & Skull)

- **Zero Page Allocations ([zeropage.asm](zeropage.asm))**:
  - Allocated `secrets_blink_lum = $E4` as a dedicated zero-page counter for secret blinking luminance cycling.
- **Scene Compiler Tooling ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Added `blink: bool = False` to `SceneSecretData` and propagated `blink` flag from secret catalogue definitions (`scenes/definitions.json`).
  - Emitted per-scene `scene_{sym}_secret_blink` tables and master index tables `scene_secret_blink_lo` / `scene_secret_blink_hi`.
- **Secret Engine ([engine/secrets.asm](engine/secrets.asm))**:
  - Added SoA table `secrets_blink :MAX_SECRETS .byte 0`.
  - In `secrets_init`: initialized `secrets_blink_lum = 0` and copied `scene_secret_blink_lo/hi` into `secrets_blink`.
  - In `update_secret_hpos`: configured initial color based on `(secrets_color & $F0) | secrets_blink_lum` when secret has `blink == 1`.
  - In `secrets_update`: added color pulse phase that calculates `(secrets_color,x & $F0) | secrets_blink_lum` for all active blinking secrets and updates DLI color registers (`dli_zone_secret_col` in both double buffers, and `dli_z0_secret_col`/`COLPF3` for Zone 0); then increments `secrets_blink_lum` by 2 (wrapping `$00..$0E` via `AND #$0E`).
- **Memory Map Layout ([main.asm](main.asm))**:
  - Moved `engine/status_line.asm` into `TILES_META` segment ($2A30-$2E62) to prevent `SCENES_DATA` ($5000) from overflowing into Title Display List at $6000, maintaining memory map continuity and headroom.
- **Integration Tests ([tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - Added `test_secrets_blinking_cd_and_skull` verifying that active CD ($80 hue) cycles through luminances `$80, $82, $84, $86, $88, $8A, $8C, $8E -> $80, $82...` across consecutive frames while static secrets (Gold Key) maintain constant color.

## [2026-10-22] - Fix False Ceiling Collision During Horizontal Leaps Under 2-Tier Platforms

- **Hero Jump Engine ([engine/player.asm](engine/player.asm))**:
  - Added `player_jump_start_y` variable and recorded standing `player_y` at jump initiation in `@setup_jump_state`.
  - In `player_jump_update` (`@ceil_loop`), filtered out platforms 2+ tiers above the starting floor (`plat_y + 8 <= player_jump_start_y`), eliminating false ceiling collision detection during horizontal leaps (`JUMP_TYPE_SHORT`).
  - Resolved bug where jumping left from `platform-016` (y=56) to `platform-012` (y=56) bounced into `PLAYER_STATE_FALL` on frame 4 due to false ceiling detection against `platform-010` (y=24).
- **Integration Tests ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added `test_player_jump_short_from_platform_016_to_012_under_platform_010` verifying that Hero jumping left from `platform-016` under `platform-010` does not bounce into fall state and cleanly lands on `platform-012`.

## [2026-10-22] - Fix Secret Positions on Progression via Dynamic DLI Missile Registers

- **Scene Compiler ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Added `zone_idx` to `SceneSecretData` and computed zone index `(plat_y - 8) // 16` for compiled secrets.
  - Exported `scene_{sym}_secret_zone` arrays in per-scene ASM blocks and added `scene_secret_zone_lo`/`hi` pointer tables.
- **Secret Engine ([engine/secrets.asm](engine/secrets.asm))**:
  - Added SoA arrays `secrets_color` and `secrets_zone`.
  - Updated `secrets_init` to copy colors and zones from ROM tables and invoke `update_secret_hpos` for initially active secrets.
  - Implemented `.proc update_secret_hpos` to dynamically update `dli_zone_hpos_m0..3` (`48 + x, +2, +4, +6`), `dli_zone_secret_col`, and `dli_zone_prior` across both DLI double buffers (and Zone 0).
  - Implemented `.proc clear_secret_hpos` to set `dli_zone_hpos_m0..3 = $FF` when secrets are collected.
- **Gameplay State ([scenes/game.asm](scenes/game.asm))**:
  - Added dedicated `secret_unl_count` variable to avoid zero-page register clobbering during the unlock loop.
  - Updated `secret_collect` to call `clear_secret_hpos` when a secret is touched, and call `update_secret_hpos` for each newly unlocked dependent secret.
- **Integration Tests ([tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - Added assertions to `test_secret_collection_and_stage_progression_scene0` verifying that collecting initial keys dynamically updates DLI `HPOSM0..3` and `COLPF3` tables to the newly unlocked Skulls' exact defined coordinates across both DLI double-buffer offsets.

## [2026-10-22] - Refactor Enemy Speed Tests to Follow Rule 05 (Asset Agnosticism)

- **Enemy Runtime Tests ([tests/test_enemies_runtime.py](tests/test_enemies_runtime.py))**:
  - Refactored `test_enemies_init_scene0` to dynamically derive expected enemy count, definition IDs, speeds, movement strategies, and coordinates from `scenes/01-forest.json` instead of asserting hardcoded values per Rule 05.
  - Refactored `test_enemies_speed_intervals` to explicitly set up fixture speed, timer, and strategy registers on emulated memory rather than relying on mutable production scene data.
- **Scene Compiler Tests ([tests/test_compile_scenes.py](tests/test_compile_scenes.py))**:
  - Updated `test_parse_01_forest_scene` to dynamically assert scene dimensions, element counts, platform counts, and enemy speed/strategy codes against `scenes/01-forest.json`.


## [2026-10-22] - Fix Sprite Definitions Wiped Out on Scene Open in Atari Scene Editor

- **Main Window Scene Loading ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Fixed bug in `open_scene()` where calling `ProjectCatalogues.load_from_dir()` on opening a scene replaced startup manifest catalogues with a blank sprite catalogue, disabling the sprite combobox with `[definicje nie załadowane]`.
  - Updated `open_scene()` to refresh catalogues via `_load_initial_catalogues()` and preserve existing sprites.
  - Enhanced `_populate_sprite_combo()` so default option labels display matching sprite name/description (e.g. `Default (1: Azathoth)` instead of raw `Default (1)`).
- **Catalogue Model ([atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py))**:
  - Updated `load_from_dir()` to check for project manifests (`manifest.json`, `manifest.yaml`, `manifest.yml`) before falling back to individual catalogue files, preventing any callers from discarding sprite definitions.
- **Catalogue Dialog ([atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py))**:
  - Added fallback check in `CataloguesDialog.__init__` to load sprites from manifest if not already populated.
- **Test Suite ([tests/test_scene_editor_manifest.py](tests/test_scene_editor_manifest.py))**:
  - Added `test_open_scene_preserves_sprites_and_manifest` verifying that opening a scene file preserves all manifest-loaded sprites and keeps the sprite selector dropdown active and correctly populated.


## [2026-10-22] - Add CLI Logging Flag and YAML Manifest Fallback in Atari Scene Editor

- **CLI Logging Option ([atari-scene-editor/src/scene_editor/app.py](atari-scene-editor/src/scene_editor/app.py))**:
  - Added CLI argument parser supporting `--log-level` (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`), defaulting to `INFO`.
  - Configured root logger format (`%(asctime)s [%(levelname)s] %(name)s: %(message)s`) and numeric level before launching the Qt application.
- **YAML Manifest Support & Logging ([atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py))**:
  - Added fallback search for `manifest.yaml` and `manifest.yml` when `manifest.json` is not present, resolving the issue where sprite definitions were not auto-loaded in projects utilizing YAML manifests.
  - Implemented lightweight regex-based YAML parsing fallback (`_parse_manifest_yaml_fallback`) to extract `scenes.catalogues` and `graphics.sprites.objects` without external PyYAML dependencies.
  - Added explicit `DEBUG`, `INFO`, and `WARNING` logs covering manifest discovery, catalogue/sprite file resolution, sprite counts loaded, and warnings when files or sections are missing.
- **Main Window Logging ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Added debug and info logs to `_load_initial_catalogues()`, logging successful sprite load count or issuing warnings if sprites are absent and the dropdown is disabled.
- **Test Suite ([tests/test_scene_editor_manifest.py](tests/test_scene_editor_manifest.py))**:
  - Added `test_main_window_startup_with_yaml_manifest` testing auto-loading from `manifest.yaml`.
  - Added `test_cli_log_level_argument` asserting CLI argument handling, exit codes, and logger level configuration for `--help`, `DEBUG`, and `WARNING`.


## [2026-10-22] - Support Manifest-Driven Auto-Loading in Atari Scene Editor

- **Catalogues Model ([atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py))**:
  - Added `find_manifest_path(base_dir)` to detect `manifest.json` in `base_dir` or working directory.
  - Added `load_from_manifest(manifest_path, base_dir)` resolving catalogues from `scenes['catalogues']` and objects sprite definitions from `graphics['sprites']['objects']` (supporting both dict and list schema structures).
  - Stored `manifest_path` reference in `ProjectCatalogues`.
- **Main Window Integration ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Implemented `_load_initial_catalogues()` in `MainWindow.__init__`: if `manifest.json` is found in the current folder, automatically loads catalogues and sprites at startup; if absent or invalid, preserves exact previous directory fallback behavior without breaking changes or popups.
- **Test Suite ([tests/test_scene_editor_manifest.py](tests/test_scene_editor_manifest.py))**:
  - Added 6 comprehensive unit and integration tests covering path discovery, dictionary/list sprite parsing formats, error handling on corrupted manifests, and `MainWindow` UI sprite combo activation with/without `manifest.json`.

## [2026-10-22] - Add Test Design & Asset Agnosticism Rule (05-tests.md)

- **Agent Rules ([.agents/rules/05-tests.md](.agents/rules/05-tests.md))**:
  - Added new system rule forbidding hardcoded asset and resource counts (e.g., platforms, enemies, secrets, objects defined in `manifest.yaml` or `scenes/*.json`).
  - Mandated dynamic derivation of asset metrics from source files or using isolated synthetic fixtures for engine logic verification to prevent brittle test failures during active game design.

## [2026-10-22] - Update Scene 0 Tests for 5-Secret Progression Chain

- **Scene Compilation Tests ([tests/test_compile_scenes.py](tests/test_compile_scenes.py))**:
  - Updated `test_parse_01_forest_scene` to expect 8 total scene objects (3 enemies and 5 secrets) in `01-forest.json`.
- **Secrets Runtime Tests ([tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - Updated `test_secrets_init_scene0` to assert 5 secrets in Scene 0 (`SECRETS_COUNT == 5`), verifying initial active states for keys (secrets 0 and 1 active) and inactive states for skulls (secrets 2 and 3) and CD (secret 4, dependent on secret definition 2).
  - Extended `test_secret_collection_and_stage_progression_scene0` with multi-tier stage progression: collecting skulls unlocks secret 4 (CD on platform-004), rendering its sprite into PMG missiles, followed by collecting the CD before the scene transition to Scene 1 triggers.

## [2026-10-22] - Add Scrollable Containers to Atari Scene Editor Property Tabs

- **Scrollable Containers ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Added helper `_create_scrollable_tab(widget: QWidget) -> QScrollArea` wrapping tab contents in borderless (`QFrame.Shape.NoFrame`), resizable (`widgetResizable=True`) `QScrollArea` containers with automatic vertical and horizontal scrollbars (`ScrollBarAsNeeded`).
  - Wrapped tabs "Tiles & Elements", "Hardware Platforms", "Objects", and "Player Start" inside scrollable containers so that all form rows, control groups, buttons, and element lists are accessible regardless of dock or window height.
  - Set a minimum height of 120 px on `self.layers_list`, `self.platforms_list`, and `self.objects_list` to prevent list widgets from collapsing inside the scroll areas while retaining layout expansion (`stretch=1`).
- **Integration Test Suite ([tests/test_gui_integration.py](tests/test_gui_integration.py))**:
  - Added `test_properties_dock_tabs_have_scroll_areas` verifying all 4 tabs in `self.prop_tabs` are instances of `QScrollArea`, have `widgetResizable=True`, frame shape `NoFrame`, and that list widgets maintain required minimum heights.
- **Scene Regression Synchronization ([tests/test_compile_scenes.py](tests/test_compile_scenes.py), [tests/test_dli_system.py](tests/test_dli_system.py), [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py))**:
  - Synchronized platform pattern and enemy position test expectations with the latest scene definition updates.

## [2026-10-22] - Implement POKEY Sound Effects Engine (Walk, Jump, Free Fall, Death)

- **Sound Effects Engine ([engine/sfx.asm](engine/sfx.asm))**:
  - Implemented standalone 6502 SFX engine for Atari POKEY using standard RAM for state (0 Zero Page bytes consumed).
  - Implemented `sfx_init`: resets SKCTL ($D20F) to 3, AUDCTL ($D208) to 0, and silences all channels.
  - Implemented `sfx_stop_all`: silences audio channels 1..4 and resets all active timers.
  - Implemented Footstep SFX (`sfx_play_step`): 3-frame crisp poly4 noise click ($C0 distortion) on Channel 1, triggered on walk animation frames 1 and 3.
  - Implemented Jump SFX (`sfx_play_jump`): 14-frame pure tone ($A0 distortion) upward pitch sweep ($84 down to $1A frequency divisor) on Channel 1, overriding footstep sound.
  - Implemented Free Fall Wind Whoosh (`sfx_play_fall`, `sfx_stop_fall`, and auto-tracked in `sfx_update`): ambient poly17 rushing wind noise ($80 distortion) on Channel 2, active whenever Hero is in fall animation (`PLAYER_STATE_FALL`, `PLAYER_STATE_EMERGE`, or vertical jump descent step >= 13), and silenced immediately upon landing.
  - Implemented Death SFX (`sfx_play_death`): 72-frame highest-priority sequence with initial impact crash on Channel 1 ($8C) and Channel 2 ($C8), followed by a 4-note mournful minor descending arpeggio (E4 -> D4 -> C4 -> A3) on Channel 1 matching the death animation duration.
  - Implemented `sfx_update`: per-frame dispatcher managing envelopes, pitch sweeps, priority preemption, and channel silencing.
- **Hardware Equates & Integration ([hardware.asm](hardware.asm), [main.asm](main.asm), [Makefile](Makefile), [manifest.yaml](manifest.yaml))**:
  - Added `SKCTL = $D20F` equate to [hardware.asm](hardware.asm).
  - Included `engine/sfx.asm` in `SCENES_DATA` ($5000) segment in [main.asm](main.asm), fitting with 386 bytes remaining before $6000.
  - Registered `engine/sfx.asm` in `ASM_SRCS` in [Makefile](Makefile) and `engine` source files in [manifest.yaml](manifest.yaml).
- **Scene & Player Triggers ([engine/player.asm](engine/player.asm), [scenes/game.asm](scenes/game.asm), [scenes/gameover.asm](scenes/gameover.asm))**:
  - Initialized SFX engine in `game_init` via `jsr sfx_init`, updated per frame in `scenes/game.asm` `@do_playing` via `jsr sfx_update`.
  - Silenced SFX engine in `scenes/gameover.asm` `gameover_init` and `engine/player.asm` `player_init` via `jsr sfx_stop_all`.
  - Triggered `sfx_play_step` during walking animation updates in [engine/player.asm](engine/player.asm) `@tick_anim` on frames 1 and 3.
  - Triggered `sfx_play_jump` in [engine/player.asm](engine/player.asm) `@setup_jump_state`.
  - Triggered `sfx_play_death` in [engine/player.asm](engine/player.asm) `@regular_death` and upon completing bottom emergence at `@reached_target`.
- **Test Suite ([tests/test_sfx.py](tests/test_sfx.py))**:
  - Added py65 CPU emulation test suite verifying symbol presence, register initialization, footstep decay, jump sweep and override, fall wind auto-tracking, and death crash + arpeggio lifecycle.

## [2026-10-22] - Implement Hero Death Animation Sequence with Bottom Edge Emergence

- **Zero Page Equates ([zeropage.asm](zeropage.asm))**:
  - Added `PLAYER_STATE_DEATH = 4` and `PLAYER_STATE_EMERGE = 5` to hero state machine constants.
- **Sprite Compiler ([scripts/compile_sprites.py](scripts/compile_sprites.py))**:
  - Emitted `PLAYER_ANIM_DEATH_COUNT` (3 frames), `PLAYER_ANIM_DEATH_DUR` (10 frames), and `PLAYER_ANIM_DEATH_HOLD` (60 frames: 10 animation ticks + 50 ticks for 1-second PAL hold) into [gen/player_sprites.asm](gen/player_sprites.asm).
  - Emitted `player_anim_death_frames` containing the 3-frame 8x20 death animation bitmap sequence.
- **Player State Machine & Renderer ([engine/player.asm](engine/player.asm))**:
  - Added constants `PLAYER_VISIBLE_DEATH_Y = 68` and `PLAYER_VISIBLE_DEATH_PMG_Y = 188` (matching lowest platform row height at `plat_y = 88`), and `PLAYER_EMERGE_START_PMG_Y = 224`.
  - Updated `player_render_frame` to bind `player_anim_death_frames` for `PLAYER_STATE_DEATH` and `player_anim_fall_frames` for `PLAYER_STATE_EMERGE`.
  - Added `player_emerge_update`: smoothly slides hero sprite upwards from below status line edge (`PMG Y = 224` to `188`, 36 frames at 1 scanline / frame) up to the lowest platform height using the fall frame ("fall") before transitioning to `PLAYER_STATE_DEATH`.
  - Added `player_death_update`: advances through death frames 0 -> 1 -> 2 at 10 ticks per frame, holds frame 2 for an additional 50 ticks (1 second on PAL), clears PMG Player 0 buffer upon expiration, and either respawns hero (`player_init`) or transitions to Game Over (`GAME_FAILED`, `STATE_OVER`).
  - Refactored `player_handle_death`: guards against redundant triggers, decrements `player_lives` (if > 0), refreshes status line HUD, and zeros speed. If dying off-screen (`player_y > PLAYER_VISIBLE_DEATH_Y`), initiates 36-frame emergence up to lowest platform height (`PLAYER_STATE_EMERGE`); otherwise starts death animation in place (`PLAYER_STATE_DEATH`).
  - Updated `player_update` to dispatch to `player_emerge_update` or `player_death_update`.
- **Collision Invariants ([engine/enemies.asm](engine/enemies.asm), [scenes/game.asm](scenes/game.asm))**:
  - Suppressed enemy-player and secret-player collision evaluations while in `PLAYER_STATE_DEATH` or `PLAYER_STATE_EMERGE`.
- **Test Suite Updates ([tests/test_compile_sprites.py](tests/test_compile_sprites.py), [tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added assertions for death equates and labels in `test_generate_player_sprites_asm`.
  - Updated fall death and game over tests to step through 36 frames of smooth emergence to lowest platform height (`y=68`, `pmg_y=188`) followed by 80 frames of death animation sequence before asserting respawn and game over.
  - Added `test_player_death_animation_sequence` validating frame progression (0 -> 1 -> 2), PMG bitmap match, 1-second hold timing, and subsequent respawn.


## [2026-10-22] - Synchronize Platform Widths with Atari Hardware & Engine Limits

- **Scene Model Platform Width Constraints ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py))**:
  - Restricted `SPRITE_WIDTHS` to `(8, 16, 24, 32, 48, 64, 96)` strictly matching `SUPPORTED_SPRITE_WIDTHS` from [scripts/compile_scenes.py](scripts/compile_scenes.py).
  - Restricted `MISSILE_WIDTHS` to `(8, 32)` strictly matching GTIA missile capabilities supported by the DLI compiler and engine (8 px single quad-missile, 32 px full 4-missile quad bar).
  - Updated `get_required_platform_resources()` to return 4 missiles for 32 px and 1 missile for 8 px, rejecting any unsupported missile widths (such as 4, 12, 16, 20, 24, 28 px).
- **Editor Documentation ([atari-scene-editor/README.md](atari-scene-editor/README.md))**:
  - Updated section 5 specification with the hardware-accurate sprite and missile platform width lists and resource consumption metrics.
- **Scene Definition ([scenes/01-forest.json](scenes/01-forest.json))**:
  - Fixed `platform-015` width from unsupported 16 px to 32 px at (x=48, y=56), resolving compiler failure in `scripts/compile_scenes.py`.
- **Test Suite Updates ([tests/test_platform_editor.py](tests/test_platform_editor.py), [tests/test_compile_scenes.py](tests/test_compile_scenes.py), [tests/test_gui_integration.py](tests/test_gui_integration.py), [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - Updated [tests/test_platform_editor.py](tests/test_platform_editor.py) to assert exact supported hardware width tuples, invalid width rejection, and resource limit coexistence tests using widths 8 and 32.
  - Updated [tests/test_compile_scenes.py](tests/test_compile_scenes.py) platform and object counts for `01-forest.json`.
  - Updated [tests/test_gui_integration.py](tests/test_gui_integration.py) platform resizing verification to test 48 px.
  - Updated [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py) initialization and progression harness for the 4 secrets in Scene 0.

## [2026-10-22] - Move Secret Dependency Management to Scene Level

- **Scene Object Element Model ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py))**:
  - Added `dependency: Optional[int] = None` attribute to `SceneObjectElement`, serialized into/deserialized from scene JSON files (`dependency` field).
  - Enforced self-dependency validation (`cannot depend on itself`) in `SceneObjectElement.validate()`.
  - Updated `Scene.get_secret_dependency(definition_id, obj=None)` prioritizing explicit object-level dependency, then scene objects matching definition ID, and falling back to catalogue definitions for backward compatibility.
  - Updated `Scene.validate()` to evaluate hardware PMG row secret constraints using per-scene dependencies and added circular dependency validation across scene secrets.
  - Updated `Scene.can_add_object_to_platform()` and `Scene.can_move_platform()` to pass explicit object context to dependency resolution.
  - Updated `Scene.update_object_props()` to accept and rollback `new_dependency`.
  - Updated `SceneSecretRuntime` to resolve dependencies dynamically via `Scene.get_secret_dependency()`.
- **Command Architecture ([atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py))**:
  - Extended `UpdateSceneObjectPropsCommand` to support `new_dependency` and `old_dependency` with full undo/redo support.
- **Scene Editor UI ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py), [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py))**:
  - Removed dependency controls (`dep_combo`, `stage_lbl`) from `CataloguesDialog` ("Manage Catalogues"); secret catalogue items now display clean names without dependency suffixes.
  - Added `new_obj_dependency_combo` to "New Object Creator" in `MainWindow`, displayed conditionally when creating secrets, populated with other secret definitions.
  - Added `obj_prop_dependency_combo` to "Selected Object" properties panel in `MainWindow`, displayed conditionally when a secret is selected, allowing live dependency changes with undo/redo and PMG conflict warnings.
- **Scene Compiler & Pipelines ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Updated `parse_scene_json()` to resolve secret dependency from scene object definition first with fallback to catalogue item.
- **Scene & Catalogue Definitions ([scenes/definitions.json](scenes/definitions.json), [scenes/01-forest.json](scenes/01-forest.json), [scenes/02-forest-castle.json](scenes/02-forest-castle.json))**:
  - Removed catalogue-level dependency from Skull in `definitions.json`.
  - Assigned `"dependency": 1` directly to Skull secret instances (id 5) in `01-forest.json` and `02-forest-castle.json`.
- **Game Scenes Invariant Validation ([scripts/compile_scenes.py](scripts/compile_scenes.py), [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py))**:
  - Enforced that every scene included in the game manifest (`scenes/scenes.json`) must contain at least one secret (`len(scene.secrets) >= 1`), raising an informative build error otherwise.
  - Enforced that all platforms in any given row share the identical color profile (`color_profile_id`), rejecting row-level color profile conflicts during compilation and in `Scene.validate()`.
- **Automated Verification ([tests/test_scene_secret_dependencies.py](tests/test_scene_secret_dependencies.py), [tests/test_catalogues.py](tests/test_catalogues.py), [tests/test_secret_row_constraints.py](tests/test_secret_row_constraints.py), [tests/test_compile_scenes.py](tests/test_compile_scenes.py), [tests/test_platform_profiles.py](tests/test_platform_profiles.py), [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py))**:
  - Created [tests/test_scene_secret_dependencies.py](tests/test_scene_secret_dependencies.py) covering serialization, self-dependency rejection, circular dependency detection, priority resolution, row constraint validation, undo/redo, and GUI controls.
  - Added test cases in [tests/test_compile_scenes.py](tests/test_compile_scenes.py) and [tests/test_platform_profiles.py](tests/test_platform_profiles.py) verifying game scenes have secrets and consistent row color profiles, rejecting zero-secret scenes and row color mismatches.
  - Verified full test suite (527 passing tests) and `make all` clean build.

## [2026-10-22] - Fix Platform PMG Resource Calculation & Unify Row Color Profile Editing

- **Platform 24px Hardware Resource Correction ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py))**:
  - Corrected `get_required_platform_resources(platform_type, width)` for `PLATFORM_TYPE_SPRITE`: 24 px platform now returns 2 hardware sprites (16 px double + 8 px normal) instead of 1, adhering strictly to GTIA `SIZEP` register constraints and `compile_scenes.py` table `SUPPORTED_SPRITE_WIDTHS`.
  - Updated resource limit validations to prevent placing combinations exceeding 3 sprites per row (e.g. 32px + 24px + 32px or 24px + 24px).
  - Updated documentation in [atari-scene-editor/README.md](atari-scene-editor/README.md).
- **Streamlined Platform Color Profile Editing ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Removed separate "Platform Row Color Profiles" group box (`row_profiles_group`) and per-row comboboxes (`row_cprof_combos`) from the UI.
  - Retained "Row Color Profile" (`plat_prop_color_profile_combo`) exclusively under "Selected Platform".
  - Ensured changing "Row Color Profile" for any platform synchronizes `color_profile_id` across ALL platforms residing on that level/row via `ChangeRowColorProfileCommand`.
- **Automated Verification ([tests/test_platform_editor.py](tests/test_platform_editor.py), [tests/test_platform_profiles.py](tests/test_platform_profiles.py), [tests/test_scene_objects.py](tests/test_scene_objects.py))**:
  - Updated `test_sprite_resource_calculation_all_intervals` to assert 2 sprites for 24 px platforms.
  - Added unit tests `test_sprite_platform_24px_resource_limit_rejection`, `test_two_24px_sprite_platforms_in_same_row_rejected`, and `test_resize_to_24px_enforces_limit`.
  - Added GUI integration test `test_gui_changing_platform_profile_updates_all_platforms_in_same_row` verifying UI removal of `row_profiles_group` and row-wide profile synchronization with undo/redo.

## [2026-10-21] - Sprite Linkage Exclusively by Numeric ID (De-namification & Reversion)

- **Numeric ID As Sole Linkage Key ([scripts/sprite_links.py](scripts/sprite_links.py))**:
  - Reverted primary linkage from sprite description names to numeric `sprite_id` (integer) exclusively.
  - Removed name-based primary resolution, typo suggestions, and duplicate name constraints (duplicate sprite names are now allowed).
  - Maintained duplicate `id` detection, non-existent `id` check, missing link check, and role conflict check (wróg vs Sekret).
  - Retained legacy `sprite` field strictly as backward-compatible read-only fallback with `UserWarning`.
  - Added build-time resolution table generation (`format_resolution_table`) printing mapping `source -> sprite_id -> name (info) -> role`.
  - Added Polish error reporting when `sprite_id` does not exist, presenting list of available sprite IDs and informative names.
- **Migration Tooling ([scripts/migrate_sprite_links.py](scripts/migrate_sprite_links.py))**:
  - Implemented reverse migration converting legacy `sprite` string fields to `sprite_id` and deleting `sprite` fields.
  - Preserved existing numeric-only definitions (`Yog-Sothoth`, `Gold Key`).
  - Pruned redundant scene object overrides equal to catalog defaults.
  - Applied migration (`--apply`) to [scenes/definitions.json](scenes/definitions.json) and scene files; verified idempotence and `.bak` backups.
- **Scene Editor Refactoring (`atari-scene-editor`)**:
  - Updated [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py) and [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py) to read legacy `sprite` with warning and save strictly `sprite_id` (never serializing `sprite`).
  - Updated [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py) and [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py): combos show `id: name` and store integer `spr.id`; warn when `sprite_id` is missing from loaded sprite JSON.
  - Scene objects omit `sprite_id` when equal to catalog default.
- **Build Pipeline & Compiler ([scripts/compile_scenes.py](scripts/compile_scenes.py), [scripts/sprite_roles.py](scripts/sprite_roles.py))**:
  - Updated `compile_scenes.py` to print compilation resolution table and raise informative Polish error with available sprites list on invalid `sprite_id`.
  - Supported in-memory `sprites_dict` in `resolve_object_sprite_id` for isolated unit tests.
- **Documentation & Verification ([README.md](README.md), [tests/test_sprite_links.py](tests/test_sprite_links.py), [tests/test_catalogues.py](tests/test_catalogues.py))**:
  - Documented authorial vs generated files, numeric `sprite_id` workflow in Sprite Studio & Scene Editor, and undetectable ID-swap behavior.
  - Rewrote [tests/test_sprite_links.py](tests/test_sprite_links.py) with 8 tests covering all specified requirements.
  - Full suite passing (507 passed), `make all` clean, memory check passing with 3,319 bytes headroom.

## [2026-10-21] - Decoupling Type Catalog & Scenes from Sprite Numeric IDs (Name-Based Resolution)

- **Shared Resolver Module ([scripts/sprite_links.py](scripts/sprite_links.py))**:
  - Implemented `SpriteRegistry` loading `sprites/objects.sprite.json`, checking for duplicate sprite names, and providing O(1) resolution by name (`resolve_by_name`) and ID (`resolve_by_id`).
  - Implemented Levenshtein distance matching (`max_distance=3`) for helpful typo suggestions in error messages and Scene Editor warnings.
  - Implemented `resolve_object_sprite` with priority order: scene explicit `sprite` (name) > scene legacy `sprite_id` (warns) > catalog `sprite` (name) > catalog legacy `sprite_id` (warns).
  - Implemented `resolve_definitions` generating `gen/definitions_resolved.json` (git-ignored build artifact) mapping catalog types to resolved numeric `sprite_id` and names, leaving authorial `scenes/definitions.json` intact.
- **Build Pipeline Integration ([Makefile](Makefile), [scripts/compile_sprites.py](scripts/compile_sprites.py), [scripts/compile_scenes.py](scripts/compile_scenes.py), [scripts/sprite_roles.py](scripts/sprite_roles.py))**:
  - Added `$(SCENES_DEFINITIONS_RESOLVED)` build target to [Makefile](Makefile); updated `$(SPRITES_ASM)` and `$(SCENES_ASM)` prerequisites.
  - Enhanced `compile_sprites.py` and `compile_scenes.py` to consume resolved catalog definitions and resolve sprites via `SpriteRegistry`.
  - Updated `determine_sprite_roles_from_scenes` in [scripts/sprite_roles.py](scripts/sprite_roles.py) to inspect scene overrides by name and preserve exact player vs missile PMG formatting.
- **Scene Editor Refactoring (`atari-scene-editor`)**:
  - Updated catalogue models ([atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py)) and dialog ([atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py)) to store sprite description names in `sprite` field and show warnings with typo suggestions on missing sprites.
  - Updated scene models ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py)) and serializer ([atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py)) so objects omit the `sprite` field when matching catalog defaults, and serialize `sprite` string only when overriding.
  - Updated main window property panels and commands ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py), [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py)) to populate sprite comboboxes with names and support undo/redo with name overrides.
- **Migration Tooling ([scripts/migrate_sprite_links.py](scripts/migrate_sprite_links.py))**:
  - Implemented one-time idempotent migration script supporting dry-run (default), `--apply`, `--map "Type=Sprite"`, and automatic `.bak` backups.
  - Applied migration for unambiguous exact matches (Azathoth, Nyarlathotep, Shub-Niggurath, Hastog, Skull, CD, Mjolnir) in [scenes/definitions.json](scenes/definitions.json) and cleaned redundant overrides in [scenes/01-forest.json](scenes/01-forest.json).
  - Preserved ambiguous entries (Yog-Sothoth and Gold Key) with backward-compatible legacy fields for user confirmation.
- **Verification & Test Suite ([tests/test_sprite_links.py](tests/test_sprite_links.py), [tests/test_catalogues.py](tests/test_catalogues.py))**:
  - Added comprehensive test suite with 8 tests: ID renumbering invariance, enemy-only scene override PMG validation, unknown name suggestions, duplicate name rejection, role conflict detection, legacy fallback warning, Scene Editor serialization, and repository PMG invariant checks.
  - Full test suite passing 100% (507 passed), `make all` clean, memory check passing with 3,319 bytes headroom.


- **Catalogue & Definition Synchronization ([scenes/definitions.json](scenes/definitions.json))**:
  - Re-mapped enemy definitions to sequential IDs in `sprites/objects.sprite.json`: Azathoth (1), Nyarlathotep (2), Yog-Sothoth (3), Shub-Niggurath (4), Hastog (5).
  - Synchronized secret definitions: Gold Key (`sprite_id: 8`), Skull (`sprite_id: 7`, replacing Ladder), CD (`sprite_id: 6`), Mjolnir (`sprite_id: 9`).
- **Scene Objects Linkage ([scenes/01-forest.json](scenes/01-forest.json))**:
  - Updated enemy objects to reference Azathoth (`sprite_id: 1`) and Nyarlathotep (`sprite_id: 2`).
  - Secret 2 (`definition_id: 2`) now manifests as Skull on platform-011.
- **Pipeline Baseline Roles ([scripts/sprite_roles.py](scripts/sprite_roles.py))**:
  - Enhanced `determine_sprite_roles_from_scenes` to register catalog enemy definitions as baseline `player` format and secrets as `missiles` format, preventing unplaced enemy sprites from falling back to missile packing.
- **Test Suite Alignment ([tests/test_catalogues.py](tests/test_catalogues.py), [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py), [tests/test_enemy_sprites_bitmap.py](tests/test_enemy_sprites_bitmap.py))**:
  - Updated catalog integration tests to verify sprite 1 (Azathoth) and sprite 6 (CD).
  - Updated secret runtime tests for Gold Key (`SPRITE_8_FRAME_0/1`) and Skull (`SPRITE_7_FRAME_0`, height 15 at PMG Y=62).
  - Updated enemy runtime tests for Azathoth (`SPRITE_1_FRAME_0`) and Nyarlathotep (sprite 2).
  - Updated missile regression tests to check secret IDs (6, 7, 8, 9).
  - Full test suite passing 100% (499 passed), `make all` clean.

## [2026-10-21] - Sprite Studio: Horizontal (H Mirror) and Vertical (V Mirror) Transformations

- **UI & Controls ([sprite_studio/widgets/timeline.py](sprite_studio/widgets/timeline.py), [sprite_studio/main.py](sprite_studio/main.py))**:
  - Renamed `Mirror` button to `H Mirror` (`btn_mirror_h`), retaining horizontal pixel flipping across each scanline row (`row[::-1]`).
  - Added new `V Mirror` button (`btn_mirror_v`) and menu action `Edit -> V Mirror Frame` for vertical axis reflection (`reversed(pixels)`).
  - Added `mirror_h_requested` and `mirror_v_requested` Qt signals to `TimelineWidget` with backward-compatible aliases for `mirror_requested`.
  - Added full undo/redo command execution support for both `H Mirror Frame` and `V Mirror Frame`.
- **Automated Verification ([tests/test_sprite_studio.py](tests/test_sprite_studio.py))**:
  - Added `test_timeline_mirror_h_and_v_signals` to verify button labels and signal emissions.
  - Added `test_frame_h_and_v_mirror_with_undo_redo` validating pixel array transformations and undo/redo state preservation.
  - All 15 tests in `test_sprite_studio.py` passing cleanly.

## [2026-10-21] - Memory Optimization MEM-006: Reclaimed Unused PMG DMA Space for Render Tables

- **PMG Memory Reorganization & Reclaim ([main.asm](main.asm))**:
  - Reclaimed 768 bytes in `$6800-$6AFF` unused by GTIA single-line PMG DMA (`PMBASE=$68`, active range `$6B00-$6FFF`).
  - Relocated `engine/render_tables.asm` (448 B: `flip_byte_2bpp` 256 B + `playfield_row_lo/hi` 192 B) from `$7A00` to `RENDER_TABLES = $6800` (preserving 256-byte page alignment for 0-cycle crossing lookup overhead).
  - Defined active PMG buffer starting at `PMG_MISSILES = $6B00` (`:PMG_ACTIVE_SIZE .byte 0`, 1,280 bytes = 5 pages: Missiles + Players 0..3).
  - Reserved free RAM headroom (`$69C0-$6AFF`, 320 bytes) between render tables and active PMG.
  - Relocated blitter engine and sprite data to `RENDER_CODE = $7A00` (`engine/render.asm` + `gen/sprites_data.asm`, 901 B total).
  - Expanded headroom in `$7000` block before ANTIC Mode E tilesets at `$8000` from 187 B to **635 B** (space for ~14 additional typical sprites).
  - Increased total available RAM below `$C000` from 2,773 B to **3,568 B** (+795 B net gain).
- **Shortened PMG Clearing Loops ([scenes/title.asm](scenes/title.asm), [scenes/gameover.asm](scenes/gameover.asm), [engine/dli.asm](engine/dli.asm))**:
  - Modified `@clr_pmg` loops across Title, GameOver, and DLI engine routines to only clear the 5 active PMG pages (`PMG_MISSILES`, `PMG_PLAYER0`..`PMG_PLAYER3`) instead of 8 pages (`$6800-$6FFF`).
  - Preserves `$6800-$6AFF` lookup tables from accidental clearing on screen transitions while speeding up init loops by ~3,000 CPU cycles.
- **Tooling & Test Harnesses ([scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py), [tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Updated memory auditor and map generator to classify `$6800` as `Render Lookup Tables`, `$6B00` as `Active PMG (1.25 KB) + Audio`, and `$7A00` as `Playfield Blitter Engine & Sprites Data`.
  - Added detection of the 320 B free gap at `$69C0-$6AFF` in memory map reports.
  - Updated DLI integration tests to assert both `$6800` tables and `$6B00` active PMG segments cleanly.
  - Ran `make all` with 100% test pass rate (497 tests) and verified memory validation.

## [2026-10-21] - Vertical Jump Physics & Animation: Halved Descent Speed and Fall Sprite

- **Vertical Jump Descent & Physics ([engine/player.asm](engine/player.asm))**:
  - Separated `jump_up` trajectory from `jump_long_dy`:
    - Kept ascent intact (11 steps to apex at -18 lines).
    - Reduced descent speed 2-fold from ~2 lines/frame to a steady 1 line/frame (`:18 .byte 1`), taking 18 frames to return cleanly to platform height.
    - Updated `JUMP_UP_LEN` from 22 to 30 steps (`jump_up_dy`, `jump_up_dx`, `jump_up_anim`).
- **Fall Animation Integration ([engine/player.asm](engine/player.asm))**:
  - Updated `player_render_frame` during vertical jump descent (`JUMP_TYPE_UP`, post-incremented step >= 13): renders animation frames from `player_anim_fall_frames` (currently 1 frame from `sprites/player.sprite.json`, extensible to multi-frame) instead of jump directional frame 2.
  - Standardized `PLAYER_STATE_FALL` to resolve frames through `player_anim_fall_frames`.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Updated `test_player_jump_up_vertical` to trace the full 30-step trajectory, asserting exact 1 px/frame descent progression and validating PMG buffer content against `player_anim_fall_frame_0`.
  - Updated ceiling and animation frame tests; full test suite passing (497 tests), `make all` and `check_memory` validated cleanly.

- **Segment Relocation ([main.asm](main.asm))**:
  - Implemented Option A: relocated `engine/status_line.asm` from the render tables segment (`$7A00`) to the scene data segment (`$5000`).
  - Render tables segment (`$7A00`) size reduced from 1,486 bytes (`$7FCD`) to 1,349 bytes (`$7F44`).
  - Increased available headroom before ANTIC Mode E tileset at `$8000` from 50 bytes to **187 bytes** (room for 4 additional typical sprites at 44 B each).
  - Scene data segment (`$5000`) now ends at `$5C65`, retaining 922 bytes of headroom before Title DList at `$6000`.
- **Automated Verification**:
  - Full test suite passing (497 tests), `make all` and `check_memory` validated cleanly.

### Instrukcja: Jak dodać nowego wroga / Sekret

1. **Definicja sprite'a (`sprites/objects.sprite.json` lub Sprite Editor)**:
   - Dodaj sprite o unikalnym `id` (int), stałej szerokości 8 pikseli (`width: 8`) i wysokości od 1 do maksymalnie 20 linii skanowania (`height <= 20`).
   - Każda klatka musi zawierać dokładnie tyle wierszy, ile wynosi `height`, a każdy wiersz musi być 8-znakowym ciągiem zer i jedynek (`"0"` / `"1"`).
   - Zapisz plik. Uwaga: Sprite Editor (`atari-scene-editor`) ładuje `objects.sprite.json`; dodatkowe pliki w `sprites/` (np. `azatoth.sprite.json`) są ignorowane przez build i traktowane jako ostrzeżenie.

2. **Katalog typów (`scenes/definitions.json`)**:
   - Dla Wroga: dodaj wpis w sekcji `enemies` z unikalnym `id`, nazwą, kolorem `atari_color` oraz domyślnym `sprite_id`.
   - Dla Sekretu: dodaj wpis w sekcji `secrets` z unikalnym `id`, nazwą, kolorem, `sprite_id` oraz opcjonalnym `dependency`.

3. **Umieszczenie obiektu w scenie (`scenes/01-forest.json`, itp.)**:
   - W sekcji `objects` utwórz obiekt z `"type": "enemy"` lub `"type": "secret"`, przypisanym `platform_id`, pozycją `x` oraz `definition_id`.
   - **Reguła pierwszeństwa `sprite_id`**: Jeśli obiekt w scenie posiada jawne pole `sprite_id`, ma ono pierwszeństwo przed wpisem w `definitions.json`. Jeśli obiekt nie ma `sprite_id`, kompilator pobiera je z katalogu `definitions.json`. Brak obu skutkuje natychmiastowym błędem kompilacji.
   - **Ograniczenia rozmieszczenia**:
     - Maksymalnie 3 wrogów w jednej strefie międzyplatformowej (`MAX_ENEMIES_PER_ZONE = 3`).
     - Maksymalnie 6 wrogów (`MAX_ENEMIES_TOTAL = 6`) oraz 6 sekretów (`MAX_SECRETS_TOTAL = 6`) na scenę.
     - Tylko jeden sekret z daną zależnością (`dependency`) na dane pasmo platform.

4. **Weryfikacja i budowanie (`make all`)**:
   - Uruchom `make all`. Potok automatycznie:
     1. Zbada faktyczne użycie każdego sprite'a we wszystkich scenach z `scenes/scenes.json`:
        - Użyty tylko jako wróg -> format `player` (1 bpp, bit 7 = lewy piksel).
        - Użyty tylko jako sekret -> format `missiles` (5. gracz, M0..M3).
        - Użyty w obu rolach -> błąd `SpriteValidationError` z wykazem konfliktów.
        - Nieużywany -> domyślny format `missiles` z informacją w logu.
     2. Wygeneruje manifest `gen/sprites_manifest.json` oraz kod asemblera `gen/sprites_data.asm`.
     3. Kompilator scen `compile_scenes.py` zweryfikuje spójność: wróg musi wskazywać format `player`, a sekret format `missiles`.
     4. `check_memory.py` zweryfikuje rezerwę pamięci segmentu `$7A00-$7FFF` przed tilesetem `$8000`.

5. **Znaczenie komunikatów błędów**:
   - `Błąd w scenie ...: obiekt ... nie ma przypisanego sprite_id`: Obiekt sceny nie ma pola `sprite_id`, a jego typ w `definitions.json` nie posiada domyślnego `sprite_id`.
   - `Błąd: konflikt ról dla sprite ID ...`: Ten sam sprite został przypisany jednocześnie do wroga (Player) i sekretu (Pociski).
   - `Błąd: powtórzone ID sprite'a ...`: Dwa sprite'y w plikach wejściowych mają taki sam identyfikator numeryczny.
   - `Błąd ...: sprite ... ma szerokość ... != 8 lub wysokość ... poza zakresem 1..20`: Naruszenie wymiarów GTIA/PMG (wysokość strefy wynosi 20 linii skanowania).
   - `Błąd ...: przekroczono limit maksymalnie 3 wrogów w strefie`: Do jednego pasma przypisano 4 lub więcej wrogów (brak wolnych kanałów sprzętowych Players 1-3).
   - `Błąd ...: wróg ... wskazuje sprite ID ... skompilowany w formacie 'missiles'`: Niezgodność ról manifestu wykryta w kompilatorze scen.

### Wdrożone zmiany techniczne

- **Pojedyncze źródło prawdy (`scripts/sprite_roles.py`)**:
  - Utworzono moduł implementujący `resolve_object_sprite_id` (priorytet: obiekt sceny > katalog `definitions.json` > `SpriteValidationError`).
  - Zaimplementowano `determine_sprite_roles_from_scenes` analizującą wszystkie sceny manifestu i wykrywającą konflikty ról między wrogami i sekretami.
  - Zdefiniowano stałe projektowe: `MAX_ZONE_SPRITE_HEIGHT = 20`, `MAX_ENEMIES_PER_ZONE = 3`, `MAX_ENEMIES_TOTAL = 6`, `MAX_SECRETS_TOTAL = 6`.
  - Zaimplementowano `validate_sprite_definition_data` (szerokość 8, wysokość 1..20, znaki binarne, spójność klatek) oraz `check_sprite_id_uniqueness`.
- **Kompilator sprite'ów (`scripts/compile_sprites.py`)**:
  - Dodano obsługę flag `--scenes` oraz `--manifest-out`.
  - Generowanie manifestu `gen/sprites_manifest.json` zawierającego metadane, format (`player` / `missiles`), wymiary, klatki i rozmiary buforów.
  - Wykrywanie nieużywanych plików `*.sprite.json` w `sprites/` (wypisywanie ostrzeżenia bez usuwania).
  - Pakowanie danych sprite'ów w formacie zależnym od roli wynikającej ze scen.
- **Kompilator scen (`scripts/compile_scenes.py`)**:
  - Zastąpiono ad-hoc logikę pobierania sprite'ów wywołaniem `resolve_object_sprite_id`.
  - Dodano weryfikację formatu sprite'a z manifestu (`player` dla wrogów, `missiles` dla sekretów) jako drugą linię obrony.
  - Dodano sprawdzanie limitu 3 wrogów na strefę oraz łącznych limitów na scenę.
- **Potok budowania (`Makefile`)**:
  - Dodano zależność reguły `$(SPRITES_ASM)` od manifestu scen, plików scen oraz `scripts/sprite_roles.py`.
  - Przekazano parametry `--scenes $(SCENES_MANIFEST)` i `--manifest-out $(SPRITES_MANIFEST)`.
- **Walidacja pamięci (`scripts/check_memory.py`)**:
  - Zdefiniowano `TYPICAL_SPRITE_COST = 44` bajty (20 B/klatkę * 2 klatki + 4 B wskaźniki).
  - Wypisywanie rezerwy w segmencie `$7A00-$7FFF` przed tilesetem `$8000` (obecnie 50 bajtów wolnych).
  - Zgłaszanie błędu kompilacji, jeśli rezerwa spadnie poniżej kosztu typowego sprite'a (< 44 B).
- **Zestaw testów automatycznych (`tests/test_enemy_sprites_bitmap.py`, `tests/test_secret_row_constraints.py`)**:
  - Rozszerzono `test_enemy_sprites_bitmap.py` o 11 testów: parametryzowana weryfikacja wszystkich scen/obiektów z niezależnym modelem referencyjnym, regresja bajt-w-bajt sekretów, syntetyczne testy przypadków brzegowych (a-h) w `tmp_path`, oraz test zgodności manifestu z kodem ASM.
  - Zaktualizowano mocki w `test_secret_row_constraints.py` o `sprite_id`.
  - Wszystkie 497 testów w projekcie przechodzi pomyślnie.

## [2026-10-21] - Synchronize Test Harnesses with Scene Editor Changes (01-Forest Platforms & Objects)

- **Test Harness Dynamic Synchronization ([tests/test_compile_scenes.py](tests/test_compile_scenes.py), [tests/test_dli_system.py](tests/test_dli_system.py), [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py), [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - Following edits in `atari-scene-editor`, `platform-012` was resized from 16 px to 24 px (`x=104`), changing pas 3 PMG width patterns to `$F0` (16 px) and `$C0` (8 px).
  - Synchronized expected PMG pattern tables in [tests/test_compile_scenes.py](tests/test_compile_scenes.py) and [tests/test_dli_system.py](tests/test_dli_system.py).
  - Updated enemy speed and position assertions in [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py) to match new scene definitions (Enemy 0 medium at x=120, Enemy 1 slow at x=5, Enemy 2 slow at x=107).
  - Replaced hardcoded enemy and secret collision test coordinates with dynamic table lookups (`SECRETS_X`, `ENEMIES_X`, `ENEMIES_PMG_Y`).
  - Full test suite passing (490 tests), `make all` and `check_memory` validated successfully.

## [2026-10-21] - Fix Enemy Sprite Packing Format (1 bpp Player Bitmap vs 5th Player Missiles)

- **Diagnostic & Root Cause Analysis ([scripts/compile_sprites.py](scripts/compile_sprites.py), [tests/test_enemy_sprites_bitmap.py](tests/test_enemy_sprites_bitmap.py))**:
  - Confirmed via red test that enemy sprites compiled in `--mode missiles` were packed using `pack_row_to_5th_player_missiles` (2-bit pairs for M0..M3), causing row `"10010000"` of Azathoth (Sprite 4) to yield byte `$06` (`%00000110`) instead of `$90` (`%10010000`).
  - When copied to `PMG_PLAYER1..3`, GTIA rendered pixels on the right edge of Player channels instead of their intended shape.
  - Secrets (Gold Key, Ladder, CD) utilize 5th player missile memory (`PMG_MISSILES`) and require missile packing, whereas enemies displayed on Players 1..3 require standard 1 bpp Player bitmaps (bit 7 = leftmost pixel).
- **Per-Sprite Format Selection & Zero-RAM Headroom Impact ([scripts/compile_sprites.py](scripts/compile_sprites.py), [Makefile](Makefile))**:
  - Analyzed memory constraints: Render tables segment (`$7A00 - $7FCD`) had only 50 bytes of headroom before the Mode E tileset at `$8000`. Duplicating both formats for all sprites would have added ~426 bytes, causing a fatal segment overlap with `$8000`.
  - Implemented per-sprite format selection in [scripts/compile_sprites.py](scripts/compile_sprites.py) via `--definitions`: sprites mapped to enemies in `definitions.json` are packed in Player format (`pack_row_to_player_bitmap`), while secret sprites retain missile packing (`pack_row_to_5th_player_missiles`).
  - Added `$(SCENES_DEFINITIONS)` dependency to `$(SPRITES_ASM)` in [Makefile](Makefile).
  - Net RAM growth: exactly 0 bytes (370 bytes of frame data preserved, 2,862 bytes headroom below `$C000` retained).
- **Definitions Cleanup & Missing Sprite Reporting ([scenes/definitions.json](scenes/definitions.json))**:
  - Reverted artificial fallback `sprite_id: 4` from enemy definitions 2..5 (Nyarlathotep, Yog-Sothoth, Shub-Niggurath, Hastog), restoring strict validation requiring each enemy type to have an explicit or defined sprite.
  - Retained `sprite_id: 4` for Enemy 1 (Azathoth).
- **Automated Verification & Test Harnesses ([tests/test_enemy_sprites_bitmap.py](tests/test_enemy_sprites_bitmap.py))**:
  - Created automated test harness `tests/test_enemy_sprites_bitmap.py`:
    - Verified Azathoth row 0 renders as `$90` in PMG RAM across all scenes and enemy slots.
    - Verified independent reference calculation from JSON against memory after `enemies_init` and `enemies_update`.
    - Enforced byte-for-byte regression checks on Secrets missile encoding across all frames.
    - Verified negative tests for missing/invalid sprite IDs and frame stride limits.
  - Full suite passed (490 tests), `make all` and `check_memory` validated successfully.

## [2026-10-21] - Fix PMG Horizontal Streaks Under Enemies and Secrets (DLI Transition Windows)

- **Diagnostic & Root Cause Analysis ([scripts/compile_scenes.py](scripts/compile_scenes.py), [engine/dli.asm](engine/dli.asm))**:
  - Proved via empirical PMG scanline dump that horizontal colored streaks of quad width (x4) matching enemy and secret colors were caused by sprites overlapping the 3-scanline DLI pre-pas transition window (`p_base - 3 .. p_base - 1`).
  - DLI triggers on line 6/22/38/54/70/86 (scanline `p_base - 3`) and sets `SIZEP1..3 = 3`, platform `HPOSP1..3`, and `SIZEM` during Faza A before waiting 3 `WSYNC` cycles.
  - Previous `pmg_y` formulas placed 20-line enemies at `p_base - 20 .. p_base - 1` and 16-line secrets at `p_base - 18 .. p_base - 3`, causing bottom sprite rows (rows 17..19 of enemies, row 15 of secrets) to be rendered at quad width using platform coordinates.
  - Flickering was caused by enemy horizontal motion altering the raster beam timing relative to mid-scanline `HPOS` writes and animation frame cycling.
  - The appearance of enemies "floating" above platforms was caused by their bottom 3 rows being torn away and rendered across the platform below.
- **Compiler Geometric Realignment & Invariant Enforcement ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Realigned `pmg_y = max(0, p_base - spr_h - 3)` for both enemies and secrets, placing the bottom sprite scanline precisely at `p_base - 4`.
  - Enforced a 3-scanline clean zero gap (`p_base - 3 .. p_base - 1`) for DLI Faza A register setup and 1 clean guard scanline (`p_base - 24`) for DLI Faza C palette/size restoration.
  - Added build-time height validation rejecting any enemy or secret sprite exceeding the maximum safe zone height of 20 scanlines with descriptive error messages.
- **PMG Memory Cleanliness on Scene Entry ([engine/enemies.asm](engine/enemies.asm), [engine/secrets.asm](engine/secrets.asm), [engine/dli.asm](engine/dli.asm))**:
  - Updated `enemies_init` and `secrets_init` to clean up all `MAX_ENEMIES` and `MAX_SECRETS` slots and reset `_active` flags on scene change.
  - Updated `dli_init` to index platform patterns dynamically by `active_scene_id`.
- **Automated Verification & Test Harnesses ([tests/test_scanline_pmg_invariants.py](tests/test_scanline_pmg_invariants.py), [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py), [tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Implemented red/green scanline simulator test suite `tests/test_scanline_pmg_invariants.py` enforcing strict zero bytes in all transition and guard scanlines for all scenes and verifying oversized sprite rejection.
  - Added `test_dli_init_scene1_patterns` to `tests/test_dli_system.py` verifying dynamic pattern loading for Scene 1.
  - Updated existing py65 runtime test harnesses to use dynamic table lookups for `pmg_y`.
  - Full project test suite passed cleanly (486 passed), with `make all` and `check_memory.py` validating 2,862 bytes headroom below `$C000`.

## [2026-10-21] - Scene Enemies Implementation: Sprite Linkage, Speeds, Strategies & 50-Frame Pause

- **Enemy-to-Sprite Validation & Pipeline ([scripts/compile_scenes.py](scripts/compile_scenes.py), [scenes/definitions.json](scenes/definitions.json))**:
  - Enforced mandatory sprite linkage for every enemy placed in a scene; verified against definition `sprite_id` fallback and valid IDs in `sprites/objects.sprite.json`.
  - Added strict validation raising `ValueError` when an enemy has missing or non-existent `sprite_id`.
  - Assigned default `sprite_id: 4` (Azathoth) to enemy definitions 1..5 in [scenes/definitions.json](scenes/definitions.json).
  - Extended [scripts/compile_scenes.py](scripts/compile_scenes.py) with `SceneEnemyData` model, platform bound clamping (`min_x = plat_x`, `max_x = plat_x + plat_w - 8`), PMG scanline calculation (`pmg_y = 32 + plat_y * 2 - spr_h`), zone mapping (`(plat_y - 8) // 16`), and hardware player channel assignment (0..2 for Players 1..3).
  - Emitted per-scene Structure-of-Arrays (SoA) tables (`scene_{sym}_enemy_*`) and master pointer tables (`scene_enemy_count`, `scene_enemy_*_lo/hi`) into [gen/scenes_data.asm](gen/scenes_data.asm).
- **6502 Enemies Runtime Engine ([engine/enemies.asm](engine/enemies.asm))**:
  - Implemented Structure-of-Arrays state arrays (`enemies_count`, `_active`, `_def_id`, `_sprite_id`, `_min_x`, `_max_x`, `_x`, `_pmg_y`, `_height`, `_frame_dur`, `_frame_count`, `_speed`, `_strategy`, `_dir`, `_color`, `_channel`, `_zone`, `_timer`, `_frame_idx`, `_speed_timer`, `_pause_timer`).
  - Implemented `enemies_init`: clears previous enemy PMG scanlines, copies active scene tables from ROM pointers, renders initial sprite frames into `PMG_PLAYER1..3`, and initializes hardware `HPOSP1..3` via DLI tables (`dli_zone_hpos_p1..3`, `dli_z0_hpos_p1..3`).
  - Implemented `enemies_update`:
    - Handles sprite animation frame advancement and PMG rewriting.
    - Handles movement speed countdown: `slow` (interval 4 frames), `medium` (interval 2 frames), `fast` (interval 1 frame).
    - Implemented platform patrol movement for strategies: `stationary` (0), `left_right` (1), `right_left` (2), `left_pause_right` (3), `right_pause_left` (4).
    - Enforced initial direction from strategy (`left_right` and `left_pause_right` start left with `dir = 1`; `right_left` and `right_pause_left` start right with `dir = 0`).
    - Enforced 50-frame pause (1 second at 50 Hz PAL) on boundary hits for `left_pause_right` and `right_pause_left` before executing reverse phase.
    - Automatically updates DLI horizontal position tables (`48 + x`) across both double buffers.
  - Implemented `enemies_check_player_collision`: detects bounding box overlap (`abs(player_x - enemies_x) < 8` and vertical span overlap) and triggers `player_handle_death`.
- **System & Memory Map Integration ([main.asm](main.asm), [scenes/game.asm](scenes/game.asm), [Makefile](Makefile))**:
  - Included [engine/enemies.asm](engine/enemies.asm) in build chain and [main.asm](main.asm).
  - Reorganized segments across `$4000-$4FFF` and `$5000-$5FFF` blocks to accommodate enemy code/tables while preserving 100% ascending order, non-overlapping segments, and remaining below `$C000` with 2,891 bytes headroom.
  - Wired `enemies_init` into `game_init` and `enemies_update` + `enemies_check_player_collision` into `@do_playing` in [scenes/game.asm](scenes/game.asm).
- **Automated Verification & Py65 Test Suite ([tests/test_enemies_runtime.py](tests/test_enemies_runtime.py))**:
  - Created 8 automated tests in [tests/test_enemies_runtime.py](tests/test_enemies_runtime.py) verifying sprite_id absence/invalidity rejection, initialization in PMG memory, slow/medium/fast frame intervals, 50-frame pause countdown, boundary bouncing, and player collision death triggering.
  - Full project test suite passed cleanly (482 passed).

## [2026-10-21] - Atari Logo Character Codes in JSON (title/title.json)

- **Logo Data Source ([title/title.json](title/title.json))**:
  - Defined Atari logo grid in [title/title.json](title/title.json) as a fixed 5-column × 4-row matrix (20 character screen codes, 0–127, from `intro_font`).
  - Screen code 0 represents a space / blank glyph. Values are restricted to valid font screen codes (0..127) and arranged row-by-row matching the visual logo layout.
- **Python Compilation Tool ([scripts/convert_title_logo.py](scripts/convert_title_logo.py))**:
  - Implemented standalone Python conversion script [scripts/convert_title_logo.py](scripts/convert_title_logo.py) generating MADS include file [gen/title_logo.inc](gen/title_logo.inc).
  - Validates JSON existence, structure, types (strict integer rejection of floats, strings, booleans), bounds (0..127), and fixed grid geometry (5 cols × 4 rows) with informative Polish error messages.
  - Generates `TITLE_LOGO_COLS = 5`, `TITLE_LOGO_LINES = 4`, and formatted `title_logo_codes:` `.byte` statements.
- **Build Pipeline Integration ([Makefile](Makefile))**:
  - Added build target rule `gen/title_logo.inc` from `title/title.json` and `scripts/convert_title_logo.py`.
  - Registered `$(TITLE_LOGO_INC)` under `assets` and as a dependency for `$(TARGET)` (`call_of_the_wintermon.xex`).
  - Rebuilding is automatically handled via `make` / `make assets` / `make all`.
- **Title Screen Assembly Integration ([scenes/title.asm](scenes/title.asm))**:
  - Replaced manual 20-byte `title_logo_codes` table and top-level equates with `icl 'gen/title_logo.inc'`.
  - Retained compile-time bounds and dimension assertions (`TITLE_LOGO_COLS`, `TITLE_LOGO_OFFSET`, table size).
  - Maintained 100% binary equivalence in user RAM and memory map.
- **Test Suite & Integration Verification ([tests/test_title_logo_json.py](tests/test_title_logo_json.py), [tests/test_title_text.py](tests/test_title_text.py))**:
  - Updated [tests/test_title_text.py](tests/test_title_text.py) to read logo screen codes dynamically from [title/title.json](title/title.json).
  - Created 22 new tests in [tests/test_title_logo_json.py](tests/test_title_logo_json.py) covering successful conversion, boundary values, error diagnostics on invalid inputs, and binary integration verification against the compiled XEX image.

## [2026-10-21] - Fix ANTIC DL_VSCROL on Second Line of Vertical Scroll Window

- **Display List VSCROL Geometry ([main.asm](main.asm))**:
  - Removed `DL_VSCROL` from the second line of the vertical scroll window: changed from `.byte DL_MODE_2 | DL_VSCROL` to `.byte DL_MODE_2`.
  - In ANTIC hardware, a vertical scroll zone begins with the first mode line having `DL_VSCROL` ($8 - V$ scanlines rendered from $V$ to 7) and terminates with the first mode line without `DL_VSCROL` (the buffer line, rendered from scanline 0 to $V$, $V + 1$ scanlines).
  - Removing `DL_VSCROL` from the second line guarantees a constant physical window height of $(8 - V) + (V + 1) = 9$ scanlines across all $V \in [0, 7]$, eliminating expansion to $16 - V$ scanlines.
  - Overall Display List scanline count remains constant at exactly 200 scanlines.
- **Documentation & Geometry Comments ([scenes/title.asm](scenes/title.asm), [main.asm](main.asm))**:
  - Updated architectural comments to document that the terminating line without `DL_VSCROL` is truncated to $V + 1$ scanlines as the buffer line.
- **Test Suite Updates ([tests/test_title_vscroll.py](tests/test_title_vscroll.py), [tests/test_title_text.py](tests/test_title_text.py))**:
  - Updated `test_dlist_title_exact_instruction_sequence_and_height` in [tests/test_title_text.py](tests/test_title_text.py) to assert `mem[pc] == DL_MODE_2`.
  - Updated `test_dlist_title_vscroll_instructions_and_properties` in [tests/test_title_vscroll.py](tests/test_title_vscroll.py) to assert `second_line_inst == DL_MODE_2` and verified that exactly one mode instruction in the entire Display List contains `DL_VSCROL`.


## [2026-10-21] - Fix Text Visibility Below Title Screen Vertical Scroll Window

- **Below-Window Black Palette Configuration ([scenes/title.asm](scenes/title.asm))**:
  - Defined constants `TITLE_BELOW_PF1 = $00` and `TITLE_BELOW_PF2 = $00` for color registers after the vertical scroll window.
  - In `dli_title_scroll`: on the first scanline after the 9-scanline window gradient (following the final `WSYNC`), sets `COLPF1 = TITLE_BELOW_PF1` ($00), `COLPF2 = TITLE_BELOW_PF2` ($00), and `COLBK = $00` (8 additional cycles, zero extra WSYNCs), preventing any residual text below the window from being rendered against bright Mode D/E restoration colors.
  - Hardware registers remain black until VBI / next frame's first DLI.
- **Display List Tail Verification ([main.asm](main.asm))**:
  - Verified Display List tail instructions at `$6074`–`$6076`: strictly contains blank margin instructions (`DL_BLANK1`, `DL_BLANK8`, `DL_BLANK3`) followed by `DL_JVB dlist_title`.
- **Test Suite Updates ([tests/test_title_vscroll.py](tests/test_title_vscroll.py), [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py))**:
  - Updated `test_dli_title_scroll_execution_and_clean_exit` and `test_title_scroll_rainbow_dli` to assert that `COLPF1 == TITLE_BELOW_PF1`, `COLPF2 == TITLE_BELOW_PF2`, and `COLBK == $00` upon completing the handler.
  - All 452 unit and py65 integration tests passed in `make all`.

## [2026-10-21] - Vertical Scroll Window (ANTIC Mode 2 VSCROL) on Title Screen

- **Vertical Scroll Data Compilation Pipeline ([scripts/compile_title_vscroll.py](scripts/compile_title_vscroll.py), [Makefile](Makefile))**:
  - Implemented `compile_title_vscroll.py` compiling non-empty lines from [scroll/title.txt](scroll/title.txt) into 40-byte centered, space-padded screen code lines [gen/title_vscroll_data.asm](gen/title_vscroll_data.asm).
  - Shortened GitHub repo URL in [scroll/title.txt](scroll/title.txt) to 37 characters (`github.com/grzes71/call-of-the-wintermon`) to conform to the 40-character playfield width constraint; added build-time assertion raising `ValueError` and exit code 1 if any line exceeds 40 characters.
  - Generates `TITLE_VS_COUNT = 4`, `title_vs_lines` array (N × 40 bytes), and Structure-of-Arrays pointer tables `title_vs_lines_ptr_lo` / `title_vs_lines_ptr_hi`.
  - Updated [Makefile](Makefile) with `TITLE_VSCROLL_SRC` / `TITLE_VSCROLL_ASM` rules and dependencies, removing obsolete horizontal scroll text artifacts.
- **Display List VSCROL Geometry ([main.asm](main.asm))**:
  - Replaced single-line HSCROL instruction with 2 consecutive ANTIC Mode 2 lines with `DL_VSCROL` (`DL_MODE_2 | DL_LMS | DL_VSCROL title_vs_buf` and `DL_MODE_2 | DL_VSCROL`).
  - Total Display List height is exactly 200 scanlines (window contributes constant 9 scanlines: `8 - VSCROL + VSCROL + 1`), total size 122 bytes (`$6000`–`$6079`, well within `$6000`–`$60FF` 1 KB page limit).
  - Kept exactly 5 DLI bits across the Display List; scroll window contains no HSCROL or extra DLI bits.
- **Vertical Scroll State Machine & DLI Handler ([scenes/title.asm](scenes/title.asm))**:
  - Replaced horizontal scroll variables with vertical scroll state variables: `title_vs_pos` (p, 7..15), `title_vs_state` (IN=0, HOLD=1, OUT=2, PAUSE=3), `title_vs_timer`, `title_vs_index`, and `title_vs_ptr`.
  - Configured PAL 50 Hz timings: `TITLE_VS_FRAMES_PER_STEP = 3` (24 frames for 8 scanlines in/out), `TITLE_VS_HOLD_FRAMES = 200` (4 seconds), `TITLE_VS_PAUSE_FRAMES = 100` (2 seconds), with compile-time 8-bit bounds assertions `<= 255`.
  - Implemented `update_title_vscroll`: steps `p` 7→15 in `IN`, holds at 15 in `HOLD`, steps 15→7 in `OUT`, swaps message in L2 (`title_vs_buf + 80`) via `title_vs_load_message` on reaching hidden state `p = 7` (wrapping after N messages), and pauses for 100 frames in `PAUSE`.
  - Updates hardware `VSCROL = p & 7` and DL LMS operand `title_dl_vs_addr` (`title_vs_buf` for `p < 8`, `title_vs_buf + 40` for `p >= 8`) atomically in the same frame.
  - In `title_init`: clears 120-byte buffer `title_vs_buf` (`$4000`–`$4077`), sets `p = 7`, `VSCROL = 7`, LMS = `title_vs_buf`, loads message 0 into L2, and sets state to `IN`.
  - In `title_run`: executes `update_title_vscroll` once per frame; resets `VSCROL = 0`, `HSCROL = 0`, `NMIEN = $40` upon fire button or keypress exit.
  - In `dli_title_scroll`: removed all `HSCROL` operations; adapted rainbow gradient to span 9 scanlines (`$C0, $C2, $C4, $C6, $C6, $C4, $C2, $C0, $C0`), restoring Mode D/E `COLPF1` and `COLPF2` on the following blank scanline.
- **Memory Map & Documentation Updates ([scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py), [manifest.yaml](manifest.yaml))**:
  - Allocated 120-byte buffer `title_vs_buf` at `$4000`–`$4077` and compiled text lines at `$4078`–`$4117`.
  - Updated segment identifiers to `Title Vertical Scroll VRAM & Text` in memory checkers and visual map generators.
  - Documented asset pipeline in [manifest.yaml](manifest.yaml).
- **Unit and py65 Emulation Test Harnesses ([tests/test_title_vscroll.py](tests/test_title_vscroll.py), [tests/test_title_text.py](tests/test_title_text.py), [tests/test_title_scroll.py](tests/test_title_scroll.py), [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py))**:
  - Created [tests/test_title_vscroll.py](tests/test_title_vscroll.py) testing source text bounds, compile-time error rejection on lines > 40 chars, DL instructions/scanlines, initial state, full state machine frame simulation across all messages and wrap, 9-scanline DLI gradient without HSCROL, and exit cleanup.
  - Updated [tests/test_title_text.py](tests/test_title_text.py) for 200 scanlines, 122 bytes, and 2-line Mode 2 VSCROL sequence.
  - Updated [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py) for 9-scanline rainbow DLI.
  - Removed legacy horizontal scroll emulation tests from [tests/test_title_scroll.py](tests/test_title_scroll.py).
  - All 452 unit and py65 tests passed in `make all`; memory check verified 4,081 bytes of headroom below `$C000`.

## [2026-10-21] - Procedural Atari Logo, 12-Value DLI Colors, and Relocated Scroller

- **Atari Logo Data & Procedural Generation ([scenes/title.asm](scenes/title.asm))**:
  - Defined 20-byte logo screen codes table `title_logo_codes` (4 lines × 5 characters from `intro_font`):
    - Line 0: `$00, $7D, $7E, $7F, $00`
    - Line 1: `$00, $7C, $50, $60, $00`
    - Line 2: `$4B, $4C, $4D, $4E, $4F`
    - Line 3: `$5B, $5C, $5D, $5E, $5F`
  - Sub-allocated 1,280 bytes in `GAME_VRAM` at `$33C0`–`$38BF` (`title_text_logo`) contiguous with prior title buffers.
  - Implemented `title_generate_logo` invoking `title_text_generate` 4 times with symmetric centering (`x_offset = 15`, width = 10 bytes).
  - Added compile-time MADS bounds assertions for logo dimensions, offset, code table length, and buffer termination.
  - Expanded `title_init` overlay clearing from 960 bytes to exactly 2,240 bytes (`$3000`–`$38BF`) while leaving `$38C0+` untouched.
- **12-Value DLI Color Table & Extended Chain ([scenes/title.asm](scenes/title.asm))**:
  - Added logo color constants `TITLE_LOGO_PF0 = $24` (dark red), `TITLE_LOGO_PF1 = $2C` (bright red), `TITLE_LOGO_PF2 = $28` (medium red).
  - Expanded `title_row_colors` to 12 bytes in RAM (offset 9 for logo).
  - Implemented `dli_title_color_logo` (49 cycles, writes `COLPF0`, `COLPF1`, `COLPF2`) and re-chained: `call` → `of_the` → `winter` → `logo` → `scroll` → `call`.
- **Display List Restructuring ([main.asm](main.asm))**:
  - Replaced 110-scanline padding with: 8-scanline spacing DLI (`DL_BLANK8 | DL_DLI`), 64-scanline logo in ANTIC Mode D (`DL_MODE_D | DL_LMS title_text_logo` + 31× `DL_MODE_D`), and 8-scanline spacing margin (`DL_BLANK8`).
  - Total Display List height reduced to 199 scanlines (within 240-scanline limit), with scroller starting at scanline 179 directly under the logo.
  - Total DL size is 121 bytes (within `$6000`–`$6078`). Exactly 5 DLI instructions across the Display List.
- **py65 Emulation & Integration Tests ([tests/test_title_text.py](tests/test_title_text.py))**:
  - Added `test_logo_codes_and_generation` verifying byte-by-byte match of all 1,280 bytes with independent Python reference, centering, zero margins, and space rendering.
  - Updated clearing test for 2,240 bytes with sentinels at `$38C0`–`$38FF`.
  - Updated Display List test for 199 scanlines, 121 bytes, and exactly 5 DLI bits.
  - Updated color table tests for 12 bytes and simulated the full 5-DLI frame chain.
  - All 449 unit and py65 tests passed in `make all` with 4,365 bytes of headroom below `$C000`.

## [2026-10-20] - 2+4+2 Glyph Conversion and 9-Value DLI Color Table

- **2+4+2 Glyph-to-2bpp Conversion ([scenes/title.asm](scenes/title.asm))**:
  - Replaced the 4+4 LUT mapping with a 2+4+2 bit-per-glyph mapping:
    - Bits 7–6 (pixels 0–1): `1 → 10` (`COLPF1`).
    - Bits 5–2 (pixels 2–5): `1 → 11` (`COLPF2`).
    - Bits 1–0 (pixels 6–7): `1 → 01` (`COLPF0`).
    - Bit `0` maps strictly to `00` (`COLBK`).
  - Updated explicit 16-byte lookup tables `title_text_lut_hi` and `title_text_lut_lo`.
- **Expanded DLI Playfield Colors (9 Values) ([scenes/title.asm](scenes/title.asm))**:
  - Added new default color constant `TITLE_COLOR_PF2_TEXT = $EE` (contrasting bright blue-white).
  - Defined 9 color constants (`TITLE_CALL_PF0/PF1/PF2`, `TITLE_OFTHE_PF0/PF1/PF2`, `TITLE_WINTER_PF0/PF1/PF2`).
  - Expanded `title_row_colors` to 9 bytes in RAM (`PF0`, `PF1`, `PF2` per title line).
  - Expanded DLI handlers `dli_title_color_call`, `dli_title_color_of_the`, and `dli_title_color_winter` to write `COLPF0`, `COLPF1`, and `COLPF2` (49 cycles each, well within the 114-cycle blank line budget).
  - Verified `COLPF2` isolation: `dli_title_scroll` sets `COLPF2 = $C0` at cycle 6 of scanline 0 of Mode 2 before pixel graphics rendering begins; preceding blank scanlines render background black (`COLBK = $00`), ensuring no color bleed onto the scroll line.
- **Font Column Usage & py65 Test Suite ([tests/test_title_text.py](tests/test_title_text.py))**:
  - Analyzed `intro_font` column usage for all title characters (`CALL`, `OF THE`, `WINTERMON`): verified that all 3 color bands (left: cols 0–1, center: cols 2–5, right: cols 6–7) contain active pixels across all characters.
  - Implemented independent `conv(b)` reference function in Python and verified equivalence against memory LUTs for all 256 byte values and test vectors.
  - Added structural pixel band verification replacing the legacy pair test.
  - Updated DLI handler tests to check 9-byte color vectors, 49 cycles, and allowed writes to `COLPF0`, `COLPF1`, `COLPF2`, and `VDSLST`.
  - All 448 automated unit and py65 tests and memory validation checks passed cleanly in `make all`.

## [2026-10-20] - Separate Colors (COLPF0/COLPF1) per Title Line via DLI

- **Title Screen Display List ([main.asm](main.asm))**:
  - Added `DL_DLI` (`$80`) bit to the 3 blank lines (`DL_BLANK8 | DL_DLI` = `$F0`) directly preceding each of the three title lines (`CALL`, `OF THE`, `WINTERMON`).
  - Total DLI count in `dlist_title` is now exactly 4 (3 blank line color DLIs + 1 marquee scroll line prolog DLI).
  - Maintained overall height (229 scanlines), binary size (99 bytes), and LMS addresses without modification.
- **Color Tables & Self-Resetting DLI Chain ([scenes/title.asm](scenes/title.asm))**:
  - Defined 6 color constants (`TITLE_CALL_PF0/PF1`, `TITLE_OFTHE_PF0/PF1`, `TITLE_WINTER_PF0/PF1`) defaulting to `$C4` / `$CA`.
  - Added 6-byte runtime-writable RAM table `title_row_colors` at `$41DC` (outside VRAM, scroll buffers, and DLI double buffers).
  - Implemented 3 lightweight DLI handlers (`dli_title_color_call`, `dli_title_color_of_the`, `dli_title_color_winter`), each executing in exactly 41 cycles without `WSYNC` (during blank lines with no playfield DMA) and chaining `VDSLST` to the next handler.
  - Updated `dli_title_scroll` to self-reset `VDSLST` back to `dli_title_color_call` at the end of every frame.
  - Updated `title_init` and `title_run` to point `VDSLST` to `dli_title_color_call`.
- **Automated Verification ([tests/test_title_text.py](tests/test_title_text.py), [tests/test_title_scroll.py](tests/test_title_scroll.py))**:
  - Added tests verifying exactly 4 DLI instructions in `dlist_title` at offsets 2, 13, 24, and 88.
  - Added parameterized test verifying color pair loading from `title_row_colors` into `COLPF0` / `COLPF1` and `VDSLST` progression across the entire chain.
  - Verified cycle counts (41 cycles each) and strict register / memory isolation (A, X, Y preserved; only `COLPF0`, `COLPF1`, `VDSLST` modified).
  - Verified full-frame 4-interrupt simulation and `title_run` fallback reset.
  - All 448 automated tests and memory architecture checks passed cleanly in `make all`.

## [2026-10-20] - External Title Text Compilation & Dynamic Centering

- **Data Compiler & Pipeline ([scripts/compile_title_text.py](scripts/compile_title_text.py), [Makefile](Makefile), [manifest.yaml](manifest.yaml))**:
  - Implemented `scripts/compile_title_text.py` converting lines from `texts/title.txt` into Atari ANTIC internal screen codes and automatically calculating symmetric horizontal centering offsets (`offset = (40 - length * 2) // 2`).
  - Generates `gen/title_text_data.asm` defining line lengths, centering offsets, bounds validation checks, and screen code tables with backward-compatible symbol aliases (`TITLE_CALL_*`, `TITLE_OF_THE_*`, `TITLE_WINTERMOON_*`).
  - Added `TITLE_TXT_SRC` / `TITLE_TXT_ASM` targets and prerequisites to `Makefile` and registered the new compiler script and text asset in `manifest.yaml`.
- **Title Screen Engine Integration ([scenes/title.asm](scenes/title.asm))**:
  - Removed hardcoded title line lengths and offsets from `scenes/title.asm` in favor of including `gen/title_text_data.asm`.
  - Display generator seamlessly renders any three title lines loaded from `texts/title.txt` (currently: `CALL` at offset 16, `OF THE` at offset 14, `WINTERMON` at offset 11).
- **Automated Verification ([tests/test_title_text.py](tests/test_title_text.py))**:
  - Updated test suite to dynamically parse `texts/title.txt`, verifying screen code memory tables, character counts, centering zero-margins, and buffer matching against reference model.
  - All 442 automated tests and memory architecture checks pass cleanly in `make all`.

## [2026-10-20] - Dual-Tone 2bpp Glyph Conversion for Title Text

- **Dual-Tone 2bpp Conversion Tables & Generator ([scenes/title.asm](scenes/title.asm))**:
  - Implemented dual-tone 2bpp glyph conversion where high nibble (bits 7-4, left 4 pixels) maps `0 -> 00`, `1 -> 10` (color `COLPF1`), and low nibble (bits 3-0, right 4 pixels) maps `0 -> 00`, `1 -> 01` (color `COLPF0`).
  - Added explicit 16-byte tables `title_text_lut_hi` (`$00, $02, ..., $AA`) and `title_text_lut_lo` (`$00, $01, ..., $55`), satisfying `lut_lo[n] == lut_hi[n] >> 1`.
  - Updated `title_text_generate` loop so the first byte of each destination pair reads `title_text_lut_hi,x` and the second byte reads `title_text_lut_lo,x`.
  - Added named constant `TITLE_COLOR_PF0 = $C4` (dark forest green) and initialized `COLOR0` and `COLPF0` in `title_init`, ensuring high contrast against black background (`COLBK = $00`) and clear distinction from `COLPF1 = $CA`.
- **Automated Verification ([tests/test_title_text.py](tests/test_title_text.py))**:
  - Updated Python test suite with independent mathematical reference formulas `hi(n)` and `lo(n)`.
  - Verified LUT memory contents, `lut_lo[n] == lut_hi[n] >> 1` relationship, and all test vectors (`$00`, `$FF`, `$F0`, `$0F`, `$9A`, `$81`).
  - Added `test_pixel_patterns_and_no_11_pairs` asserting left bytes contain only `%00`/`%10`, right bytes contain only `%00`/`%01`, and no `%11` pixel pairs exist across all title buffers.
  - Verified `COLPF0` / `COLOR0` initialization to `$C4` (non-zero, distinct from `COLBK` and `COLPF1`).
  - All 442 automated tests and memory architecture checks passed cleanly.

## [2026-10-20] - Procedural 2bpp Text Generator & Title Display List

- **Procedural 2bpp Text Generator ([scenes/title.asm](scenes/title.asm), [zeropage.asm](zeropage.asm))**:
  - Implemented `title_text_generate` converting 1bpp font glyphs (`intro_font` at `$2400`) to 2bpp pixel data (`0 -> 00`, `1 -> 10`) using a 16-byte nibble LUT (`title_text_lut`).
  - Added strict parameter validation enforcing `length in 1..20`, `x_offset < 40`, and `x_offset + 2*length <= 40` (with 8-bit overflow safety) returning Carry=1 on error with zero buffer modification, and Carry=0 on success.
  - Implemented `title_generate_all_texts` rendering `CALL` (ANTIC E, offset 16), `OF THE` (ANTIC D, offset 14), and `WINTERMOON` (ANTIC D, offset 10) into 320-byte buffers inside `GAME_VRAM` (`$3000-$33BF`).
  - Added assembly-time compile assertions verifying valid bounding parameters for all three static title lines.
  - Implemented 960-byte overlay memory clearing loop in `title_init` strictly erasing `$3000-$33BF` while leaving `$33C0` onwards untouched.
- **New Title Display List & Architecture ([main.asm](main.asm), [scenes/title.asm](scenes/title.asm))**:
  - Replaced the static 3,072-byte bitmap (`gen/title.bin`) with a procedural 99-byte Display List (`dlist_title` at `$6000`):
    - 24 blank scanlines top margin (3x `DL_BLANK8`)
    - `CALL`: ANTIC Mode E with LMS + 7 lines Mode E (8 scanlines)
    - 8 blank scanlines spacing (`DL_BLANK8`)
    - `OF THE`: ANTIC Mode D with LMS + 7 lines Mode D (16 scanlines)
    - 8 blank scanlines spacing (`DL_BLANK8`)
    - `WINTERMOON`: 16 lines ANTIC Mode D with explicit LMS per row repeating each of the 8 source rows twice (32 scanlines)
    - 110 blank scanlines padding (13x `DL_BLANK8` + 1x `DL_BLANK6`)
    - 3 blank scanlines DLI prolog (`DL_BLANK1`, `DL_BLANK1 | DL_DLI`, `DL_BLANK1`)
    - 1 line ANTIC Mode 2 hardware scroller with LMS & HSCROL (8 scanlines)
    - 12 blank scanlines tail (`DL_BLANK1`, `DL_BLANK8`, `DL_BLANK3`) + `DL_JVB` to `dlist_title`
    - Total Display List height: exactly 229 scanlines (preserving exact vertical position of the marquee scroller).
  - Switched entire title screen display to Normal playfield DMA (`SDMCTL = $22`, `DMACTL = $22`), eliminating DLI DMA width toggling.
  - Relocated title screen code and scroll buffers to `$4000-$438E`, recovering 3,072 bytes of ROM/RAM footprint and providing 4,663 bytes of headroom below `$C000`.
- **Build Pipeline & Tooling ([Makefile](Makefile), [scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py), [manifest.yaml](manifest.yaml))**:
  - Removed `TITLE_IMG` and `TITLE_BIN` rules and targets from `Makefile` and deleted `gen/title.bin`.
  - Updated segment memory validation and report generators for the new `$4000` Title Scroll VRAM & Text segment.
  - Updated `manifest.yaml` marking legacy bitmap artwork as archived.
- **Automated Verification ([tests/test_title_text.py](tests/test_title_text.py), [tests/test_title_scroll.py](tests/test_title_scroll.py), [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py))**:
  - Added new 10-test test suite in `tests/test_title_text.py` verifying font identity against `fonts/font.fnt`, test vectors, LUT table, Python reference render matching, exact offsets and row zero-margins, sentinel bounds, negative and positive validation, Display List LMS instructions, 229-scanline height, and hardware registers.
  - Updated existing scroll and fade tests to assert `SDMCTL = $22` and `DMACTL = $22`.
  - All 441 automated tests and `check_memory` passed cleanly in `make all`.


- **Documentation ([README.md](README.md))**:
  - Completely updated and modernized project documentation to reflect current engine architecture, tools, and build pipeline.
  - Added comprehensive overview of Atari 8-bit architecture (ANTIC Mode D Narrow 128x96 scroller with rainbow raster DLI, Mode D 160x96 gameplay, Mode E tilesets, PMG Player 0 & Missiles, GTIA hardware collisions, HUD in ANTIC Mode 2, and Game Over states).
  - Documented full player controls table (directional movement, inertia, vertical jump, short jump, and long jump combinations).
  - Documented complete project tooling suite including [atari-scene-editor/](atari-scene-editor/README.md), [sprite_studio/](sprite_studio/), and the full Python asset pipeline (`convert_image.py`, `convert_tiles.py`, `compile_scenes.py`, `compile_sprites.py`, `compile_music.py`, `compile_scroll_text.py`, `check_memory.py`, and `generate_memory_map.py`).
  - Added build target reference guide for `Makefile` (`make all`, `xex`, `tests`, `check_memory`, `map`, `run`, `clean`) and GUI editor launch instructions.
  - Added summary of the 431+ automated tests covering py65 6502 CPU emulation and Python tool verification.


- **Physics & Collision Engine ([engine/player.asm](engine/player.asm))**:
  - Extended the ceiling collision bypass in `player_jump_update` (`beq @render_jump`) to `JUMP_TYPE_UP` (vertical jump), mirroring the existing behavior for `JUMP_TYPE_LONG`.
  - Platforms directly overhead (1 tier above, <= 20 lines) remain fully blocked from initiating any jump at start via `player_initiate_jump`.
  - Platforms two or more tiers above (>= 32 lines higher) no longer artificially truncate vertical jumps, allowing Hero to reach his full 18-line vertical jump apex and cleanly land back on his starting platform.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added `test_player_jump_up_does_not_hit_ceiling_two_tiers_above` verifying that a vertical jump beneath a platform at `plat_y = 56` (32px above floor `y = 88`) reaches full apex without bouncing into `PLAYER_STATE_FALL`.
  - Updated `test_player_jump_ceiling_collision_bounces_to_fall` to use `JUMP_TYPE_SHORT`, confirming that horizontal leaping directly into low overhead obstacles continues to bounce into fall state.
  - All 431 py65 emulation and Python unit tests passed in `make all`.


- **State Management & Title Architecture ([scenes/title.asm](scenes/title.asm), [scenes/game.asm](scenes/game.asm))**:
  - Fixed STAB-004 where completing all scenes or exiting from Game Over left `active_scene_id = SCENE_COUNT` without resetting game state upon return to title.
  - Updated `title_init` in [scenes/title.asm](scenes/title.asm) to reset `active_scene_id = 0` and call `status_line_reset`, restoring `player_lives = 3`, `player_cds = 0`, and `game_result = GAME_RESULT_NONE` for fresh playthroughs.
  - Added front-gate defensive validation in `game_init` ([scenes/game.asm](scenes/game.asm)) clamping `active_scene_id` to `0` if `>= SCENE_COUNT`.
- **Defensive Bounds Checking & Size Optimization ([engine/secrets.asm](engine/secrets.asm), [engine/player.asm](engine/player.asm), [engine/status_line.asm](engine/status_line.asm))**:
  - Added `cmp #SCENE_COUNT; bcc @valid_id; rts` bounds guards in `player_init`, `secrets_init`, and `status_line_init` to prevent out-of-bounds table indexing.
  - Removed 8 redundant `ldx active_scene_id` instructions across copy phases in `secrets_init` and redundant `lda secrets_count`, recovering 18 bytes and shrinking `SCENES_DATA` ($5000-$5FED, 19 bytes of headroom before `$6000`).
- **Automated Verification ([tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py))**:
  - Added `test_title_init_resets_game_state_and_active_scene_id` verifying that returning to title after game completion resets `active_scene_id = 0`, `player_lives = 3`, `player_cds = 0`, and `game_result = GAME_RESULT_NONE`.
  - Added `test_subroutines_reject_out_of_bounds_scene_id` verifying that `secrets_init`, `player_init`, and `status_line_init` safely reject `scene_id >= SCENE_COUNT` without memory corruption.
  - All 430 py65 emulation and Python unit tests passed in `make all`.


- **Physics & Engine Runtime ([engine/player.asm](engine/player.asm))**:
  - Fixed STAB-006 where `player_init` erased the active scene index in register `X` during the PMG buffer clearing loop (`@clr_p0`), causing platform pointer tables (`zp_plat_count`, `zp_plat_ptr_x`, `zp_plat_ptr_y`, `zp_plat_ptr_w`) to always index Scene 0 geometry even when called for Scene 1 ("Be Quick or Be Dead").
  - Moved platform table setup before PMG buffer clearing so `X = active_scene_id` is retained directly from procedure entry without requiring register reloading.
  - Added `sta active_scene_id` at the start of `player_init` ensuring Zero Page `active_scene_id` is always updated when entering from external callers with `A = scene_id`.
  - Consolidated register zero-initialization (`player_prev_pmg_y`, `player_dir`, `player_state`, `player_frame_idx...`, `SIZEP0`), saving 10 bytes in `SCENES_DATA` ($5000-$5FF6) and keeping the segment within bounds.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Expanded `test_player_init_scene1_custom_color` to assert that Scene 1 (`A = 1`) sets `zp_plat_count == 14` (matching Scene 1 platform count instead of Scene 0's 11) and that `zp_plat_ptr_x`, `zp_plat_ptr_y`, `zp_plat_ptr_w` point to Scene 1 platform tables.
  - All 428 py65 emulation and Python unit tests passed in `make all`.
  - Segment memory validation passes with 1,835 bytes of total headroom below `$C000`.


- **Image Converter & Asset Pipeline ([scripts/convert_image.py](scripts/convert_image.py), [Makefile](Makefile), [manifest.yaml](manifest.yaml))**:
  - Updated `convert_image_to_antic_d` to convert 128-pixel narrow images (32 bytes/line) for 96 or 102 lines into ANTIC Mode D format.
  - Replaced title screen image source in `Makefile` and `manifest.yaml` with `images/title3.png` (128x96 2bpp indexed Mode P), compiling to `gen/title.bin` (3,072 bytes vs former 3,840 bytes, saving 768 bytes of VRAM).
- **Display List & DLI Architecture ([main.asm](main.asm), [scenes/title.asm](scenes/title.asm))**:
  - Rebuilt `dlist_title` in `main.asm` to display 96 lines of ANTIC Mode D in Narrow playfield (128 pixels wide, 32 bytes/line), vertically centered (14 blank lines top, 11 blank lines bottom) with 229 total scanlines.
  - Resolved visible horizontal color glitch above scroll line by placing a 1-scanline blank buffer (`DL_BLANK1`) between DLI 1 and `DL_MODE_2`:
    - **DLI (`dli_title_scroll`)**: Triggers on `DL_BLANK1 | DL_DLI`, synchronizes with `WSYNC` to configure `DMACTL = $22`, `HSCROL`, and `COLPF1 = TITLE_COLOR_SCROLL` during the blank buffer line. Then across the 8 scanlines of the ANTIC Mode 2 text line, writes the rainbow raster gradient (`$C0, $C2, $C4, $C6, $C6, $C4, $C2, $C0`) into `COLPF2` with explicit per-scanline `WSYNC` synchronization. On the post-scroll blank line, restores Narrow playfield (`DMACTL = $21`), resets `HSCROL = 0`, and restores Mode D colors (`COLPF1 = $CA`, `COLPF2 = $EE`).
- **Scroll Speed & Timing ([scenes/title.asm](scenes/title.asm), [tests/test_title_scroll.py](tests/test_title_scroll.py))**:
  - Adjusted `TITLE_SCROLL_SPEED` to `2` (steps fine scroll every 2 frames / 25 fps, ~6.25 chars/sec) for comfortable reading pace.
  - Updated `test_title_scroll.py` to step fine scroll according to `TITLE_SCROLL_SPEED` delay dynamically.
- **Memory Footprint & Validation ([scripts/check_memory.py](scripts/check_memory.py))**:
  - `TITLE_VRAM` segment shrunk from 4,039 bytes to 3,271 bytes ($4000-$4CC6), freeing 768 bytes of headroom below `$5000`.
  - Total allocated user RAM reduced to 39,094 bytes (1,866 bytes available below `$C000`).
- **Automated Verification ([tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py), [tests/test_title_scroll.py](tests/test_title_scroll.py))**:
  - Added test `test_title_init_immediate_full_brightness_and_narrow_playfield` asserting immediate colors and `SDMCTL = $21`.
  - Updated `test_title_dual_dli_chain` and `test_dli_title_scroll_sets_registers` to dynamically assert `labels["TITLE_COLOR_SCROLL"]` instead of hardcoded literal.
  - All 428 automated py65 emulation and python unit tests passed in `make all`.

- **Data Pipeline & Pointer Tables ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Added `dep_id` field to `SceneSecretData` and populated it from scene object definitions.
  - Exported `scene_{sym}_secret_dep_id` arrays in per-scene ASM blocks and added `scene_secret_dep_id_lo` and `scene_secret_dep_id_hi` pointer tables in master scenes metadata.
- **Secrets Runtime Engine ([engine/secrets.asm](engine/secrets.asm))**:
  - Added SoA arrays: `secrets_collected`, `secrets_def_id`, `secrets_dep_id`, and `secrets_x`.
  - Updated `secrets_init` to copy `def_id`, `dep_id`, and `x` tables, reset `secrets_collected` array to zero, clear PMG missile scanlines for all secrets, and render Frame 0 for initially active secrets.
- **Hardware Collision & Stage Unlocking Engine ([scenes/game.asm](scenes/game.asm))**:
  - Implemented `secrets_check_player_collision`: reads GTIA hardware registers `M0PL..M3PL` bit 0 for Player 0 - Missile contact; filters against false positives (such as standing on missile platforms) using 2D bounding-box checks (`abs(player_x - secrets_x) < 8` and vertical PMG overlap `player_pmg_y < secrets_pmg_y + height` & `secrets_pmg_y < player_pmg_y + 20`); clears `HITCLR` at the end of each evaluation.
  - Implemented `secret_collect`: clears touched secret's scanlines from `PMG_MISSILES` via `clear_secret_rows`, marks `secrets_collected = 1` and `secrets_active = 0`.
  - When all active secrets in the current stage are collected, scans uncollected secrets for matching `dep_id == collected_def_id`, unlocks them (`secrets_active = 1`), and renders initial Frame 0 into PMG memory.
  - When all possible secrets on the scene are collected, triggers `game_next_scene`.
- **Level & Victory Progression ([scenes/game.asm](scenes/game.asm))**:
  - Implemented `game_next_scene`: advances `active_scene_id`; if more scenes exist, calls `game_init` (initiating scene title card fade-in/out and spawning player at new level position while preserving lives and CD count); if all scenes are complete, sets `game_result = GAME_SUCCESS` and `game_state = STATE_OVER`.
  - Integrated `secrets_check_player_collision` into `@do_playing` loop in `game_run`.
- **Memory Architecture & Segment Layout ([main.asm](main.asm), [engine/player.asm](engine/player.asm), [scripts/check_memory.py](scripts/check_memory.py))**:
  - Aliased duplicate jump trajectory tables (`jump_up_dy = jump_long_dy`, `jump_up_anim = jump_long_anim`) in `engine/player.asm`, saving 44 bytes in `SCENES_DATA` segment ($5000-$5FFC).
  - Relocated `scenes/gameover.asm` to dedicated `GAMEOVER_ADDR` ($6710), keeping `CODE_ADDR` ($2000-$238A) strictly below `$2400` font boundary and maintaining strictly ascending `org` order without segment backtracking or overlaps.
  - Updated `scripts/check_memory.py` to validate strictly ascending segments and prevent XEX segment overwrites.
- **Automated Verification ([tests/test_secrets_runtime.py](tests/test_secrets_runtime.py), [tests/test_memory_map.py](tests/test_memory_map.py))**:
  - Added py65 test `test_secret_collection_and_stage_progression_scene0` verifying hardware collision collection, PMG scanline clearing, missile platform collision rejection, sequential stage unlocking (Keys $\to$ Ladder), Frame 0 rendering on unlock, and automatic level transition to Scene 1 with preserved lives.
  - Added py65 test `test_game_success_on_final_scene_completion` verifying completion of the final scene sets `game_result = GAME_SUCCESS` and `game_state = STATE_OVER`.
  - All 429 tests passed in `make all`.

- **Vertical Jump Profile Update ([engine/player.asm](engine/player.asm))**:
  - Increased vertical jump length `JUMP_UP_LEN` from 16 to 22 steps.
  - Updated `jump_up_dy` to match the 18-line apex trajectory of `jump_long_dy` (`-2, -2, -2, -2, -2, -2, -2, -1, -1, -1, -1, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3`), reaching peak ascent at step 11 (-18 lines) with net $\Delta Y = 0$.
  - Expanded `jump_up_dx` to 22 bytes (`:22 .byte 0`) and aligned `jump_up_anim` to matching 3-phase timing (steps 0..7 Frame 0, steps 8..13 Frame 1, steps 14..21 Frame 2).
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Updated `test_player_jump_up_trajectory` verifying full 22-step vertical trajectory, 18-line peak ascent ($Y = 68 \to 50$), and landing back on Platform 0 at $Y=68$.
  - Updated `test_player_jump_animation_frames_in_pmg` and `test_player_jump_on_row_1_full_height` to verify updated step boundaries and 18-line apex ($Y = 4 \to -14$) with PMG scanline 24.
  - All 427 tests passed in `make all`.

## [2026-10-19] - Fix Jump Height Restriction on Top Platform Row (Row 1, Y=24)

- **Signed Player Coordinate Clamping ([engine/player.asm](engine/player.asm))**:
  - Identified cause of artificial jump height truncation on Row 1 platforms ($Y=24$, standing head at $Y=4$): `player_jump_update` previously clamped `player_y` at $0$ upon underflow, freezing upward ascent after only 4 lines of rise.
  - Replaced zero-clamp with signed limit down to $Y=-24$ (`$E8`, PMG scanline 4): allows full vertical/short jump ascent (apex $Y=-6$) and long jump ascent (apex $Y=-14$) into open sky above the playfield without wrapping.
  - Added negative $Y$ guard (`bmi @do_render`) to `player_fall_update` before death check against `PLAYER_DEATH_Y`, preventing negative two's-complement values from falsely triggering bottom-of-screen death.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added `test_player_jump_on_row_1_full_height` verifying full 10-line vertical rise to apex $Y=-6$ ($250 / \$FA$) with valid PMG scanline 40, followed by exact return to starting platform ($Y=4$) in `PLAYER_STATE_IDLE`.
  - All 427 tests passed in `make all`.

## [2026-10-19] - Block Jump Initiation Under Directly Overhead Platforms

- **Jump Initiation Validation ([engine/player.asm](engine/player.asm))**:
  - Implemented overhead platform detection in `player_initiate_jump`: before starting any jump trajectory, iterates through scene platforms to check if any platform is directly overhead (`plat_x <= mid_x < plat_x + plat_w`, `overhead_y < floor_y`, and `overhead_y + 20 >= floor_y`).
  - When standing directly beneath a platform 16 lines above, Hero has insufficient clearance to jump; jumping is completely blocked without modifying `player_state` or transitioning to fall, preventing the ceiling bounce routine from snapping the player through the floor.
  - In `player_update`, verified `player_state == PLAYER_STATE_JUMP` after `player_initiate_jump` before routing to `player_jump_update`, allowing normal movement handling to proceed seamlessly when jump is blocked.
- **Ceiling Bounce Snapping Safeguard ([engine/player.asm](engine/player.asm))**:
  - In `player_jump_update`, clamped ceiling bounce snap `plat_y + 4` against `player_prev_y` (`cmp player_prev_y; bcc @snap_ok; lda player_prev_y`), guaranteeing `player_y` never increases (moves downwards) during ceiling collisions.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Updated `test_player_jump_blocked_when_platform_directly_overhead` verifying that pressing Fire (or Fire + directional input) while standing directly under an overhead platform keeps Hero securely in `PLAYER_STATE_IDLE` on his standing platform without movement or state corruption.
  - All 426 tests passed in `make all`.

## [2026-10-19] - Set Long Jump Apex to 18 Lines and Fix Ceiling Collision Detection

- **Ceiling Collision Overhaul ([engine/player.asm](engine/player.asm))**:
  - Fixed false-negative ceiling collision when a platform is directly overhead (16px above floor, e.g. `plat_y = 72` for floor `88`): previously checked `player_prev_y >= plat_y`, which falsely evaluated to false because Hero's standing head at $Y=68$ is numerically $< 72$.
  - Replaced with robust condition: verified platform is above Hero's feet (`player_y + 20 > plat_y`) and Hero's head penetrated the platform underside (`player_y <= plat_y + 4`).
  - Bypassed ceiling collision during `JUMP_TYPE_LONG` so jumping to an adjacent higher tier is not obstructed by ceilings 2 tiers higher ($Y - 32$).
- **Long Jump Trajectory Adjusted to 18-Line Apex ([engine/player.asm](engine/player.asm))**:
  - Re-profiled `jump_long_dy` to 22 steps with peak ascent of -18 lines at step 11 (`-2, -2, -2, -2, -2, -2, -2, -1, -1, -1, -1, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3`), returning net $\Delta Y = 0$.
  - Adjusted horizontal step distribution in `jump_long_dx` across steps 0..10 for 8px total displacement.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added `test_player_jump_ceiling_directly_above_hero_bounces` verifying immediate bounce into `PLAYER_STATE_FALL` when jumping directly beneath a platform 16px higher.
  - Updated `test_player_jump_long_does_not_hit_ceiling_two_tiers_above` and `test_player_jump_short_crosses_gap`.
  - Full test suite passed (426 tests).

## [2026-10-19] - Tune Long Jump Trajectory to Prevent Ceiling Collision with Higher Platforms

- **Long Jump Trajectory Optimization ([engine/player.asm](engine/player.asm))**:
  - Reduced `jump_long_dy` apex height from 20 lines to exactly 16 lines (`steps 0..3: dy=-2`, `steps 4..5: dy=-2`, `steps 6..9: dy=-1`, `steps 10..11: dy=0`, `steps 12..15: dy=+1`, `steps 16..21: dy=+2`).
  - Matches the exact 16-line distance between platform tiers, eliminating vertical overshoot (4 lines lower) and preventing Hero's head from bumping into ceilings located 2 tiers above (e.g. at $Y - 32$).
  - Front-loaded horizontal displacement in `jump_long_dx` across steps 0..11 (traversing the full 8px before or at apex), ensuring Hero immediately moves away from any platform overhang above his spawn point before cresting onto the destination platform.
  - Adjusted `jump_long_anim` phase markers: Frame 0 (fast ascent, steps 0..7), Frame 1 (apex & landing, steps 8..13), Frame 2 (accelerating descent if falling, steps 14..21).
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added `test_player_jump_long_does_not_hit_ceiling_two_tiers_above`, confirming that with a ceiling platform at scanline 46 (bottom 50), the long jump to a tier at scanline 72 cleanly lands without triggering ceiling collision.
  - All 425 unit and py65 tests passing.

## [2026-10-19] - Hero Jumping Physics, Trajectory Profiles, Ceiling Bounce, and Three-Phase Animation

- **Zero Page Architecture & Equates ([zeropage.asm](zeropage.asm))**:
  - Added player movement state equate `PLAYER_STATE_JUMP = 3`.
  - Added jump type equates: `JUMP_TYPE_UP = 0` (vertical), `JUMP_TYPE_SHORT = 1` (forward ~16px), `JUMP_TYPE_LONG = 2` (upward to higher platform, max 8px horizontal).
  - Allocated zero page jump registers: `player_jump_type = $D7`, `player_jump_step = $D8`, `player_jump_len = $D9`, `player_fire_released = $DA` (single-press fire debounce), `player_prev_y = $DB` (for ceiling and landing collision detection).
- **Trajectory Profiles & Three-Phase Animation Selection ([engine/player.asm](engine/player.asm))**:
  - Defined trajectory profiles for vertical jump (16 steps, apex 10 lines, net dy=0, dx=0), short forward jump (18 steps, apex 10 lines, net dy=0, dx=18px across gaps), and long upward jump (22 steps, apex 20 lines, reaching platforms 16 lines above, dx=8px).
  - Configured three-phase animation lookup tables (`jump_up_anim`, `jump_short_anim`, `jump_long_anim`): Frame 0 during initial fast ascent, Frame 1 at apex transition and initial descent, and Frame 2 during accelerating descent.
  - Added directional frame address tables `player_jump_anim_table_lo/hi` selecting `player_anim_jump_right_frames` and `player_anim_jump_left_frames`.
- **Joystick Jump Dispatch & Debounce ([engine/player.asm](engine/player.asm))**:
  - In `player_update`: tracks joystick Fire button release (`STRIG0 == 1`) in `player_fire_released` to ensure a deliberate, single-press trigger per jump.
  - Implemented `player_initiate_jump`: evaluates joystick direction:
    - Neutral joystick (or Up only) + Fire -> `JUMP_TYPE_UP`.
    - Left or Right + Fire -> `JUMP_TYPE_SHORT` in the corresponding direction.
    - Up+Left or Up+Right + Fire -> `JUMP_TYPE_LONG` in the corresponding direction.
- **Jump Physics & Collision Engine ([engine/player.asm](engine/player.asm))**:
  - Implemented `player_jump_update`: steps through active trajectory table, updates canvas coordinates `player_x` (clamped to `PLAYER_MAX_X`) and `player_y` (clamped to 0), and updates PMG scanline `player_pmg_y`.
  - Ascent ceiling detection (`dy < 0`): checks if Hero's head overlaps any platform from below (`plat_x <= mid_x < plat_x + plat_w` and `player_y <= plat_y + 4` and `player_prev_y >= plat_y`). Bounces off immediately, transitioning to `PLAYER_STATE_FALL` and falling vertically downward using `player_anim_fall_frame_0`.
  - Descent landing detection (`dy > 0`): checks if Hero's feet cross platform top surface (`prev_feet_y <= plat_y` and `feet_y >= plat_y` and `plat_x <= mid_x < plat_x + plat_w`). Snaps feet to platform top and returns to `PLAYER_STATE_IDLE`.
- **Memory Architecture Optimization ([main.asm](main.asm), [tests/test_memory_map.py](tests/test_memory_map.py))**:
  - Relocated `gen/sprites_data.asm` and `engine/status_line.asm` from `$5000` to the `RENDER_TABLES` segment at `$7A00`, keeping `$5000` segment at `$5F3B` (well below `$6000`) and `$7A00` segment at `$7F95` (below `$8000`).
  - Total headroom below `$C000`: 1,460 bytes.
- **Automated Integration Tests ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added 5 py65 integration tests: `test_player_jump_up_vertical`, `test_player_jump_short_crosses_gap`, `test_player_jump_long_reaches_higher_platform`, `test_player_jump_ceiling_collision_bounces_to_fall`, and `test_player_jump_animation_frames_in_pmg`.
  - All 424 tests pass in automated verification.

## [2026-10-19] - Fix Status Line Clipping, Top-of-Screen Wrap, and Title/Game Over PMG Clearing

- **Status Line Sprite Hiding & Anti-Wrap Fix ([engine/player.asm](engine/player.asm), [engine/dli.asm](engine/dli.asm))**:
  - Adjusted PMG sprite clipping threshold in `player_render_frame` from 244 to 224 (`cmp #224` and carry check `bcs @skip`), matching the end of the Mode D playfield (scanlines 32..223) and beginning of the status line area (224..239). Sprite smoothly hides behind the status line as it falls.
  - Corrected `PLAYER_DEATH_Y` from 104 to 94 (`pmg_y = 94 * 2 + 52 = 240`), ensuring the top of the sprite completely clears the bottom of the status line without 8-bit arithmetic wrap-around (which previously wrapped 260 to 4, redrawing the sprite at the top of the screen).
  - In `dli_status_line` ([engine/dli.asm](engine/dli.asm)): added hardware zeroing for Player 0 (`sta HPOSP0`, `sta SIZEP0`) to guarantee that no sprite pixels appear on the Mode 2 text row.
  - In `dli_vblank_update` ([engine/dli.asm](engine/dli.asm)): restored `HPOSP0 = 48 + player_x` and `SIZEP0 = 0` for the active playfield area.
- **PMG Buffer & Hardware Register Clearing ([scenes/title.asm](scenes/title.asm), [scenes/gameover.asm](scenes/gameover.asm), [scenes/intro.asm](scenes/intro.asm), [engine/player.asm](engine/player.asm))**:
  - In `title_init`, `gameover_init`, and `intro_init`: disabled GTIA PMG latching (`sta GRACTL`), cleared all horizontal positions (`HPOSP0..3`, `HPOSM0..3`), size registers (`SIZEP0..3`, `SIZEM`), and graphics latch registers (`GRAFP0..3`, `GRAFM`), and wiped all 2,048 bytes of PMG memory (`$6800-$6FFF`) to eliminate residual vertical strips or flickering on the title screen after game over.
  - In `player_handle_death` ([engine/player.asm](engine/player.asm)): added immediate clearing of `HPOSP0` and `GRAFP0` upon death.
- **Test Suite Updates ([tests/test_player_movement.py](tests/test_player_movement.py), [tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Updated falling death tests for `PLAYER_DEATH_Y = 94` and verified scanlines `>= 224` are strictly 0.
  - Updated DLI 7 status line assertions to verify `HPOSP0 == 0` and `SIZEP0 == 0` on the status line, with position restoration on VBLANK.
  - All 419 unit and integration tests passing; memory map passes with 2,115 bytes headroom below `$C000`.

## [2026-10-19] - Platform Edge Falling Physics, Fall Animation, PMG Status Line Clipping, and Defeat Handling

- **Zero Page Architecture ([zeropage.asm](zeropage.asm))**:
  - Added game result equates (`GAME_RESULT_NONE = 0`, `GAME_FAILED = 1`, `GAME_SUCCESS = 2`).
  - Added player movement state equate `PLAYER_STATE_FALL = 2`.
  - Allocated zero page variables: `player_y = $CC`, `player_plat_idx = $CD` (standing platform index, `$FF` if falling), `player_prev_pmg_y = $CE` (previous frame PMG scanline for glitch-free clearing), `game_result = $CF` (defeat/victory outcome).
  - Allocated platform collision pointers in Zero Page: `zp_plat_ptr_x = $D0`, `zp_plat_ptr_y = $D2`, `zp_plat_ptr_w = $D4`, `zp_plat_count = $D6`.
- **Platform Edge & Falling Engine ([engine/player.asm](engine/player.asm))**:
  - In `player_init`: initializes `player_y`, `player_prev_pmg_y`, sets up active scene platform pointers, and scans platform bounds (`plat_y == player_y + 20` and `plat_x <= player_x + 4 < plat_x + plat_w`) to detect the initial standing platform.
  - In `player_update`: checks if Hero walks > 50% of sprite width (midpoint `player_x + 4`) beyond either left or right platform bounds (`mid_x < plat_x` or `mid_x >= plat_x + plat_w`); transitions immediately to `PLAYER_STATE_FALL`, zeroes horizontal speed and resets platform index to `$FF`.
  - Implemented `player_fall_update`: drops Hero downwards by 1 canvas line/frame, updates `player_pmg_y`, and checks for landing on lower platforms in the active scene.
  - Landing detection: if `feet_y == plat_y` and `plat_x <= mid_x < plat_x + plat_w`, lands safely, resetting state to `PLAYER_STATE_IDLE` and setting `player_plat_idx`.
- **PMG Rendering & Status Line Clipping Invariant ([engine/player.asm](engine/player.asm))**:
  - In `player_render_frame`: selects 1-frame fall animation `player_anim_fall_frame_0` when in `PLAYER_STATE_FALL`.
  - Implemented scanline-precise erasing of previous sprite lines (`player_prev_pmg_y + y < 244`) from `PMG_PLAYER0` buffer to prevent vertical smearing.
  - Enforced strict hardware clipping at scanline 244 (`PMG_MAX_DRAW_SCANLINE`): any sprite scanline falling onto or below scanline 244 is never written to PMG memory, guaranteeing zero sprite visibility over the status line text or bottom blank margins.
- **Death & Defeat / Game Over State Handling ([engine/player.asm](engine/player.asm), [engine/status_line.asm](engine/status_line.asm))**:
  - Implemented `player_handle_death`: triggered once the entire sprite frame completely traverses through the bottom of the status line (`player_y >= PLAYER_DEATH_Y = 104`).
  - Clears `PMG_PLAYER0` buffer, decrements `player_lives` by 1, and immediately updates hearts on the Mode 2 status line HUD via `status_line_refresh_lives`.
  - If lives remain (`player_lives > 0`), re-initializes Hero at the scene spawn position via `player_init`.
  - If no lives remain (`player_lives == 0`), sets `game_result = GAME_FAILED` and triggers defeat game over transition to `game_state = STATE_OVER`.
  - Updated `status_line_reset` in [engine/status_line.asm](engine/status_line.asm) to reset `game_result` to `GAME_RESULT_NONE`.
- **Memory Layout & Segment Headroom ([main.asm](main.asm))**:
  - Relocated `scenes/title.asm` into `TILES_META` segment ($2A30), preventing segment $5000 from overflowing into Title Display List ($6000).
  - Maintained memory continuity with 2,354 bytes headroom below `$C000`.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added py65 CPU integration tests covering right-edge fall trigger (> 50% width), left-edge fall trigger (> 50% width), fall animation in PMG memory, landing on lower platforms, bottom-of-screen status line clipping and lives decrement respawn, and Game Over failure transition upon reaching 0 lives (419/419 tests passing).

## [2026-10-19] - Per-Scene Player 0 Color Configuration in Scene Editor and Engine

- **Scene Model & Serialization ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py), [atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py))**:
  - Added `DEFAULT_PLAYER_COLOR = 0x98` and `color` attribute to [PlayerSpawn](atari-scene-editor/src/scene_editor/scene_model.py) dataclass.
  - Implemented GTIA register validation for `color` (integer in range 0..255, lowest bit must be 0 for even luminance step).
  - Updated `to_dict` and `from_dict` to serialize/deserialize player color (supporting both integer and `$XX`/`0xXX` hex string formats, defaulting to `$98`).
  - Added `set_player_spawn_color(color)` helper to [Scene](atari-scene-editor/src/scene_editor/scene_model.py) and updated `set_player_spawn` to retain/accept color.
- **Palette Dialog & Commands ([atari-scene-editor/src/scene_editor/atari_palette.py](atari-scene-editor/src/scene_editor/atari_palette.py), [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py))**:
  - Added [AtariColorPickerDialog](atari-scene-editor/src/scene_editor/atari_palette.py) providing an interactive 16x8 GTIA matrix (16 hues x 8 luminances) with live preview swatch, hex/RGB labels, and `get_color()` modal helper.
  - Implemented [ChangePlayerSpawnColorCommand](atari-scene-editor/src/scene_editor/commands.py) with full Undo/Redo stack integration.
  - Ensured [MovePlayerSpawnCommand](atari-scene-editor/src/scene_editor/commands.py) and [SetPlayerSpawnCommand](atari-scene-editor/src/scene_editor/commands.py) preserve the configured color.
- **Graphics Item & Editor UI ([atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py), [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Updated [PlayerSpawnGraphicsItem](atari-scene-editor/src/scene_editor/scene_items.py) to dynamically paint the hero torso and helmet using the active scene color converted via `atari_color_to_rgb`, and appended color details to the tooltip.
  - Added Hero Color controls to [MainWindow](atari-scene-editor/src/scene_editor/main_window.py) Player Start property panel (even-step `QSpinBox`, hex label, live color swatch button, and "Palette..." dialog button).
- **Scene Compiler & Data Generation ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Extended `SceneCompiledData` with `player_color` (defaulting to `$98`).
  - Parsed `color`/`atari_color` from `player_spawn` in `parse_scene_json`.
  - Emitted per-scene equates (`SCENE_{sym}_PLAYER_COLOR = $XX`) and master Structure-of-Arrays table `scene_player_color` in `gen/scenes_data.asm`.
- **6502 Memory & Engine Architecture ([zeropage.asm](zeropage.asm), [engine/player.asm](engine/player.asm))**:
  - Allocated `player_color = $CB` in Zero Page.
  - Updated `player_init` in [engine/player.asm](engine/player.asm) to load `scene_player_color,x`, initializing `player_color`, `COLPM0`, and shadow `PCOLR0` dynamically per scene.
  - Renamed constant `PLAYER_COLOR` to `PLAYER_DEFAULT_COLOR` in `engine/player.asm` to avoid MADS symbol collision.
- **Scene Assets & Automated Verification ([scenes/01-forest.json](scenes/01-forest.json), [scenes/02-forest-castle.json](scenes/02-forest-castle.json), [tests/test_player_spawn.py](tests/test_player_spawn.py), [tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Dynamically assert player initialization colors against the active ROM table (`scene_player_color`), verifying distinct colors across scenes without breaking when scenes are reconfigured via editor.
  - Added unit, integration, and py65 emulation tests verifying model validation, command undo/redo, UI interaction, compilation to assembly, and 6502 `player_init` execution loading distinct colors per scene (413/413 passed).



- **Sprite Studio Frame Clipboard ([sprite_studio/main.py](sprite_studio/main.py), [sprite_studio/widgets/timeline.py](sprite_studio/widgets/timeline.py))**:
  - Implemented `_on_copy_frame(idx)`: copies current frame's pixel rows into `clipboard_frame_pixels` (retaining full pixel data).
  - Implemented `_on_paste_frame(idx)`: pastes clipboard content into the selected/current active frame with undo/redo command support (`_execute_cmd("Paste Frame", ...)`).
  - Handled height adjustments automatically: pads with zeroes or slices if clipboard content dimensions differ from target sprite height.
  - Added "Copy Frame" (`Ctrl+C`) and "Paste Frame" (`Ctrl+V`) actions to the `Edit` menu, yielding politely to text inputs when a `QLineEdit` is focused.
  - Added dedicated "Copy" and "Paste" buttons in `TimelineWidget` under `transform_layout`, connected via `copy_requested` and `paste_requested` signals.
- **Sprite Compiler & Memory Architecture ([scripts/compile_sprites.py](scripts/compile_sprites.py), [main.asm](main.asm), [scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Sanitized animation symbol names in `compile_sprites.py` replacing non-alphanumeric characters (such as hyphens in `jump-right`) with underscores to ensure valid MADS 6502 assembly labels.
  - Relocated `player_sprites.asm` into the `$2A30` metadata segment (utilizing free headroom before `$3000`), preventing the expanded `$5000` block from overflowing past the `$6000` Title DLIST boundary.
- **Automated Verification ([tests/test_sprite_studio.py](tests/test_sprite_studio.py), [tests/test_memory_map.py](tests/test_memory_map.py))**:
  - Added unit and GUI tests for frame copy/paste, undo/redo, empty clipboard safety, and timeline signal routing (13/13 passed in `test_sprite_studio.py`).
  - Passed full test suite and memory validation (`make all`: 409 passed, 2,715 bytes headroom below $C000).

## [2026-10-19] - Restore Integer Sprite ID and Description in Sprite Studio

- **Sprite Studio Models & Validation ([sprite_studio/models.py](sprite_studio/models.py), [sprite_studio/validation.py](sprite_studio/validation.py))**:
  - Restored `Sprite.id` to `int` (range 1..255) and `Sprite.description` to `str` (max 40 characters) in `Sprite` dataclass.
  - Reinstated validation rules verifying non-boolean integer IDs, ID range bounds (1..255), uniqueness among sprites, and description string lengths.
- **Serialization & Backward Compatibility ([sprite_studio/io.py](sprite_studio/io.py))**:
  - Maintained safe integer conversion for legacy string IDs during `load_project`.
  - Saved `id` as integer and `description` as string.
- **User Interface & Undo/Redo ([sprite_studio/widgets/properties.py](sprite_studio/widgets/properties.py), [sprite_studio/widgets/sprite_list.py](sprite_studio/widgets/sprite_list.py), [sprite_studio/main.py](sprite_studio/main.py))**:
  - Restored `spin_id` (`QSpinBox`, 1..255) and `edit_description` (`QLineEdit`) in `PropertiesWidget`.
  - Reinstated sprite list item labeling format (`"{id}: {description}"`) and `update_sprite_display`.
  - Updated auto-generation of unique integer IDs upon adding or duplicating sprites in `MainWindow`.
- **Automated Verification ([tests/test_sprite_studio.py](tests/test_sprite_studio.py))**:
  - Verified all 10 unit and GUI integration tests pass in `tests/test_sprite_studio.py`.
  - Passed full test suite and memory validation (`make all`: 406 passed, 2,847 bytes headroom below $C000).

## [2026-10-18] - Hero Movement Inertia (Acceleration, Deceleration & Braking)

- **Inertia Physics Engine ([engine/player.asm](engine/player.asm), [zeropage.asm](zeropage.asm))**:
  - Replaced single-bit divider with a sub-pixel accumulator `player_x_sub` ($C9, 0..255) and speed magnitude `player_speed` ($CA, 0..`PLAYER_MAX_SPEED`).
  - Set top speed `PLAYER_MAX_SPEED = $80` (0.5 pixels/frame), acceleration rate `PLAYER_ACCEL = $10` (16 subpixels/frame^2, reaching top speed smoothly in 8 frames / ~0.16s), and friction deceleration rate `PLAYER_DECEL = $10` (coasting to a stop over 8 frames / ~0.16s).
  - Implemented turnaround braking: pushing stick opposite to current travel direction decelerates speed down to 0 before reversing facing direction and accelerating.
  - Symmetric 16-bit sub-pixel position integration (`player_x_sub += player_speed`, stepping integer `player_x` on carry overflow/borrow) with double-layer boundary clamping (`0 <= player_x <= 152`) that zeroes speed and sub-pixels at edges.
  - Idle state transitions: walk animation cycles while coasting (`player_speed > 0`); once speed reaches 0, transitions to `PLAYER_STATE_IDLE` with standing frame 0 in the current facing direction.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Updated py65 test suite validating gradual acceleration curves (0x10..0x80), deceleration friction coasting down to 0x00 upon stick release, active reversal braking, and wall clamping.
  - Ran full build pipeline (`make all`: 406 passed, 2,847 bytes headroom below $C000).

## [2026-10-18] - Reduce Player Walk Movement Speed by Half

- **Player Engine Physics ([engine/player.asm](engine/player.asm), [zeropage.asm](zeropage.asm))**:
  - Allocated `player_sub_x` ($C9) in Zero Page as a sub-pixel step divider.
  - Reduced horizontal movement speed from 1.0 px/frame to 0.5 px/frame (moves 1 pixel every 2 frames): `inc player_sub_x` followed by `lsr` carry check so the first movement step responds immediately on frame 1.
  - Reset `player_sub_x = 0` on entering idle state to ensure instantaneous response on subsequent stick presses.
- **Automated Verification ([tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Updated py65 test expectations verifying 0.5 px/frame right/left progression, idle sub-pixel reset, and 3-frame boundary clamping.
  - Verified full test suite (`make all`: 406 passed, 3,004 bytes headroom below $C000).

## [2026-10-18] - Hero (Player 0) Spawn and Horizontal Walk Movement

- **Player Sprite Compilation Pipeline ([scripts/compile_sprites.py](scripts/compile_sprites.py), [Makefile](Makefile))**:
  - Added `pack_row_to_player_bitmap()` converting 8-pixel scanlines to MSB-first 1bpp Player 0 bitmap bytes (`bit 7` = leftmost pixel, `bit 0` = rightmost pixel).
  - Implemented `generate_player_sprites_asm()` emitting `player_anim_right_frames`, `player_anim_left_frames`, and direction lookup tables (`player_anim_table_lo/hi`) into `gen/player_sprites.asm`.
  - Added `--mode {missiles,player}` CLI switch and integrated `PLAYER_SPRITE_SRC` / `PLAYER_SPRITE_ASM` targets into `Makefile`.
- **Hero Player 0 Engine ([engine/player.asm](engine/player.asm), [zeropage.asm](zeropage.asm), [main.asm](main.asm))**:
  - Allocated Player 0 Zero Page state registers: `player_x` ($C3), `player_pmg_y` ($C4), `player_dir` ($C5), `player_state` ($C6), `player_frame_idx` ($C7), `player_frame_timer` ($C8).
  - Implemented `player_init(A = active_scene_id)`: reads scene spawn coordinates (`scene_player_start_x/y`), maps vertical position to PMG scanline (`player_pmg_y = (player_start_y << 1) + 52`), sets `COLPM0 = $98` (royal cyan), `SIZEP0 = 0`, sets `HPOSP0 = 48 + player_x`, clears `PMG_PLAYER0` buffer ($6C00-$6CFF), and renders initial standing frame.
  - Implemented `player_render_frame()`: resolves frame address via `player_anim_table_lo/hi` based on `player_dir` and copies 20 scanlines to `PMG_PLAYER0 + player_pmg_y`.
  - Implemented `player_update()`: polls `STICK0` (bits 2 and 3), moves left/right with boundary clamping (`0 <= player_x <= 152`), updates `HPOSP0`, cycles 5-frame walk animation with wrap-around, and resets to standing frame 0 on idle while preserving last direction.
- **Gameplay State Machine Integration ([scenes/game.asm](scenes/game.asm))**:
  - Hooked `player_init` into `game_init` sequence after DLI and secrets setup.
  - Hooked `player_update` into active gameplay loop (`@do_playing`).
- **Resource Manifest Update ([manifest.yaml](manifest.yaml))**:
  - Registered `engine/player.asm` in the engine components section.
- **Automated Verification ([tests/test_compile_sprites.py](tests/test_compile_sprites.py), [tests/test_player_movement.py](tests/test_player_movement.py))**:
  - Added unit tests for player bitmap packing and assembly generation.
  - Added 5 py65 integration tests verifying spawn state, PMG scanline rendering, right walk animation progression, left walk direction switching, idle state frame reset, and boundary clamping.
  - Verified full test suite (`make all`: 406 passed, 3,022 bytes headroom below $C000).

## [2026-10-18] - Game Resource Manifest (manifest.yaml)

- **Game Manifest Creation ([manifest.yaml](manifest.yaml))**:
  - Created master YAML manifest aggregating all input/source assets and tooling for building the game (excluding generated files).
  - Categorized resources into: `source_code` (entry point, system, engine, scenes, libraries), `graphics` (screens, tilesets, fonts, sprites), `audio` (title JSON score, intro DSL music), `texts` (intro narrative, title scroller), `scenes` (ordering manifest, definition catalogues, levels), and `tools` (build pipeline Python scripts).
- **Automated Manifest Validation ([tests/test_manifest.py](tests/test_manifest.py))**:
  - Implemented unit test suite verifying manifest existence, ensuring all referenced files exist in the repository, and guarding against inclusion of generated (`gen/`) build artifacts.
  - Verified full test suite (`make all`: 399 passed, 3,430 bytes headroom below $C000).

## [2026-10-17] - Player Initial Spawn Configuration in Atari Scene Editor

- **Scene Data Model & Validation ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py))**:
  - Added `PlayerSpawn` dataclass representing Player 0 (Hero) initial spawn coordinates (`x`, `y`) with 8x20 pixel dimensions (`PLAYER_WIDTH = 8`, `PLAYER_HEIGHT = 20`).
  - Added geometric properties (`width`, `height`, `right`, `bottom`) and bounding validation against scene canvas dimensions (`0 <= x <= scene_width - 8`, `0 <= y <= scene_height - 20`).
  - Integrated `player_spawn: Optional[PlayerSpawn] = None` into `Scene` model with `set_player_spawn(x, y)` and `remove_player_spawn()`.
- **JSON Serialization & Backward Compatibility ([atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py))**:
  - Updated `SceneSerializer.to_dict()` and `from_dict()` to serialize `player_spawn: {"x": ..., "y": ...}` when configured.
  - Maintained full backward compatibility: scenes without `player_spawn` deserialize gracefully with `player_spawn = None`.
- **Undo / Redo Architecture ([atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py))**:
  - Implemented `SetPlayerSpawnCommand(SceneBaseCommand)` for creating and removing the player spawn position.
  - Implemented `MovePlayerSpawnCommand(SceneBaseCommand)` for position translations (keyboard arrows, spinboxes, and canvas dragging).
- **Interactive Canvas Rendering ([atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py), [atari-scene-editor/src/scene_editor/scene_view.py](atari-scene-editor/src/scene_editor/scene_view.py))**:
  - Implemented `PlayerSpawnGraphicsItem(QGraphicsItem)` rendering the 8x20 pixel-art Hero sprite (cyan body, skin face, brown boots), dashed bounding box, coordinate label, and ground baseline indicator.
  - Added canvas drag-and-drop with boundary clamping, selection synchronization with other elements/platforms/objects, and dedicated signals `player_spawn_selected` and `player_spawn_moved`.
- **Editor UI Integration ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Added Tab 4 ("Player Start") to the right property dock with status indicator, `+ Set Player Start Position` button, X/Y spinboxes, platform snap selector (`Snap to Platform Feet`), and `Remove Player Start` button.
  - Integrated canvas selection, keyboard arrow nudge, and Delete key removal for the player spawn item.
  - Updated status bar to display active player spawn coordinates `Player: (X, Y)` or `Player: None`.
- **Scene Compiler & MADS Assembly Generation ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Added `player_start_x` and `player_start_y` to `SceneCompiledData` and `parse_scene_json` (defaults to X=20, Y=68 if omitted in scene JSON).
  - Emits per-scene equates (`SCENE_{sym}_PLAYER_START_X`, `SCENE_{sym}_PLAYER_START_Y`) and master index tables (`scene_player_start_x`, `scene_player_start_y`) in `gen/scenes_data.asm`.
- **Automated Verification ([tests/test_player_spawn.py](tests/test_player_spawn.py))**:
  - Added 20 comprehensive unit and integration tests covering model validation, JSON serialization/backward compatibility, undo/redo commands, compiler assembly generation, and headless GUI interactions.
  - Verified full build pipeline via `make all` (all 397 tests passed, 3,430 bytes headroom below $C000).


- **Automated Sprite Tests ([tests/test_compile_sprites.py](tests/test_compile_sprites.py))**:
  - Refactored `test_parse_sprites_json_objects` to dynamically compare parsed sprite attributes (width, height, frames, loop, frame duration) directly against `objects.sprite.json` instead of hardcoded frame counts, preventing test breakage when sprite animations are expanded in Sprite Studio.
- **Runtime Secret Animation Tests ([tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - Updated `test_secrets_animation_progression` to read frame duration (`SECRETS_FRAME_DUR`) and frame count (`SECRETS_FRAME_COUNT`) dynamically from initialized engine tables.
  - Validates timer countdown, frame progression up to `key_frame_count - 1`, and loop wrapping back to frame 0 for arbitrary frame counts (such as the new 12-frame Gold Key animation).
- **Verification**: `make all` passes cleanly (all 377 tests passed, 3,434 bytes headroom below $C000).

## [2026-10-17] - Update Gameplay Mechanics Specification (MECHANIKA.md)

- **Mechanics Documentation ([MECHANIKA.md](MECHANIKA.md))**:
  - Corrected player sprite source file reference from `objects.sprite.json` to `player.sprite.json`.
  - Added section `2.5. Linia statusowa (HUD) i licznik płyt CD` detailing the ANTIC 2 bottom status bar, heart icons (decimal code 64) for lives, centered scene title, and 2-digit CD counter (00..99).
  - Documented CD counter retention across scene transitions and persistence upon player death.
  - Added status line definition to Section 1 terminology table.
  - Added acceptance scenarios 19 and 20 covering status line rendering and CD counter behavior.

## [2026-10-17] - Fix DLI Faza A Scanline Alignment & Platform Color Artifact

- **Zero-Overhead Faza A Restoration ([engine/dli.asm](engine/dli.asm))**:
  - Removed branch/jump instructions from `dli_handler` entry, restoring Faza A to its exact 47-cycle pre-WSYNC budget and eliminating scanline slip.
  - Resolved artifact where platform top scanline rendered in Zone 0 enemy color (purple) instead of black ($00), ensuring all 8 profile scanlines align cycle-exact to scanlines $2L..2L+7$ (starting with black and ending with black).
  - Shifted status line DLI vector hooking to DLI 6 Faza C: dynamically updates `VDSLST` to point to dedicated `dli_status_line` only after Pas 5 completes.
  - Dedicated `dli_status_line` handles DLI 7 (status line blank separator), sets black background (`COLPF2 = $00`), white text (`COLPF1 = $0E`), zeroes PMG positions/sizes, and restores `VDSLST` back to `dli_handler` for the next frame.
  - Corrected register loading order in `dli_vblank_update` before shifting `dli_active_offset` into `X`.
- **Automated Verification ([tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Verified `VDSLST` dynamic hooking on DLI 6 and restoration on DLI 7.
  - Confirmed `test_dli_faza_a_cycle_budget_and_faza_b_iter0` passes with cycle-exact pre-WSYNC alignment.
  - Validated full build pipeline via `make all` (all 377 tests pass, 3,542 bytes headroom).

## [2026-10-17] - In-Game Status Line in ANTIC Mode 2

- **Status Line Engine ([engine/status_line.asm](engine/status_line.asm))**:
  - Implemented 40-column ANTIC Mode 2 status bar placed at the bottom of the active gameplay screen.
  - Left side: Player lives (initially 3), rendered as heart glyphs (decimal code 64) at columns 0..2.
  - Center: Active scene name loaded from pre-centered `scene_{sym}_name_line`.
  - Right side: Collected CDs counter (0..99) formatted as 2-digit decimal number in screen codes ($10..$19) at columns 38..39.
  - Routines provided: `status_line_reset`, `status_line_init(A = scene_id)`, `status_line_refresh_lives`, `status_line_refresh_cds`, `status_line_add_cd`, `status_line_lose_life`, and `status_line_update`.
- **Display List & DLI Architecture ([main.asm](main.asm), [engine/dli.asm](engine/dli.asm), [zeropage.asm](zeropage.asm))**:
  - Allocated 40-byte `status_line_vram` buffer in segment $3F00-$3FFF (address $3F8B, strictly avoiding ANTIC 4 KB boundary wrap).
  - Updated `dlist_game` with `DL_BLANK8 | DL_DLI` ($F0, 8 scanlines separator and DLI trigger), `DL_MODE_2 | DL_LMS` ($42, status line, 8 scanlines), and `DL_BLANK8` ($70, 8 scanlines bottom margin), maintaining the deterministic 240-scanline frame timing.
  - Added DLI 7 in `dli_handler` triggered on the blank scanline before Mode 2: sets `COLPF2 = $00` (black background), `COLPF1 = $0E` (crisp white text), and clears PMG horizontal positions/sizes so sprites do not bleed into the status bar.
  - Allocated `player_lives` ($C1) and `player_cds` ($C2) in Zero Page.
- **Scene & State Integration ([scenes/game.asm](scenes/game.asm))**:
  - Integrated `status_line_init` into `game_init` (initializes 3 lives and 0 CDs on start, preserves counters across scene transitions).
- **Automated Verification & py65 Test Suites ([tests/test_status_line.py](tests/test_status_line.py), [tests/test_dli_system.py](tests/test_dli_system.py), [tests/test_convert_tiles.py](tests/test_convert_tiles.py))**:
  - Created [tests/test_status_line.py](tests/test_status_line.py) testing reset, Scene 0/1 layout, heart glyphs at columns 0..2, CD counter at 38..39, clamping at 99, and life decrementation.
  - Updated Display List assertions in [tests/test_dli_system.py](tests/test_dli_system.py) and [tests/test_convert_tiles.py](tests/test_convert_tiles.py).
  - Verified full test suite (`make all`: 377 passed in 7.71s, 3,573 bytes headroom below `$C000`).

## [2026-10-17] - Animated Secrets Display via 5th-Player Missiles

- **Sprite Compilation Pipeline ([scripts/compile_sprites.py](scripts/compile_sprites.py))**:
  - Implemented GTIA 5th-player missile bit-packing (`(p6<<7)|(p7<<6)|(p4<<5)|(p5<<4)|(p2<<3)|(p3<<2)|(p0<<1)|p1`) combining 4 missiles (M0..M3) into an 8-pixel player colored by `COLPF3`.
  - Exported per-sprite frame scanline byte arrays, `.word` frame pointer arrays, and master 1-based lookup tables (`sprite_height`, `sprite_frame_count`, `sprite_frame_dur`, `sprite_frames_table_lo/hi`) into [gen/sprites_data.asm](gen/sprites_data.asm).
- **Scene Compiler Integration ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Added `--sprites` CLI argument to parse sprite definitions and compute PMG Y scanline offsets with 2 scanlines (1 Mode D line $\ge 1$) margin above platform surfaces: `pmg_y = max(0, p_base - spr_h - 2)`.
  - Filtered initial DLI display to only secrets without dependencies (`dependency is None`), keeping dependent secrets inactive.
  - Generated Structure-of-Arrays (SoA) per-scene secret tables (`scene_{sym}_secret_active`, `_sprite_id`, `_pmg_y`, `_height`, `_frame_dur`, `_frame_count`) and master address pointer tables in [gen/scenes_data.asm](gen/scenes_data.asm).
- **Secrets Runtime Engine ([engine/secrets.asm](engine/secrets.asm))**:
  - Implemented `secrets_init(A = scene_id)`: copies scene SoA tables into RAM buffers, sets `secrets_timer = frame_dur` and `secrets_frame_idx = 0`, and renders Frame 0 into `PMG_MISSILES` (`$6B00`) for active secrets.
  - Implemented `render_secret_frame(X = secret_idx)`: resolves frame address via `sprite_frames_table_lo/hi` and copies scanlines into `PMG_MISSILES + pmg_y`.
  - Implemented `secrets_update()`: decrements per-secret timers each frame, advances frame indices with wrap-around at `frame_count`, and re-renders updated frames to `PMG_MISSILES`.
- **System Integration & Build Pipeline ([main.asm](main.asm), [scenes/game.asm](scenes/game.asm), [Makefile](Makefile))**:
  - Included `gen/sprites_data.asm` and `engine/secrets.asm` into `SCENES_DATA` ($5000 segment).
  - Wired `secrets_init` into `game_init` and `secrets_update` into `game_run` per-frame loop.
  - Updated `Makefile` with `SPRITES_SRC`, `SPRITES_ASM`, compilation target, and automated build dependencies.
- **Automated Verification & py65 Test Suites ([tests/test_compile_sprites.py](tests/test_compile_sprites.py), [tests/test_secrets_runtime.py](tests/test_secrets_runtime.py))**:
  - Validated bit packing, sprite parsing, and ASM generation.
  - Tested `secrets_init` state initialization, margin $\ge 1$ line above platforms, Frame 0 missile graphics, inactive secret filtering, timer decrementing, and animation frame looping.

## [2026-10-16] - Sprite Studio Integration in Atari Scene Editor

- **Catalogue Model & Session Loading ([atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py))**:
  - Added optional `sprite_id: Optional[int] = None` to `CatalogDefinition` with validation (`1 <= sprite_id <= 255`).
  - Updated `to_dict()` and `from_dict()` for `EnemyDefinition` and `SecretDefinition` to serialize and deserialize `sprite_id`.
  - Added `sprites: dict[int, Any]` and `sprites_path: Optional[Path]` to `ProjectCatalogues`.
  - Implemented `ProjectCatalogues.load_sprites_from_json(path)` supporting Sprite Studio format (`version: 1`, `sprites: [...]`).
  - Ensured sprite definitions are strictly loaded on demand via user action (menu/button) and not automatically persisted in [scenes/definitions.json](scenes/definitions.json), guaranteeing comboboxes start disabled.
- **Scene Model & Commands ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py), [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py))**:
  - Added `sprite_id: Optional[int] = None` to `SceneObjectElement`, serialized in `to_dict()` and `from_dict()`.
  - Added `SceneObjectElement.get_effective_sprite_id(catalogues)` to inherit definition's sprite mapping or use an instance override.
  - Added `new_sprite_id` parameter to `Scene.update_object_props()` and `UpdateSceneObjectPropsCommand`.
- **Catalogue Dialog UI ([atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py))**:
  - Added `btn_load_sprites` ("Load Sprites...") button in the catalogue manager footer.
  - Added `sprite_combo` (`QComboBox`) for Enemies and Secrets: strictly disabled (`setEnabled(False)`) when no sprites are loaded, with tooltip explaining how to unlock it.
  - Implemented `_populate_sprite_combo()` to dynamically unlock the combobox (`setEnabled(True)`) and populate available sprites (`id: description`) only after a sprite JSON is loaded.
  - Updated enemy and secret save/selection handlers to map and display `[Sprite: X]` in entry lists and form controls.
  - Allowed multiple enemies and secrets to map to the same sprite while restricting each entry to at most one sprite.
- **Main Window & Menus ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Added menu items: `Load &Sprites (JSON)...` under `&Catalogues` and `Load &Sprites (JSON)...` under `&File`.
  - Implemented `MainWindow.load_sprites_from_json(file_path)` to load sprite files on demand.
  - Added `new_obj_sprite_combo` to New Object Creator and `obj_prop_sprite_combo` to Selected Object properties (both strictly disabled when sprites are not loaded, enabled upon loading).
  - Connected `_on_obj_prop_sprite_changed` to push `UpdateSceneObjectPropsCommand(new_sprite_id=...)`.
- **Scene Graphics Item & Exporter ([atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py), [scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Updated `SceneObjectGraphicsItem` tooltip to display mapped `Sprite: ID {id} ({description})`.
  - Added `sprite_id: Optional[int] = None` to `CatalogueItem` in [scripts/compile_scenes.py](scripts/compile_scenes.py) and updated `load_catalogues()`.
- **Automated Verification ([tests/test_catalogues.py](tests/test_catalogues.py))**:
  - Added `TestSpriteStudioIntegration` test suite covering validation, JSON loading of [sprites/objects.sprite.json](sprites/objects.sprite.json), combobox disabled state verification prior to loading, unlock after loading, multi-mapping, effective sprite resolution, and main window menu integration.
  - Ran `make all`: all 364 tests passed, assembly and memory validation passed.


## [2026-10-16] - Sprite Studio Integer ID (1-255) & Description Field

- **Data Models ([sprite_studio/models.py](sprite_studio/models.py))**:
  - Changed `Sprite.id` from `str = "NEW_SPRITE"` to `int = 1` (valid range 1..255).
  - Added `Sprite.description: str = ""` (string with maximum 40 characters).
- **Validation Engine ([sprite_studio/validation.py](sprite_studio/validation.py))**:
  - Updated `validate_project` to enforce integer IDs in range `1 <= id <= 255`, rejecting non-integers (including booleans), out-of-range values, and duplicates.
  - Added validation for `description`, ensuring it is a string not exceeding 40 characters.
- **Serialization & Backward Compatibility ([sprite_studio/io.py](sprite_studio/io.py))**:
  - Updated `load_project` to parse integer IDs with fallback, migrate legacy string IDs, and load `description`.
  - Updated `save_project` to emit `id` as integer and `description` as string.
  - Migrated [sprites/secret-cd.sprite.json](sprites/secret-cd.sprite.json) to integer ID and added `"description": "Secret CD"`.
- **Properties & UI Controls ([sprite_studio/widgets/properties.py](sprite_studio/widgets/properties.py))**:
  - Replaced ID `QLineEdit` with `QSpinBox` bounded to 1..255 emitting `id_changed(int)`.
  - Added description `QLineEdit` with `maxLength=40` emitting `description_changed(str)`.
  - Implemented focus-preserving value updates in `update_from_sprite` to avoid cursor jumping while typing.
- **Sprite List & Main Window Integration ([sprite_studio/widgets/sprite_list.py](sprite_studio/widgets/sprite_list.py), [sprite_studio/main.py](sprite_studio/main.py))**:
  - Display list items as `f"{sprite.id}: {sprite.description}"` or `f"{sprite.id}"`.
  - Added `update_sprite_display` to update list items without reselecting or triggering re-render cascades.
  - Updated `_on_add_sprite` and `_on_copy_sprite` to automatically allocate the smallest unused integer ID in 1..255.
  - Added undo/redo commands for description and ID modifications.
- **Automated Verification ([tests/test_sprite_studio.py](tests/test_sprite_studio.py))**:
  - Created test suite covering models, validation, serialization, legacy JSON migration, UI widgets, and undo/redo workflows.
  - Ran `make all`: all 359 tests passed.

## [2026-10-16] - Intro Music Replacement & Dynamic Tempo Test Harness

- **Intro Music Composition ([music/intro.dsl](music/intro.dsl))**:
  - Replaced intro music with new composition ("Rlyeh Awakening") at 140 BPM using 16-bit bass mode (`audctl_mode = $10`, `frames_per_tick = 4`).
  - Compiled DSL to [gen/intro_music.asm](gen/intro_music.asm) via [scripts/compile_music.py](scripts/compile_music.py).
- **Dynamic Tempo Test Harness ([tests/test_intro_music.py](tests/test_intro_music.py))**:
  - Updated `test_audio_play_intro_initialization` and `test_audio_update_advances_frame` to read song tempo directly from the compiled header (`mpu.memory[labels["MUSIC_INTRO_DATA"]]`) rather than asserting hardcoded 90 BPM (`frames_per_tick = 5`).
- **Build & Memory Verification**:
  - Ran `make all`: all 349 tests pass; binary [call_of_the_wintermon.xex](call_of_the_wintermon.xex) compiled cleanly.
  - Memory validation passes with 36,373 bytes total allocated and 4,587 bytes headroom below `$C000`.

## [2026-10-16] - Fix 1-Scanline Enemy Artifacts via 3x WSYNC Alignment

- **Root Cause Analysis ([engine/dli.asm](engine/dli.asm))**:
  - Identified the source of the 1-scanline horizontal stripes indicated by the user (purple stripe at $X=107$ corresponding to Enemy 1, blue stripe at $X=116$ corresponding to Enemy 7):
  - In ANTIC Mode D (2 scanlines per mode line), triggering DLI on line $2L-2$ (e.g. line 6) occurs on scanline 1 of that line (scanline 45).
  - The gap before line $2L$ (scanline 48) spans 3 TV scanlines: remaining scanline 1 of line 6, followed by scanlines 0 and 1 of pre-pas line 7.
  - Using only 2x `WSYNC` caused Faza B to start 1 scanline too early (scanline 47 instead of 48). Consequently, Faza B finished 1 scanline early (scanline 54), causing Faza C (guard line enemy positioning) to run on scanline 55 (the 8th scanline of the platform PMG bitmap, which still contained `$FF`).
  - When Faza C updated `HPOSP` to the enemy position and `COLPM` to the enemy color, the hardware immediately rendered an 8-pixel horizontal stripe in that enemy's color for that single scanline.
- **Cycle-Exact Scanline Alignment ([engine/dli.asm](engine/dli.asm))**:
  - Added the 3rd `STA WSYNC` in Faza A, correctly halting through all 3 scanlines (scanline 1 of line $2L-2$, scanlines 0 and 1 of line $2L-1$), aligning Faza B iteration 0 to cycle 0 of scanline $2L$ (the first scanline of platform PMG memory).
  - Faza C now executes cleanly on scanline $2L+8$ (the true guard line), where PMG memory is `$00`, eliminating both artifact lines completely.
- **Automated Verification ([tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Updated `test_dli_faza_a_cycle_budget_and_faza_b_iter0` py65 test harness to step across the 3 synchronizing `WSYNC`s. All 349 tests pass.

- **Unified Color Table Generation ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Replaced redundant 24 color tables (`pas_c1_sl0..7`, `pas_c2_sl0..7`, `pas_c3_sl0..7`) in `SceneDliCompiledData` and `compile_scene_dli_data()` with a single unified `pas_color_sl: list[list[int]]` (8 scanlines $\times$ 6 pas).
  - Updated `generate_scenes_dli_asm()` to emit `pas_color_sl0..7` (34 tables total $\times$ 6 bytes + 15 bytes Zone 0 = 219 bytes per scene, down from 315 bytes).
  - Saved 192 bytes of ROM in `SCENES_DATA` segment ($5000) across 2 scenes.
- **Engine DLI Buffering & Faza B Execution ([engine/dli.asm](engine/dli.asm))**:
  - Replaced 24-table double buffer allocation with 8 tables (`dli_pas_color_sl0..7`), saving 256 bytes in `DLI_SEGMENT` ($6100).
  - Reduced `DLI_TABLE_COUNT` from 50 to 34 and trimmed `dli_table_ptrs_lo` / `dli_table_ptrs_hi` by 32 bytes.
  - Streamlined Faza B iteration 0 from 60 cycles to 48 cycles before WSYNC (single `LDA dli_pas_color_sl0,y` followed by `STA COLPM1/2/3`).
  - Streamlined Faza B iterations 1–7 from 32 cycles to 24 cycles before WSYNC (single `LDA dli_pas_color_slN,y` followed by `STA COLPM1/2/3`, `STA COLPF3`).
  - Saved 68 cycles per pas (408 cycles per frame across all 6 pas).
- **Test Suite Updates ([tests/test_compile_scenes.py](tests/test_compile_scenes.py))**:
  - Updated `make_dummy_dli()` to construct `SceneDliCompiledData` with `pas_color_sl`.
  - Updated missile platform test assertions to resolve coordinates dynamically.
  - Verified 349 tests pass cleanly (`make all` and `make check_memory`).

- **Open Scene Target Path Fix ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Fixed `TypeError: argument should be a str or an os.PathLike object ..., not 'NoneType'` in `open_scene()`.
  - Replaced `Path(file_path)` with `Path(target_path).resolve()` on line 989, ensuring that when `open_scene()` is invoked without arguments from the menu, the file path selected via `QFileDialog` is correctly stored in `self.current_file_path`.
- **Eliminate QFont Warning ([atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py))**:
  - Removed redundant `font.setPixelSize(6)` following `QFont("Monospace", 6)` in `PlatformGraphicsItem`, resolving `QFont::setPointSize: Point size <= 0 (-1)` warnings.
- **Automated Verification ([tests/test_gui_integration.py](tests/test_gui_integration.py))**:
  - Added `test_open_scene_with_file_dialog` testing `open_scene(None)` with mock file selection dialog. All 349 tests pass.

## [2026-10-16] - Row-Based Platform Color Profiles Architecture

- **Row-Based Profile Assignment ([atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py))**:
  - Added `row_color_profiles: list[Optional[int]]` to `Scene` model, replacing per-platform profile assignment with uniform row-level profiles (all platforms in a row share that row's profile).
  - Implemented `get_row_color_profile_id()`, `set_row_color_profile_id()`, and `set_platform_color_profile()`.
  - Added automatic synchronization in `add_platform()`, `move_platform()`, and `__post_init__()`: platforms on row $r$ immediately reflect row $r$'s profile, and moving a platform between rows dynamically adapts it to the destination row's profile.
- **Scene Serialization & Migration ([atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py))**:
  - Updated `SceneSerializer.to_dict()` and `from_dict()` to serialize `row_color_profiles`.
  - Maintained backward compatibility: legacy scenes without `row_color_profiles` automatically infer row profiles from their platforms.
- **Scene Editor UI ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py), [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py))**:
  - Added `ChangeRowColorProfileCommand` with full Undo/Redo support.
  - Added dedicated `Platform Row Color Profiles` group in Tab 2 with combo selectors for each of the 6 platform rows (Row 0..5, y=8..88).
  - Updated Selected Platform panel to show and edit the selected platform's row profile, immediately updating all platforms sharing that row.
- **Compiler Pipeline & DLI Color Uniformity ([scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Updated `parse_scene_json` to support `row_color_profiles` and assign uniform scanline colors to all platforms in each row.
  - Initialized `pas_c1_sl`, `pas_c2_sl`, `pas_c3_sl` with the row's color profile in `compile_scene_dli_data`, ensuring sprite channels and missile platforms (`COLPF3`) share the exact same scanline colors across the row.
  - Configured `scenes/01-forest.json` and `scenes/02-forest-castle.json` with explicit `row_color_profiles`.
- **Automated Verification ([tests/test_platform_profiles.py](tests/test_platform_profiles.py))**:
  - Added unit and integration tests verifying row profile sharing, moving platforms across rows, command undo/redo, and JSON round-trip serialization.
  - Verified full test suite (`make all`: 348 tests passed, 3,505 bytes headroom).

## [2026-10-16] - DLI Timing Fix via 1-Line Pre-Trigger & SIZEM Hardware Fix

- **DLI Trigger Re-Alignment ([main.asm](main.asm))**:
  - Shifted all 6 DLI triggers in `dlist_game` by 1 Mode D line earlier: from lines 7, 23, 39, 55, 71, 87 to lines 6, 22, 38, 54, 70, 86.
  - Gives Faza A an entire pre-pas Mode D line (2 scanlines = 228 cycles) before the start of each platform pas (lines 8, 24, 40, 56, 72, 88).
- **2x WSYNC Scanline 2L Synchronization ([engine/dli.asm](engine/dli.asm))**:
  - Synchronized Faza A to the start of scanline `2L` via double `STA WSYNC` (halting through the 2 scanlines of the pre-pas line).
  - Eliminates the 1-scanline late start of Faza B with 100% cycle-exact determinism across PAL, NTSC, and py65 emulation.
- **GTIA SIZEM Missile Platform Width Fix ([engine/dli.asm](engine/dli.asm))**:
  - Identified root cause of missile platforms appearing as 4 dashes: GTIA size register requires `%11` (bit 0=1 and bit 1=1) for 4x quad width; `%10` (`$AA`) is parsed by GTIA as 1x width.
  - Restored `LDA dli_sizem,y / STA SIZEM` in Faza A, which applies `%11111111` (`$FF`) generated by `compile_scenes.py` for 32px missile platforms (forming a solid 32-pixel platform).
  - Configured `STA SIZEM = #0` in Faza C and `dli_vblank_update` so zone secrets use normal 1x missile widths.
- **Automated Verification ([tests/test_dli_system.py](tests/test_dli_system.py), [tests/test_convert_tiles.py](tests/test_convert_tiles.py))**:
  - Updated DLI line indices in test harnesses to reflect shifted lines `{6, 22, 38, 54, 70, 86}`.
  - Verified Faza A cycle budget, 2x WSYNC execution, and SIZEM transitions across all 6 DLIs. All 344 tests pass.

## [2026-10-16] - DLI Faza A Reduction to 51 Cycles & Faza B Iteration 0 Missile Setup

- **Faza A Optimization to 51 Cycles ([engine/dli.asm](engine/dli.asm))**:
  - Removed `HPOSM0-3` setup from Faza A (saved 32 cycles), reducing Faza A pre-WSYNC execution to exactly 51 cycles.
  - Guarantees `STA WSYNC` is reached well within the ~60 CPU cycle budget of scanline `2L-1`, preventing scanline spillover.
- **Faza B Iteration 0 Missile Positioning ([engine/dli.asm](engine/dli.asm))**:
  - Removed the temporary Faza B prologue (`SIZEM` / `PRIOR` conditional branching).
  - Moved `HPOSM0-3` to Faza B iteration 0 on scanline `2L` along with `COLPM1..3` (60 cycles total, cleanly fitting scanline `2L`).
  - Removed `STA COLPF3` from iteration 0 to reserve cycles for missile positions.
- **Global Hardware Constants ([engine/dli.asm](engine/dli.asm), [scripts/compile_scenes.py](scripts/compile_scenes.py))**:
  - Configured `SIZEM = $AA` (quad-width missiles) and `PRIOR = $11` (5th player mode enabled) as global frame constants in `dli_vblank_update`.
  - Removed `STA SIZEM` and `STA PRIOR` resets from Faza C guard line so the hardware constants persist across all 6 platform pas.
  - Updated `scripts/compile_scenes.py` to default `HPOSM0-3` to `$FF` (offscreen) for pas and zones without active missile platforms or secrets.
- **Automated Verification ([tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Updated py65 emulation harness `test_dli_faza_a_cycle_budget_and_faza_b_iter0` confirming Faza A reaches WSYNC in $\le 60$ cycles (~51 cycles) and iteration 0 completes within $\le 65$ cycles (~60 cycles).

## [2026-10-16] - DLI Faza A Cycle Reduction and Faza B PRIOR/SIZEM Prologue

- **Cycle Budget Optimization ([engine/dli.asm](engine/dli.asm))**:
  - Removed X register saving (`stx dli_save_x`) from DLI entry and restoration (`ldx dli_save_x`) from DLI exit, saving 6 cycles (X is never modified by any subroutine inside `dli_handler`).
  - Removed `lda dli_sizem,y / sta SIZEM` (8 cycles) and `lda #$11 / sta PRIOR` (6 cycles) from Faza A, saving 14 cycles.
  - Reduced Faza A execution before `STA WSYNC` down to 79 cycles (fits safely inside the 85-cycle window on scanline `2L-1`), eliminating the 1-scanline late start of Faza B.
- **Faza B Prologue Implementation ([engine/dli.asm](engine/dli.asm))**:
  - Moved SIZEM application to the beginning of Faza B on scanline `2L`.
  - Implemented dynamic PRIOR derivation (Option B): evaluates `dli_sizem,y` to set `PRIOR = $11` if missile 5th player platform is active (`SIZEM != 0`), or `PRIOR = $01` if no missile platform is present (`SIZEM == 0`).
  - Avoided adding any new tables or memory buffers, preserving 100% data compatibility and zero extra RAM consumption.
- **Automated Verification ([tests/test_dli_system.py](tests/test_dli_system.py))**:
  - Updated `test_dli_handler_full_execution_and_palette_transition` to assert that register X is strictly preserved across all 6 DLI phases.
  - Added `test_dli_faza_a_cycle_budget_and_faza_b_prologue` to emulate instruction execution up to `WSYNC`, asserting Faza A reaches WSYNC in <= 85 cycles and verifying PRIOR and SIZEM values in Faza B prologue.

## [2026-10-16] - Atari Scene Editor QAction Triggered Bool TypeError Fix

- **Qt Signal Argument Guard ([atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py))**:
  - Fixed `TypeError: argument should be a str or an os.PathLike object where __fspath__ returns a str, not 'bool'` occurring when clicking `Catalogues -> Load Catalogues (JSON)...`.
  - Root cause: `QAction.triggered(bool checked = False)` emits a boolean argument. Slots with default parameters `file_path: Optional[Path | str] = None` received `file_path=False`, failing `file_path is None` and attempting `Path(False)`.
  - Replaced `if file_path is None:` with `if not file_path or isinstance(file_path, bool):` in `load_catalogues_from_json` and guarded `open_scene`.
  - Wrapped action connections (`self.act_load_catalogues.triggered.connect(lambda: self.load_catalogues_from_json())` and `act_open.triggered.connect(lambda: self.open_scene())`) to prevent signal parameters from bleeding into path arguments.
- **Automated Verification ([tests/test_catalogues.py](tests/test_catalogues.py))**:
  - Added unit test `test_load_catalogues_triggered_action` verifying `load_catalogues_from_json` safely handles boolean inputs and launches file dialog without error.

## [2026-10-16] - Memory Map Visualizer Dynamic Free Block & Zero Page Fixes

- **Dynamic Free Block Resolution ([scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Replaced hardcoded text `($60CA–$67FF)` in the PDF largest-gap overview panel with dynamic evaluation of `max(free_gaps, key=lambda g: g.size)`.
  - Added contextual description annotations to free gaps (`describe_free_gap`), identifying origin of vacated headroom (e.g., `$2C1E–$2FFF` vacated by `scenes_data`, `$22D0–$23FF` vacated by title code, and `$5C6B–$5FFF` headroom before DLIST).
  - Fixed duplicate size printing in the memory map zoom bar (`FREE RAM (994 B) (994 B)` -> `★ FREE: 994 B [$2C1E–$2FFF]`).
- **Zero Page Allocation Audit ([scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Corrected stale `$B8–$FF` free block display to reflect modern layout in [zeropage.asm](zeropage.asm): `$B8–$C0` used by DLI Engine, leaving `$C1–$FF` (63 bytes) available.
- **Segment Naming Consistency ([scripts/check_memory.py](scripts/check_memory.py), [scripts/generate_memory_map.py](scripts/generate_memory_map.py))**:
  - Updated segment `0x4000` label to "Title VRAM & Scroller" and `0x5000` to "Scene Data, Title & Intro Music" across memory validation and visualization tools.

## [2026-10-16] - Intro Screen Background Music (music/intro.dsl)

- **Music Tooling DSL Support ([scripts/compile_music.py](scripts/compile_music.py))**:
  - Enhanced `compile_music` to detect `.dsl` files and invoke `generate_music_from_dsl` from the `atari_music` engine alongside `.json` compositions.
  - Automatically exports relocatable MADS assembly with configurable label prefix (`music_intro_data`).
- **Build Pipeline Integration ([Makefile](Makefile))**:
  - Added `MUSIC_INTRO_DSL := music/intro.dsl` and `MUSIC_INTRO_ASM := $(GEN_DIR)/intro_music.asm`.
  - Added compilation rule generating `$(MUSIC_INTRO_ASM)` from `$(MUSIC_INTRO_DSL)` with label `music_intro_data`.
  - Added `$(MUSIC_INTRO_ASM)` as prerequisite to `music:` and `$(TARGET)`.
- **Audio Manager & Intro Scene Driver ([lib/audio.asm](lib/audio.asm), [scenes/intro.asm](scenes/intro.asm))**:
  - In `lib/audio.asm`, implemented `audio_play_intro` subroutine loading `music_intro_data` pointers into `music_init` and triggering `music_play`.
  - In `scenes/intro.asm` (`intro_init`), calls `audio_play_intro` to start music when the Intro screen is entered.
  - In `scenes/intro.asm` (`intro_run`), calls `audio_update` every VBLANK frame to advance the POKEY music player.
  - In `scenes/intro.asm` (`@fire_pressed`), calls `audio_stop` to silence all POKEY channels before transitioning to `STATE_GAME`.
- **Memory Map Placement ([main.asm](main.asm))**:
  - Included `gen/intro_music.asm` (1,299 bytes) in the expanded `$5000` block (`$5000-$5C6A`) right after `scenes/title.asm`.
  - Leaves 917 bytes of headroom before `$6000` (`DLIST_ADDR`) and 3,492 bytes of total headroom below `$C000`.
- **Automated Verification**:
  - Added [tests/test_intro_music.py](tests/test_intro_music.py) testing DSL compilation, symbol resolution, `audio_play_intro` player state, `audio_update` tick advancement, `audio_stop` POKEY silencing, and `intro_init` triggering playback.
  - All 342 unit and py65 emulation tests passed; memory validation passed.


## [2026-10-16] - Smooth ANTIC Mode 2 Marquee Scroller Under Title Screen

- **Marquee Text Compiler ([scripts/compile_scroll_text.py](scripts/compile_scroll_text.py))**:
  - Implemented standalone text compiler converting UTF-8 text ([scroll/title.txt](scroll/title.txt)) to ANTIC 2 internal screen display codes (`0..127`), supporting standard ASCII and Polish diacritics.
  - Automatically appends trailing spaces (minimum 24 spaces) to guarantee a clean visual gap before the marquee loops.
  - Generates [gen/title_scroll_text.asm](gen/title_scroll_text.asm) containing `TITLE_SCROLL_TEXT_LEN` and formatted `.byte` tables.
- **Title Display List & Scroller Integration ([main.asm](main.asm))**:
  - Defined `TITLE_SCROLL_VRAM_LEN = 48` buffer equate (normal playfield width fetches 48 bytes with `DL_HSCROL`).
  - Placed 48-byte scrolling VRAM line `title_scroll_vram` ($4F00-$4F2F) and compiled text `title_scroll_text` ($4F30-$4FC6) into the `$4000-$4FFF` segment immediately after `gen/title.bin`.
  - Updated `dlist_title` ($6000) to 229 scanlines: 16 top blank scanlines, 96 Mode D lines (192 scanlines), 4 blank separator scanlines, 1 blank scanline with DLI (`DL_BLANK1 | DL_DLI`), 1 line ANTIC Mode 2 (`DL_MODE_2 | DL_LMS | DL_HSCROL` pointing to `title_scroll_vram`), 8 bottom blank scanlines, and `DL_JVB`.
  - Relocated [scenes/title.asm](scenes/title.asm) into the expanded `$5000` block (`$5000-$5757`), freeing up 240+ bytes in the `$2000` engine segment (now 314 bytes free before `$2400`).
- **Driver & DLI Routines ([scenes/title.asm](scenes/title.asm))**:
  - In `title_init`: sets `CHBAS`/`CHBASE` to `intro_font` ($24), hooks `dli_title_scroll` to `VDSLST`, enables NMI `VBLANK + DLI = $C0`, clears `title_scroll_vram` with spaces ($00), and resets scroll state (`title_scroll_fine = 3`).
  - In `title_run`: executes `update_title_scroll` once per frame to advance the ticker. On fire/key exit to `STATE_INTRO`, resets `HSCROL = 0` and restores `NMIEN = $40`.
  - Implemented `dli_title_scroll`: triggers on the blank scanline right before Mode 2, executes `WSYNC`, applies `HSCROL = title_scroll_fine`, sets `COLPF2 = $00` (black background for text line), and `COLPF1 = COLOR1` (text foreground tracks 28-frame fade-in).
  - Implemented `update_title_scroll`: decrements `title_scroll_fine` (3 -> 2 -> 1 -> 0); on underflow wraps to 3, coarse-shifts the 48-byte buffer left by 1 character, fetches next screen code from `title_scroll_text,x`, and advances `title_scroll_idx` (wrapping at `TITLE_SCROLL_TEXT_LEN`).
- **Build Pipeline & Automated Testing**:
  - Updated [Makefile](Makefile) with `TITLE_SCROLL_SRC`, `TITLE_SCROLL_ASM`, and build prerequisites.
  - Added [tests/test_title_scroll.py](tests/test_title_scroll.py) covering text compilation, symbol resolution, `title_init` state initialization, py65 emulation of fine/coarse scroll progression, and `dli_title_scroll` register updates.
  - All 336 unit/integration tests passed; memory validation passed.


## [2026-10-16] - Switch Title Screen to ANTIC Mode D (160x95) and Relocate Scene Data to $5000

- **ANTIC Mode D Title Screen (3,840 bytes vs 7,696 bytes)**:
  - In [scripts/convert_image.py](scripts/convert_image.py), added `convert_image_to_antic_d()` converting 160x95..97 4-color indexed images to standard 160x96 2bpp ANTIC Mode D binary (`gen/title.bin`, 3,840 bytes). Updated CLI to make Mode D default.
  - In [Makefile](Makefile), updated `TITLE_IMG := images/title2.png`.
  - In [scenes/title.asm](scenes/title.asm), converted title screen driver to ANTIC Mode D with 4-color palette (`COLPF0 = $C4` dark green, `COLPF1 = $CA` medium green, `COLPF2 = $EE` light yellow-green, `COLBK = $00` black). Replaced 1-color luminance fade with 8-step fade tables (`title_fade_c0..c2`) smoothly fading all 3 playfield registers over 28 frames.
  - In [main.asm](main.asm), replaced 2-segment Mode F `dlist_title` with a clean 96-line Mode D display list (`dlist_title` at `$6000`, 104 bytes) with a single LMS pointing to `TITLE_VRAM = $4000`.
- **Memory Map Architecture Refactoring (Headroom increased from 1.28 KB to 5.16 KB)**:
  - Relocated `SCENES_DATA` from `$2C30` to `$5000`, now including both `gen/scenes_data.asm` (796 B) and `gen/scenes_dli_data.asm` (666 B).
  - Relocated `RENDER_TABLES` to page-aligned `$7A00`, containing strictly `engine/render_tables.asm` (flip table) and `engine/render.asm` (blitter).
  - Freed 994 bytes of low RAM gap between `$2C1E` and `$3000` (before `GAME_VRAM`).
  - Created 2,626 bytes of contiguous unallocated headroom in `$55BE-$5FFF` allowing scene definitions and DLI tables to scale to 10+ scenes.
  - Created 628 bytes of headroom in `$7D8C-$7FFF` before `$8000` (`TILES_ADDR`).
  - Total allocated User RAM reduced from 39,671 to 35,800 bytes; headroom below `$C000` expanded to 5,160 bytes.
  - Updated [scripts/check_memory.py](scripts/check_memory.py) and [scripts/generate_memory_map.py](scripts/generate_memory_map.py) with the new segment locations.
- **Test Suite Updates**:
  - In [tests/test_convert_image.py](tests/test_convert_image.py), added unit tests for `convert_image_to_antic_d`.
  - In [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py), updated title initialization and fade tests for 4-color Mode D palette.
  - All 330 unit/integration tests passed; memory validation passed.

## [2026-10-16] - Platform PMG Patterns and Hardcoded SIZEP in DLI Faza A

- **Hardcoded SIZEP in Faza A**:
  - In [engine/dli.asm](engine/dli.asm) (`dli_handler`), replaced dynamic indexing of `dli_sizep1..3,y` with hardcoded `lda #3; sta SIZEP1; sta SIZEP2; sta SIZEP3`, saving 10 cycles in Faza A (~108 cycles total) and eliminating scanline timing overflow into Faza B.
  - SIZEM remains dynamic (`dli_sizem,y`), and Faza C continues resetting `SIZEP1..3 = 0` and `SIZEM = 0` for Zone enemies and secrets.
- **Scene Compiler PMG Pattern Generation**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), added `WIDTH_TO_PMG_PATTERN` mapping (32px $\rightarrow$ `$FF`, 16px $\rightarrow$ `$F0`, 8px $\rightarrow$ `$C0`, 24px $\rightarrow$ `$FC`), `ScenePmgPatterns` dataclass, and extraction of 18 pattern bytes per scene (6 passes $\times$ 3 channels).
  - Generated `scene_{sym}_pmg_patterns` tables and pointer arrays `scene_pmg_patterns_lo` and `scene_pmg_patterns_hi` in [gen/scenes_dli_data.asm](gen/scenes_dli_data.asm).
- **DLI PMG Pattern Staging and Buffer Update**:
  - In [zeropage.asm](zeropage.asm), allocated `dli_scene_pmg_ptr = $BF` (2 bytes, `$BF-$C0`).
  - In [engine/dli.asm](engine/dli.asm), implemented `dli_apply_pmg_patterns` subroutine copying 18 pattern bytes from ROM into PMG memory for P1..P3 across all 6 passes while keeping missiles solid `$FF`.
  - Updated `dli_init` to pre-fill PMG memory using Scene 0 patterns.
  - Updated `dli_stage_scene` to save `scene_pmg_patterns_lo/hi,x` into `dli_scene_pmg_ptr`.
  - Updated `dli_vblank_update` to call `dli_apply_pmg_patterns` upon committing a double-buffer swap (`dli_swap_requested != 0`).
- **Test Suite Updates**:
  - In [tests/test_dli_system.py](tests/test_dli_system.py), updated `test_dli_init_execution` to assert Scene 0 patterns (`$F0` for 16-px platforms) and added `test_pmg_patterns_are_applied_on_scene_change`.
  - Updated test runner helper `step_until_rts_or_rti` to support `target_sp` so nested subroutines do not prematurely terminate harness execution.
  - In [tests/test_compile_scenes.py](tests/test_compile_scenes.py), added `test_pmg_patterns_match_platform_widths`.
  - All 327 unit/integration tests passed; memory validation passed with segment ending at `$67F4` (below `$6800`) and headroom below `$C000` at 1,289 bytes.

## [2026-10-16] - Fix Bottom Platform (Row 5) Visibility and Missile Platform Coloring

- **PMG Pre-fill Scanline Alignment Fix**:
  - In [engine/dli.asm](engine/dli.asm) (`dli_init`), corrected pre-filled solid PMG offsets from `16, 48, 80, 112, 144, 176` to `48, 80, 112, 144, 176, 208`.
  - Mode D lines start after 24 blank scanlines (TV scanline 32), so Mode D line $Y$ corresponds to scanline $32 + (Y \times 2)$. The previous offsets omitted the bottom row 5 (Mode D line 88 $\rightarrow$ scanlines 208..215), leaving `PMG_PLAYER1..3` and `PMG_MISSILES` at 208..215 empty ($00).
  - Row 5 platforms (`platform-014` and `platform-002`) now render solid 8-scanline bars across scanlines 208..215.
- **5th Player Mode and Missile Platform Color Gradient**:
  - In [engine/dli.asm](engine/dli.asm) (`dli_handler`), configured `PRIOR = $11` in Faza A to enable 5th player mode (converting all 4 missiles into a single entity colored by `COLPF3`).
  - In Faza B, added `sta COLPF3` to each of the 8 scanline updates to mirror `COLPM1`, giving missile platforms the exact same color gradient as player platforms without consuming Mode D playfield palette registers.
- **Test Suite Alignment**:
  - In [tests/test_dli_system.py](tests/test_dli_system.py), updated `pas_scanline_starts` to `[48, 80, 112, 144, 176, 208]` and guard line assertions.
  - In [tests/test_compile_scenes.py](tests/test_compile_scenes.py), updated assertion for row 5 x coordinate ($48 + 48 = 96$).
  - All 325 unit/integration tests passed via `.venv/Scripts/python.exe -m pytest`.


- **Unified Catalogue Schema and File**:
  - Combined `platform_profiles.json`, `enemies.json`, and `secrets.json` into a single file [scenes/definitions.json](scenes/definitions.json) containing `version`, `enemies`, `secrets`, and `platform_profiles`.
  - Removed obsolete individual files (`enemies.json`, `secrets.json`, and `platform_profiles.json`).
- **Atari Scene Editor Architecture**:
  - In [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py), added `definitions_path` to `ProjectCatalogues`, updated `find_definitions_path()`, `load_from_paths()`, `load_from_dir()`, `save_to_dir()`, and `save_to_paths()` to default to and atomically persist [scenes/definitions.json](scenes/definitions.json) (while preserving fallback for legacy separate paths if explicitly supplied).
  - In [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py), updated `CataloguePathsDialog` to configure the unified `definitions.json` path while providing backwards-compatible properties for existing consumers and tests.
  - In [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py), updated `save_catalogues_to_json()`, `save_catalogues_as()`, and `configure_catalogue_paths()` to read, write, and configure [scenes/definitions.json](scenes/definitions.json).
- **Scene Compiler & Build Pipeline Integration**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), updated `load_catalogues()` and `load_platform_profiles()` to parse unified [scenes/definitions.json](scenes/definitions.json) directly.
  - Added `--definitions` / `-d` argument (defaulting to `scenes/definitions.json`) to `compile_scenes()` CLI.
  - In [Makefile](Makefile), updated `SCENES_DEFINITIONS := scenes/definitions.json` as prerequisite and parameter for `compile_scenes.py`.
- **Test Suite Updates**:
  - Updated [tests/test_compile_scenes.py](tests/test_compile_scenes.py), [tests/test_secret_row_constraints.py](tests/test_secret_row_constraints.py), [tests/test_platform_profiles.py](tests/test_platform_profiles.py), and [tests/test_catalogues.py](tests/test_catalogues.py) to assert and load against `scenes/definitions.json`.
  - Full test suite passed (325/325 tests) and clean build via `make all`.

- **Platform Profiles Auto-Save Fix in Atari Scene Editor**:
  - In [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py), added missing persistence calls `self.catalogues.save_to_dir(self.base_dir)` to `_on_new_profile_clicked`, `_on_duplicate_profile_clicked`, `_on_delete_profile_clicked`, and `_on_save_profile_clicked`.
  - Platform color profile changes are now immediately and atomically written to `platform_profiles.json` on disk.
- **Relocated Catalogues to `scenes/` as Default Directory**:
  - Moved `enemies.json`, `secrets.json`, and `platform_profiles.json` into [scenes/](scenes/).
  - Updated `ProjectCatalogues.find_catalogue_paths()` and `find_platform_profiles_path()` in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py) to check `scenes/` first and default to `scenes/`.
  - Updated [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py) `CataloguePathsDialog` and [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py) `save_catalogues_to_json()`, `save_catalogues_as()`, and `configure_catalogue_paths()` to configure and persist `platform_profiles.json` alongside enemies and secrets.
- **Scene Compiler & Build Pipeline Updates**:
  - In [scripts/compile_scenes.py](scripts/compile_scenes.py), updated `load_catalogues()`, `load_platform_profiles()`, and `compile_scenes()` to resolve catalogue files from `scenes/` by default with fallback to parent/scenes directories.
  - Updated CLI argument defaults for `--enemies`, `--secrets`, and `--profiles` to `scenes/enemies.json`, `scenes/secrets.json`, and `scenes/platform_profiles.json`.
  - Updated [Makefile](Makefile) target dependency for `scenes_data.asm` and `scenes_dli_data.asm` to use `scenes/enemies.json`, `scenes/secrets.json`, and `scenes/platform_profiles.json`.
- **Test Suite Updates**:
  - Updated [tests/test_compile_scenes.py](tests/test_compile_scenes.py), [tests/test_secret_row_constraints.py](tests/test_secret_row_constraints.py), and [tests/test_catalogues.py](tests/test_catalogues.py) to expect catalogues in `scenes/` and support 3-path configuration dialog.
  - Added new integration tests in [tests/test_platform_profiles.py](tests/test_platform_profiles.py): `test_catalogues_dialog_profile_auto_save_to_scenes_dir` and `test_default_catalogue_paths_point_to_scenes_dir`.
  - All 325 tests passing, `make all` clean build with memory verification.


## [2026-10-16] - Platform Widths via Dynamic SIZEP and SIZEM per Pas

- **Per-Pas Dynamic SIZEP and SIZEM**:
  - Replaced hardcoded `#3` and `#$FF` in Faza A of `dli_handler` in [engine/dli.asm](engine/dli.asm) with dynamic loads from `dli_sizep1,y`, `dli_sizep2,y`, `dli_sizep3,y`, and `dli_sizem,y`.
  - Configured hardware sizes according to GTIA specification: 32 px $\rightarrow$ `SIZEP=3` (quadruple width, 32 color clocks), 16 px $\rightarrow$ `SIZEP=1` (double width, 16 color clocks), 8 px $\rightarrow$ `SIZEP=0` (normal width, 8 color clocks), inactive $\rightarrow$ 0.
  - Configured missile platform size: 32 px (4 $\times$ 8 px) $\rightarrow$ `SIZEM=$FF` (%11111111, 4 quadruple-width missiles spaced by 8 color clocks).
- **PMG Missile Pre-Fill Pattern Correction**:
  - Corrected PMG missiles pre-fill pattern in `dli_init` in [engine/dli.asm](engine/dli.asm) from `$FC` to `$FF` so all 4 missiles (M0..M3) are solid 8-scanline bars in 5th player (5P) mode.
  - Updated [tests/test_dli_system.py](tests/test_dli_system.py) line 191 to assert `$FF`.
- **50-Table DLI Data Expansion (315 Bytes/Scene)**:
  - Added 4 new tables (`sizep1`, `sizep2`, `sizep3`, `sizem`) of 6 bytes each:
    - [engine/dli.asm](engine/dli.asm): allocated double buffers `dli_sizep1..3`, `dli_sizem` (`:16 .byte 0`), updated `DLI_TABLE_COUNT = 50`, and registered table pointers in `dli_table_ptrs_lo` / `hi`.
    - [scripts/compile_scenes.py](scripts/compile_scenes.py): added `sizep1..3` and `sizem` to `SceneDliCompiledData`, updated `compile_scene_dli_data()` to decompose sprite platforms into segments based on `SUPPORTED_SPRITE_WIDTHS` (e.g. 48 px $\rightarrow$ 32 px with SIZEP=2 + 16 px with SIZEP=1) and calculate missile `SIZEM`, updated `generate_scenes_dli_asm()` to output the 4 tables in order matching table pointers.
- **Relocated RENDER_TABLES to $79D0**:
  - Relocated `RENDER_TABLES = $79D0` in [main.asm](main.asm) into the 49-byte gap between Audio (`$79CE`) and `$7A00`, preventing the expanded 634-byte `scenes_dli_data` segment from exceeding `$8000` (`TILES_ADDR`). Segment ends at `$7FD5` with 42 bytes headroom.
  - Updated [scripts/check_memory.py](scripts/check_memory.py) and [scripts/generate_memory_map.py](scripts/generate_memory_map.py) to recognize `0x79D0`.
- **Exporter Validation & Tests**:
  - Added build-time validation in `validate_scene_dli_platforms()` in [scripts/compile_scenes.py](scripts/compile_scenes.py): checks `SIZEP` matches platform width, `SIZEM` matches missile platform, and rejects unsupported widths.
  - Added `test_sizep_matches_platform_width` and `test_sizem_for_missile_platforms` in [tests/test_compile_scenes.py](tests/test_compile_scenes.py).
  - All 323 automated unit and integration tests passed; memory map validated cleanly via `make all`.


## [2026-10-15] - Fix Scene Exporter Platform Allocation & DLI Rendering (Bugs 1-3)

- **Bug 1: Platform Profile Collision in Exporter**:
  - Replaced `color_profile_id` grouping in `compile_scene_dli_data()` in [scripts/compile_scenes.py](scripts/compile_scenes.py) with sequential channel allocation.
  - Platforms in each pas are now sorted by X ascending and assigned to channels sequentially, ensuring platforms sharing the same profile (e.g. `platform-010` and `platform-011` in Pas 1) do not overwrite each other. Color profiles are assigned per occupied channel.
- **Bug 2: Multi-Segment Wide Platform Rendering**:
  - Implemented multi-segment chunking for platforms wider than 32 px in [scripts/compile_scenes.py](scripts/compile_scenes.py): sprite platforms $> 32$ px are split into 32 px segments across consecutive player channels (P1 $\rightarrow$ P2 $\rightarrow$ P3), with any remainder width mapped to missile channels (8 px per missile).
  - Missile platforms are segmented into 8 px chunks across M0..M3.
  - In Scene 1 (`01-forest`) Pas 5 ($y=88$), `platform-002` (96 px sprite) now allocates P1=$61, P2=$81, P3=$A1, while `platform-014` (32 px missile) allocates M0=$40, M1=$48, M2=$50, M3=$58 (total 128 px across 4 active channels).
- **Bug 3: Missing HPOSM0 in DLI Faza A & 46-Table Format Expansion**:
  - Added `lda dli_hpos_m0,y; sta HPOSM0` before `HPOSM1` in Faza A of `dli_handler` in [engine/dli.asm](engine/dli.asm).
  - Expanded DLI table format from 45 to 46 tables (291 bytes per scene: $46 \times 6 + 15$ bytes Zone 0):
    - Added `dli_hpos_m0 :16 .byte 0` to double-buffered tables in [engine/dli.asm](engine/dli.asm).
    - Updated `DLI_TABLE_COUNT = 46` and updated `dli_table_ptrs_lo` / `dli_table_ptrs_hi`.
    - Added `hpos_m0` to `SceneDliCompiledData` and updated `generate_scenes_dli_asm()` in [scripts/compile_scenes.py](scripts/compile_scenes.py).
- **Build-Time Hardware Validation**:
  - Added `validate_scene_dli_platforms()` in [scripts/compile_scenes.py](scripts/compile_scenes.py) enforcing:
    1. Every platform from JSON has a matching HPOS in generated data.
    2. Sum of platform widths in each pas does not exceed 128 px.
    3. Active channels per pas do not exceed 4 (P1, P2, P3, 5P).
    4. Platforms $> 32$ px occupy consecutive player channels P1 $\rightarrow$ P2 $\rightarrow$ P3 without skips.
- **Automated Verification**:
  - Added `test_scene_dli_data_matches_json` and `test_validate_scene_dli_platforms_rejects_invalid` in [tests/test_compile_scenes.py](tests/test_compile_scenes.py).
  - Full test suite passed (321 tests), `check_memory` passed with 1,487 bytes headroom below `$C000`, and `make all` clean.

## [2026-10-15] - Shared Display List & Unified DLI Architecture

- **Unified Display List (`dlist_game`) & DLI Triggers**:
  - Configured shared 96-line ANTIC Mode D ($0D) Display List in [main.asm](main.asm) with Display List Interrupt flag (`DL_DLI = $80`) on lines 7, 23, 39, 55, 71, and 87 (the last scanline before each of the 6 platform pas).
  - Maintained single shared Display List invariant without scene-specific colors, object IDs, or positions.
- **Unified 3-Phase DLI Engine & Double Buffering**:
  - Implemented [engine/dli.asm](engine/dli.asm) containing `dli_init`, `dli_stage_scene`, `dli_vblank_update`, and `dli_handler`.
  - Allocated double buffers at `$6100` (`DLI_BUFFERS`) with 45 tables (Buf 0 at +0, Buf 1 at +8) for zero-branch, `absolute,Y` indexed register staging.
  - Zero Page allocation in [zeropage.asm](zeropage.asm) for register preservation and state tracking (`dli_save_a`, `dli_save_x`, `dli_save_y`, `dli_pas_idx`, `dli_active_offset`, `dli_pending_offset`, `dli_swap_requested`).
  - **Faza A** (pre-WSYNC on scanline before pas): Sets up PMG sizes (`SIZEP1..3 = $03`, `SIZEM = $FC`), positions (`HPOSP1..3`, `HPOSM1..3`), and resets `PRIOR` bit 4 ($04).
  - **Faza B** (8 scanlines of pas): Unrolled per-scanline color updates for `COLPM1`, `COLPM2`, `COLPM3` in HBLANK, interspersed with `WSYNC`.
  - **Faza C** (post-pas guard line): Updates background palette `COLPF0..2` (swapping lower palette after pas 40, restoring upper palette after pas 88), restores normal width (`SIZEP1..3 = $00`, `SIZEM = $00`), restores `PRIOR` bit 4 ($14) if secret present, sets enemy P1..P3 / secret M0..M3 positions and colors for the upcoming zone, and increments pas counter.
  - Strict preservation of Hero Player 0: DLI never accesses `HPOSP0`, `SIZEP0`, or `COLPM0`. `COLBK` kept permanently black ($00).
- **Scene DLI Data Compiler & Exporter**:
  - Extended [scripts/compile_scenes.py](scripts/compile_scenes.py) with `compile_scene_dli_data()` and `generate_scenes_dli_asm()`.
  - Generates [gen/scenes_dli_data.asm](gen/scenes_dli_data.asm) (285 bytes per scene) mapping platforms, platform profiles (8 scanlines per profile), enemies, secrets, and palettes into SoA format.
- **Engine Lifecycle Integration**:
  - Initialized DLI system in [scenes/game.asm](scenes/game.asm) (`dli_init`, `dli_stage_scene`, `dli_vblank_update`).
  - Set hardware registers `SDMCTL = $3E` and `GRACTL = $03` for full PMG DMA and latching.
- **Build System & Validation**:
  - Updated [Makefile](Makefile), [scripts/check_memory.py](scripts/check_memory.py), and [scripts/generate_memory_map.py](scripts/generate_memory_map.py) for the `$6100` DLI segment.
  - Added [tests/test_dli_system.py](tests/test_dli_system.py) with 6 py65 CPU emulation tests verifying DLI structure, memory layout, PMG pre-fills, buffer staging isolation, VBLANK atomic commits, 6-pas execution, and Hero isolation.
  - Updated existing tests [tests/test_convert_tiles.py](tests/test_convert_tiles.py), [tests/test_compile_scenes.py](tests/test_compile_scenes.py), and [tests/test_memory_map.py](tests/test_memory_map.py).

## [2026-10-15] - Platform Profile ID Range Constraint (Integer 1-255) & QPainter Import Fix

- **Platform Profile ID Integer Constraint (1-255)**:
  - Updated `PlatformColorProfile.id` to `int` in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py), enforcing integer range 1-255 in `.validate()` and `.from_dict()` (rejecting 0, negative values, values > 255, booleans, and non-numeric strings, while parsing numeric strings).
  - Updated `DEFAULT_PLATFORM_PROFILES` with integer IDs: `1` (Glacial Ice), `2` (Ancient Gold), `3` (Castle Stone), and `4` (Forest Moss).
  - Updated `ProjectCatalogues.platform_profiles` mapping from `dict[str, PlatformColorProfile]` to `dict[int, PlatformColorProfile]`, normalizing profile IDs with `_normalize_id()` in `add_platform_profile`, `update_platform_profile`, `get_platform_profile`, `remove_platform_profile`, `get_profile_platform_usage`, and `duplicate_platform_profile`.
  - Updated `PlatformElement.color_profile_id` in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py) to `Optional[int] = None`, with integer 1-255 range validation in `.validate()` and `.from_dict()`.
  - Updated `ChangePlatformColorProfileCommand` in [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py) to use `Optional[int]` for old and new profile IDs.
  - Updated `CataloguesDialog` profile management UI in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py) to use `QSpinBox` with range 1-255 (`self.prof_id_spin`) instead of `QLineEdit`, allocating next available integer in `_on_new_profile_clicked()` and validating `1 <= new_id <= 255` in `_on_save_profile_clicked()`.
  - Updated `load_platform_profiles()` and platform parsing in [scripts/compile_scenes.py](scripts/compile_scenes.py) to load integer IDs and map `color_profile_id: int | None`.
- **Fixed QPainter paintEvent NameError**:
  - Imported `QPainter` from `PySide6.QtGui` in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py), resolving `NameError: name 'QPainter' is not defined` inside `PlatformPreviewBar.paintEvent`.
- **Updated Test Suite**:
  - Updated and extended [tests/test_platform_profiles.py](tests/test_platform_profiles.py) to test integer profile IDs (1-255), including boundary tests (1, 255), numeric string conversion, rejection of 0, negative, >255, non-numeric strings, and booleans for both `PlatformColorProfile` and `PlatformElement`. All 313 tests passing clean.

- **Updated Hardware Secret Row Limit Constraint** in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Enforced rule: on each platform row (`row_y`), at most one secret per unique `Dependency` value is allowed (including `Dependency = None`). Multiple secrets on the same row are permitted if and only if each has a distinct dependency.
  - Removed and replaced the previous 4-secrets-per-stage restriction (`MAX_SECRETS_PER_STAGE`).
  - Added helper methods `Scene.get_secret_dependency(definition_id)` and `Scene.get_dependency_display_name(dependency)`.
  - Added `Scene.duplicate_object()` with integrated validation against row constraints.
  - Updated `Scene.validate()` to group row secrets by `dep = self.get_secret_dependency(definition_id)` and raise `ObjectLimitExceededError` with descriptive conflict details if duplicate dependencies are found.
  - Updated `Scene.can_add_object_to_platform()` to block adding secrets whose resolved dependency matches an existing secret on the target platform row.
  - Updated `Scene.move_platform()` and `Scene.move_object()` to validate target row dependencies and prevent secret collision across platforms moving to the same row.
  - Updated `Scene.update_object_props()` to guarantee scene validity and roll back on dependency collision.
- **Enhanced Catalogue Model & Secret Dependency Conflict Detection** in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py) and [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py):
  - Added `ProjectCatalogues.get_secret_dependency()`, `ProjectCatalogues.get_dependency_display_name()`, and `ProjectCatalogues.check_scene_secret_dependency_conflict()`.
  - In `CataloguesDialog._on_save_secret_clicked()`, validated whether editing a secret's dependency introduces a row conflict on any existing scene secret instance, blocking the update and presenting a user warning if violated.
- **Integrated Validation in UI and Serialization** in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py) and [atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py):
  - Added row dependency collision pre-checks in `_on_obj_prop_definition_changed` and `_on_obj_prop_type_changed`.
  - Updated `SceneSerializer.from_dict()`, `from_json()`, and `load_from_file()` to support catalogues resolution and detect row dependency violations during project import and scene loading, raising `CorruptedFileError`.
- **Enforced Build-Time Export Validation** in [scripts/compile_scenes.py](scripts/compile_scenes.py):
  - Added `dependency: Optional[int] = None` to `CatalogueItem` and loaded secret dependencies in `load_catalogues()`.
  - Added validation in `parse_scene_json()` ensuring no platform row contains duplicate secret dependencies prior to assembly generation.
- **Updated Project Data & Catalogues** in [secrets.json](secrets.json):
  - Set `dependency: 1` on Exit Door (id 2) to establish the linear chain (Gold Key -> Exit Door), ensuring compatibility for existing multi-secret rows in `scenes/01-forest.json` and `scenes/02-forest-castle.json`.
- **Created Comprehensive Acceptance Test Suite** in [tests/test_secret_row_constraints.py](tests/test_secret_row_constraints.py) and updated [tests/test_scene_objects.py](tests/test_scene_objects.py):
  - Verified all 9 acceptance criteria: multiple distinct dependencies per row allowed (Examples A & D), duplicate `None` rejected (Example B), duplicate parent dependencies rejected across different secret types (Example C), same dependency across different rows allowed, horizontal/vertical platform and object moves blocked on collision, catalogue dependency changes protected against scene conflicts, duplicate secret creation safeguarded, import/export corruption detection, and existing scene stability. All 312 tests passing clean.

- **Implemented Atari GTIA Color/Luminance Palette & Validation Engine** in [atari-scene-editor/src/scene_editor/atari_palette.py](atari-scene-editor/src/scene_editor/atari_palette.py):
  - Provided 256-color composite Atari GTIA RGB palette table `ATARI_GTIA_PALETTE`.
  - Added conversion helpers `atari_color_to_rgb`, `atari_color_to_hex_rgb`, and `format_atari_color_hex` (`0x{:02X}`).
  - Enforced hardware-accurate Atari GTIA color register validation in `parse_atari_color_hex` and `is_valid_atari_color_string`: checks range `0x00`-`0xFE` and requires bit 0 to be 0 (strictly even byte values).
- **Added Platform Color Profiles Model & Catalogue Management** in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py):
  - Created `PlatformColorProfile` dataclass containing `id`, `name`, `colors` (strictly 8 integers corresponding to the 8 scanlines of a 4-pixel ANTIC Mode D platform), and optional `description`.
  - Added starter presets (`profile_ice`, `profile_gold`, `profile_stone`, `profile_forest`) in `DEFAULT_PLATFORM_PROFILES` and standalone `platform_profiles.json`.
  - Added CRUD operations to `ProjectCatalogues`: `add_platform_profile`, `update_platform_profile`, `get_platform_profile`, `duplicate_platform_profile`, `get_profile_platform_usage`, and safe deletion in `remove_platform_profile` (raises `ProfileInUseError` unless `force=True`, safely unlinking references from platforms).
  - Integrated persistence paths and directory auto-save/load (`platform_profiles.json`).
- **Extended Scene Model, Item Rendering & Commands** in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py), [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py), and [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py):
  - Added `color_profile_id: Optional[str] = None` to `PlatformElement` with full backwards compatibility for legacy scene files.
  - Implemented `ChangePlatformColorProfileCommand` for undo/redo support.
  - Updated `PlatformGraphicsItem` and `SceneView`: renders 4 Mode D pixel rows where each row displays the color corresponding to scanlines `r*2` from the assigned profile.
- **Added Platform Profiles UI Tab & Platform Property Inspector Combo** in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py) and [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Added "Platform Profiles" tab to `CataloguesDialog` with vertical 8-scanline gradient preview bar (`PlatformPreviewBar`), 8 editable hex fields with real-time swatch previews and `#RRGGBB` labels, new, duplicate, delete, and revert buttons.
  - Added color profile dropdown to platform creator bar and platform property panel, enabling individual assignment per platform.
- **Updated Scene Exporter and Build Tooling** in [scripts/compile_scenes.py](scripts/compile_scenes.py), [main.asm](main.asm), [Makefile](Makefile), [scripts/check_memory.py](scripts/check_memory.py), and [scripts/generate_memory_map.py](scripts/generate_memory_map.py):
  - Added `--profiles` argument to `compile_scenes.py` to resolve 8-scanline colors per platform into `PlatformData`.
  - Generated Structure-of-Arrays (SoA) tables `scene_{symbol}_plat_color_sl1` through `scene_{symbol}_plat_color_sl8` and master index pointer tables `scene_plat_color_sl1_lo`/`hi` .. `scene_plat_color_sl8_lo`/`hi` in [gen/scenes_data.asm](gen/scenes_data.asm).
  - Repositioned `TILES_META` to `$2A30` and `SCENES_DATA` to `$2C30`, preventing overlap with `GAME_VRAM` ($3000) while keeping all `org` addresses strictly ascending.
- **Added Comprehensive Test Suite** in [tests/test_platform_profiles.py](tests/test_platform_profiles.py):
  - Added 11 automated pytest tests verifying all acceptance criteria: creation, hex/even validation, RGB conversion, editing/cloning, multi-platform sharing, independent assignments, reactive updates, safe deletion with usage guards, save/reload roundtrip, exact-order 8-scanline assembly export, and backwards compatibility.


## [2026-10-15] - Memory Map Reporting Tool and Graphical Vector PDF Generator

- **Created Memory Map Generator Tool** in [scripts/generate_memory_map.py](scripts/generate_memory_map.py):
  - Parses Atari DOS XEX binary segments and calculates continuous memory ranges from `$2000` to `$BFFF`.
  - Computes exact addresses, sizes in bytes, and categorization for all allocated segments (Code, Graphics VRAM, Tileset Bitmaps, Display Lists, Audio, PMG, Metadata).
  - Identifies and ranks all unallocated free memory gaps (headroom) across user RAM.
  - Formats detailed Zero Page allocation breakdown (`$00-$FF`) highlighting the 72 free bytes (`$B8-$FF`).
  - Outputs a color-coded terminal report with summary statistics and headroom metrics.
  - Generates high-resolution graphical vector PDF diagram (`memory_map.pdf`) using Matplotlib:
    - Left column: Full 64 KB memory space overview (`$0000-$FFFF`) with system RAM, DOS, User area, OS ROM, and hardware I/O.
    - Center column: Zoomed User RAM diagram (`$2000-$BFFF`) with color-coded segments and highlighted free gaps.
    - Right sidebar: Memory utilization statistics card, category legend, top free memory regions table, and Zero Page layout card.
- **Added Build Integration** in [Makefile](Makefile):
  - Added `make memory_map` and `make map` targets to regenerate `memory_map.pdf` directly from the compiled binary.
- **Added Automated Pytest Test Suite** in [tests/test_memory_map.py](tests/test_memory_map.py):
  - Tests XEX segment parsing, segment identification, address continuity, and PDF file generation.
  - Verified all 292 tests pass and memory validation passes with 3,984 bytes headroom.


## [2026-10-15] - Scene Title Card Screen with Centered ANTIC 2 Display List & Fade Sequence

- **Generated 40-Character Centered Screen Codes in Scene Compiler** in [scripts/compile_scenes.py](scripts/compile_scenes.py):
  - Added `POLISH_CHARS` diacritic mapping and `char_to_atari_screencode(c)` converting ASCII/Unicode to Atari ANTIC Mode 2 internal screen codes.
  - Added `text_to_screencodes_line(text, width=40)` to pre-center scene names into 40-character screen lines at build time.
  - Emitted `scene_{symbol}_name_line` per scene and master index pointer tables `scene_name_line_lo` / `scene_name_line_hi` in [gen/scenes_data.asm](gen/scenes_data.asm).
- **Added Centered ANTIC 2 Display List** in [main.asm](main.asm):
  - Defined `dlist_scene_title` in segment `GAME_DLIST` ($3F00) safely below 1 KB boundary ($3F88): 92 blank scanlines (11x `DL_BLANK8` + 1x `DL_BLANK4`), 1 line of ANTIC Mode 2 with LMS (`dlist_scene_title_addr`, 8 scanlines), 92 blank scanlines, and `DL_JVB` back to `dlist_scene_title` (total 192 scanlines, perfectly centered vertically).
  - Relocated [engine/render.asm](engine/render.asm) code into segment `RENDER_ADDR = $7A00` alongside lookup tables, freeing 300+ bytes in code segment at `$2000`.
- **Implemented Frame-Driven Title Card Phase State Machine** in [scenes/game.asm](scenes/game.asm):
  - Added game sub-phases: `GAME_PHASE_TITLE_IN` (0), `GAME_PHASE_TITLE_HOLD` (1), `GAME_PHASE_TITLE_OUT` (2), `GAME_PHASE_PLAYING` (3).
  - Added green luminance fade table `scene_title_fade_colors` ($00, $C2, $C4, $C6, $C8, $CA, $CC, $CE).
  - `game_init`: pre-renders playfield into `GAME_VRAM` ($3000), points `dlist_scene_title_addr` to active scene name line, sets font to `intro_font` ($24), sets colors to black, and switches `SDLSTL` to `dlist_scene_title`.
  - `game_run`:
    - Phase 0: Smooth 24-frame fade-in (8 luminance steps x 3 frames = ~0.48s).
    - Phase 1: 100-frame hold (~2.0s at 50 Hz PAL) with optional debounced button/key skip.
    - Phase 2: Smooth 24-frame fade-out (8 luminance steps x 3 frames = ~0.48s).
    - Transition: switches `SDLSTL` to `dlist_game` ($3F00) and restores scene gameplay palette via `set_scene_palette`.
- **Added Automated Emulation & Unit Tests**:
  - Added screen code unit tests in [tests/test_compile_scenes.py](tests/test_compile_scenes.py) verifying ASCII, Polish diacritics, and 40-character centering.
  - Added py65 6502 emulation test `test_scene_title_card_frame_progression` in [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py) validating the complete 148-frame progression (fade in -> 100-frame hold -> fade out -> playfield display list swap).
  - All 288 automated tests pass and memory validation passes with 3,984 bytes headroom.


## [2026-10-15] - Switch Gameplay Graphics Mode to ANTIC $0D (Graphics 7)

- **Switched Gameplay Display List to ANTIC Mode D ($0D)** in [main.asm](main.asm):
  - Updated `dlist_game` from `DL_MODE_E` ($0E) to `DL_MODE_D` ($0D) with `DL_MODE_D | DL_LMS` at `$3000` followed by 95 mode lines of `DL_MODE_D`.
  - In ANTIC Mode D, each mode line spans 2 scanlines (totaling 192 scanlines for full-screen display height), preserving 160x96 2bpp resolution with 3,840 bytes of VRAM while avoiding 7,680-byte 192-line Mode E VRAM expansion.
- **Updated State Handlers and Renderers** in [scenes/game.asm](scenes/game.asm) and [engine/render.asm](engine/render.asm):
  - Updated gameplay DMA comments and mode documentation.
- **Updated Automated Validation and Tests** in [scripts/check_memory.py](scripts/check_memory.py) and [tests/test_convert_tiles.py](tests/test_convert_tiles.py):
  - Updated `check_memory.py` segment label for `$3000` to `Gameplay VRAM (ANTIC Mode D 160x96) + DLIST`.
  - Updated DLIST assertions in `test_convert_tiles.py` to assert `0x4D` (`DL_MODE_D | DL_LMS`) and `0x0D` (`DL_MODE_D`).
  - Confirmed all 285 tests pass and memory validation passes with 4,386 bytes headroom via `make all`.

## [2026-10-15] - Playfield Background Renderer (ANTIC Mode E) & Hardware Horizontal Flip

- **Implemented Core Renderer Engine** in [engine/render.asm](engine/render.asm):
  - Created `clear_game_vram` clearing all 3,840 bytes of gameplay playfield VRAM ($3000-$3EFF) using an unrolled 15-page loop (~21,000 cycles).
  - Created `render_scene_background`: parameterized background graphics renderer accepting scene index in `A` (`0..SCENE_COUNT-1`).
  - Automatically configures Atari GTIA color palette registers (`COLBK`, `COLPF0..COLPF2`, and OS shadows `COLOR4`, `COLOR0..COLOR2`) from the scene's primary tileset.
  - Computes source tileset bitmap row offsets from 16-bit row tables and playfield row offsets from precomputed lookup tables.
  - Implemented boundary clipping against screen bounds (40 bytes / 96 scanlines) preventing memory overruns.
  - Implemented 2bpp horizontal flipping (`flip_x`): inverts pixel bit ordering using precomputed lookup table `flip_byte_2bpp` and reverses byte order across the scanline.
- **Created Precomputed Render Lookup Tables** in [engine/render_tables.asm](engine/render_tables.asm):
  - `flip_byte_2bpp` (256 bytes): swaps pixel 0 <-> pixel 3 and pixel 1 <-> pixel 2.
  - `playfield_row_lo` and `playfield_row_hi` (192 bytes): 96 precomputed addresses for Mode E scanlines at `$3000`.
  - Allocated in memory segment `RENDER_TABLES = $7A00` ($7A00-$7BCA, 459 bytes) within free RAM before `$8000`.
- **Integrated Scene Rendering in Gameplay State** in [scenes/game.asm](scenes/game.asm):
  - Updated `game_init` to invoke `render_scene_background` with `SCENE_SC_01_FOREST_ID` (Scene 0 - Forest).
  - Screen displays rendered forest background when transitioning to `STATE_GAME`.
- **Added Automated Pytest Test Harness** in [tests/test_render_scene.py](tests/test_render_scene.py):
  - Tested `clear_game_vram` verifying 100% of bytes in `$3000-$3EFF` are cleared to 0.
  - Tested `flip_byte_2bpp` verifying exact 2-bit pixel reversal across all 4 pixel positions.
  - Tested `render_scene_background` on Scene 0 (Forest) and Scene 1 (Castle) verifying correct GTIA palette configuration, active scene ID update, and non-zero blitted graphics at expected element coordinates.
  - Verified full test suite (285 passed) and memory check (4,386 bytes headroom) via `make all`.

## [2026-10-15] - Automated Scene Compiler & Structure-of-Arrays 6502 Engine Data Integration

- **Created Scene Compilation Tool** in [scripts/compile_scenes.py](scripts/compile_scenes.py):
  - Parses scene definitions listed in [scenes/scenes.json](scenes/scenes.json) and resolves tilesets, element dimensions/coordinates, platforms, and entities.
  - Cross-references entity definition IDs with [enemies.json](enemies.json) and [secrets.json](secrets.json) to resolve Atari GTIA colors and blink flags.
  - Automatically associates objects with platform indices and calculates resting vertical positions (`platform.y - 8`).
  - Generates Structure-of-Arrays (SoA) tables in [gen/scenes_data.asm](gen/scenes_data.asm) containing per-scene element, platform, and object tables plus master indexing pointer tables for `O(1)` runtime scene loading (`LDX active_scene_id`).
- **Integrated Scene Compilation into Build Pipeline** in [Makefile](Makefile):
  - Added `data: $(SCENES_ASM)` rule compiling scene data whenever [scenes/scenes.json](scenes/scenes.json), scene JSON files, or catalogue definitions change.
  - Added `$(SCENES_ASM)` as prerequisite to `$(TARGET)` (`call_of_the_wintermon.xex`).
- **Mapped Scene Structures into 6502 Memory Map** in [main.asm](main.asm):
  - Allocated segment `SCENES_DATA = $2D00` ($2D00-$2EF8, 505 bytes) in available RAM before gameplay VRAM ($3000), preserving strictly ascending `org` order.
  - Included `gen/scenes_data.asm` into assembly.
- **Updated Memory Map Validation** in [scripts/check_memory.py](scripts/check_memory.py):
  - Registered segment `$2D00` as `Scene Definitions & Object Tables`.
- **Added Automated Pytest Test Suite** in [tests/test_compile_scenes.py](tests/test_compile_scenes.py):
  - Verified symbol sanitization, tileset ID resolution, catalogue lookups, scene parsing, and end-to-end ASM generation.
  - Verified presence of all generated scene and table symbols in compiled `gen/main.lab`.
  - Confirmed all 281 tests pass and memory validation passes with 5,257 bytes headroom.

## [2026-10-15] - Add Game Scenes Order Manifest (scenes/scenes.json)

- **Created scenes order manifest** in [scenes/scenes.json](scenes/scenes.json):
  - Defined the list and sequence of game scenes (`01-forest.json`, `02-forest-castle.json`).
  - Formatted as a JSON object with `"scenes"` array for game level progression.

## [2026-10-15] - Simplification of Secret Dependency UI and Scene-Isolated Progress Runtime

- **Refactored Secrets Catalogue UI to Pure Type-Based Dependencies** in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py):
  - Removed all `Stage 1`, `Stage 2`, and `(Stage X -> Unlocks Stage Y)` text from the Dependency dropdown, label, and secrets list items.
  - Dependency dropdown now clearly displays `None (dostępny od początku sceny)` for root secrets and clean prerequisite names: `Name [ID]` (e.g. `Gold Key [ID: 11]`).
  - Replaced the `Stage in Chain` label with an intuitive `Unlock Condition (Warunek):` label displaying either `"Available from the start of the scene (no dependency)"` or `"Unlocks after collecting all '<Prerequisite>' secrets on the scene"`.
  - Secrets list widget displays clean annotations: `Name [ID] (from start)` or `Name [ID] (requires: <Prerequisite>)`.
- **Refactored Scene Runtime for Strict Multi-Scene Isolation** in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Refactored [SceneSecretRuntime](atari-scene-editor/src/scene_editor/scene_model.py) so unlock checks evaluate prerequisite secret types on the specific scene instance.
  - Secret collection progress is strictly isolated per scene: collecting keys on Scene 1 leaves doors on Scene 2 locked.
  - A dependent secret type unlocks only when all instances of its prerequisite type on the current scene are collected.
  - Preserved backward-compatible helper properties (`current_stage`, `is_stage_complete`) while keeping internal state purely type- and scene-driven.
- **Added Integration Tests for Multi-Scene Isolation and Type Prerequisites** in [tests/test_catalogues.py](tests/test_catalogues.py) and [tests/test_scene_objects.py](tests/test_scene_objects.py):
  - Added `test_dependencies_work_across_multiple_scenes_with_isolated_progress` verifying Scene 1 actions do not unlock Scene 2.
  - Added `test_unlock_requires_all_secrets_of_dependent_type_on_scene` verifying partial collection does not unlock dependent types.
  - Updated UI tests to assert absence of `Stage` text and presence of prerequisite descriptions.
  - Verified full test suite (271 passed) and memory check via `make all`.


## [2026-10-15] - Linear Dependency Chain for Secrets & Stage-Based Row Limit Validation

- **Extended Secrets Catalogue Data Model** in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py):
  - Added `dependency: Optional[int] = None` to `SecretDefinition` with backward-compatible JSON serialization (`to_dict` / `from_dict`).
  - Implemented single linear dependency chain validation in `ProjectCatalogues`: rejects cycles, branching (multiple dependents on the same predecessor), and multiple independent chains.
  - Added `get_secret_stage()`, `get_all_secret_stages()`, and `get_valid_dependencies_for()` to dynamically compute topological stage numbering and filter valid predecessor candidates.
  - Implemented deletion guards in `remove_secret()` to prevent deleting secrets referenced as dependencies, and automatic ID cascading in `update_secret()`.
- **Refined Row Limits and Scene Validation** in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Separated hardware object limits: `MAX_ENEMIES_PER_ROW = 3` (Players P1-P3) and `MAX_SECRETS_PER_STAGE = 4` (Missiles M0-M3).
  - Updated `can_add_object_to_platform()`, `add_object()`, `move_object()`, and `Scene.validate()`: secrets in the same row are validated per-stage. Up to 4 secrets per stage are allowed per row, enabling multiple stages (e.g. 4 Stage 1 + 4 Stage 2 = 8 secrets) to occupy the same row and positions without exceeding hardware capacity.
  - Implemented `SceneSecretRuntime` to simulate single-scene gameplay progression: activates Stage 1 at start, automatically unlocks the next stage upon collecting all secrets of the current stage, prevents collected secrets from reappearing, and triggers scene transition upon finishing the final stage.
- **Enhanced Catalogue & Scene Editor UI** in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py) and [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Added dependency selector (`QComboBox`) and dynamic stage indicator label (`QLabel`) in Secret Details panel.
  - Displayed stage badges and dependency links in catalogue list items (`[Stage X] Name [ID] (after: ...)`).
  - Integrated `self.catalogues` into `MainWindow.scene_model` for real-time stage-aware placement validation.
- **Unit and Integration Test Suites** in [tests/test_catalogues.py](tests/test_catalogues.py) and [tests/test_scene_objects.py](tests/test_scene_objects.py):
  - Added tests covering legacy backward compatibility, linear chain rules, cycle/branching prevention, 4-secrets-per-stage validation, row position sharing, and runtime progression.
  - Verified full test suite (269 passed) and memory map validation via `make all`.

## [2026-10-15] - Memory Reservation for Gameplay VRAM (ANTIC E 160x96) & PMG Buffer

- **Reserved dedicated Gameplay Playfield VRAM (`GAME_VRAM`)** in [main.asm](main.asm):
  - Address: `$3000` (aligned to a 4 KB boundary: `$3000-$3EFF`).
  - Size: 3,840 bytes ($40 \text{ bytes/line} \times 96 \text{ lines}$).
  - Hardware advantage: Because the entire 3,840-byte buffer lies strictly inside the 4 KB page `$3000-$3FFF`, ANTIC's 12-bit address counter never wraps, eliminating the need for any mid-screen LMS instructions.
- **Created Gameplay Display List (`dlist_game`)** in [main.asm](main.asm):
  - Address: `GAME_DLIST = $3F00` (107 bytes: `$3F00-$3F6A`, aligned within `$3C00-$3FFF`, no 1 KB boundary crossing).
  - Structure: 3x top blank scanlines (`DL_BLANK8`), 1x mode line with LMS (`DL_MODE_E | DL_LMS` pointing to `$3000`), 95x `DL_MODE_E` lines, 3x bottom blank scanlines (`DL_BLANK8`), and `DL_JVB` back to `dlist_game`.
- **Reserved Player-Missile Graphics buffer (`PMG_ADDR`)** in [main.asm](main.asm):
  - Address: `$6800` (2 KB boundary aligned: `$6800-$6FFF`, `PMBASE = $68`).
  - Size: 2,048 bytes (supports both 1-line single-line resolution and 2-line double-line resolution).
  - Equates defined: `PMBASE_PAGE = $68`, `PMG_MISSILES = $6B00`, `PMG_PLAYER0 = $6C00`, `PMG_PLAYER1 = $6D00`, `PMG_PLAYER2 = $6E00`, `PMG_PLAYER3 = $6F00`.
- **Updated Gameplay State Initializer** in [scenes/game.asm](scenes/game.asm):
  - Configures `SDLSTL`/`SDLSTH` (and direct `DLISTL`/`DLISTH`) to point to `dlist_game`.
  - Sets `PMBASE` hardware register to `$68`.
  - Applies default Forest palette from `tileset_trees` (`COLOR4/COLBK = $00`, `COLOR0/COLPF0 = $C4`, `COLOR1/COLPF1 = $C8`, `COLOR2/COLPF2 = $DC`).
  - Enables ANTIC Mode E playfield DMA (`$22` into `SDMCTL` and `DMACTL`).
- **Enhanced Memory Checker** in [scripts/check_memory.py](scripts/check_memory.py):
  - Automatically identifies and labels known subsystem segments: Engine Code, Fonts, Intro, Tileset Metadata, Gameplay VRAM & DLIST, Title Screen VRAM & DLIST, PMG + Audio, and Tileset Bitmaps.
  - Accurately tracks total user allocation (**35,198 bytes**) and remaining contiguous/total headroom (**5,762 bytes** below `$C000`).
- **Added Automated Emulation Tests** in [tests/test_convert_tiles.py](tests/test_convert_tiles.py):
  - `test_gameplay_vram_and_pmg_reservation`: Verifies addresses, 4 KB alignment of VRAM, 2 KB alignment of PMG, 107-byte display list structure, and py65 emulation of `game_init` setting `PMBASE=$68` and `SDLSTL=$3F00`.
  - Full test suite passing: 242 tests.

## [2026-10-15] - ANTIC Mode E Tileset Conversion & Memory Integration

- **Developed ANTIC Mode E tile conversion pipeline** in [scripts/convert_tiles.py](scripts/convert_tiles.py):
  - Scans `tiles/` folder directly (excluding subdirectories like `tiles/org`).
  - Supports both indexed mode `P` images (`castles.png`, `depths.png`, `trees.png`) and true-color RGB (`hell.png`).
  - Implemented 1D k-means luminance clustering for RGB graphics: classifies background ($\le 10$ lum) as index 0 and non-black pixels into 3 distinct tone levels (1=dark, 2=mid, 3=highlight).
  - Packs 4 pixels per byte in ANTIC Mode E format (2bpp, MSB leftmost: `(p0<<6)|(p1<<4)|(p2<<2)|p3`), padding incomplete bytes with background color.
  - Generates binary bitmapped assets:
    - [gen/tiles_castles.bin](gen/tiles_castles.bin) (270x44 px, 68 B/line, 2,992 bytes)
    - [gen/tiles_depths.bin](gen/tiles_depths.bin) (360x72 px, 90 B/line, 6,480 bytes)
    - [gen/tiles_hell.bin](gen/tiles_hell.bin) (291x57 px, 73 B/line, 4,161 bytes)
    - [gen/tiles_trees.bin](gen/tiles_trees.bin) (246x42 px, 62 B/line, 2,604 bytes)
    - Total tiles payload: 16,237 bytes across 4 tilesets.
- **Generated MADS 6502 assembly descriptors and SoA tables** in [gen/tiles_data.asm](gen/tiles_data.asm):
  - Equates: `TILESET_CASTLES=0`, `TILESET_DEPTHS=1`, `TILESET_HELL=2`, `TILESET_TREES=3`, `TILESET_COUNT=4`.
  - Dimensions & pitch constants (`TILESET_*_W_PX`, `TILESET_*_W_BYTES`, `TILESET_*_H_LINES`, `TILESET_*_SIZE`).
  - Structure-of-Arrays (SoA) tables: `tileset_w_px_lo/hi`, `tileset_w_bytes`, `tileset_h_lines`, `tileset_size_lo/hi`, `tileset_data_lo/hi`.
  - Recommended Atari GTIA color palette registers for each tileset (`tileset_colbk`, `tileset_colpf0`, `tileset_colpf1`, `tileset_colpf2`).
  - Precomputed row offset tables (`tiles_*_row_lo/hi` for $y \times \text{stride}$) and pointers (`tileset_row_table_lo/hi`) for $O(1)$ fast indexed blitting.
- **Integrated tiles into game memory architecture** in [main.asm](main.asm):
  - Allocated `TILES_META` at `$2B00` (486 bytes: `$2B00-$2CE5`) in the gap between intro display list and title VRAM.
  - Added early boot vector `init_disable_basic` (`ini`) before tiles payload to disable BASIC ROM (`PORTB |= $02`), ensuring `$A000-$BFFF` RAM is writable during XEX loading.
  - Allocated `TILES_ADDR` at `$8000`: all 4 tileset binaries reside contiguously in `$8000-$BF6C` (16,237 bytes), strictly below `$C000`.
- **Integrated build automation** in [Makefile](Makefile):
  - Added `tiles` target and dependencies on `scripts/convert_tiles.py` and `$(TILES_SRCS)`.
  - Added tile binaries and ASM descriptors as prerequisites for binary assembly `$(TARGET)`.
- **Automated verification & testing**:
  - Added unit, packing, and integration tests in [tests/test_convert_tiles.py](tests/test_convert_tiles.py).
  - py65 CPU emulation test verifying memory layout, symbol addresses, SoA tables, and row offset lookups directly from the compiled binary.
  - Full suite passes: 241 tests, memory checker confirms 29,145 bytes user RAM allocated with 11,815 bytes available headroom below `$C000`.

## [2026-10-15] - Intro Screen in ANTIC Mode 2 with Polish Diacritics & Text Source

- **Implemented Intro Screen text generation pipeline** in [scripts/gen_intro_text.py](scripts/gen_intro_text.py):
  - Reads 10 story lines from [texts/intro.txt](texts/intro.txt) instead of hardcoded strings.
  - Automatically calculates horizontal centering for each line across 40 columns (`left_pad = (40 - len) // 2`).
  - Implemented new custom font Polish character mappings:
    - Uppercase (`Ą, Ć, Ę, Ł, Ń, Ó, Ś, Ź, Ż` -> `65, 66, 67, 68, 69, 70, 71, 72, 73`).
    - Lowercase (`ą, ć, ę, ł, ń, ó, ś, ź, ż` -> `81, 82, 83, 84, 85, 86, 87, 88, 89`).
  - Outputs 400-byte raw screen VRAM binary [gen/intro_text.bin](gen/intro_text.bin).
- **Added Polish 8-bit character font**:
  - Integrated 1,024-byte font [fonts/font.fnt](fonts/font.fnt) containing the updated Polish diacritics layout.
  - Placed at 1 KB boundary `$2400` (`FONT_ADDR`), referenced by `CHBASE = $24`.
- **Created ANTIC 2 Display List with 8-line spacing** in [main.asm](main.asm) and [scenes/intro.asm](scenes/intro.asm):
  - Total vertical layout: 3x `DL_BLANK8` (top margin) + 10x `DL_MODE_2` text lines with 9x `DL_BLANK8` (8 blank scanlines between each line) + 3x `DL_BLANK8` (bottom margin) + `DL_JVB`.
  - Configured colors: Light green text foreground (`COLOR1` / `COLPF1` = `$CA`, Hue $C, Lum $A), pure black background/border (`COLOR2` / `COLOR4` = `$00`).
  - Display list located at `$2A00` (`INTRO_DLIST`), text VRAM at `$2800` (`INTRO_VRAM`).
- **Updated build automation** in [Makefile](Makefile):
  - Added `$(INTRO_TXT_SRC)` dependency (`texts/intro.txt`), `$(INTRO_TXT_BIN)`, and `$(INTRO_FONT)` to targets.
  - Ensured `tests` depend on `$(TARGET)` so clean builds run binary assembly before py65 emulation tests.
- **Added automated tests** in [tests/test_intro_screen.py](tests/test_intro_screen.py):
  - Verified exact Polish character mappings (65..73 and 81..89) and file-based conversion from [texts/intro.txt](texts/intro.txt).
  - py65 emulation test verifying `intro_init` registers: `COLOR1` ($CA), `COLOR2` ($00), `CHBASE` ($24), and Display List pointer.
  - All 233 tests pass, memory validation confirms 12,411 bytes allocated with 28,549 bytes headroom below `$C000`.


## [2026-10-15] - State Machine & 28-Frame Title Fade-In with Music Trigger

- **Implemented game state machine architecture**:
  - In [zeropage.asm](zeropage.asm): Defined state equates (`STATE_TITLE=0`, `STATE_INTRO=1`, `STATE_GAME=2`, `STATE_OVER=3`) and state control variables (`game_state`, `current_state`, `title_first_run`, `fade_frame`, `fire_released`).
  - In [main.asm](main.asm): Built top-level dispatcher that detects state changes, calls `*_init` upon entry, and dispatches `*_run` each frame.
- **Implemented 28-frame smooth fade-in for title screen** in [scenes/title.asm](scenes/title.asm):
  - Formula: `(fade_frame >> 1) & $0E` smoothly increments foreground color (`COLOR1` / `COLPF1`) through even GTIA luminances (`$00, $02, ..., $0E`) over exactly 28 frames.
  - Music playback is delayed during fade-in and starts only upon reaching full brightness at frame 28 (`audio_play_title`).
  - Sets `title_first_run = 0` when fade-in finishes.
  - On re-entry from Game Over (`title_first_run == 0`), skips fade-in completely, displaying title image at full brightness (`$0E`) and playing music immediately.
  - Input polling (Joystick Fire `STRIG0` / Keyboard `CH`) with debounce stops music (`audio_stop`) and transitions to `STATE_INTRO`.
- **Created scene stubs with input debouncing**:
  - [scenes/intro.asm](scenes/intro.asm): blanks display, waits for Fire press to transition to `STATE_GAME`.
  - [scenes/game.asm](scenes/game.asm): blanks display, waits for Fire press to transition to `STATE_OVER`.
  - [scenes/gameover.asm](scenes/gameover.asm): blanks display, waits for Fire press to transition back to `STATE_TITLE`.
- **Automated verification & py65 testing**:
  - Added [tests/test_state_machine_and_fade.py](tests/test_state_machine_and_fade.py) with py65 MPU emulation:
    - Tested `title_init` on first run (`title_first_run == 1`): asserts color is `$00` and `fade_frame == 0`.
    - Tested `title_init` on subsequent runs (`title_first_run == 0`): asserts color is `$0E` and `fade_frame == 28` immediately.
    - Tested 28-frame luminance progression formula.
  - Added `py65>=1.1.0` to [requirements.txt](requirements.txt).
  - Updated [Makefile](Makefile) with scene sources in `ASM_SRCS`.
  - All 230 unit/integration/emulation tests pass (`make all`).


## [2026-10-15] - Title Screen Music Integration (Atari Music Composer & POKEY Player)

- **Created music compilation pipeline** in [scripts/compile_music.py](scripts/compile_music.py):
  - Uses `atari_music` library (`load_composition_json`, `generate_music_from_composition`, `export_mads_asm`) to compile [music/title.json](music/title.json) into relocatable MADS assembly [gen/title_music.asm](gen/title_music.asm) with label `music_title_data`.
  - Song "Horde of the North" by Chiptune Necromancer (140 BPM, D minor, 4 channels with 16-bit coupled bass on Ch1+Ch2).
- **Added audio subsystem wrapper** in [lib/audio.asm](lib/audio.asm):
  - Integrates 4-channel relocatable driver [lib/player.asm](lib/player.asm).
  - Implements `audio_play_title` (initializes song via `music_init` and triggers playback with `music_play`), `audio_update` (advances playback by 1 frame), and `audio_stop` (stops and silences POKEY).
- **Configured Zero Page allocations** in [zeropage.asm](zeropage.asm):
  - Allocated `PLAYER_ZP_BASE = $90` ($90-$99, 10 bytes) for audio player track and temporary pointers, avoiding collision with engine variables ($80-$8F).
- **Integrated playback into title screen** in [main.asm](main.asm):
  - Calls `audio_play_title` at startup.
  - Updates music player once per 50 Hz frame (`audio_update`) synchronized with vertical blank via `RTCLOK`.
  - Allocated isolated audio segment at `$7000` (`$7000-$79CE`, 2,511 bytes: 886 bytes player + 1,618 bytes song data and structures), keeping music memory isolated from VRAM (`$4000-$5E0F`) and Display List (`$6000-$60C9`).
- **Updated build automation** in [Makefile](Makefile):
  - Added `music` target compiling `music/title.json` into `gen/title_music.asm`.
  - Updated dependencies and added `-i:lib` flag to MADS assembly command.
- **Added automated tests** in [tests/test_compile_music.py](tests/test_compile_music.py):
  - Verified music compilation, label generation, and error handling.
  - All 227 tests passing; memory validation verifies 10,495 bytes allocated with 30,465 bytes headroom below `$C000`.


## [2026-10-15] - Title Screen Implementation in ANTIC Mode F & Build Pipeline

- **Created image conversion tool for ANTIC Mode F** in [scripts/convert_image.py](scripts/convert_image.py):
  - Converts 320x192 1bpp PNG images into ANTIC Mode F (Graphics 8, 40 bytes/line) binary data.
  - Automatically splits image into two VRAM segments to respect ANTIC's 12-bit address 4 KB boundary wrap:
    - Segment 1: scanlines 0..101 (102 lines * 40 bytes = 4,080 bytes) at `$4000`.
    - Padding: 16 zero-bytes to align Segment 2 at `$5000`.
    - Segment 2: scanlines 102..191 (90 lines * 40 bytes = 3,600 bytes) at `$5000`.
    - Total output binary size: 7,696 bytes (`gen/title.bin`).
- **Created automated memory validation tool** in [scripts/check_memory.py](scripts/check_memory.py):
  - Parses Atari DOS `.xex` segments and verifies adherence to project architecture rules.
  - Asserts that no segment overlaps OS ROM (`$C000-$CFFF`, `$E000-$FFFF`) or Hardware registers (`$D000-$DFFF`), and all code/data ends at or below `$BFFF`.
  - Calculates total allocated RAM and reports remaining headroom below `$C000`.
- **Created assembly architecture for title screen**:
  - In [zeropage.asm](zeropage.asm): Defined user zero-page equates strictly in `$80-$FF`.
  - In [main.asm](main.asm):
    - Added startup routine disabling BASIC ROM (`PORTB |= $02`) to ensure full 64 KB RAM is accessible.
    - Configured ANTIC Mode F colors: Background black (`COLPF2` / `COLOR2` = `$00`, `COLBK` / `COLOR4` = `$00`), Foreground white (`COLPF1` / `COLOR1` = `$0E`).
    - Built Display List (`dlist_title`) at `$6000` with 24 top blank scanlines, two LMS mode F segments (`$4000` and `$5000`), and a `DL_JVB` loop.
    - Synchronized main loop with vertical blank via `RTCLOK` and reset `ATRACT` screensaver timer.
    - Set standard DOS run vector at `RUNAD` (`$02E0`).
- **Created cross-platform build automation** in [Makefile](Makefile):
  - Target binary set to `call_of_the_wintermon.xex`.
  - Integrated portable Python-based directory and cleanup helpers (`MKDIR`, `RM`).
  - Configured target chain: `assets -> data -> tests -> xex -> check_memory`.
  - Targets: `all`, `assets`, `data`, `tests`, `xex`, `check_memory`, `run`, `clean`.
- **Added automated tests** in [tests/test_convert_image.py](tests/test_convert_image.py):
  - Tested output binary length (7,696 bytes), pixel packing (MSB first), 16-byte padding at offset 4080, and dimension validation.
  - Verified full test suite passes (225 tests) and memory check validates `call_of_the_wintermon.xex` (7,978 bytes allocated with 32,982 bytes headroom).


## [2026-10-15] - Support Multi-Resource Hardware Platform Widths (Sprite & Missile)

- **Expanded hardware platform width lists and resource consumption logic** in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Added new `SPRITE_WIDTHS`: `[4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, 68, 72, 76, 80, 84, 88, 92, 96]`.
  - Added new `MISSILE_WIDTHS`: `[4, 8, 12, 16, 20, 24, 28, 32]`.
  - Implemented single shared calculation function `get_required_platform_resources(platform_type, width)`:
    - Sprite: `ceil(width / 32)` (4–32 px: 1 sprite, 36–64 px: 2 sprites, 68–96 px: 3 sprites).
    - Missile: `ceil(width / 8)` (4–8 px: 1 missile, 12–16 px: 2 missiles, 20–24 px: 3 missiles, 28–32 px: 4 missiles).
    - Rejects invalid platform types with `ModelValidationError` and invalid widths with `InvalidPlatformDimensionError`.
  - Added `required_resources` property on `PlatformElement`.
  - Updated `get_row_resource_usage()` to accumulate hardware resource units rather than raw platform count.
  - Updated `can_add_platform_to_row()`, `Scene.add_platform()`, `Scene.move_platform()`, `Scene.resize_platform()`, `Scene.set_platform_type()`, and `Scene.validate()` to validate hardware resource limits using platform width.
- **Updated UI controls and resource indicators** in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Populated creator width combo `new_plat_width_combo` and property panel `plat_prop_width_combo` with new allowed widths and resource counts.
  - Enforced resource validation and collision detection when resizing platform width (`_on_plat_prop_width_changed`) and changing type (`_on_plat_prop_type_changed`).
  - Updated row status labels and combo row labels to format resource usage as `Sprite: X/3, Missile: Y/4`.
  - Updated platform documentation in [atari-scene-editor/README.md](atari-scene-editor/README.md).
- **Automated Tests**:
  - In [tests/test_platform_editor.py](tests/test_platform_editor.py), added `TestPlatformResourceCalculation` and comprehensive tests covering all width intervals, limit checks, combinations (Sprite 96, 32+64, 32+32+32, 64+64 rejected; Missile 12+8, 12+12, 32+4 rejected), resize and move limits, and JSON load rejections.
  - In [tests/test_gui_integration.py](tests/test_gui_integration.py), added `test_platform_gui_resource_limit_rejection`.
  - In [tests/test_scene_objects.py](tests/test_scene_objects.py), made `test_load_01_forest_scene_with_numeric_objects` verify object count dynamically from the scene file.
  - Verified all 222 unit and integration tests pass.

## [2026-10-14] - Fix Scene Loading for Integer Object IDs in Sequence Number Calculation

- **Fixed `AttributeError: 'int' object has no attribute 'split'` when loading scenes with numeric object IDs** in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - In `MainWindow.open_scene()`, updated `_next_object_num` calculation to inspect `isinstance(obj.id, int)` directly and parse numeric IDs cleanly, avoiding calling `.split("-")` on integer object IDs from saved scenes like [scenes/01-forest.json](scenes/01-forest.json).
  - Also safeguarded element and platform ID sequence number calculations with `str()` conversions.
  - Allowed `MainWindow.open_scene()` to take an optional `file_path: Optional[str] = None` argument so scene files can be loaded programmatically.
- **Automated Tests**:
  - Added `test_load_01_forest_scene_with_numeric_objects` in [tests/test_scene_objects.py](tests/test_scene_objects.py) verifying that [scenes/01-forest.json](scenes/01-forest.json) loads without errors, all 4 objects are preserved with numeric IDs, and objects can be moved with Undo/Redo.
  - Verified all 203 tests pass.


## [2026-10-14] - Enable All Selected Object Controls (ID, Type, Definition, X, Speed, Strategy, Delete) with Platform Exclusively Read-Only

- **Kept all property editing components enabled under "Selected Object"** in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - In `_update_object_property_panel()`, ensured `self.obj_elem_group`, `obj_prop_id_spin`, `obj_prop_type_combo`, `obj_prop_definition_combo`, `obj_prop_x_spin`, `obj_prop_speed_combo`, `obj_prop_strategy_combo`, and `btn_delete_obj` remain enabled (`setEnabled(True)`).
  - Enforced that **exclusively** `self.obj_prop_platform_combo` is read-only (`setEnabled(False)`).
  - Connected `self.prop_tabs.currentChanged` to `_on_prop_tab_changed()` so that switching to the "Objects" tab immediately selects and populates the active/first scene object.
  - Implemented `_get_effective_selected_object_id()` to seamlessly fall back to the highlighted list object or active object, ensuring direct edits to `x_spin`, `speed_combo`, `strategy_combo`, `type_combo`, and `definition_combo` update the object without being dropped.
  - In `_on_object_command_executed()`, called `self._on_object_selected(select_id)` to keep the property panel refreshed after adding or modifying an object.
- **Removed `QFont::setPointSize: Point size <= 0 (-1)` runtime warning**:
  - In [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py), changed glyph and badge font sizing from `setPixelSize()` to `setPointSize()`.
- **Automated Tests**:
  - Added `test_selected_object_components_enabled_and_only_platform_readonly` in [tests/test_scene_objects.py](tests/test_scene_objects.py) verifying that all controls in "Selected Object" are enabled while only `Platform` is read-only, and that modifying properties via these controls functions properly.
  - Verified all 202 tests pass.


## [2026-10-14] - Fix Canvas Object Selection and Paint Rendering for Numeric Object IDs

- **Fixed object selection on canvas click** in [atari-scene-editor/src/scene_editor/scene_view.py](atari-scene-editor/src/scene_editor/scene_view.py):
  - Changed `object_selected` and `object_moved` signals from `Signal(str)` to `Signal(object)`. With numeric IDs (1–255), PySide6 failed C++ copy-conversion for `Signal(str)`, emitting an empty string `""` and causing `_on_object_selected` to clear rather than populate the Selected Object panel.
  - Updated `select_object()`, `get_selected_object_id()`, `update_object_item()`, and `populate_scene()` to match object IDs flexibly whether represented as `int` or `str`.
  - In [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py), added explicit `self.setSelected(True)` on left mouse click in `SceneObjectGraphicsItem.mousePressEvent()`.
- **Fixed `NameError: name 'is_enemy' is not defined` during `paint()`**:
  - In [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py), defined `is_enemy` and resolved `defn` at the beginning of `SceneObjectGraphicsItem.paint()`, resolving the paint crash that prevented graphics item selection and visual borders from rendering.
- **Fixed `TypeError: can_add_object_to_platform() got unexpected keyword argument 'exclude_obj_id'**:
  - In [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py), added `exclude_obj_id` alias parameter to `can_add_object_to_platform()` and normalized argument usage in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py).
- **Automated Tests**:
  - Added `test_click_object_on_canvas_selects_and_populates_properties` in [tests/test_scene_objects.py](tests/test_scene_objects.py) verifying clean `paint()`, canvas selection signal emission, property panel synchronization, and automatic tab switching.
  - Verified all 201 tests pass.


## [2026-10-14] - Objects Tab UI Refinements: Remove Manage Catalogues Button, Numeric Object ID (1-255), and Read-Only Platform Dropdown

- **Removed "Manage Catalogues" button from the "Objects" tab** in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Removed `btn_manage_catalogues` and simplified the Objects tab layout. Catalogue management remains cleanly accessible via the top-level `Catalogues` menu (`Ctrl+K`).
- **Standardized Scene Object IDs to numeric range 1-255**:
  - In [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py), replaced the static ID label in "Selected Object" panel with `obj_prop_id_spin` (`QSpinBox`, range 1..255).
  - Implemented `ChangeSceneObjectIdCommand` in [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py) to support full Undo/Redo tracking when changing an object's ID.
  - Added duplicate ID validation in `_on_obj_prop_id_changed()` with user-friendly warnings.
  - Updated auto-generation of new object IDs in `_on_add_object_clicked()` to automatically assign the lowest unused integer in 1..255.
  - In [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py), updated `SceneObjectElement.__init__()` and `validate()` to accept and enforce integer IDs within 1..255 while preserving backwards-compatibility for existing tests.
- **Made "Platform" dropdown read-only in "Selected Object" panel**:
  - In [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py), disabled `obj_prop_platform_combo` (`setEnabled(False)`) with updated label `"Platform (read-only):"` and tooltip.
  - Guaranteed `obj_prop_platform_combo` remains disabled across all object selection and property update flows.
- **Automated Tests**:
  - Added `test_objects_tab_ui_specifications` in [tests/test_scene_objects.py](tests/test_scene_objects.py) validating the absence of the button, numeric ID assignment (1-255), ID mutation with undo/redo, and read-only state of the platform dropdown.
  - Verified all 200 tests pass.


## [2026-10-14] - Fix Object Creation AttributeError on None Source and Resolve QFont Warning

- Fixed `AttributeError: 'NoneType' object has no attribute 'replace'` in `Scene.get_sources()` in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Added guard check `if obj.source:` before normalizing source file path with `.replace("\\", "/")`. Objects created from definition catalogues without an explicit tile crop have `source=None`, which previously triggered an unhandled exception inside `QUndoCommand::redo()` and interrupted scene rendering.
  - Added guard check `if elem.source:` for scene elements.
- Resolved Qt font point size warnings in [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py):
  - Passed explicit positive point sizes in `QFont` constructors (`QFont("Arial", 6)`, `QFont("Arial", 5)`, `QFont("Courier", 8)`, `QFont("Monospace", 6)`) to eliminate `QFont::setPointSize: Point size <= 0 (-1)` runtime warnings.
- Added automated integration tests in [tests/test_scene_objects.py](tests/test_scene_objects.py):
  - Added `test_get_sources_handles_none_source` ensuring `Scene.get_sources()` properly handles `obj.source=None`.
  - Added `test_add_catalogue_object_without_source_in_main_window` validating full GUI addition workflow, scene rendering, and Undo/Redo commands when creating catalogue objects without source images.
  - Verified all 199 tests pass.

## [2026-10-14] - Dedicated Catalogues Menu and Custom Catalogue File Paths Configuration

- Removed duplicated catalogue management options (`Load Catalogues (JSON)...`, `Save Catalogues (JSON)`, `Save Catalogues As...`) from the `File` menu in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py), centralizing all catalogue operations in the dedicated `Catalogues` top-level menu.
- Implemented configurable catalogue file paths in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py):
  - Added `enemies_path` and `secrets_path` fields to `ProjectCatalogues`.
  - Added `set_paths()` and `get_effective_paths()` methods allowing custom file paths for enemies and secrets definitions while falling back to project defaults.
  - Added `load_from_paths()` and updated `save_to_dir()` to load and save definitions using configured paths.
- Added `CataloguePathsDialog` in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py):
  - Allows user to browse and customize file paths for enemies and secrets JSON files with relative and absolute path support.
  - Added "Reset to Defaults" button and option to reload definitions from newly selected paths immediately.
  - Added `"⚙ Configure Paths..."` button to the bottom toolbar in `CataloguesDialog`.
- Added `"Configure Catalogue Paths..."` action to the `Catalogues` menu in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py) with handler `configure_catalogue_paths()`.
- Extended automated tests in [tests/test_catalogues.py](tests/test_catalogues.py):
  - Verified `File` menu no longer contains catalogue actions.
  - Verified `Catalogues` menu contains all management and path configuration actions.
  - Added tests for `ProjectCatalogues` custom path saving and loading (`test_custom_catalogue_paths`).
  - Added tests for `CataloguePathsDialog` path resolution and reset logic (`test_catalogue_paths_dialog`).
  - Verified all 197 tests pass.

## [2026-10-14] - Update Entry Button and Main Menu Catalogue JSON Import/Export

- Updated button label to `"Update Entry"` for editing existing entries in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py):
  - Changed default entry button text to `"Update Entry"` and switched dynamically between `"Add Entry"` (when creating a new definition) and `"Update Entry"` (when viewing, selecting, or updating an existing definition).
  - Ensured `currentRow` is reset to `-1` when creating a new definition so subsequent selection changes reliably trigger updates.
  - Added `"📂 Load JSON..."` and `"💾 Save JSON"` buttons to the bottom action bar in `CataloguesDialog`.
- Added catalogue JSON persistence and management actions to the main application menu in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Added `Load Catalogues (JSON)...`, `Save Catalogues (JSON)`, and `Save Catalogues As...` to the `File` menu.
  - Added dedicated top-level `Catalogues` menu with items `Manage Catalogues... (Ctrl+K)`, `Load Catalogues (JSON)...`, `Save Catalogues (JSON)`, and `Save Catalogues As...`.
  - Implemented `load_catalogues_from_json()`, `save_catalogues_to_json()`, and `save_catalogues_as()` handlers supporting both combined dictionary format and discrete `enemies.json` / `secrets.json` files with automatic UI synchronization and scene definition refresh.
- Extended integration test suite in [tests/test_catalogues.py](tests/test_catalogues.py):
  - Added `test_dialog_button_says_update_entry_when_editing` verifying dynamic label switching.
  - Added `test_menu_contains_catalogue_actions` verifying menu presence in both `File` and `Catalogues` menus.
  - Added `test_main_window_save_and_load_catalogues_json` verifying JSON save and reload functionality.
  - Verified all 195 tests pass.

## [2026-10-14] - Enforce Integer Object Definition ID in Range 1-255

- Enforced integer range `1-255` for catalogue definition IDs in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py):
  - Updated `CatalogDefinition.id` to `int` with strict validation (`1 <= id <= 255`), rejecting numbers outside bounds, non-numeric strings, and booleans.
  - Added support for numeric string conversions in `validate()` and `from_dict()`.
  - Updated `ProjectCatalogues` with `_normalize_id` helper ensuring dictionary lookups (`get_definition`, `get_enemy`, `get_secret`) work seamlessly with both `int` and numeric `str` keys.
  - Updated `save_to_dir()` to sort catalogue entries deterministically by integer `id`.
- Replaced definition ID text input with `QSpinBox` (range `1-255`) in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py):
  - Updated label to `"ID (unique identifier 1-255):"`.
  - Implemented automatic suggestion of the lowest unused integer ID in `1..255` when clicking "+ New Enemy" or "+ New Secret".
  - Added automatic cascading update of scene object references when an existing definition ID is modified.
  - Made `scene` parameter optional in `CataloguesDialog.__init__`.
- Updated scene object model and editor integration in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py) and [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Ensured `SceneObjectElement.definition_id` parses and serializes integer IDs cleanly, while maintaining fallback support for legacy strings.
  - Updated definition combo selection matching in property inspector.
- Updated automated test suite in [tests/test_catalogues.py](tests/test_catalogues.py):
  - Added tests for valid integer IDs (1, 255), out-of-bounds rejection (0, -1, 256, 1000), string numbers, and `CataloguesDialog` spinbox bounds.
  - Verified all 192 tests pass.

## [2026-10-14] - English UI Translation and Font Initialization Fix

- Translated all user interface elements, labels, tooltips, comboboxes, and dialog messages in `atari-scene-editor` to pure English:
  - In [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py): Updated `ENEMY_SPEED_LABELS` (`Slow`, `Medium`, `Fast`) and `MOVEMENT_STRATEGY_LABELS` (`Stationary`, `Left - Right`, `Right - Left`, `Left - Pause - Right`, `Right - Pause - Left`).
  - In [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py): Translated window title ("Enemies & Secrets Catalogues"), tab titles ("Enemies", "Secrets"), form labels ("ID (unique identifier):", "Name:", "Enable RGB Color", "Enable Atari Color (GTIA)", "Blink (cycle luminance)"), buttons ("Save Entry", "Delete Entry"), and confirmation/deletion protection dialogs.
  - In [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py): Translated catalogue management button ("Manage Catalogues..."), action menu item, object creator type selector ("Enemy", "Secret"), speed/strategy form labels, definition status badges, and critical/warning message boxes (corrupted catalogue file, missing catalogue definitions, empty catalogue, object limit exceeded).
- Fixed Qt font warning in [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py):
  - Replaced `QFont("Arial", -1, QFont.Weight.Bold)` with `QFont("Arial")` + `f.setBold(True)` + `f.setPixelSize(...)`, resolving `QFont::setPointSize: Point size <= 0 (-1), must be greater than 0`.
- Verified all 183 automated tests in [tests/](tests/) pass cleanly with zero warnings.

## [2026-10-14] - Implement Enemy & Secret Project Catalogues and Scene Object Instances

- Created project-level catalogue model in [atari-scene-editor/src/scene_editor/catalogue_model.py](atari-scene-editor/src/scene_editor/catalogue_model.py):
  - Added dataclasses `CatalogDefinition`, `EnemyDefinition`, `SecretDefinition` with fields: `id` (mandatory, non-empty, unique within catalogue), `name` (mandatory, non-empty), `rgb_color` (optional tuple of 3 ints 0-255), `atari_color` (optional int 0-255 / GTIA color byte, not computed from RGB), and `blink` (boolean flag, default False).
  - Added `ProjectCatalogues` container managing separate collections of enemies and secrets with CRUD operations, duplicate ID prevention, and lookup (`get_definition`).
  - Implemented atomic file persistence (`save_to_dir`, `load_from_dir`, `_atomic_save_json`) saving to `enemies.json` and `secrets.json` via temporary files and `os.replace`.
  - Added corrupted file protection (`CorruptedCatalogueFileError`): raises descriptive error without silently overwriting malformed files.
- Implemented catalogue management dialog in [atari-scene-editor/src/scene_editor/catalogue_dialog.py](atari-scene-editor/src/scene_editor/catalogue_dialog.py):
  - Created PySide6 modal `CataloguesDialog` with dedicated tabs for Enemies and Secrets.
  - Added reactive form with real-time RGB color swatch preview, color picker dialog, Atari hex/dec spinbox, and blink toggle.
  - Implemented deletion safety check preventing deletion of definitions currently referenced by scene objects on the active scene.
- Updated scene object model in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Unified object types around `OBJECT_TYPE_SECRET = "secret"` with `OBJECT_TYPE_TREASURE = "secret"` backward-compatible alias.
  - Updated `SceneObjectElement` to store `definition_id` referencing catalogue definitions without duplicating definition properties in scene instances.
  - Preserved backward-compatible constructors and crop attributes for legacy scenes.
  - Enforced combined limit of 3 objects (enemies and secrets) per platform row.
- Updated undo/redo commands in [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py):
  - Added support for `new_definition_id` in `UpdateSceneObjectPropsCommand`.
- Updated canvas graphics rendering in [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py) and [atari-scene-editor/src/scene_editor/scene_view.py](atari-scene-editor/src/scene_editor/scene_view.py):
  - Rendered scene object instances as crisp 8x8 colored squares resting on platforms (`y = platform.y - height`).
  - Implemented `resolve_color`: renders square using definition `rgb_color` if present, or neutral readable fallback (`#D32F2F` crimson for Enemy, `#FFA000` amber for Secret).
  - Rendered contrasting glyph ("E" or "S") inside each square.
  - Added comprehensive tooltip displaying definition name, Atari color in hex, blink status, and warning badge if definition or platform is missing.
- Updated main application window in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Integrated `self.catalogues` loaded from `enemies.json` and `secrets.json` on startup.
  - Added "Manage Catalogues (Kartoteki)..." button (`Ctrl+K` shortcut and Edit menu action).
  - Replaced crop capture controls on `Objects` tab with definition selector combo boxes reflecting active catalogue entries.
  - Blocked object creation when catalogue is empty with informative user prompt to define entries first.
  - Added definition property inspector and reselection combo in Selected Object panel.
  - Updated `save_scene` to save both scene JSON and project catalogues atomically.
- Updated JSON serialization in [atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py):
  - Handled `obj.source is None` for definition-based scene objects.
  - Ensured scene JSON stores only instance data and definition references (`definition_id`), avoiding definition duplication.
- Created test suite in [tests/test_catalogues.py](tests/test_catalogues.py):
  - 37 unit and integration tests covering model validation, uniqueness, persistence, corrupted file safety, definition renaming, square rendering, fallback colors, empty catalogue blocking, and deletion protection.
- Updated documentation in [atari-scene-editor/README.md](atari-scene-editor/README.md).


## [2026-10-14] - Update Platform Height to 4 Lines & Backward Compatibility

- Updated platform height specification from 8 scanlines to exactly 4 scanlines in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Changed `PLATFORM_HEIGHT = 4`.
  - Enforced strict validation: height must equal 4; non-4 values raise `InvalidPlatformDimensionError`.
  - Added backward compatibility in `PlatformElement.from_dict`: automatically migrates legacy platform definitions with `height == 8` to `PLATFORM_HEIGHT = 4`.
  - Updated `can_add_platform_to_row` to support optional `scene_height` parameter for row boundary validation (`(y + PLATFORM_HEIGHT) <= scene_height`).
  - Maintained vertical positioning rule (`y % 16 == 8`) and resource limits (max 3 sprites, 4 missiles per row).
- Updated GUI rendering and item manipulation in [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py):
  - Set `boundingRect` and paint dimensions to exactly 4 logical pixels high.
  - Adjusted label rendering condition (`if h >= 6 and w >= 12:`) to prevent font overflow within a 4px tall platform.
  - Constrained mouse dragging/snapping to `scene_h - self.platform.height`.
- Updated keyboard navigation in [atari-scene-editor/src/scene_editor/scene_view.py](atari-scene-editor/src/scene_editor/scene_view.py):
  - Clamped vertical arrow navigation `new_y` strictly to valid rows within `scene_h - PLATFORM_HEIGHT`.
- Updated GUI properties panel in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Displayed fixed "4 lines (Fixed)" label for platform height.
  - Handled row and type changes passing `scene_height=self.scene_model.height` to row limit checks.
  - Prevented invalid moves from triggering uncaught exceptions.
- Updated JSON serialization and sample scenes:
  - Ensured platforms serialize with `"height": 4`.
  - Migrated [scenes/01-forest.json](scenes/01-forest.json) platforms to height 4.
- Updated test suite in [tests/test_platform_editor.py](tests/test_platform_editor.py):
  - Updated all platform test cases to assert and validate `height == 4`.
  - Added tests ensuring invalid platform heights (`[1, 2, 3, 5, 8, 16]`) are rejected.
  - Added test `test_backward_compatibility_platform_height_8_migrated_to_4` verifying legacy JSON data with height 8 seamlessly converts to 4.
  - Added collision tests verifying 4px vertical collision boundaries, edge touching without overlap, and pairwise collision detection.
- Updated documentation in [atari-scene-editor/README.md](atari-scene-editor/README.md) to document 4-line platform height.


## [2026-10-14] - Implement Strict Platform Collision Prohibition & Fix Selection Recursion

- Added strict platform collision validation in [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Added `PlatformCollisionError` exception.
  - Implemented `platforms_overlap(x1, y1, w1, h1, x2, y2, w2, h2)`: checks strict 2D rectangular intersection (platforms touching edges without sharing pixels do not collide).
  - Implemented `check_platform_collision(platforms, candidate_rect, exclude_id)` helper function.
  - Updated `Scene.validate()` to perform pairwise platform collision checks across all platforms on the scene.
  - Updated `Scene.add_platform()`, `Scene.move_platform()`, `Scene.resize_platform()`, and `Scene.set_platform_type()` to atomically validate collisions before mutating platform state, preserving original coordinates and dimensions upon rejection.
- Updated JSON deserialization in [atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py) to wrap `ModelValidationError` from `scene.validate()` in `CorruptedFileError`, reporting exact colliding platform IDs and coordinates.
- Fixed selection signal recursion and font point size warnings:
  - Added re-entrancy protection flags in [atari-scene-editor/src/scene_editor/scene_view.py](atari-scene-editor/src/scene_editor/scene_view.py) (`_is_updating_selection`) and [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py) (`_is_selecting_platform`, `_is_selecting_element`) preventing infinite signal loop between canvas items and list widgets.
  - Updated [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py) to use `font.setPixelSize(...)` instead of `setPointSize(...)`, resolving font point size warning.
- Integrated GUI collision rejection in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Platform Creator: checks collision before creating platform; shows warning dialog on overlap.
  - Drag & Drop: checks collision upon mouse release; reverts item position on canvas if collision occurs.
  - Property Controls: validates Position X, Row, Width, and Type changes; reverts controls and keeps previous valid platform state.
- Added 12 new automated tests in [tests/test_platform_editor.py](tests/test_platform_editor.py) and [tests/test_gui_integration.py](tests/test_gui_integration.py):
  - Tested identical positions, partial overlaps, varying widths, sprite vs. missile collisions, touching edges without overlap, different row independence, rejected moves/resizes/type changes, JSON collision detection, Undo/Redo collision invariants, and GUI rejection flows.


## [2026-10-14] - Implement Atari 8-Bit Hardware Platform Editor (PMG Sprites & Missiles)

- Added PMG platform domain logic and hardware constraints to [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py):
  - Defined `PlatformElement` dataclass with `id`, `type` (`sprite` or `missile`), `position` (`Position(x, y)`), `width`, and fixed `height = 8`.
  - Enforced horizontal ×4 expansion rules: sprite widths strictly in `[4, 8, 12, 16, 20, 24, 28, 32]` px; missile widths strictly in `[4, 8]` px.
  - Enforced vertical row rule: platforms can only start at `y % 16 == 8` (e.g. `y = 8, 24, 40, ...`) and within scene bounds (`y + 8 <= height`).
  - Implemented row resource tracking and validation: maximum **3 sprites** and **4 missiles** per allowed row; raised `HardwareResourceLimitError` when exceeding limits.
  - Added scene methods: `add_platform()`, `remove_platform()`, `get_platform()`, `move_platform()`, `resize_platform()`, `set_platform_type()`, `get_platform_row_usage()`, and `can_add_platform_to_row()`.
- Extended JSON serialization in [atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py):
  - Serialized `platforms` list in scene JSON.
  - Provided backwards compatibility: older scene files without `platforms` load seamlessly as empty list.
- Implemented Undo/Redo commands in [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py):
  - Added `AddPlatformCommand`, `RemovePlatformCommand`, `MovePlatformCommand`, `ResizePlatformCommand`, `ChangePlatformTypeCommand` integrated with `QUndoStack`.
- Added graphics rendering in [atari-scene-editor/src/scene_editor/scene_items.py](atari-scene-editor/src/scene_editor/scene_items.py):
  - Implemented `PlatformGraphicsItem` with Atari retro styling (cyan for sprites, orange for missiles), 4px bit grid ticks, 3D border, type and width labels, and selection handles.
  - Implemented vertical dragging constrained strictly to allowed platform rows (`y % 16 == 8`) with boundary clamping.
- Updated canvas view in [atari-scene-editor/src/scene_editor/scene_view.py](atari-scene-editor/src/scene_editor/scene_view.py):
  - Added subtle guide bands for allowed platform rows (`y % 16 == 8`).
  - Added platform selection and movement signals (`platform_selected`, `platform_moved`).
  - Configured keyboard navigation: arrows for 1px X nudging and 16-line vertical row jumping; Delete/Backspace for removing selected platform.
- Implemented dedicated GUI controls in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Converted properties dock to a `QTabWidget` with tabs: "Tiles & Elements" and "Hardware Platforms".
  - Created platform creator panel: resource type selector, width dropdown with valid sizes, row picker, and X position spinbox.
  - Created selected platform properties panel: type, position, width, height (fixed 8), row index, and dynamic row resource usage counter (`Sprites: M/3, Missiles: N/4`).
  - Added platform list widget and warning dialogs (`QMessageBox.warning`) preventing actions that violate per-row hardware resource limits.
- Added comprehensive automated test suite in [tests/test_platform_editor.py](tests/test_platform_editor.py) (23 tests):
  - Tested all allowed widths, rejection of invalid widths, and fixed 8px height.
  - Tested vertical row acceptance (`y = 8, 24, 40`) and rejection (`y = 0, 16, 32`, out-of-bounds).
  - Tested hardware row limits: 3 sprites accepted, 4th rejected; 4 missiles accepted, 5th rejected; independent resource counting; resource freeing upon deletion; resource recalculation upon row transfers.
  - Tested JSON serialization round-trip, invalid data validation, and legacy file loading.
  - Tested Undo/Redo for adding, removing, moving, resizing, and changing types of platforms.
- Updated documentation in [atari-scene-editor/README.md](atari-scene-editor/README.md) and [README.md](README.md).

## [2026-10-14] - Configurable Scene Resolution (Default 160x192)

- Updated [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py) to support configurable per-scene resolution with default `160 × 192`, constraints `16 <= width <= 320` and `16 <= height <= 256`, and out-of-bounds element detection.
- Updated [atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py) to serialize/deserialize scene `width` and `height`, migrating legacy unversioned files to `160 × 96` and new default files to `160 × 192`.
- Added `ResizeSceneCommand` in [atari-scene-editor/src/scene_editor/commands.py](atari-scene-editor/src/scene_editor/commands.py) for Undo/Redo support on scene dimension changes.
- Added `NewSceneDialog` in [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py) prompting for scene name, width, and height with presets. Added resolution spinboxes in scene properties dock.
- Added automated test suite [tests/test_scene_resolution.py](tests/test_scene_resolution.py) (10 tests). All tests pass.


## [2026-10-14] - Support Multiple Graphic Sources on a Single Scene

- Removed single-graphic constraint from [atari-scene-editor/src/scene_editor/scene_model.py](atari-scene-editor/src/scene_editor/scene_model.py): elements now independently store their own `source` graphics path; added `Scene.get_sources()` helper.
- Updated [atari-scene-editor/src/scene_editor/json_serializer.py](atari-scene-editor/src/scene_editor/json_serializer.py) to serialize scenes with multiple tile sources cleanly, preserving element-level `source` paths and backwards compatibility with legacy projects.
- Updated [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py):
  - Removed tile source blocking in `_on_add_element_requested`, allowing elements from different tilesets to be added dynamically without resetting the scene.
  - Updated layer list items and scene properties panel to display element-specific graphic filenames and all active tilesets.
  - Updated `open_scene` to validate all unique graphic sources used across elements and warn on missing files without crashing or dropping elements.
- Added [examples/sample_multisource_scene.json](examples/sample_multisource_scene.json) combining `tiles/castles.png` and `tiles/trees.png`.
- Added [tests/test_multi_source.py](tests/test_multi_source.py) containing 10 comprehensive tests covering adding from multiple files, overlap, independent `flip_x`, draw order preservation, JSON round-trip, Undo/Redo, and missing source fallback.
- Updated [tests/test_scene_model.py](tests/test_scene_model.py) and [tests/test_gui_integration.py](tests/test_gui_integration.py) to assert multi-source support. All 71 tests pass.
- Updated documentation in [atari-scene-editor/README.md](atari-scene-editor/README.md) and root [README.md](README.md).

## [2026-10-14] - Add Console Script Entry Point for atari-scene-editor

- Added [atari-scene-editor/pyproject.toml](atari-scene-editor/pyproject.toml) declaring `[project.scripts]` entry point `atari-scene-editor = "scene_editor.app:main"`.
- Installed package in editable mode (`pip install -e ./atari-scene-editor`) and added `-e ./atari-scene-editor` to [requirements.txt](requirements.txt).
- Enabled direct terminal execution via `atari-scene-editor` without typing `python`.
- Updated [atari-scene-editor/src/scene_editor/app.py](atari-scene-editor/src/scene_editor/app.py), [atari-scene-editor/README.md](atari-scene-editor/README.md), and root [README.md](README.md) with the new execution command.

## [2026-10-14] - Relocate Scene Editor to atari-scene-editor Subdirectory

- Moved `src/` to [atari-scene-editor/src](atari-scene-editor/src) and tool documentation to [atari-scene-editor/README.md](atari-scene-editor/README.md).
- Added [atari-scene-editor/main.py](atari-scene-editor/main.py) as the dedicated tool entry point with `--help` CLI option.
- Created root [README.md](README.md) for the "Call of the Wintermoon" Atari 8-bit game project, organizing tools, scripts, and assets.
- Updated [atari-scene-editor/src/scene_editor/asset_manager.py](atari-scene-editor/src/scene_editor/asset_manager.py) and [atari-scene-editor/src/scene_editor/main_window.py](atari-scene-editor/src/scene_editor/main_window.py) to resolve the game project root and `tiles/` directory automatically via `find_project_root()`.
- Updated test suite [tests/](tests/) to import from `atari-scene-editor/src`. Verified all 61 tests pass.

## [2026-10-14] - Implement Atari 8-Bit Scene Editor (atari-scene-editor)

- Implemented full desktop GUI application for designing 160x96 Atari 8-bit platformer screens using PySide6.
- Added [src/scene_editor/scene_model.py](src/scene_editor/scene_model.py): Core data models (`Scene`, `SceneElement`, `Rect`, `Position`) enforcing 160x96 fixed dimensions, unique element IDs, single tile graphic invariant per scene, horizontal flip (`flip_x`), integer pixel precision, and draw order management.
- Added [src/scene_editor/json_serializer.py](src/scene_editor/json_serializer.py): Versioned schema (`schema_version: 1`) JSON serialization/deserialization with atomic writing (`os.replace` via temporary files), relative path conversion, and validation of source graphic files.
- Added [src/scene_editor/asset_manager.py](src/scene_editor/asset_manager.py): Graphics management for `tiles/` directory supporting PNG, BMP, GIF, and JPEG with thumbnail caching, non-destructive cropping, crop bounds validation, and horizontal flip via `QTransform`.
- Added [src/scene_editor/commands.py](src/scene_editor/commands.py): `QUndoCommand` implementations for Add, Remove, Move, Flip, Reorder, and Property modifications.
- Added [src/scene_editor/scene_items.py](src/scene_editor/scene_items.py) and [src/scene_editor/scene_view.py](src/scene_editor/scene_view.py): Pixel-perfect nearest-neighbor rendering (`QGraphicsView` / `QGraphicsScene`), custom non-destructive selection highlight, out-of-bounds warning indicators, toggleable helper grids (Off, 4x8, 8x8, 16x16), and keyboard nudging (1px/4px).
- Added [src/scene_editor/tile_browser.py](src/scene_editor/tile_browser.py) and [src/scene_editor/crop_editor.py](src/scene_editor/crop_editor.py): Interactive tile library browser with thumbnails and crop editor supporting mouse drag selection, handle resizing, manual coordinate spinboxes, and crop validation.
- Added [src/scene_editor/main_window.py](src/scene_editor/main_window.py) and [src/scene_editor/app.py](src/scene_editor/app.py): Complete main window integrating menus, shortcuts (`Ctrl+N`, `Ctrl+O`, `Ctrl+S`, `Ctrl+Shift+S`, `Ctrl+Z`, `Ctrl+Y`, `Delete`, `F`/`H`), dockable property panels, layers list, and unsaved changes prompts.
- Added [main.py](main.py) and [src/scene_editor/__main__.py](src/scene_editor/__main__.py) for running via `python main.py` and `python -m scene_editor`.
- Added example scenes in [examples/sample_castle_scene.json](examples/sample_castle_scene.json) and [examples/sample_forest_scene.json](examples/sample_forest_scene.json).
- Added comprehensive unit and integration test suites:
  - [tests/test_scene_model.py](tests/test_scene_model.py) (14 tests)
  - [tests/test_json_serializer.py](tests/test_json_serializer.py) (8 tests)
  - [tests/test_asset_manager.py](tests/test_asset_manager.py) (7 tests)
  - [tests/test_scene_operations.py](tests/test_scene_operations.py) (6 tests)
  - [tests/test_gui_integration.py](tests/test_gui_integration.py) (4 tests)
- Added technical documentation in [README.md](README.md) and updated [requirements.txt](requirements.txt).

## [2026-10-14] - Add Project .gitignore

- Created [.gitignore](.gitignore) covering Python bytecode and cache directories, pytest/coverage/lint caches, virtual environments, Atari 8-bit build outputs (`*.xex`, `*.fnt`, `gen/`), and editor/OS metadata.

## [2026-10-14] - Relocate Charset Generator to scripts Directory

- Moved `png_to_charset.py` to [scripts/png_to_charset.py](scripts/png_to_charset.py).
- Updated [tests/test_png_to_charset.py](tests/test_png_to_charset.py) to configure `sys.path` dynamically for importing modules from `scripts/`.
- Verified all 22 pytest unit and integration tests pass cleanly.

## [2026-10-14] - Implement Atari 8-bit Charset Generator from PNG

- Added [png_to_charset.py](png_to_charset.py): CLI tool converting 4-color indexed PNG images into Atari 8-bit charset binary files (`.fnt`, 1024 bytes) and JSON tile mapping.
  - Implemented 4x8 pixel tile extraction and 2-bit color index pixel packing (`(p0 << 6) | (p1 << 4) | (p2 << 2) | p3`) into 8 bytes per character.
  - Added strict image validation: file existence, PNG format, palette mode `P`, dimensions divisible by 4 (width) and 8 (height), exactly 4 used colors `{0, 1, 2, 3}`.
  - Implemented character deduplication preserving order of first appearance and enforced 128 character capacity limit with full unique pattern reporting on overflow.
  - Implemented atomic file writing to prevent partial outputs on validation, capacity, or I/O errors, along with collision detection.
- Added [tests/test_png_to_charset.py](tests/test_png_to_charset.py): 22 automated pytest unit and integration tests covering all 18 specification requirements.
- Added [requirements.txt](requirements.txt) with dependencies `pillow>=10.0.0` and `pytest>=8.0.0`.
