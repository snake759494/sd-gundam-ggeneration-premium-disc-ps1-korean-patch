"""engine.py : EXE 엔진 패치 (해시 디렉터리 + 한글 글꼴 상주 + Krom 훅)
patch_exe(exe_bytes, dir_entries[(name,sector,count)], font_bytes) -> bytes
"""
import struct
from keystone import Ks, KS_ARCH_MIPS, KS_MODE_MIPS32, KS_MODE_LITTLE_ENDIAN
O = 0x8000F800
DIR = 0x80028f28
NAMES = 0x800104d8          # 이름 영역 시작(여기부터 DIR 전까지 자유)
FONT = 0x800104e0
NGLYPH = 2350
HOOK = FONT + NGLYPH * 30 + 0x10 & ~0xF
FREE_END = DIR
ks = Ks(KS_ARCH_MIPS, KS_MODE_MIPS32 + KS_MODE_LITTLE_ENDIAN)

def asm(src, addr):
    enc, _ = ks.asm(".set noreorder\n" + src, addr)
    return bytes(enc)

def h31(s):
    x = 0
    for c in s.encode():
        x = (x * 31 + c) & 0xffffffff
    return x

def hi_lo(v):
    lo = v & 0xffff
    hi = (v >> 16) + (1 if lo & 0x8000 else 0)
    return hi & 0xffff, lo - 0x10000 if lo & 0x8000 else lo

BSEARCH = 0x8006b8d4
BSEARCH_END = 0x8006b9ac

def bsearch_code():
    src = """
    move $t0,$a0
    move $v1,$zero
L1: lbu $t1,0($t0)
    nop
    beqz $t1,L2
    addiu $t0,$t0,1
    sll $t2,$v1,5
    subu $v1,$t2,$v1
    b L1
    addu $v1,$v1,$t1
L2: lui $t3,0x800d
    lh $t4,-0x7480($t3)
    move $t5,$zero
    addiu $t4,$t4,-1
    lui $t6,0x8003
    addiu $t6,$t6,-0x70d8
L3: slt $t7,$t5,$t4
    beqz $t7,L4
    addu $t8,$t5,$t4
    srl $t8,$t8,1
    sll $t9,$t8,3
    addu $t9,$t9,$t6
    lw $t9,4($t9)
    nop
    sltu $t7,$t9,$v1
    beqz $t7,L5
    nop
    b L3
    addiu $t5,$t8,1
L5: b L3
    move $t4,$t8
L4: jr $ra
    move $v0,$t5
"""
    c = asm(src, BSEARCH)
    assert BSEARCH + len(c) <= BSEARCH_END, len(c)
    return c

def krom_hook():
    fh, fl = hi_lo(FONT)
    src = f"""
    andi $t0,$a0,0xffff
    addiu $t1,$t0,-0x889f
    sltiu $t1,$t1,0xfd4
    beqz $t1,ORIG
    srl $t1,$t0,8
    andi $t2,$t0,0xff
    addiu $t1,$t1,-0x88
    sll $t3,$t1,7
    sll $t4,$t1,5
    addu $t3,$t3,$t4
    sll $t4,$t1,4
    addu $t3,$t3,$t4
    sll $t4,$t1,3
    addu $t3,$t3,$t4
    sll $t4,$t1,2
    addu $t3,$t3,$t4
    sltiu $t4,$t2,0x80
    addu $t3,$t3,$t2
    addu $t3,$t3,$t4
    addiu $t3,$t3,-159
    sltiu $t4,$t3,{NGLYPH}
    beqz $t4,ORIG
    sll $t4,$t3,5
    sll $t3,$t3,1
    subu $t4,$t4,$t3
    lui $v0,{fh}
    addiu $v0,$v0,{fl}
    jr $ra
    addu $v0,$v0,$t4
ORIG:
    addiu $sp,$sp,-0x20
    j 0x80090744
    sw $s1,0x14($sp)
"""
    return asm(src, HOOK)

def put(b, addr, data):
    o = addr - O
    b[o:o + len(data)] = data

def patch_exe(exe, entries, font):
    b = bytearray(exe)
    assert len(font) == NGLYPH * 30
    # 이름 영역 비우기
    put(b, NAMES, bytes(DIR - NAMES))
    put(b, FONT, font)
    hk = krom_hook()
    put(b, HOOK, hk)
    put(b, 0x8009073c, asm(f"j {HOOK:#x}; nop", 0x8009073c))
    put(b, BSEARCH, bsearch_code())
    put(b, 0x8006bc50, asm("addiu $a1,$sp,0x10", 0x8006bc50))
    # 디렉터리
    ents = sorted(((h31(n), s, c) for n, s, c in entries))
    assert len(set(e[0] for e in ents)) == len(ents)
    tab = bytearray()
    for h, s, c in ents:
        assert 0 <= s < (1 << 19) and 0 <= c < 2048, (s, c)
        tab += struct.pack('<II', (c << 20) | s, h)
    tab += struct.pack('<II', 0xffffffff, 0)
    assert len(tab) <= 8301 * 8 + 8
    put(b, DIR, bytes(tab))
    return bytes(b), HOOK + len(hk)

def ko_code(i):
    """i번째(0~) 한글 → SJIS 2바이트"""
    k = i + 94
    hi = 0x88 + k // 188
    lo = k % 188 + 0x40
    if lo >= 0x7f:
        lo += 1
    return bytes([hi, lo])
