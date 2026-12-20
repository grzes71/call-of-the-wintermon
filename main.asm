; ==============================================================================
; MAIN.ASM — Atari 8-bit State Machine & Game Engine Entry Point
; Target: Atari 800XL / 65XE (64 KB RAM)
; Mode: ANTIC Mode E & D (Title 2bpp) + Mode 2 (Scroller & Intro) / ANTIC Mode D (Game)
; Audio: Atari POKEY Music (4-channel relocatable player)
; ==============================================================================

    icl 'hardware.asm'
    icl 'zeropage.asm'

; --- Memory Map Equates ---
; Runtime-only (BSS) buffers live in $0800-$1FFF. DOS owns that area only while
; the XEX loads; the game never returns to DOS and uses no CIO, so the buffers
; may overwrite it once `start` runs (see the RESET note there). Nothing in the
; XEX may load below $2000. scripts/check_memory.py enforces both rules using
; GAME_VRAM/GAME_VRAM_SIZE and PMG_MISSILES/PMG_ACTIVE_SIZE from gen/main.lab.
PMG_ADDR    = $0800     ; BSS: PMG base, 2 KB aligned (PMBASE=$08); single-line DMA fetches only $0B00-$0FFF
GAME_VRAM   = $1000     ; BSS: playfield VRAM, ANTIC Mode D 160x96 canvas (92 scene lines + narrow HUD),
                        ; $1000-$1F5F, inside one 4 KB block
                        ; also overlaid by the title bitmaps and the Game Over buffers
HUD_VRAM    = GAME_VRAM + 3680 ; In-game HUD VRAM (256 bytes, 8 lines x 32 bytes)

; Loaded segments ($2000-$BFFF), in address order (sizes: see `make check_memory`)
CODE_ADDR   = $2000     ; start-up, state machine, scenes/game.asm
FONT_ADDR   = $2400     ; 1 KB aligned font ($2400-$27FF)
INTRO_VRAM  = $2800     ; Intro text VRAM (480 bytes: 12 lines x 40 cols)
INTRO_DLIST = $2A00     ; Intro display list
TILES_META  = $2A30     ; Tileset metadata, hero sprite, status line, scroll engine
FREE_3000   = $3000     ; free: $3000-$3F5F (3,936 B, former gameplay VRAM)
GAME_DLIST  = $3F60     ; Gameplay + scene title card display lists (inside the $3C00 1 KB page)
TITLE_VRAM  = $4000     ; Title vertical scroll buffer + text, title code, hero engine, intro music
SCENES_DATA = $5000     ; Scene runtime engine (secrets, channel dispatch, enemies, SFX)
GAMEOVER_CODE = $5C00   ; Game Over / Victory module: 2 display lists + DLI chain + builder (1 KB page)
DLIST_ADDR  = $6000     ; Title display list (1 KB aligned) + scene object init helpers
DLI_BUFFERS = $6100     ; Unified DLI engine & double buffers + platform state part 1
RENDER_TABLES = $6800   ; Render lookup tables: flip byte (256 B, page aligned) + playfield row offsets
INTRO_CODE_ADDR = $69C0 ; Intro screen handler + platform carry logic
FREE_6B00   = $6B00     ; free: $6B00-$6FFF (1,280 B, former PMG active area; adjoins the audio block)
AUDIO_ADDR  = $7000     ; Audio player & title music
RENDER_CODE = $7A00     ; Playfield blitter engine & sprites data (must keep room before $8000)
TILES_ADDR  = $8000     ; ANTIC Mode E tileset bitmaps
SCENE_TABLES = $9DFE    ; Scene SoA tables, per-scene DLI blocks, Game Over texts, secret SFX,
                        ; game over & victory music; must end at or below $BFFF

; --- Gameplay & Title Buffer Equates ---
SCENE_PLAYFIELD_LINES = 92
HUD_LINES             = 8
HUD_PITCH             = 32
HUD_VRAM_SIZE         = 256
GAME_VRAM_SIZE        = 3936  ; 3680 (scene) + 256 (HUD)
GAME_VRAM_LINES       = 96
GAME_VRAM_PITCH       = 40
TITLE_VS_BUF_LEN      = 120   ; 3 lines * 40 bytes for vertical scroll window (L0, L1, L2)

; --- PMG Equates (single-line resolution, active memory PMG_ADDR+$300..+$7FF) ---
PMG_ACTIVE_SIZE = 1280  ; 5 pages: Missiles (+$300) + P0..P3 (+$400..+$7FF)
PMG_SIZE        = 1280  ; Alias for active PMG size
PMBASE_PAGE     = >PMG_ADDR
PMG_MISSILES    = PMG_ADDR + $0300
PMG_PLAYER0     = PMG_ADDR + $0400
PMG_PLAYER1     = PMG_ADDR + $0500
PMG_PLAYER2     = PMG_ADDR + $0600
PMG_PLAYER3     = PMG_ADDR + $0700

; ==============================================================================
; CODE SEGMENT ($2000)
; ==============================================================================
    org CODE_ADDR

start
    ; Disable BASIC ROM ($A000-$BFFF) to expose full 64 KB RAM
    sei
    lda PORTB
    ora #$02            ; Bit 1 = 1: disable BASIC ROM
    sta PORTB
    cli

    ; The BSS buffers below $2000 overwrite DOS from here on:
    ; - RESET must not warm start into the overwritten DOS (DOSINI/DOSVEC), so
    ;   COLDST <> 0 turns RESET into a cold start (reboot).
    ; - A DOS may have hooked the VBI with handlers in low memory; point both
    ;   VBI vectors back to the OS exits (the game installs no VBI handlers).
    lda #1
    sta COLDST
    lda #6
    ldx #>SYSVBV
    ldy #<SYSVBV
    jsr SETVBV
    lda #7
    ldx #>XITVBV
    ldy #<XITVBV
    jsr SETVBV

    ; Initialize state machine variables
    lda #STATE_TITLE
    sta game_state
    lda #$FF
    sta current_state   ; Force initialization on first entry

    lda #1
    sta title_first_run ; First run: enable 28-frame fade-in

    lda #0
    sta active_scene_id ; Default to scene 0 (Forest)

main_loop
    ; Check if active state needs initialization
    lda game_state
    cmp current_state
    beq @run_active

    ; State transition: update current_state and dispatch scene init
    sta current_state
    cmp #STATE_TITLE
    bne @chk_intro_init
    jsr title_init
    jmp @run_active

@chk_intro_init
    cmp #STATE_INTRO
    bne @chk_game_init
    jsr intro_init
    jmp @run_active

@chk_game_init
    cmp #STATE_GAME
    bne @chk_over_init
    jsr game_init
    jmp @run_active

@chk_over_init
    jsr gameover_init

@run_active
    ; Dispatch active state frame runner
    lda current_state
    cmp #STATE_TITLE
    bne @chk_intro_run
    jsr title_run
    jmp main_loop

@chk_intro_run
    cmp #STATE_INTRO
    bne @chk_game_run
    jsr intro_run
    jmp main_loop

@chk_game_run
    cmp #STATE_GAME
    bne @chk_over_run
    jsr game_run
    jmp main_loop

@chk_over_run
    jsr gameover_run
    jmp main_loop

; ==============================================================================
; SCENE MODULES (Game)
; scenes/intro.asm lives at INTRO_CODE_ADDR ($69C0) so this block stays clear of
; the intro font at $2400 and has room for future gameplay logic.
; ==============================================================================
    icl 'scenes/game.asm'

; ==============================================================================
; INTRO FONT SEGMENT ($2400) - 1024 bytes (1 KB boundary aligned)
; ==============================================================================
    org FONT_ADDR
intro_font
    ins 'fonts/font.fnt'

; ==============================================================================
; INTRO TEXT VRAM SEGMENT ($2800) - 480 bytes (12 lines x 40 bytes)
; ==============================================================================
    org INTRO_VRAM
intro_text
.ifdef LANG_EN
    ins 'gen/intro_text_en.bin'
.else
    ins 'gen/intro_text.bin'
.endif

; ==============================================================================
; INTRO DISPLAY LIST SEGMENT ($2A00)
; 12 lines in ANTIC mode 2 with 8 empty scanlines between each line:
; 3 x DL_BLANK8 + 12 x (8 + 8) + 3 x DL_BLANK8 = 232 scanlines (PAL screen is 240,
; so the text block stays vertically centred with 8 scanlines of slack at the bottom)
; ==============================================================================
    org INTRO_DLIST
dlist_intro
    .byte DL_BLANK8
    .byte DL_BLANK8
    .byte DL_BLANK8

    ; Line 1 with LMS
    .byte DL_MODE_2 | DL_LMS
    .word INTRO_VRAM
    .byte DL_BLANK8

    ; Line 2
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 3
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 4
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 5
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 6
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 7
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 8
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 9
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 10
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 11
    .byte DL_MODE_2
    .byte DL_BLANK8

    ; Line 12
    .byte DL_MODE_2

    .byte DL_BLANK8
    .byte DL_BLANK8
    .byte DL_BLANK8

    ; Jump and wait for vertical blank
    .byte DL_JVB
    .word dlist_intro

; ==============================================================================
; TILESET METADATA, STATUS LINE & SCROLL ENGINE ($2A30)
; ==============================================================================
    org TILES_META
    icl 'gen/tiles_data.asm'
    icl 'gen/player_sprites.asm'
    icl 'engine/status_line.asm'
    icl 'engine/scroll.asm'

; ==============================================================================
; GAME PLAYFIELD VRAM (GAME_VRAM = $1000, BSS)
; ANTIC Mode D ($0D, 160x92 scene = 3680 B + 128x8 narrow HUD = 256 B, total 3,936 bytes)
; 4 KB aligned: strictly within $1000-$1FFF (never crosses 4 KB boundary)
; Uninitialized BSS buffer below $2000 (cleared at runtime; not stored in the XEX)
; ==============================================================================
game_vram_buf = GAME_VRAM

; ==============================================================================
; GAME DISPLAY LIST SEGMENT ($3F60)
; 92 lines of ANTIC Mode D (Normal 40B) + 8 blank scanlines margin + 8 lines Mode D (Narrow 32B) + 8 blank scanlines
; Strictly within $3C00-$3FFF (never crosses 1 KB boundary)
; ==============================================================================
    org GAME_DLIST
dlist_game
    .byte DL_BLANK8
    .byte DL_BLANK8
    .byte DL_BLANK8

    ; Line 0 with LMS (starts at GAME_VRAM, 3680 bytes, 92 lines)
    .byte DL_MODE_D | DL_LMS
    .word GAME_VRAM
    :5 .byte DL_MODE_D          ; Lines 1-5
    .byte DL_MODE_D | DL_DLI    ; Line 6 (DLI 1: setup Pas 0 at line 8)
    :15 .byte DL_MODE_D         ; Lines 7-21
    .byte DL_MODE_D | DL_DLI    ; Line 22 (DLI 2: setup Pas 1 at line 24)
    :15 .byte DL_MODE_D         ; Lines 23-37
    .byte DL_MODE_D | DL_DLI    ; Line 38 (DLI 3: setup Pas 2 at line 40)
    :15 .byte DL_MODE_D         ; Lines 39-53
    .byte DL_MODE_D | DL_DLI    ; Line 54 (DLI 4: setup Pas 3 at line 56)
    :15 .byte DL_MODE_D         ; Lines 55-69
    .byte DL_MODE_D | DL_DLI    ; Line 70 (DLI 5: setup Pas 4 at line 72)
    :15 .byte DL_MODE_D         ; Lines 71-85
    .byte DL_MODE_D | DL_DLI    ; Line 86 (DLI 6: setup Pas 5 at line 88)
    :5 .byte DL_MODE_D          ; Lines 87-91 (Row 5 platform: 88, 89, 90, 91)

    ; 8 blank scanlines margin below lowest platform (DLI 7 triggers here: narrow width + HUD palette)
    .byte DL_BLANK8 | DL_DLI

    ; HUD in ANTIC Mode D (Narrow width: 32 bytes/line * 8 lines = 256 bytes)
    .byte DL_MODE_D | DL_LMS
    .word HUD_VRAM
    :7 .byte DL_MODE_D          ; Lines 1-7 of HUD

    ; 8 blank scanlines bottom margin (DLI 8 triggers here: restore normal width + reset DLI chain)
    .byte DL_BLANK8 | DL_DLI

    ; Jump and wait for vertical blank
    .byte DL_JVB
    .word dlist_game

; ==============================================================================
; SCENE TITLE CARD DISPLAY LIST
; 1 line of ANTIC Mode 2 (8 scanlines) centered in 192 scanlines:
; 92 blank scanlines (11x8 + 1x4), 1 line ANTIC 2 with LMS (8 scanlines),
; 92 blank scanlines (11x8 + 1x4), and JVB.
; Strictly within $3C00-$3FFF (never crosses 1 KB boundary)
; ==============================================================================
dlist_scene_title
    :11 .byte DL_BLANK8
    .byte DL_BLANK4

    .byte DL_MODE_2 | DL_LMS
dlist_scene_title_addr
    .word 0

    :11 .byte DL_BLANK8
    .byte DL_BLANK4

    .byte DL_JVB
    .word dlist_scene_title

; ==============================================================================
; TITLE VERTICAL SCROLLER DATA SEGMENT ($4000)
; 120-byte ANTIC Mode 2 vertical scroll buffer ($4000-$4077: 3x 40B L0, L1, L2)
; and centered text lines ($4078-...).
; Strictly within $4000-$4FFF (never crosses 4 KB boundary)
; ==============================================================================
    org TITLE_VRAM
title_vs_buf
    :TITLE_VS_BUF_LEN .byte 0

; Compiled vertical scroll text lines (internal screen codes, 40 bytes each)
.ifdef LANG_EN
    icl 'gen/title_vscroll_data_en.asm'
.else
    icl 'gen/title_vscroll_data.asm'
.endif

; Title screen state handler & 2bpp text generator
    icl 'scenes/title.asm'

; Player 0 Hero Engine & Intro Music Data (residing in $4000 block)
    icl 'engine/player.asm'
    icl 'gen/intro_music.asm'

; ==============================================================================
; SCENE RUNTIME ENGINE SEGMENT ($5000)
; Scene runtime code (secrets + sprite channel dispatch, enemies, SFX). The
; per-scene DLI blocks live in the SCENE DATA TABLES segment (SCENE_TABLES),
; because they grow with the scene count exactly like the SoA tables, and this
; block has to stay inside $5000-$5BFF (the Game Over module starts at $5C00).
; ==============================================================================
    org SCENES_DATA
    icl 'engine/secrets.asm'
    icl 'engine/secrets_channel.asm'
    icl 'engine/enemies.asm'
    icl 'engine/sfx.asm'

; ==============================================================================
; TITLE DISPLAY LIST SEGMENT ($6000)
; Procedural 2bpp Title Screen + 1 line ANTIC Mode 2 Scroller (Normal width, 40 bytes/line)
; Height:
;   - 24 blank scanlines top (3x DL_BLANK8)
;   - CALL: ANTIC Mode E, 8 lines (8 scanlines)
;   - 8 blank scanlines (1x DL_BLANK8)
;   - OF THE: ANTIC Mode D, 8 lines (16 scanlines)
;   - 8 blank scanlines (1x DL_BLANK8)
;   - WINTERMOON: ANTIC Mode D, 16 lines (32 scanlines, 8 rows duplicated via 16x LMS)
;   - 110 blank scanlines padding (13x DL_BLANK8 + 1x DL_BLANK6)
;   - 3 blank scanlines DLI prolog (2x DL_BLANK1 + 1x DL_BLANK1 with DLI)
; ==============================================================================
; PROCEDURAL TITLE SCREEN DISPLAY LIST ($6000)
; Structure:
;   - 24 blank scanlines top margin (3x DL_BLANK8, third has DL_DLI)
;   - 8 scanlines CALL in ANTIC Mode E with LMS
;   - 8 blank scanlines spacing with DL_DLI
;   - 16 scanlines OF THE in ANTIC Mode D with LMS
;   - 8 blank scanlines spacing with DL_DLI
;   - 32 scanlines WINTERMOON in ANTIC Mode D (8 rows x 2 lines each with LMS)
;   - 8 blank scanlines spacing with DL_DLI (sets logo colors)
;   - 64 scanlines ATARI LOGO in ANTIC Mode D (1 LMS + 31 successive Mode D lines)
;   - 8 blank scanlines margin (DL_BLANK8)
;   - 3 blank scanlines scroll prolog (3x DL_BLANK1, second has DL_DLI)
;   - 2 lines ANTIC Mode 2 vertical scroll window (1x DL_VSCROL + 1x buffer line without VSCROL = 9 scanlines)
;   - Tail: 12 blank scanlines (DL_BLANK1 + DL_BLANK8 + DL_BLANK3)
;   - JVB to dlist_title
; Total height = 24 + 8 + 8 + 16 + 8 + 32 + 8 + 64 + 8 + 3 + 9 + 12 = 200 scanlines
; Total bytes = 122 bytes (strictly within $6000-$6079, max $60FF)
; ==============================================================================
    org DLIST_ADDR
dlist_title
    ; Top margin: 24 scanlines
    .byte DL_BLANK8
    .byte DL_BLANK8
    ; DLI in blank line triggers on its last scanline immediately before CALL.
    ; No graphics are drawn during blank scanlines, making color changes invisible
    ; without requiring WSYNC synchronization.
    .byte DL_BLANK8 | DL_DLI

    ; CALL: ANTIC Mode E (1 scanline/line * 8 lines = 8 scanlines)
    .byte DL_MODE_E | DL_LMS
    .word title_text_call
    :7 .byte DL_MODE_E

    ; Spacing: 8 scanlines (DLI triggers on last scanline before OF THE, no WSYNC needed)
    .byte DL_BLANK8 | DL_DLI

    ; OF THE: ANTIC Mode D (2 scanlines/line * 8 lines = 16 scanlines)
    .byte DL_MODE_D | DL_LMS
    .word title_text_of_the
    :7 .byte DL_MODE_D

    ; Spacing: 8 scanlines (DLI triggers on last scanline before WINTERMOON, no WSYNC needed)
    .byte DL_BLANK8 | DL_DLI

    ; WINTERMOON: ANTIC Mode D (2 scanlines/line * 16 lines = 32 scanlines)
    ; Each of the 8 source rows is displayed twice using explicit LMS
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 0
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 0
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 40
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 40
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 80
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 80
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 120
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 120
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 160
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 160
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 200
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 200
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 240
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 240
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 280
    .byte DL_MODE_D | DL_LMS
    .word title_text_wintermoon + 280

    ; Spacing: 8 scanlines (DLI triggers on last scanline before LOGO, no WSYNC needed)
    .byte DL_BLANK8 | DL_DLI

    ; ATARI LOGO: ANTIC Mode D (2 scanlines/line * 32 lines = 64 scanlines)
    ; 1 LMS instruction + 31 successive Mode D lines (ANTIC automatically advances address)
    .byte DL_MODE_D | DL_LMS
    .word title_text_logo
    :31 .byte DL_MODE_D

    ; Spacing margin between logo and scroll: 8 scanlines
    .byte DL_BLANK8

    ; DLI Prolog: 3 scanlines
    .byte DL_BLANK1
    .byte DL_BLANK1 | DL_DLI
    .byte DL_BLANK1

    ; ANTIC Mode 2 vertical scroll window (1 line with VSCROL + 1 buffer line without VSCROL = 9 scanlines)
title_dl_vs_lms
    .byte DL_MODE_2 | DL_LMS | DL_VSCROL
title_dl_vs_addr
    .word title_vs_buf
    .byte DL_MODE_2

    ; Tail (12 scanlines) copied directly from original display list
    .byte DL_BLANK1
    .byte DL_BLANK8
    .byte DL_BLANK3

    ; End of display list: Jump and wait for vertical blank
    .byte DL_JVB
    .word dlist_title

; --- Scene Object Init Helpers (111 B in $607A-$60E8 < $6100) ---
    icl 'engine/platforms_init_helpers.asm'

; ==============================================================================
; UNIFIED DLI ENGINE & DOUBLE BUFFERS SEGMENT ($6100)
; Strictly between the title DL helpers and the render tables ($6800)
; ==============================================================================
    org DLI_BUFFERS
    icl 'engine/dli.asm'

; --- Active Scene Platforms State Part 1 (must end below $6800) ---
plat_count        .byte 0
plat_movement     :42 .byte 0
plat_dir          :42 .byte 0
plat_speed        :42 .byte 0
plat_speed_timer  :42 .byte 0
plat_pause_timer  :42 .byte 0
plat_check_j      .byte 0
plat_other_x      .byte 0
plat_other_w      .byte 0
plat_cur_w        .byte 0
plat_step_dir     .byte 0
plat_cur_idx      .byte 0
plat_cur_x        .byte 0

; ==============================================================================
; GAMEOVER SCENE MODULE ($5C00) — two display lists + DLI chain + screen builder
; Uses the free tail of the $5000 block (scene runtime ends at $5BC1, title DL
; starts at $6000): the whole module fits in the 1 KB page $5C00-$5FFF, so the
; display lists can never cross a 1 KB boundary.
; ==============================================================================
    org GAMEOVER_CODE
    icl 'scenes/gameover.asm'

; --- Active Scene Platforms State Part 2 (122 B in $5F0A-$5F83 < $6000) ---
plat_pas          :42 .byte 0
plat_hw_info      :42 .byte 0
secrets_plat_idx    :MAX_SECRETS .byte 0
secrets_rel_x       :MAX_SECRETS .byte 0
secrets_special     :MAX_SECRETS .byte 0
secrets_killer      :MAX_SECRETS .byte 0
secrets_extra_life  :MAX_SECRETS .byte 0
secrets_channel     :MAX_SECRETS .byte 0
enemies_plat_idx    :MAX_ENEMIES .byte 0

; ==============================================================================
; RENDER LOOKUP TABLES SEGMENT ($6800)
; Page-aligned at $6800 for 0-cycle crossing overhead on flip_byte_2bpp
; ==============================================================================
    org RENDER_TABLES
    icl 'engine/render_tables.asm'

; ==============================================================================
; INTRO SCREEN HANDLER SEGMENT ($69C0)
; Directly after the render lookup tables; must end below $6B00 (FREE_6B00).
; ==============================================================================
    org INTRO_CODE_ADDR
    icl 'scenes/intro.asm'
    icl 'engine/platforms_carry.asm'

; ==============================================================================
; PLAYER-MISSILE GRAPHICS (PMG) ACTIVE MEMORY (PMG_ADDR = $0800, BSS)
; GTIA single-line resolution DMA (PMBASE=$08) only accesses $0B00-$0FFF (1,280 B):
; - Missiles: $0B00
; - Player 0: $0C00
; - Player 1: $0D00
; - Player 2: $0E00
; - Player 3: $0F00
; Uninitialized BSS buffer below $2000 (cleared at runtime; not stored in the XEX).
; $6B00-$6FFF (FREE_6B00) is free for loaded data and adjoins the audio block.
; ==============================================================================
pmg_memory = PMG_MISSILES

; ==============================================================================
; AUDIO SYSTEM SEGMENT ($7000)
; Isolated from VRAM and display lists
; ==============================================================================
    org AUDIO_ADDR
    icl 'lib/audio.asm'
    icl 'gen/title_music.asm'

; ==============================================================================
; RENDER CODE & SPRITES DATA SEGMENT ($7A00)
; Playfield blitter engine and sprite bitmaps (room expanded before $8000)
; ==============================================================================
    org RENDER_CODE
    icl 'engine/render.asm'
    icl 'gen/sprites_data.asm'
    icl 'engine/hud_dli.asm'
    icl 'engine/sfx_victory.asm'

; ==============================================================================
; EARLY INIT VECTOR: Disable BASIC ROM so $A000-$BFFF RAM is writable by loader
; ==============================================================================
init_disable_basic
    sei
    lda PORTB
    ora #$02            ; Bit 1 = 1: disable BASIC ROM
    sta PORTB
    cli
    rts

    ini init_disable_basic

; ==============================================================================
; TILES GRAPHICS DATA SEGMENT ($8000)
; Mode E 2bpp bitmapped sheets (castles, depths, hell, trees); sizes are generated
; by scripts/convert_tiles.py. Must end below SCENE_TABLES.
; ==============================================================================
    org TILES_ADDR
tiles_castles_data
    ins 'gen/tiles_castles.bin'
tiles_depths_data
    ins 'gen/tiles_depths.bin'
tiles_hell_data
    ins 'gen/tiles_hell.bin'
tiles_trees_data
    ins 'gen/tiles_trees.bin'
tiles_data_end

; ==============================================================================
; SCENE DATA TABLES SEGMENT (SCENE_TABLES, directly above the tilesets)
; Scene definitions, platforms, objects, every pointer table the engine indexes
; (`scene_elem_*_lo/hi`, `scene_secret_*`, ...) and the per-scene DLI blocks
; (209 B/scene), followed by the Game Over texts, the secret SFX and the game
; over / victory music. Everything here must end at or below $BFFF.
; ==============================================================================
    org SCENE_TABLES
    icl 'engine/platforms.asm'
    icl 'gen/scenes_data.asm'
    icl 'gen/scenes_dli_data.asm'
.ifdef LANG_EN
    icl 'gen/gameover_texts_en.inc'
.else
    icl 'gen/gameover_texts.inc'
.endif
.if GAMEOVER_MAX_LINES != GAMEOVER_TEXT_LINES
    .error "gen/gameover_texts.inc allows a different line count than the display list"
.endif
    icl 'engine/sfx_secret.asm'
    icl 'gen/game_over_music.asm'
    icl 'gen/victory_music.asm'
scene_tables_end

; ==============================================================================
; XEX DOS RUN VECTOR
; ==============================================================================
    org RUNAD
    .word start
