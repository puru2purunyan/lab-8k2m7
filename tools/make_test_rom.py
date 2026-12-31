#!/usr/bin/env python3
"""Tiny hand-written SNES test program (LoROM, backdrop color + joypad).

Emits the 65816 code bytes as a JS array for index.html and also writes
test.sfc next to this script for local checks. The test program shows a
red screen; pressing buttons changes the backdrop color:
  A=white  B=black  Up=green  Down=blue  Left=yellow  Right=magenta
"""
import struct

code = bytearray()
labels = {}
fixups = []  # (position_of_operand, label, kind) kind: 'rel8' or 'abs16'
BASE = 0x8000


def label(name):
    labels[name] = BASE + len(code)


def emit(*bs):
    code.extend(bs)


def branch(op, name):
    emit(op)
    fixups.append((len(code), name, "rel8"))
    emit(0)


def jmp(name):
    emit(0x4C)
    fixups.append((len(code), name, "abs16"))
    emit(0, 0)


def lda_imm(v):
    emit(0xA9, v & 0xFF)


def sta_abs(addr):
    emit(0x8D, addr & 0xFF, addr >> 8)


def lda_abs(addr):
    emit(0xAD, addr & 0xFF, addr >> 8)


def set_color(name, value):
    label(name)
    lda_imm(value & 0xFF)
    emit(0x85, 0x02)  # STA $02
    lda_imm(value >> 8)
    emit(0x85, 0x03)  # STA $03
    jmp("write")


# --- init ---
emit(0x78)              # SEI
emit(0x18)              # CLC
emit(0xFB)              # XCE (native mode)
emit(0xC2, 0x30)        # REP #$30 (16-bit A/X/Y)
emit(0xA9, 0xFF, 0x01)  # LDA #$01FF
emit(0x1B)              # TCS (stack = $01FF)
emit(0xE2, 0x20)        # SEP #$20 (8-bit A)
lda_imm(0x8F)
sta_abs(0x2100)         # INIDISP: force blank
lda_imm(0x00)
sta_abs(0x212C)         # TM: no BG/OBJ layers (backdrop only)
sta_abs(0x4200)         # NMITIMEN: off for now
lda_imm(0x01)
sta_abs(0x4200)         # NMITIMEN: auto joypad read on
lda_imm(0x0F)
sta_abs(0x2100)         # INIDISP: display on, full brightness

# --- main loop ---
label("loop")
label("wait")
lda_abs(0x4212)         # HVBJOY
emit(0x29, 0x01)        # AND #$01 (auto-read busy?)
branch(0xD0, "wait")    # BNE wait
lda_abs(0x4219)         # JOY1H: B Y Select Start Up Down Left Right
emit(0x85, 0x00)        # STA $00
lda_abs(0x4218)         # JOY1L: A X L R 0 0 0 0
emit(0x85, 0x01)        # STA $01

# A -> white
emit(0xA5, 0x01)        # LDA $01
emit(0x29, 0x80)        # AND #$80
branch(0xD0, "col_white")
# B -> black
emit(0xA5, 0x00)
emit(0x29, 0x80)
branch(0xD0, "col_black")
# Up -> green
emit(0xA5, 0x00)
emit(0x29, 0x08)
branch(0xD0, "col_green")
# Down -> blue
emit(0xA5, 0x00)
emit(0x29, 0x04)
branch(0xD0, "col_blue")
# Left -> yellow
emit(0xA5, 0x00)
emit(0x29, 0x02)
branch(0xD0, "col_yellow")
# Right -> magenta
emit(0xA5, 0x00)
emit(0x29, 0x01)
branch(0xD0, "col_magenta")
jmp("col_red")

set_color("col_red", 0x001F)
set_color("col_white", 0x7FFF)
set_color("col_black", 0x0000)
set_color("col_green", 0x03E0)
set_color("col_blue", 0x7C00)
set_color("col_yellow", 0x03FF)
set_color("col_magenta", 0x7C1F)

label("write")
lda_imm(0x00)
sta_abs(0x2121)         # CGADD = 0 (backdrop color)
emit(0xA5, 0x02)        # LDA $02
sta_abs(0x2122)         # CGDATA low
emit(0xA5, 0x03)        # LDA $03
sta_abs(0x2122)         # CGDATA high
jmp("loop")

label("rti")
emit(0x40)              # RTI

for pos, name, kind in fixups:
    target = labels[name]
    if kind == "rel8":
        rel = target - (BASE + pos + 1)
        assert -128 <= rel <= 127, (name, rel)
        code[pos] = rel & 0xFF
    else:
        code[pos] = target & 0xFF
        code[pos + 1] = target >> 8

print("code bytes:", len(code))
print("labels:", {k: hex(v) for k, v in labels.items()})
print("JS array:")
print("[" + ",".join(f"0x{b:02x}" for b in code) + "]")

# --- build a 32KB LoROM image for local checks ---
rom = bytearray(32768)
rom[0:len(code)] = code
title = b"PURUNYAN TEST".ljust(21, b" ")
rom[0x7FC0:0x7FC0 + 21] = title
rom[0x7FD5] = 0x20  # LoROM
rom[0x7FD6] = 0x00  # ROM only
rom[0x7FD7] = 0x05  # 32KB
rom[0x7FD8] = 0x00  # no SRAM
rom[0x7FD9] = 0x00  # Japan (NTSC)
rom[0x7FDA] = 0x00  # developer
rom[0x7FDB] = 0x00  # version
# native vectors 7FE0.., emulation vectors 7FF0..
for off in (0x7FE4, 0x7FE6, 0x7FE8, 0x7FEA, 0x7FEE,
            0x7FF4, 0x7FF6, 0x7FF8, 0x7FFA, 0x7FFE):
    struct.pack_into("<H", rom, off, labels["rti"])
struct.pack_into("<H", rom, 0x7FFC, BASE)  # emulation RESET
s0 = sum(rom)
checksum = (s0 + 510) & 0xFFFF
struct.pack_into("<H", rom, 0x7FDC, checksum ^ 0xFFFF)
struct.pack_into("<H", rom, 0x7FDE, checksum)
assert sum(rom) & 0xFFFF == checksum
with open(__file__.rsplit("/", 1)[0] + "/test.sfc", "wb") as f:
    f.write(rom)
print("wrote test.sfc, checksum", hex(checksum))
