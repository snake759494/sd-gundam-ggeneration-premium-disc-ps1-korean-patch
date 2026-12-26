"""font12.py : 맵 화면 12x12 글꼴(FONT.TI / MAPTIM.P 0번) 한글화 + PARA.P 이름 재인코딩

12x12 글꼴 : 256x256 4bpp TIM, 21x21칸.  비트0-1 = 페이지A(코드 0..440), 비트2-3 = 페이지B(코드 441..881)
            각 2비트: bit0 = 글자, bit1 = 그림자.
코드 0..167 (기호·영숫자)은 그대로 두고 168..881 (가나·한자 자리)에 한글 음절을 배치한다.
"""
import sys, os, json, struct, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from para import cmap, sym_table, z2h, entries
import abil
import fixstr

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
GALMURI = os.path.join(ROOT, 'work', 'galmuri', 'Galmuri11.ttf')
FIRST, LAST = 168, 881
NAMELEN = 14
STRIDE = {0: 72, 1: 48, 2: 64, 3: 44, 4: 40, 5: 28, 7: 28, 9: 28, 11: 40, 12: 40, 13: 40, 14: 40, 15: 40}
TIMPIX = 0x214 + 12  # FONT.TI 픽셀 시작


def glyph12(ch, _f={}):
    if 'f' not in _f:
        _f['f'] = ImageFont.truetype(GALMURI, 12)
    im = Image.new('L', (12, 12), 0)
    ImageDraw.Draw(im).text((0, -1), ch, fill=255, font=_f['f'])
    a = np.array(im) > 127
    a[:, 11] = False; a[11, :] = False  # 그림자 자리
    sh = np.zeros_like(a)
    sh[1:, 1:] = a[:-1, :-1]
    sh &= ~a
    return a.astype(np.uint8) | (sh.astype(np.uint8) << 1)


def patch_font(tim, codes):
    """tim: FONT.TI 바이트, codes: {글자: 코드}. 새 TIM 바이트 반환"""
    t = bytearray(tim)
    px = np.frombuffer(bytes(t[TIMPIX:TIMPIX + 0x8000]), np.uint8).reshape(256, 128)
    idx = np.stack([px & 15, px >> 4], -1).reshape(256, 256).astype(np.uint8)
    for code in range(FIRST, LAST + 1):  # 가나·한자 자리 비우기
        p, c = (0, code) if code < 441 else (1, code - 441)
        r, q = divmod(c, 21)
        idx[r * 12:r * 12 + 12, q * 12:q * 12 + 12] &= np.uint8(0xC if p == 0 else 0x3)
    for ch, code in codes.items():
        p, c = (0, code) if code < 441 else (1, code - 441)
        r, q = divmod(c, 21)
        g = glyph12(ch)
        if code < FIRST:
            idx[r * 12:r * 12 + 12, q * 12:q * 12 + 12] &= np.uint8(0xC if p == 0 else 0x3)
        idx[r * 12:r * 12 + 12, q * 12:q * 12 + 12] |= (g << (2 * p)).astype(np.uint8)
    lo = idx[:, 0::2] & 15
    hi = idx[:, 1::2] & 15
    t[TIMPIX:TIMPIX + 0x8000] = (lo | (hi << 4)).astype(np.uint8).tobytes()
    return bytes(t)


def para_items(d):
    M = cmap()
    E = entries(d)
    out = []
    for k, rs in STRIDE.items():
        o, s = E[k]
        for r in range(s // rs):
            a = o + r * rs
            t = []
            while len(t) < NAMELEN and struct.unpack_from('<H', d, a + 2 * len(t))[0]:
                t.append(struct.unpack_from('<H', d, a + 2 * len(t))[0])
            if t:
                out.append(('PARA_%02d_%05x' % (k, a), a, ''.join(M.get(c, '〓') for c in t)))
    return out


def abil_items(d):
    M = cmap(); o, s = entries(d)[21]; out = []
    for r in range(s // 108):
        for f, n in abil.FIELDS:
            a = o + r * 108 + f
            t = [c for c in struct.unpack_from('<%dH' % n, d, a)]
            if 0 in t: t = t[:t.index(0)]
            if t: out.append((a, n, ''.join(M.get(c, '〓') for c in t)))
    return out


F816W = os.path.join(ROOT, 'work', 'galmuri', 'Galmuri11-Condensed.ttf')


def patch_f816(get, put, codes):
    """8x16 글꼴(F816_0/1, 4bpp). 코드표는 12x12와 같고 한 장에 512자"""
    f = ImageFont.truetype(F816W, 12)
    for pg in (0, 1):
        n = 'D1/FONT/F816_%d.TI' % pg
        t = bytearray(get(n))
        px = np.frombuffer(bytes(t[64:64 + 0x8000]), np.uint8)
        a = np.stack([px & 15, px >> 4], -1).reshape(256, 256).copy()
        def cell(c):
            r, q = divmod(c - 512 * pg, 32)
            return a[r * 16:r * 16 + 16, q * 8:q * 8 + 8]
        for c in range(max(FIRST, 512 * pg), min(LAST + 1, 512 * (pg + 1))):
            cell(c)[:] = 0
        for ch, c in codes.items():
            if c // 512 == pg:
                im = Image.new('L', (8, 16), 0)
                ImageDraw.Draw(im).text((0, 1), ch, fill=255, font=f)
                cell(c)[:] = 0
                cell(c)[np.array(im) > 127] = 15
        t[64:64 + 0x8000] = (a[:, 0::2] | (a[:, 1::2] << 4)).astype(np.uint8).tobytes()
        put(n, bytes(t))


def norm(s):
    return s.replace('［', '（').replace('］', '）')


def para_translations(d, T, src_names, src_names_u):
    """PARA 항목 -> 한국어"""
    known = {}
    U = {x['jp']: x['id'] for x in src_names_u}
    for jp, uid in U.items():
        if uid in T:
            known.setdefault(norm(jp), T[uid])
    pj = {}
    for p in glob.glob(os.path.join(ROOT, 'work', 'tr', 'chunks', 'para_*.json')):
        for it in json.load(open(p, encoding='utf8')):
            if it['id'] in T:
                pj[it['jp']] = T[it['id']]
    res = {}
    for pid, a, jp in para_items(d):
        k = T.get(pid) or pj.get(jp) or known.get(norm(jp))
        res[pid] = (a, jp, k)
    return res


def build(gg, T, src_names, src_names_u, warn):
    d = bytearray(gg.get('DATA/PARA/PARA.P'))
    tr = para_translations(bytes(d), T, src_names, src_names_u)
    sym = sym_table()
    syl = sorted({c for _, _, k in tr.values() if k for c in k if '가' <= c <= '힣'}
                 | {c for k in abil.TR.values() for c in k if '가' <= c <= '힣'} | fixstr.syllables())
    if len(syl) > LAST - FIRST + 1:
        raise SystemExit('12x12 음절 초과 %d' % len(syl))
    codes = {c: FIRST + i for i, c in enumerate(syl)}
    codes[','] = sym['、']  # 일본식 쉼표 자리에 쉼표
    miss = 0
    for pid, (a, jp, k) in tr.items():
        if not k:
            miss += 1
            warn.append(f'{pid}: PARA 번역 없음 {jp}')
            continue
        cs = []
        for ch in k:
            if ch in codes:
                cs.append(codes[ch])
            elif z2h(ch) in sym:
                cs.append(sym[z2h(ch)])
            elif z2h(ch).upper() in sym:
                cs.append(sym[z2h(ch).upper()])
            else:
                warn.append(f'{pid}: 12x12 글자 없음 {ch!r} in {k}')
        if len(cs) > NAMELEN:
            warn.append(f'{pid}: 14자 초과 잘림 {k}')
            cs = cs[:NAMELEN]
        # 원래 이름 칸(최대 14칸) 다시 채우기
        n0 = 0
        while n0 < NAMELEN and struct.unpack_from('<H', d, a + 2 * n0)[0]:
            n0 += 1
        width = NAMELEN if n0 == NAMELEN else max(n0 + 1, len(cs) + 1 if len(cs) < NAMELEN else NAMELEN)
        width = min(width, NAMELEN)
        body = cs + [0] * (width - len(cs))
        struct.pack_into('<%dH' % width, d, a, *body)
    for a, n, jp in abil_items(bytes(d)):
        k = abil.TR.get(jp)
        if k is None:
            warn.append(f'PARA21 {a:x}: 번역 없음 {jp}')
            continue
        k = k.replace('·', '・')
        bad = [c for c in k if c not in codes and z2h(c) not in sym]
        if bad or len(k) > n:
            warn.append(f'PARA21 {a:x}: {bad} {len(k)}/{n} {k}')
        cs = [codes.get(c, sym.get(z2h(c), 0)) for c in k][:n]
        struct.pack_into('<%dH' % n, d, a, *(cs + [0] * (n - len(cs))))
    gg.put('DATA/PARA/PARA.P', bytes(d))
    patch_f816(gg.get, gg.put, codes)
    ft = patch_font(gg.get('D1/FONT/FONT.TI'), codes)
    gg.put('D1/FONT/FONT.TI', ft)
    mp = bytearray(gg.get('D1/MTIMPK/MAPTIM.P'))
    o, s = struct.unpack_from('<II', mp, 8)
    mp[o:o + 0x8220] = ft[:0x8220]
    gg.put('D1/MTIMPK/MAPTIM.P', bytes(mp))
    print('12x12 음절', len(syl), 'PARA 항목', len(tr), '번역없음', miss)
    return codes
