"""insref.py : 코드 참조형 문자열 재삽입 (제자리 / 다른 곳 배치 + 참조 수정)
insert(data, base, newstr{off:bytes}, place) -> bytes
 place(nbytes) -> 새 주소 (data 끝에 붙이거나 외부 풀)
"""
import struct
from refstr import lui_pairs

def _hi(v):
    return ((v + 0x8000) >> 16) & 0xffff

class Pool:
    """고정 RAM 영역 할당기 (EXE 빈 영역 등)"""
    def __init__(self, start, end):
        self.start = self.cur = start
        self.end = end
        self.blob = bytearray()
    def alloc(self, b):
        a = self.cur
        need = len(b)
        if a + need > self.end:
            raise MemoryError('pool full')
        self.blob += b
        self.cur += need
        if self.cur & 1:
            self.blob += b'\0'; self.cur += 1
        return a

def insert(data, base, newstr, place, extra_targets=()):
    d = bytearray(data)
    n = len(d)
    P = lui_pairs(bytes(d), base, base, base + n)
    W = struct.unpack('<%dI' % (n // 4), bytes(d[:n // 4 * 4]))
    dwords = [(i * 4, w) for i, w in enumerate(W) if base <= w < base + n]
    targets = sorted(set([v - base for _, _, v in P] + [w - base for _, w in dwords] + list(extra_targets)))
    import bisect
    moved = {}
    for o, nb in sorted(newstr.items()):
        e = d.index(b'\0', o)
        # 슬롯 끝: 다음 참조 대상 또는 뒤따르는 0 바이트 끝
        k = bisect.bisect_right(targets, o)
        nxt = targets[k] if k < len(targets) else n
        z = e
        while z < n and d[z] == 0 and z < nxt:
            z += 1
        slot = min(z, nxt) - o
        if len(nb) + 1 <= slot:
            d[o:o + slot] = nb + bytes(slot - len(nb))
        else:
            moved[o] = None
            d[o:e] = bytes(e - o)  # 원래 자리 비움
            moved[o] = place(nb + b'\0')
    # 참조 수정
    if moved:
        # 데이터 워드
        for off, w in dwords:
            t = w - base
            if t in moved:
                struct.pack_into('<I', d, off, moved[t])
        # lui 쌍: lui별로 묶기
        groups = {}
        for lo, uo, v in P:
            groups.setdefault(lo, []).append((uo, v))
        for lo, uses in groups.items():
            news = [(uo, moved.get(v - base, v)) for uo, v in uses]
            if all(v == nv for (uo, v), (_, nv) in zip(uses, news)):
                continue
            his = set(_hi(nv) for _, nv in news)
            luiw = struct.unpack_from('<I', d, lo)[0]
            if len(his) == 1:
                H = his.pop()
            else:
                H = luiw & 0xffff
            for uo, nv in news:
                lo16 = nv - (H << 16)
                if not -0x8000 <= lo16 < 0x8000:
                    raise ValueError('lui 공유 충돌 %x -> %x' % (base + uo, nv))
                w = struct.unpack_from('<I', d, uo)[0]
                if w >> 26 == 13:  # ori: 부호 없음
                    if lo16 < 0:
                        raise ValueError('ori 음수 %x' % (base + uo))
                struct.pack_into('<I', d, uo, (w & 0xffff0000) | (lo16 & 0xffff))
            struct.pack_into('<I', d, lo, (luiw & 0xffff0000) | H)
    return bytes(d), moved
