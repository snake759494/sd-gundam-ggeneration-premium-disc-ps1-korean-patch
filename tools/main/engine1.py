"""engine1.py : 본편 EXE 패치 — 디렉터리 이름 비교를 해시로 바꾸고, 비운 이름 영역(0x8001d290~)에 한글 글꼴을 상주"""
import struct
from engine import asm,h31,hi_lo,NGLYPH
O=0x8000F800;DIR=0x800102dc
NAMES=0x8001d290;NEND=0x80039fd0
FONT=NAMES
HOOK=FONT+NGLYPH*30+0xF&~0xF
POOL=HOOK+0x100
def bsearch():
    return asm("""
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
L2: lui $t3,0x800c
    lh $t4,-0x7b78($t3)
    move $t5,$zero
    addiu $t4,$t4,-1
    lui $t6,0x8001
    addiu $t6,$t6,0x2dc
L3: slt $t7,$t5,$t4
    beqz $t7,L4
    addu $t8,$t5,$t4
    srl $t8,$t8,1
    sll $t9,$t8,1
    addu $t9,$t9,$t8
    sll $t9,$t9,2
    addu $t9,$t9,$t6
    lw $t9,8($t9)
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
""",0x8005b8b8)
def hook():
    import engine
    old=engine.FONT,engine.HOOK
    engine.FONT,engine.HOOK=FONT,HOOK
    fh,fl=hi_lo(FONT)
    src=f"""
    andi $t0,$a0,0xffff
    addiu $t1,$t0,-0x889f
    sltiu $t1,$t1,0xfd4
    beqz $t1,ORIG
    srl $t1,$t0,8
    andi $t2,$t0,0xff
    addiu $t1,$t1,-0x88
    addiu $t4,$zero,188
    mult $t1,$t4
    mflo $t3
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
    j 0x800815a4
    sw $s1,0x14($sp)
"""
    engine.FONT,engine.HOOK=old
    return asm(src,HOOK)
def patch(exe,entries,font,pool):
    b=bytearray(exe)
    def put(a,d): b[a-O:a-O+len(d)]=d
    keep=exe[0x8001e40c-O:exe.index(b'\0',0x8001e40c-O)]+b'\0'
    assert len(font)==NGLYPH*30
    put(NAMES,bytes(NEND-NAMES));put(FONT,font)
    h=hook();assert len(h)<=0x100;put(HOOK,h)
    a=pool.alloc(keep);hh,hl=hi_lo(a)
    put(0x80047958,asm(f"lui $a0,{hh}; addiu $a0,$a0,{hl}",0x80047958))
    put(0x8008159c,asm(f"j {HOOK:#x}; nop",0x8008159c))
    c=bsearch();assert len(c)<=0xe8,len(c);put(0x8005b8b8,c)
    put(0x8005baec,asm("nop; nop; addiu $a1,$sp,0x10",0x8005baec))
    E=sorted((h31(n),s,c) for n,s,c in entries)
    assert len({e[0] for e in E})==len(E)
    t=b''.join(struct.pack('<3I',s,c,h) for h,s,c in E);put(DIR,t)
    put(POOL,bytes(pool.blob))
    return bytes(b)
