; Variable-width font for Duel Masters (GBA, AA9J), after the Duel Masters 2/3 projects' vwf.asm.
; DM1 draws dialogue, menus and prompts with the 8x8 font (text state mode byte +0x1A == 8): per character the
; printer 0x08032434 draws one glyph into the tile [+0x40] and maps it at [+0x3C]; the caller then advances the map
; index by 1 and the tile counter by 1 (0x08032C6C, wrapping inside the box's tile range cfg+0x0C..+0x0E).
; Here an English character (ASCII 0x20-0x7F with a width in en_widths8) is drawn with the thin font en_vwf8 at a
; pixel offset inside the current tile: a character continues the last tile when the map index, map base and the
; tile mapped just before are the ones the previous English character left, and takes a new tile only when it
; reaches past it. Everything else (Japanese glyphs, other modes) is drawn as before.
; Assemble: armips vwf.asm -strequ IN in.gba -strequ OUT out.gba
; Text state struct at 0x02010010: +0x1A mode, +0x28 glyph code, +0x3C map index, +0x40 tile counter,
;   +0x74 VRAM tile base, +0x78 tilemap base, +0x7C box config (+0x10 palette, +0x12 ink, +0x13 background)

.gba
.thumb
.open IN, OUT, 0x08000000

STATE      equ 0x02010010
PRINT      equ 0x08032435          ; print(dest, code, ink, bg): glyph into dest, map entry at [+0x3C]
ALLOC      equ 0x08032C6D          ; alloc(n): tile counter += n with wrap
VWFRAM     equ 0x0203FF00          ; +0 pixel offset in the last tile (0 = none), +4 last tile, +8 map index after
                                   ; it, +0x0C tilemap base (top of EWRAM: zero in every test dump)
CODE_AREA  equ 0x087E0000          ; fonts + code (text is at 0x08400000+)

; ---------------------------------------------------------------- hooks
; each replaces the "draw glyph, advance map index and tile counter" part of a printer with vwf_put(kind)
.macro vwf_hook, at, resume, kind
.org at
    mov  r0, #kind
    ldr  r3, [@@ptr]
    bl   @@bx_r3
    b    resume
@@bx_r3:
    bx   r3
.align 4
@@ptr:
    .word vwf_put + 1
.endmacro

    vwf_hook 0x08032E0E, 0x08032E44, 0     ; typewriter (dialogue): code in +0x28 after the F0/F1/F2 prefixes
    vwf_hook 0x0803318C, 0x080331B8, 1     ; numbers (<CMD 07/08/09 23 24>, buffer +0x64)
    vwf_hook 0x08033202, 0x0803322E, 1     ; string parameters (<CMD 0A/0B/0C>: player name, card names)

; the other 8x8 printers (8bpp 0x0803221C, 4bpp 0x08032324: lists, labels) use a fixed-width font with lowercase
; letters in 0x61-0x7A
.org 0x08032278
    .word en_font8
.org 0x08032364
    .word en_font8

; ---------------------------------------------------------------- card names in fixed buffers
; Short card names (text banks 2DCBB8 / 2DD194, card id < 0x100 / >= 0x100) are copied into callers' buffers by
; copy_name 0x08005B9C(id, dest) (until the FC terminator, F0 prefixes dropped, FF added) and copy_padded
; 0x08005BE4(id, dest, width) (the same, padded with 0x00 to width; all callers pass 10). The buffers are sized for the
; Japanese names (at most 10 characters): 13-byte duel message buffers, stack buffers in the deck screens. English
; names (up to 26) overflowed them; the deck editor hung on entry. Now both keep at most 10 characters (copy_padded:
; width) in the caller's buffer and the whole name in a shadow buffer (8, round robin, remembered by destination);
; the string-parameter commands <CMD 0A/0B/0C> (handlers 0x080329BC / D0 / E4) print the shadow copy when their
; pointer is such a destination whose content still matches it, so messages show the full name.
SHADOW_NEXT equ 0x0203FF10         ; u8 next slot
SHADOW_DEST equ 0x0203FF20         ; 8 x u32 destination
SHADOW_BUF  equ 0x0203FE00         ; 8 x 32 bytes
SLOT_NEXT   equ 0x0203FF11         ; u8 list_put: next slot
LIST_FIXED  equ 0x0203FF12         ; u8 list_put: cells of a fixed-length field (0 = FF-terminated string)
SLOT_OWNER  equ 0x0203FF40         ; 12 x u32 list_put: map address owning each slot
SLOT_SIG    equ 0x0203FF70         ; 12 x u32 list_put: hash of the text last drawn into each slot
SLOT_SUM    equ 0x0203FFA0         ; 12 x u32 list_put: sum of the slot's tile words after that drawing
NAME_TMP    equ 0x0203FFD0         ; 16 bytes list_put: the player name padded for centring

.org 0x08005B9C
    mov  r2, #0xFF
    ldr  r3, [@@l1]
    bx   r3
.align 4
@@l1:
    .word copy_name + 1
.org 0x08005BE4
    ldr  r3, [@@l2]
    bx   r3
.align 4
@@l2:
    .word copy_name + 1

.macro param_hook, at, ofs
.org at
    mov  r2, #ofs
    ldr  r3, [@@lp]
    bx   r3
.align 4
@@lp:
    .word param_name + 1
.endmacro
    param_hook 0x080329BC, 0x0C
    param_hook 0x080329D0, 0x10
    param_hook 0x080329E4, 0x14

; list strings (deck screens): see list_put
.org 0x0801CB14
    ldr  r3, [@@ll]
    bx   r3
.align 4
@@ll:
    .word list_put + 1
.org 0x0801CAB0                    ; fixed-length variants: see list_fixA / list_fixB
    mov  r12, r3
    ldr  r3, [@@lfa]
    bx   r3
.align 4
@@lfa:
    .word list_fixA + 1
.org 0x0801CA80
    ldr  r3, [@@lfb]
    bx   r3
.align 4
@@lfb:
    .word list_fixB + 1
.org 0x0800362C                    ; the 0x00-terminated variant (r0 string, r1 map, r2 palette)
    ldr  r3, [@@l0]
    bx   r3
.align 4
@@l0:
    .word list_put0 + 1

; ---------------------------------------------------------------- hand bar "コスト" label
; 0x080065B8 builds the duel hand bar's label on the stack (bytes BA BD C4 = コスト, then the cost digits) and prints it
; with the list writer. Now C, o and 0x60 (an "st" glyph of en_vwf8): list_put draws "Cost" in the same 3 cells.
.org 0x080065B8
    mov  r0, #0x43
.org 0x080065BC
    mov  r0, #0x6F
.org 0x080065C0
    mov  r0, #0x60

; ---------------------------------------------------------------- new game defaults
; 0x0801D6B6: the player name ショウ (3 immediate stores + FF at 0x02010FEC) -> "Sho"; 0x0801D70A: deck 1's trump
; message オレはだれにもまけない! (12 stores at +0x24) -> "I never lose" (12 characters, the stores' count).
.org 0x0801D6B6
    mov  r1, #0x53
.org 0x0801D6BA
    mov  r1, #0x68
.org 0x0801D6BE
    mov  r1, #0x6F
.org 0x0801D70A
    mov  r1, #0x49
.org 0x0801D710
    mov  r1, #0x20
.org 0x0801D716
    mov  r1, #0x6E
.org 0x0801D71C
    mov  r1, #0x65
.org 0x0801D722
    mov  r1, #0x76
.org 0x0801D728
    mov  r1, #0x65
.org 0x0801D72E
    mov  r1, #0x72
.org 0x0801D734
    mov  r1, #0x20
.org 0x0801D73A
    mov  r1, #0x6C
.org 0x0801D740
    mov  r1, #0x6F
.org 0x0801D746
    mov  r1, #0x73
.org 0x0801D74C
    mov  r1, #0x65
; text window 0x14 (the deck name on the free duel / tournament Deck Select, 8 cells on a white plate; record
; 0x082D4040 + 0x34 * 0x14): its fill tile was 1, solid black there. The Japanese name covers all 8 cells, the VWF
; name fewer, which left a black block after it -> fill with the transparent tile 0 (the plate shows through)
.org 0x082D4040 + 0x34 * 0x14 + 0x1C
    .halfword 0xF000
; starter deck type names (deck select label, default deck name): 5 slots of 9 u16 (8 characters + FF) at
; 0x082D4B12: ビートダウン デストラクション トリッキー ディフェンシブ ファッティ
.org 0x082D4B12
    .halfword 0x42, 0x65, 0x61, 0x74, 0x64, 0x6F, 0x77, 0x6E, 0xFF      ; Beatdown
.org 0x082D4B24
    .halfword 0x44, 0x65, 0x73, 0x74, 0x72, 0x6F, 0x79, 0xFF, 0x00      ; Destroy
.org 0x082D4B36
    .halfword 0x54, 0x72, 0x69, 0x63, 0x6B, 0x79, 0xFF, 0x00, 0x00      ; Tricky
.org 0x082D4B48
    .halfword 0x44, 0x65, 0x66, 0x65, 0x6E, 0x73, 0x65, 0xFF, 0x00      ; Defense
.org 0x082D4B5A
    .halfword 0x46, 0x61, 0x74, 0x74, 0x79, 0xFF, 0x00, 0x00, 0x00      ; Fatty

; ---------------------------------------------------------------- race names
; 0x0806B2A8: 38 fixed 12-byte fields (0x00-padded): じゅもん (spell) and the 37 races, copied 12 bytes at a time into
; the duel message buffers (0x0800CB58) and shown in the card lists / detail. English from the DM2 translation, shortened
; to 12 characters where needed.
.org 0x0806B2A8
    .ascii "Spell"
    .fill 7, 0
    .ascii "Angel Cmd"
    .fill 3, 0
    .ascii "Starlight Tr"
    .ascii "Initiate"
    .fill 4, 0
    .ascii "Berserker"
    .fill 3, 0
    .ascii "Guardian"
    .fill 4, 0
    .ascii "Lightbringer"
    .ascii "MechaThunder"
    .ascii "Leviathan"
    .fill 3, 0
    .ascii "Cyber Virus"
    .fill 1, 0
    .ascii "LiquidPeople"
    .ascii "Gel Fish"
    .fill 4, 0
    .ascii "Fish"
    .fill 8, 0
    .ascii "Cyber Lord"
    .fill 2, 0
    .ascii "CyberCluster"
    .ascii "Demon Cmd"
    .fill 3, 0
    .ascii "Living Dead"
    .fill 1, 0
    .ascii "Ghost"
    .fill 7, 0
    .ascii "ParasiteWorm"
    .ascii "Dark Lord"
    .fill 3, 0
    .ascii "Chimera"
    .fill 5, 0
    .ascii "Brain Jacker"
    .ascii "Hedrian"
    .fill 5, 0
    .ascii "Arm. Dragon"
    .fill 1, 0
    .ascii "Arm. Wyvern"
    .fill 1, 0
    .ascii "Dragonoid"
    .fill 3, 0
    .ascii "Human"
    .fill 7, 0
    .ascii "Armorloid"
    .fill 3, 0
    .ascii "Rock Beast"
    .fill 2, 0
    .ascii "MachineEater"
    .ascii "Fire Bird"
    .fill 3, 0
    .ascii "Horned Beast"
    .ascii "Giant Insect"
    .ascii "Beast Folk"
    .fill 2, 0
    .ascii "ColonyBeetle"
    .ascii "Balloon Mush"
    .ascii "Tree Folk"
    .fill 3, 0
    .ascii "Giant"
    .fill 7, 0

; ---------------------------------------------------------------- card detail: rarity and set
; 0x08079650: 5 rarity names, 0x0807968C: 5 set names (12-byte fields, shown in 5-cell fields by 0x0801CAE4; a leading
; 0x00 centres them): コモン アンコモン レア V・レア S・レア, だい1だん .. だい4だん, プロモ (0x0801BDDA: by card id)
.macro field12, text
    .byte 0
    .ascii text
    .fill 11 - strlen(text), 0
.endmacro
; Options > L Button: the current setting's name in the help line ("Now: <CMD 0C> first"): 2 fields of 12 bytes,
; FF-terminated (カードのアップ / カードのデータ)
.org 0x082D4930
    .ascii "Card Art"
    .byte 0xFF, 0, 0, 0
    .ascii "Card Data"
    .byte 0xFF, 0, 0
.org 0x08079650
    field12 "Common"
    field12 "Uncom."
    field12 "Rare"
    field12 "V.Rare"
    field12 "S.Rare"
    field12 "Set 1"
    field12 "Set 2"
    field12 "Set 3"
    field12 "Set 4"
    field12 "Promo"

; ---------------------------------------------------------------- duelist names
; 11 fixed 8-byte fields at 0x08070D50 (padded with 0x00): しょうぶ はくおう こくじょう ミミ さいおんじ さるやま とおる
; じゃみら れくた ナイト しょうり. Used for the free-duel opponents ("<CMD 0A> goes first." etc.); in hiragana the VWF
; showed them as English lowercase. Spellings as in the DM2 / DM3 translations.
.org 0x08070D50
    .ascii "Shobu"
    .fill 3, 0
    .ascii "Hakuoh"
    .fill 2, 0
    .ascii "Kokujo"
    .fill 2, 0
    .ascii "Mimi"
    .fill 4, 0
    .ascii "Saionji"
    .fill 1, 0
    .ascii "Saruyama"
    .ascii "Toru"
    .fill 4, 0
    .ascii "Jamira"
    .fill 2, 0
    .ascii "Rekuta"
    .fill 2, 0
    .ascii "Knight"
    .fill 2, 0
    .ascii "Shori"
    .fill 3, 0
.if . != 0x08070DA8
    .error "duelist name table size"
.endif

; ---------------------------------------------------------------- new code and fonts
.org CODE_AREA
en_font8:
    .incbin "../build/en_font8.bin"
en_vwf8:
    .incbin "../build/en_vwf8.bin"
en_widths8:
    .incbin "../build/en_widths8.bin"
.align 4

; frame: [0] VRAM, [4] map base, [8] palette bits, [12] ink, [16] background word, [20] map index,
;        [24] tile 0, [28] tile 1 (-1 = none), [32] pixel offset, [36] width, [40] kind
vwf_put:
    push {r4-r7, lr}
    mov  r4, r8
    mov  r5, r9
    mov  r6, r10
    mov  r7, r11
    push {r4-r7}
    sub  sp, #48
    str  r0, [sp, #40]
    mov  r1, #0
    str  r1, [sp, #44]             ; tall: 0 = 8x8 mode, 16 = 16x16 mode (glyph rows 4-11 of a 2-tile column)
    ldr  r7, =STATE
    ldrb r1, [r7, #0x1A]
    cmp  r1, #8
    beq  @@mode8
    cmp  r0, #0                    ; 16x16 mode: English only in the typewriter (card names with titles)
    bne  @@plain
    mov  r1, #16
    str  r1, [sp, #44]
@@mode8:
    ldrh r0, [r7, #0x28]
    cmp  r0, #0x20
    bcc  @@plain
    cmp  r0, #0x80
    bcs  @@plain
    ldr  r2, =en_widths8
    ldrb r6, [r2, r0]
    cmp  r6, #0
    bne  @@english

@@plain:                           ; as the original: draw an 8-px cell (or 16x16 glyph), advance
    ldr  r0, [r7, #0x40]
    lsl  r0, r0, #5
    ldr  r1, [r7, #0x74]
    add  r0, r1
    ldrh r1, [r7, #0x28]
    ldr  r3, [r7, #0x7C]
    ldrb r2, [r3, #0x12]
    ldrb r3, [r3, #0x13]
    ldr  r4, =PRINT
    bl   bx_r4
    mov  r1, #1                    ; map step
    mov  r0, #1                    ; tiles
    ldrb r2, [r7, #0x1A]
    cmp  r2, #8
    beq  @@pl_adv
    ldr  r2, [sp, #40]
    cmp  r2, #0
    bne  @@pl_adv
    mov  r1, #2                    ; typewriter, 16x16 glyph: 2 map columns, 4 tiles
    mov  r0, #4
@@pl_adv:
    ldr  r2, [r7, #0x3C]
    add  r2, r1
    str  r2, [r7, #0x3C]
    ldr  r4, =ALLOC
    bl   bx_r4
    ldr  r5, =VWFRAM
    mov  r0, #0
    str  r0, [r5, #0]              ; no partly filled tile
    b    @@ret

@@english:
    str  r6, [sp, #36]
    ldr  r2, =en_vwf8
    lsl  r0, r0, #3
    add  r2, r0
    mov  r11, r2                   ; glyph rows
    ldr  r0, [r7, #0x74]
    str  r0, [sp, #0]
    ldr  r0, [r7, #0x78]
    str  r0, [sp, #4]
    ldr  r3, [r7, #0x7C]
    ldrh r0, [r3, #0x10]
    lsl  r0, r0, #12
    str  r0, [sp, #8]
    ldrb r0, [r3, #0x12]
    str  r0, [sp, #12]
    ldrb r0, [r3, #0x13]
    ldr  r1, =0x11111111
    mul  r0, r1
    str  r0, [sp, #16]
    ldr  r0, [r7, #0x3C]
    str  r0, [sp, #20]
    mov  r0, #0
    sub  r0, #1
    str  r0, [sp, #28]
    ; ---- continue the last tile?
    ldr  r5, =VWFRAM
    ldr  r0, [r5, #0]
    cmp  r0, #0
    beq  @@fresh
    ldr  r1, [r5, #8]
    ldr  r2, [sp, #20]
    cmp  r1, r2
    bne  @@fresh
    ldr  r1, [r5, #0x0C]
    ldr  r3, [sp, #4]
    cmp  r1, r3
    bne  @@fresh
    lsl  r1, r2, #1
    add  r1, r3
    sub  r1, #2
    ldrh r1, [r1]                  ; map entry before the cursor
    lsl  r1, r1, #22
    lsr  r1, r1, #22
    ldr  r2, [r5, #4]
    cmp  r1, r2
    bne  @@fresh
    str  r2, [sp, #24]
    str  r0, [sp, #32]
    b    @@have
@@fresh:
    ldr  r0, [r7, #0x40]
    str  r0, [sp, #24]
    bl   newtile
    mov  r0, #0
    str  r0, [sp, #32]
@@have:
    ldr  r0, [sp, #32]
    ldr  r1, [sp, #36]
    add  r0, r1
    cmp  r0, #8
    bls  @@one
    ldr  r0, [r7, #0x40]
    str  r0, [sp, #28]
    bl   newtile
@@one:
    ; ---- draw: every set glyph pixel x goes to pixel (offset + x) of tile 0 / tile 1
    mov  r4, #0                    ; row
@@row:
    mov  r0, r11
    ldrb r3, [r0, r4]
    cmp  r3, #0
    beq  @@nextrow
    ldr  r0, [sp, #0]
    ldr  r1, [sp, #24]
    lsl  r1, r1, #5
    add  r1, r0
    lsl  r2, r4, #2
    add  r1, r2
    ldr  r2, [sp, #44]
    add  r1, r2
    mov  r8, r1                    ; row word of tile 0
    ldr  r5, [r1]
    ldr  r1, [sp, #28]
    cmp  r1, #0
    bge  @@t1
    mov  r9, r1                    ; (none)
    b    @@t1d
@@t1:
    lsl  r1, r1, #5
    add  r1, r0
    lsl  r2, r4, #2
    add  r1, r2
    ldr  r2, [sp, #44]
    add  r1, r2
    mov  r9, r1
    ldr  r6, [r1]
@@t1d:
    mov  r2, #0                    ; x
@@px:
    mov  r0, #0x80
    lsr  r0, r2
    tst  r0, r3
    beq  @@pxn
    ldr  r0, [sp, #32]
    add  r0, r2
    cmp  r0, #8
    bcs  @@hi
    lsl  r0, r0, #2
    mov  r1, #0x0F
    lsl  r1, r0
    bic  r5, r1
    ldr  r1, [sp, #12]
    lsl  r1, r0
    orr  r5, r1
    b    @@pxn
@@hi:
    sub  r0, #8
    lsl  r0, r0, #2
    mov  r1, #0x0F
    lsl  r1, r0
    bic  r6, r1
    ldr  r1, [sp, #12]
    lsl  r1, r0
    orr  r6, r1
@@pxn:
    add  r2, #1
    cmp  r2, #8
    bcc  @@px
    mov  r0, r8
    str  r5, [r0]
    ldr  r0, [sp, #28]
    cmp  r0, #0
    blt  @@nextrow
    mov  r0, r9
    str  r6, [r0]
@@nextrow:
    add  r4, #1
    cmp  r4, #8
    bcc  @@row
    ; ---- remember where the next English character may continue
    ldr  r5, =VWFRAM
    ldr  r0, [sp, #32]
    ldr  r1, [sp, #36]
    add  r0, r1                    ; offset + width (1..15)
    ldr  r1, [sp, #24]
    cmp  r0, #8
    bcc  @@save
    sub  r0, #8                    ; 8: the tile is full (offset 0 = start a new one)
    ldr  r1, [sp, #28]
@@save:
    str  r0, [r5, #0]
    str  r1, [r5, #4]
    ldr  r0, [sp, #20]
    str  r0, [r5, #8]
    str  r0, [r7, #0x3C]
    ldr  r0, [sp, #4]
    str  r0, [r5, #0x0C]
@@ret:
    add  sp, #48
    pop  {r4-r7}
    mov  r8, r4
    mov  r9, r5
    mov  r10, r6
    mov  r11, r7
    pop  {r4-r7}
    pop  {r0}
    bx   r0

; newtile: tile r0 filled with the background, mapped at [sp+20] of the caller (advanced), tile counter + 1.
; Called from vwf_put with its frame below the return address: caller's sp = our sp + 8 (push {r4, lr}).
newtile:
    push {r4, lr}
    mov  r4, r0
    ldr  r1, [sp, #8 + 0]          ; VRAM
    lsl  r0, r0, #5
    add  r0, r1
    ldr  r1, [sp, #8 + 16]         ; background word
    mov  r2, #8
    ldr  r3, [sp, #8 + 44]         ; 16x16 mode: tiles r0 (top) and r0 + 1 (bottom, 32 cells lower), counter + 2
    cmp  r3, #0
    beq  @@fill
    mov  r2, #16
@@fill:
    str  r1, [r0]
    add  r0, #4
    sub  r2, #1
    bne  @@fill
    ldr  r0, [sp, #8 + 20]         ; map index
    lsl  r1, r0, #1
    ldr  r2, [sp, #8 + 4]
    add  r1, r2
    ldr  r2, [sp, #8 + 8]
    orr  r2, r4
    strh r2, [r1]
    add  r0, #1
    str  r0, [sp, #8 + 20]
    mov  r0, #1
    ldr  r3, [sp, #8 + 44]
    cmp  r3, #0
    beq  @@alloc
    add  r2, #1                    ; bottom tile, one map row lower
    add  r1, #64
    strh r2, [r1]
    mov  r0, #2
@@alloc:
    ldr  r4, =ALLOC
    bl   bx_r4
    pop  {r4}
    pop  {r0}
    bx   r0

bx_r4:
    bx   r4
.pool

; copy_name(r0 = card id, r1 = dest, r2 = width or 0xFF for none): see "card names in fixed buffers"
copy_name:
    push {r4-r7, lr}
    mov  r4, r1                    ; dest
    mov  r7, r2                    ; width / 0xFF
    lsl  r0, r0, #16
    lsr  r0, r0, #16
    ldr  r1, =0x082DCBB8
    cmp  r0, #0xFF
    bls  @@tab
    ldr  r1, =0x082DD194
    sub  r0, #0xFF
    sub  r0, #1
@@tab:
    lsl  r0, r0, #2
    ldr  r5, [r1, r0]              ; source string
    ; ---- shadow slot for this destination (or the next one)
    ldr  r3, =SHADOW_DEST
    mov  r1, #0
@@find:
    lsl  r0, r1, #2
    ldr  r0, [r3, r0]
    cmp  r0, r4
    beq  @@slot
    add  r1, #1
    cmp  r1, #8
    bcc  @@find
    ldr  r0, =SHADOW_NEXT
    ldrb r1, [r0]
    add  r2, r1, #1
    mov  r6, #7
    and  r2, r6
    strb r2, [r0]
    lsl  r0, r1, #2
    str  r4, [r3, r0]
@@slot:
    ldr  r6, =SHADOW_BUF
    lsl  r1, r1, #5
    add  r6, r1
    ; ---- whole name into the shadow buffer (at most 31 characters)
    mov  r2, #0
@@c1:
    ldrb r0, [r5]
    cmp  r0, #0xFC
    beq  @@c1e
    cmp  r0, #0xF0
    bne  @@c1s
    add  r5, #1
    ldrb r0, [r5]
@@c1s:
    cmp  r2, #31
    bcs  @@c1n
    strb r0, [r6, r2]
    add  r2, #1
@@c1n:
    add  r5, #1
    b    @@c1
@@c1e:
    mov  r0, #0xFF
    strb r0, [r6, r2]
    ; ---- at most cap characters into dest (cap = width, or 10), padding, FF
    mov  r3, #10
    cmp  r7, #0xFF
    beq  @@cap
    mov  r3, r7
@@cap:
    mov  r1, #0
@@c2:
    cmp  r1, r2
    bcs  @@pad
    cmp  r1, r3
    bcs  @@pad
    ldrb r0, [r6, r1]
    strb r0, [r4, r1]
    add  r1, #1
    b    @@c2
@@pad:
    cmp  r7, #0xFF
    beq  @@term
@@padl:
    cmp  r1, r7
    bcs  @@term
    mov  r0, #0
    strb r0, [r4, r1]
    add  r1, #1
    b    @@padl
@@term:
    mov  r0, #0xFF
    strb r0, [r4, r1]
    pop  {r4-r7}
    pop  {r0}
    bx   r0

; shadow_find(r0 = pointer) -> r0: the shadow copy if r0 is a card-name destination whose content still matches it
; (the whole name, or its truncated copy), else r0 unchanged. Uses r1-r3.
shadow_find:
    push {r4, r5, lr}
    mov  r4, r0
    ldr  r3, =SHADOW_DEST
    mov  r1, #0
@@pf:
    lsl  r2, r1, #2
    ldr  r2, [r3, r2]
    cmp  r2, r4
    beq  @@phit
    add  r1, #1
    cmp  r1, #8
    bcc  @@pf
    b    @@pmiss
@@phit:
    ldr  r5, =SHADOW_BUF
    lsl  r2, r1, #5
    add  r5, r2
    mov  r1, #0
@@pv:
    ldrb r2, [r5, r1]
    cmp  r2, #0xFF
    beq  @@pok
    ldrb r3, [r4, r1]
    cmp  r3, #0xFF
    beq  @@ptrunc
    cmp  r2, r3
    bne  @@pmiss
    add  r1, #1
    b    @@pv
@@ptrunc:                          ; dest ended before the name: the truncated copy
    cmp  r1, #0
    beq  @@pmiss
@@pok:
    mov  r4, r5
@@pmiss:
    mov  r0, r4
    pop  {r4, r5}
    pop  {r1}
    bx   r1
.pool

; param_name(r2 = state offset 0x0C / 0x10 / 0x14): as the original handlers, but a card-name destination prints its
; shadow copy (the whole name)
param_name:
    push {r4, lr}
    ldr  r4, =STATE
    ldr  r0, [r4, r2]
    bl   shadow_find
    str  r0, [r4, #0x70]
    mov  r0, #6
    str  r0, [r4, #0x30]
    mov  r0, #0
    str  r0, [r4, #0x44]
    pop  {r4}
    pop  {r0}
    bx   r0

.pool

center_names:                      ; buffer, map offset (index * 2) of the name field
    .word 0x02010FEC, 0x304        ; player: VS screens 0x0801EEDA / 0x0801F180 (map index 0x182)
    .word 0x02010FEC, 0x344        ; player: duel status 0x0802445A (0x1A2)
    .word 0x03005B49, 0x368        ; opponent: duel status 0x08024468 (0x1B4)
    .word 0
; list_put(r0 = string, r1 = tilemap address, r2 = palette): replaces 0x0801CB14, which writes each byte of an
; FF-terminated string as a tile number (the list font, 256 tiles at tile 0 of the BG's charblock: background 12,
; ink 15) - the deck screens' card names and labels. A string of 1-10 bytes with a lowercase letter (English) is
; drawn instead with the thin VWF font (Japanese glyphs from the 8x8 font, 0x00 = 4 px) into a slot of 12 tiles at
; tiles 354-497 of that charblock (12 slots, each owned by the field's map address, the oldest reused first; empty
; there on the deck screens), in the whole field (one tile per byte); a card name prints its shadow copy (the whole name, cut at the field's end).
; Japanese label strings of these screens (ROM addresses in list_labels) are drawn as their English text, in the
; label's own number of cells.
; frame: [0] string, [4] map address, [8] palette, [12] cells, [16] charblock, [20] first tile, [24] x,
;        [28] English text of a label (0 = none), [32] terminator (0xFF, or 0x00 for list_put0),
;        [36] tile pool start, [40] slots in the pool
; fixed-length fields: 0x0801CAB0(string, cells - 1, map, palette) and 0x0801CA60(string, cells - 1, position,
; mode) (deck names, trump messages, names: FF ends the text, the rest of the field is blank) - list_put with
; LIST_FIXED = cells
list_fixA:                         ; from 0x0801CAB0: r0 string, r1 cells - 1, r2 map, r12 palette (hook keeps r3)
    push {r4, lr}
    add  r1, #1
    ldr  r4, =LIST_FIXED
    strb r1, [r4]
    mov  r1, r2
    mov  r2, r12
    bl   list_put
    ldr  r0, =LIST_FIXED
    mov  r1, #0
    strb r1, [r0]
    pop  {r4}
    pop  {r0}
    bx   r0
list_fixB:                         ; from 0x0801CA80 inside 0x0801CA60: r7 string, r5 cells - 1, r2 map (palette 14)
    add  r5, #1
    ldr  r3, =LIST_FIXED
    strb r5, [r3]
    mov  r0, r7
    mov  r1, r2
    mov  r2, #0x0E
    bl   list_put
    ldr  r0, =LIST_FIXED
    mov  r1, #0
    strb r1, [r0]
    ldr  r3, =0x0801CAAB           ; the original's epilogue (pop {r4-r7}, return)
    bx   r3
.pool
list_put0:                         ; 0x0800362C: the same for 0x00-terminated strings (hand bar label)
    mov  r3, #0
    b    list_common
list_put:
    mov  r3, #0xFF
list_common:
    push {r4-r7, lr}
    mov  r4, r8
    mov  r5, r9
    mov  r6, r10
    mov  r7, r11
    push {r4-r7}
    sub  sp, #44
    ; duelist names on their 8-cell plates (center_names: buffer, map offset): printed as 0x00 + name + 0x00 padding
    ; to 8 cells, so they are centred like the VS screen's opponent plate
    ldr  r4, =LIST_FIXED
    ldrb r4, [r4]
    cmp  r4, #0
    bne  @@nc
    ldr  r4, =0x7FF
    and  r4, r1
    ldr  r5, =center_names
@@nct:
    ldr  r6, [r5]
    cmp  r6, #0
    beq  @@nc
    cmp  r6, r0
    bne  @@ncn
    ldr  r6, [r5, #4]
    cmp  r6, r4
    beq  @@ncy
@@ncn:
    add  r5, #8
    b    @@nct
@@ncy:                             ; only a name of 1-7 characters with a lowercase letter (drawn by the VWF; 8
    mov  r4, #0                    ; characters fill the plate as they are, others print as tiles from the string)
    mov  r6, #0
@@ncs:
    ldrb r5, [r0, r4]
    cmp  r5, #0xFF
    beq  @@ncs2
    cmp  r5, #0x61
    bcc  @@ncs1
    cmp  r5, #0x7A
    bhi  @@ncs1
    mov  r6, #1
@@ncs1:
    add  r4, #1
    cmp  r4, #8
    bcs  @@nc
    b    @@ncs
@@ncs2:
    cmp  r6, #0
    beq  @@nc
    ldr  r4, =NAME_TMP
    mov  r5, #0
    strb r5, [r4]
    mov  r6, #1                    ; out index
@@ncl:
    ldrb r5, [r0]
    cmp  r5, #0xFF
    beq  @@ncp
    cmp  r6, #15
    bcs  @@ncp
    strb r5, [r4, r6]
    add  r0, #1
    add  r6, #1
    b    @@ncl
@@ncp:
    cmp  r6, #8
    bcs  @@nce
    mov  r5, #0
    strb r5, [r4, r6]
    add  r6, #1
    b    @@ncp
@@nce:
    mov  r5, #0xFF
    strb r5, [r4, r6]
    mov  r0, r4
@@nc:
    str  r3, [sp, #32]             ; terminator
    str  r0, [sp, #0]
    str  r1, [sp, #4]
    str  r2, [sp, #8]
    ldr  r3, =list_labels          ; a known label?
    mov  r4, #0
@@lab:
    ldr  r5, [r3]
    cmp  r5, #0
    beq  @@labe
    cmp  r5, r0
    beq  @@labf
    add  r3, #8
    b    @@lab
@@labf:
    ldr  r4, [r3, #4]
@@labe:
    str  r4, [sp, #28]
    ; ---- length and lowercase check
    mov  r3, #0                    ; length
    mov  r4, #0                    ; lowercase seen
@@len:
    ldr  r6, =LIST_FIXED           ; fixed-length field: at most that many bytes
    ldrb r6, [r6]
    cmp  r6, #0
    beq  @@lnf
    cmp  r3, r6
    bcs  @@lend
@@lnf:
    ldrb r5, [r0, r3]
    ldr  r6, [sp, #32]
    cmp  r5, r6
    beq  @@lend
    cmp  r5, #0x80                 ; a kana / katakana byte: not English (unless a known label)
    bcc  @@lk
    ldr  r6, [sp, #28]
    cmp  r6, #0
    bne  @@lk
    b    @@orig
@@lk:
    cmp  r5, #0x61
    bcc  @@lnx
    cmp  r5, #0x7A
    bhi  @@lnx
    mov  r4, #1
@@lnx:
    add  r3, #1
    cmp  r3, #64
    bcc  @@len
@@lend:
    ldr  r6, =LIST_FIXED
    ldrb r6, [r6]
    cmp  r6, #0
    beq  @@lnf2
    mov  r3, r6                    ; the field's cells
@@lnf2:
    str  r3, [sp, #12]
    ldr  r5, [sp, #28]
    cmp  r5, #0
    bne  @@isen
    cmp  r4, #0
    beq  @@orig
@@isen:
    cmp  r3, #12
    bls  @@fit
    cmp  r3, #30                   ; a wider field (the trump message in the keyboard screen): the text goes into
    bhi  @@orig                    ; the first 12 cells (96 px of VWF text), the cells after them are blank
    ldr  r1, [sp, #4]
    add  r1, #24
    ldr  r2, [sp, #8]
    lsl  r2, r2, #12
    sub  r3, #12
@@wb:
    strh r2, [r1]
    add  r1, #2
    sub  r3, #1
    bne  @@wb
    mov  r3, #12
    str  r3, [sp, #12]
@@fit:
    ; ---- which BG shows this map address: charblock
    ldr  r4, =0x04000008
    mov  r5, #0
@@bg:
    lsl  r6, r5, #1
    ldrh r6, [r4, r6]
    lsr  r7, r6, #8
    mov  r1, #0x1F
    and  r7, r1
    lsl  r7, r7, #11
    ldr  r1, =0x06000000
    add  r7, r1                    ; screen base
    ldr  r1, [sp, #4]
    sub  r1, r1, r7
    bcc  @@bgn
    ldr  r2, =0x800
    cmp  r1, r2
    bcs  @@bgn
    lsr  r6, r6, #2
    mov  r2, #3
    and  r6, r2
    lsl  r6, r6, #14
    ldr  r2, =0x06000000
    add  r6, r2
    str  r6, [sp, #16]
    ; tile pool: tiles 354-497 (12 slots), or, when they would overlap an enabled BG's map (charblock 0xC000: the
    ; deck menu's BG0), the list font's own hiragana tiles 0x60-0x9B (5 slots; English never needs them there)
    ldr  r0, =0x2C40               ; 354 * 32
    add  r0, r6
    ldr  r1, =0x3E40               ; 498 * 32
    add  r1, r6
    ldr  r4, =0x04000000
    ldrh r5, [r4]                  ; DISPCNT
    mov  r7, #0
@@pl:
    lsl  r2, r7, #1                ; (every BG, enabled or not: the deck menu prints its fields while the display
    add  r2, #8                    ; is still off, and a field in tiles 0x180+ then shared memory with BG1's map)
    ldrh r2, [r4, r2]
    lsr  r2, r2, #8
    mov  r3, #0x1F
    and  r2, r3
    lsl  r2, r2, #11
    ldr  r3, =0x06000000
    add  r2, r3                    ; its map
    cmp  r2, r1
    bcs  @@pln
    ldr  r3, =0x800
    add  r3, r2
    cmp  r3, r0
    bls  @@pln
    mov  r0, #0x60                 ; overlap: the hiragana pool
    str  r0, [sp, #36]
    mov  r0, #5
    str  r0, [sp, #40]
    b    @@pool
@@pln:
    add  r7, #1
    cmp  r7, #4
    bcc  @@pl
    ldr  r0, =354
    str  r0, [sp, #36]
    mov  r0, #12
    str  r0, [sp, #40]
@@pool:
    ; slot owned by this map address, else the oldest one (round robin); slots overlapping the text engine's
    ; tile range (box config +0x0C..+0x0E, when it draws into this charblock: the duel's dialogue box) are skipped
    ldr  r1, [sp, #4]
    ldr  r2, =SLOT_OWNER
    mov  r0, #0
@@sf:
    lsl  r3, r0, #2
    ldr  r3, [r2, r3]
    cmp  r3, r1
    bne  @@sfn
    bl   slot_clash
    cmp  r3, #0
    beq  @@sgot
    b    @@snew                    ; its slot now clashes: take another one
@@sfn:
    add  r0, #1
    ldr  r3, [sp, #40]
    cmp  r0, r3
    bcc  @@sf
@@snew:
    ldr  r6, [sp, #40]             ; tries
@@snl:
    ldr  r3, =SLOT_NEXT
    ldrb r0, [r3]
    ldr  r1, [sp, #40]
    cmp  r0, r1
    bcc  @@sn0
    mov  r0, #0
@@sn0:
    add  r7, r0, #1
    cmp  r7, r1
    bcc  @@snw
    mov  r7, #0
@@snw:
    strb r7, [r3]
    bl   slot_clash
    cmp  r3, #0
    beq  @@sown
    sub  r6, #1
    bne  @@snl
    b    @@orig                    ; no usable slot
@@sown:
    ldr  r1, [sp, #4]
    ldr  r2, =SLOT_OWNER
    lsl  r3, r0, #2
    str  r1, [r2, r3]
@@sgot:
    mov  r9, r0                    ; slot
    mov  r1, #12
    mul  r0, r1
    ldr  r1, [sp, #36]
    add  r0, r1                    ; first tile = pool + slot * 12 (pool 354: the duel keeps sheet 0x69508 at
                                   ; 256-287 and its two text boxes (box configs 0x0806976C / 0x080697A0) at 288-353)
    str  r0, [sp, #20]
    b    @@draw
@@bgn:
    add  r5, #1
    cmp  r5, #4
    bcc  @@bg
@@orig:                            ; as the original: byte | palette << 12
    ldr  r0, [sp, #0]
    ldr  r1, [sp, #4]
    ldr  r2, [sp, #8]
    lsl  r2, r2, #12
    ldr  r3, =LIST_FIXED
    ldrb r3, [r3]
    cmp  r3, #0
    beq  @@ol
@@ofx:                             ; fixed field: n entries, FF -> blank tile 0
    ldrb r4, [r0]
    cmp  r4, #0xFF
    bne  @@ofx1
    mov  r4, #0
    sub  r0, #1                    ; stay on the FF
@@ofx1:
    orr  r4, r2
    strh r4, [r1]
    add  r0, #1
    add  r1, #2
    sub  r3, #1
    bne  @@ofx
    b    @@ret
@@ol:
    ldrb r3, [r0]
    ldr  r4, [sp, #32]
    cmp  r3, r4
    bne  @@ol1
    b    @@ret
@@ol1:
    orr  r3, r2
    strh r3, [r1]
    add  r0, #1
    add  r1, #2
    b    @@ol

@@draw:
    ; ---- the text drawn: a label's English, else the shadow copy of a card name, else the string itself (r8)
    ldr  r0, [sp, #28]
    cmp  r0, #0
    bne  @@txs
    ldr  r0, [sp, #0]
    bl   shadow_find
@@txs:
    mov  r8, r0
    ; ---- the card detail screen prints its fields every frame: when the slot already shows this text (same hash of
    ; the drawn text, string pointer and cells; tiles unchanged since), only map it - clearing and redrawing tore the
    ; text on screen
    ldr  r1, [sp, #12]
    lsl  r1, r1, #24
    eor  r1, r0
    ldr  r2, [sp, #0]
    eor  r1, r2
    mov  r3, #32
@@hs:
    ldrb r2, [r0]
    lsl  r4, r1, #5
    add  r1, r4
    eor  r1, r2
    cmp  r2, #0xFF
    beq  @@hse
    ldr  r4, [sp, #32]
    cmp  r2, r4
    beq  @@hse
    add  r0, #1
    sub  r3, #1
    bne  @@hs
@@hse:
    mov  r10, r1                   ; text hash
    mov  r0, r9
    lsl  r0, r0, #2
    ldr  r2, =SLOT_SIG
    ldr  r2, [r2, r0]
    cmp  r2, r1
    bne  @@redraw
    bl   @@vsum
    mov  r1, r9
    lsl  r1, r1, #2
    ldr  r2, =SLOT_SUM
    ldr  r2, [r2, r1]
    cmp  r2, r0
    bne  @@redraw
    ldr  r0, [sp, #12]             ; unchanged: map only
    ldr  r1, [sp, #4]
    ldr  r2, [sp, #8]
    lsl  r2, r2, #12
    ldr  r3, [sp, #20]
    orr  r2, r3
@@map2:
    strh r2, [r1]
    add  r1, #2
    add  r2, #1
    sub  r0, #1
    bne  @@map2
    b    @@ret
@@vsum:                            ; r0 = sum of the slot's field tiles (cells * 8 words); uses r1-r3
    ldr  r1, [sp, #12]             ; (called with bl: sp unchanged)
    lsl  r1, r1, #3
    ldr  r2, [sp, #20]
    lsl  r2, r2, #5
    ldr  r3, [sp, #16]
    add  r2, r3
    mov  r0, #0
@@vs:
    ldr  r3, [r2]
    add  r0, r3
    add  r2, #4
    sub  r1, #1
    bne  @@vs
    bx   lr
@@redraw:
    ; ---- clear the field's tiles (background 12), map them
    ldr  r0, [sp, #12]
    lsl  r0, r0, #3                ; words
    ldr  r1, [sp, #20]
    lsl  r1, r1, #5
    ldr  r2, [sp, #16]
    add  r1, r2
    ldr  r2, =0xCCCCCCCC
@@clr:
    str  r2, [r1]
    add  r1, #4
    sub  r0, #1
    bne  @@clr
    ldr  r0, [sp, #12]
    ldr  r1, [sp, #4]
    ldr  r2, [sp, #8]
    lsl  r2, r2, #12
    ldr  r3, [sp, #20]
    orr  r2, r3
@@map:
    strh r2, [r1]
    add  r1, #2
    add  r2, #1
    sub  r0, #1
    bne  @@map
    ; ---- the text (chosen at @@draw)
    mov  r0, r8                    ; text pointer
    mov  r1, #0                    ; end: a fixed-length field's own string stops after max(cells, 12) bytes (the
    sub  r1, #1                    ; 12-byte table fields: a full race name has no terminator, "MachineEater" ran
    ldr  r2, [sp, #0]              ; on into "Fire Bird")
    cmp  r0, r2
    bne  @@txe
    ldr  r2, =LIST_FIXED
    ldrb r2, [r2]
    cmp  r2, #0
    beq  @@txe
    cmp  r2, #12
    bcs  @@txm
    mov  r2, #12
@@txm:
    add  r1, r0, r2
@@txe:
    str  r1, [sp, #36]             ; (the pool fields are not needed any more)
    mov  r0, #0
    str  r0, [sp, #24]             ; x
    ; a text starting with 0x00 (a padded name): skip the padding and centre the rest in the field
    mov  r0, r8
    ldrb r1, [r0]
    cmp  r1, #0
    bne  @@nocen
@@cs:
    ldrb r1, [r0]
    cmp  r1, #0
    bne  @@cs1
    add  r0, #1
    b    @@cs
@@cs1:
    mov  r8, r0
    mov  r2, #0                    ; width of the rest (until FF / terminator / 0x00)
@@cw:
    ldrb r1, [r0]
    cmp  r1, #0xFF
    beq  @@cwe
    cmp  r1, #0
    beq  @@cwe
    ldr  r3, [sp, #32]
    cmp  r1, r3
    beq  @@cwe
    mov  r3, #8
    cmp  r1, #0x80
    bcs  @@cwa
    ldr  r3, =en_widths8
    ldrb r3, [r3, r1]
    cmp  r3, #0
    bne  @@cwa
    mov  r3, #8
@@cwa:
    add  r2, r3
    add  r0, #1
    b    @@cw
@@cwe:
    ldr  r1, [sp, #12]
    lsl  r1, r1, #3
    sub  r1, r1, r2
    bmi  @@nocen
    lsr  r1, r1, #1
    str  r1, [sp, #24]
@@nocen:
@@ch:
    mov  r0, r8
    ldr  r1, [sp, #36]
    cmp  r0, r1
    bcs  @@dend
    ldrb r0, [r0]
    cmp  r0, #0xFF                 ; shadow copies and labels end with FF
    beq  @@dend
    ldr  r1, [sp, #32]
    cmp  r0, r1
    beq  @@dend
    mov  r1, #1
    add  r8, r1
    cmp  r0, #0
    bne  @@ch1
    mov  r6, #4                    ; full-width space (padding): 4 px, nothing drawn
    b    @@adv
@@ch1:
    cmp  r0, #0x20
    bcc  @@jpg
    cmp  r0, #0x80
    bcs  @@jpg
    ldr  r2, =en_widths8
    ldrb r6, [r2, r0]
    cmp  r6, #0
    beq  @@jpg
    ldr  r2, =en_vwf8
    b    @@gl
@@jpg:
    ldr  r2, =0x082DA53C           ; Japanese 8x8 font
    mov  r6, #8
@@gl:
    lsl  r0, r0, #3
    add  r2, r0
    mov  r11, r2                   ; glyph rows
    ; ---- pixels: x + px < cells * 8
    mov  r4, #0                    ; row
@@row:
    mov  r0, r11
    ldrb r3, [r0, r4]
    cmp  r3, #0
    beq  @@nrow
    mov  r5, #0                    ; px
@@px:
    mov  r0, #0x80
    lsr  r0, r5
    tst  r0, r3
    beq  @@npx
    ldr  r0, [sp, #24]
    add  r0, r5                    ; X
    ldr  r1, [sp, #12]
    lsl  r1, r1, #3
    cmp  r0, r1
    bcs  @@npx
    lsr  r1, r0, #3                ; tile in field
    ldr  r2, [sp, #20]
    add  r1, r2
    lsl  r1, r1, #5
    ldr  r2, [sp, #16]
    add  r1, r2
    lsl  r2, r4, #2
    add  r1, r2                    ; row word
    mov  r2, #7
    and  r0, r2
    lsl  r0, r0, #2                ; nibble shift
    ldr  r2, [r1]
    mov  r7, #0x0F
    lsl  r7, r0
    orr  r2, r7                    ; ink 15
    str  r2, [r1]
@@npx:
    add  r5, #1
    cmp  r5, #8
    bcc  @@px
@@nrow:
    add  r4, #1
    cmp  r4, #8
    bcc  @@row
@@adv:
    ldr  r0, [sp, #24]
    add  r0, r6
    str  r0, [sp, #24]
    ldr  r1, [sp, #12]
    lsl  r1, r1, #3
    cmp  r0, r1
    bcc  @@ch
@@dend:                            ; remember the text hash and the tiles' sum for this slot
    bl   @@vsum
    mov  r1, r9
    lsl  r1, r1, #2
    ldr  r2, =SLOT_SUM
    str  r0, [r2, r1]
    ldr  r2, =SLOT_SIG
    mov  r0, r10
    str  r0, [r2, r1]
@@ret:
    add  sp, #44
    pop  {r4-r7}
    mov  r8, r4
    mov  r9, r5
    mov  r10, r6
    mov  r11, r7
    pop  {r4-r7}
    pop  {r0}
    bx   r0
.pool

; slot_clash(r0 = slot; caller's frame [16] = charblock, [36] = pool): r3 = 1 if the slot's tiles
; (pool + 12 * slot .. +11) overlap the text engine's tile range in the same charblock, else 0. Keeps r0-r2.
slot_clash:
    push {r0-r2, r4, lr}
    ldr  r4, =STATE
    ldr  r1, [r4, #0x74]           ; text VRAM base
    ldr  r2, [sp, #20 + 16]        ; caller's charblock ([16] of list_common's frame; 5 words pushed here)
    mov  r3, #0
    cmp  r1, r2
    bne  @@cx
    ldr  r1, [r4, #0x7C]           ; box config
    cmp  r1, #0
    beq  @@cx
    ldrh r2, [r1, #0x0E]           ; last tile
    ldrh r1, [r1, #0x0C]           ; first tile
    mov  r4, #12
    mul  r4, r0
    ldr  r3, [sp, #20 + 36]        ; the caller's pool
    add  r4, r3                    ; slot first tile
    mov  r3, #0
    cmp  r4, r2
    bhi  @@cx                      ; slot starts after the range
    add  r4, #11
    cmp  r4, r1
    bcc  @@cx                      ; slot ends before the range
    mov  r3, #1
@@cx:
    pop  {r0-r2, r4, pc}
.pool

.align 4
list_labels:                       ; ROM label string, English text (FF-terminated)
    .word 0x082D5598, lbl_left, 0x082D5F78, lbl_left       ; のこり
    .word 0x082D4BA4, lbl_left                              ; のこり, third copy (not read on any screen seen)
    .word 0x082D55A4, lbl_none, 0x082D5F84, lbl_none       ; まい (count suffix)
    .word 0x082D55D4, lbl_file                              ; カードファイル
    .word 0x082D55EC, lbl_spell                             ; [FE]じゅもん
    .word 0x082D5FB4, lbl_give                              ; あいてにわたすカード
    .word 0x082D5FCC, lbl_abtn                              ; Aボタンで
    .word 0x082D5FD8, lbl_choose                            ; カードをえらび
    .word 0x082D5FE4, lbl_start                             ; スタートボタンで
    .word 0x082D5FF0, lbl_ok                                ; けってい
    .word 0x082D6064, lbl_swap                              ; いれかえ
    .word 0x082D6090, lbl_select                            ; せんたく
    .word 0
lbl_left:   .ascii "Left"
            .byte 0xFF
lbl_none:   .byte 0xFF
lbl_file:   .ascii "Card File"
            .byte 0xFF
lbl_spell:  .ascii "Spell"
            .byte 0xFF
lbl_give:   .ascii "Cards to give"
            .byte 0xFF
lbl_abtn:   .ascii "A Button:"
            .byte 0xFF
lbl_choose: .ascii "Choose card"
            .byte 0xFF
lbl_start:  .ascii "START:"
            .byte 0xFF
lbl_ok:     .ascii "OK"
            .byte 0xFF
lbl_swap:   .ascii "Swap"
            .byte 0xFF
lbl_select: .ascii "Select"
            .byte 0xFF

.close
