; ==============================================================================
; ENGINE/RENDER_TABLES.ASM — Precomputed Tables for Fast Mode E Playfield Rendering
; Target: Atari 800XL / 65XE (MOS 6502)
; Total size: 448 bytes (256 bytes flip table + 192 bytes playfield row tables)
; ==============================================================================

; --- 2bpp Horizontal Byte Reversal Lookup Table (256 bytes) ---
; Reverses the order of 4 2-bit pixels within a byte:
; pixel 0 (bits 7..6) <-> pixel 3 (bits 1..0)
; pixel 1 (bits 5..4) <-> pixel 2 (bits 3..2)
flip_byte_2bpp
    .byte $00, $40, $80, $C0, $10, $50, $90, $D0, $20, $60, $A0, $E0, $30, $70, $B0, $F0
    .byte $04, $44, $84, $C4, $14, $54, $94, $D4, $24, $64, $A4, $E4, $34, $74, $B4, $F4
    .byte $08, $48, $88, $C8, $18, $58, $98, $D8, $28, $68, $A8, $E8, $38, $78, $B8, $F8
    .byte $0C, $4C, $8C, $CC, $1C, $5C, $9C, $DC, $2C, $6C, $AC, $EC, $3C, $7C, $BC, $FC
    .byte $01, $41, $81, $C1, $11, $51, $91, $D1, $21, $61, $A1, $E1, $31, $71, $B1, $F1
    .byte $05, $45, $85, $C5, $15, $55, $95, $D5, $25, $65, $A5, $E5, $35, $75, $B5, $F5
    .byte $09, $49, $89, $C9, $19, $59, $99, $D9, $29, $69, $A9, $E9, $39, $79, $B9, $F9
    .byte $0D, $4D, $8D, $CD, $1D, $5D, $9D, $DD, $2D, $6D, $AD, $ED, $3D, $7D, $BD, $FD
    .byte $02, $42, $82, $C2, $12, $52, $92, $D2, $22, $62, $A2, $E2, $32, $72, $B2, $F2
    .byte $06, $46, $86, $C6, $16, $56, $96, $D6, $26, $66, $A6, $E6, $36, $76, $B6, $F6
    .byte $0A, $4A, $8A, $CA, $1A, $5A, $9A, $DA, $2A, $6A, $AA, $EA, $3A, $7A, $BA, $FA
    .byte $0E, $4E, $8E, $CE, $1E, $5E, $9E, $DE, $2E, $6E, $AE, $EE, $3E, $7E, $BE, $FE
    .byte $03, $43, $83, $C3, $13, $53, $93, $D3, $23, $63, $A3, $E3, $33, $73, $B3, $F3
    .byte $07, $47, $87, $C7, $17, $57, $97, $D7, $27, $67, $A7, $E7, $37, $77, $B7, $F7
    .byte $0B, $4B, $8B, $CB, $1B, $5B, $9B, $DB, $2B, $6B, $AB, $EB, $3B, $7B, $BB, $FB
    .byte $0F, $4F, $8F, $CF, $1F, $5F, $9F, $DF, $2F, $6F, $AF, $EF, $3F, $7F, $BF, $FF

; --- Playfield Row Offset Lookup Tables (96 rows x 40 bytes/row from GAME_VRAM) ---
; Generated from GAME_VRAM so the tables follow the buffer when it moves.
playfield_row_lo
    :GAME_VRAM_LINES .byte <(GAME_VRAM + # * GAME_VRAM_PITCH)

playfield_row_hi
    :GAME_VRAM_LINES .byte >(GAME_VRAM + # * GAME_VRAM_PITCH)
