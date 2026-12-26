"""refstr.py : 코드(lui+addiu/ori/lw...)가 가리키는 SJIS 문자열 찾기"""
import struct, re

def is_jp(b):
    """일본어(2바이트) 글자가 들어 있는 정상 SJIS 문자열인가"""
    if not b:
        return False
    try:
        s = b.decode('cp932')
    except UnicodeDecodeError:
        return False
    if any(ord(c) < 0x20 and c not in '\r\n' for c in s):
        return False
    return any(ord(c) >= 0x3000 for c in s)

def lui_pairs(d, base, lo, hi):
    """[(lui_off, use_off, target)] : lui rX,hi / (addiu|ori|lb..sw) rY,imm(rX)"""
    W = struct.unpack('<%dI' % (len(d) // 4), d[:len(d) // 4 * 4])
    out = []
    last = {}
    for i, w in enumerate(W):
        op = w >> 26; rs = w >> 21 & 31; rt = w >> 16 & 31; im = w & 0xffff
        if op == 15:
            last[rt] = (i, im)
            continue
        if op in (9, 13, 32, 33, 35, 36, 37, 40, 41, 43) and rs in last and i - last[rs][0] < 40:
            li, hv = last[rs]
            s = im if op == 13 else im - 65536 * (im >> 15)
            v = ((hv << 16) + s) & 0xffffffff
            if lo <= v < hi:
                out.append((li * 4, i * 4, v))
        # 레지스터 덮어쓰기 추적(단순)
        if op in (8, 9, 10, 11, 12, 13, 14, 32, 33, 34, 35, 36, 37, 38):
            last.pop(rt, None)
        if op == 0:
            rd = w >> 11 & 31
            last.pop(rd, None)
    return out

def strings_at(d, base, targets):
    """참조 대상 중 SJIS 문자열인 것 {off: bytes}"""
    res = {}
    for t in sorted(set(targets)):
        o = t - base
        if o < 0 or o >= len(d):
            continue
        e = d.find(b'\0', o)
        if e < 0:
            continue
        b = d[o:e]
        if is_jp(b):
            res[o] = b
    return res
