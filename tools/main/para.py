"""para.py : DATA/PARA/PARA.P (12x12 폰트 코드 u16 문자열) 분석
 - cmap(): 코드 -> 글자 (가나 산술 + 기존 SJIS 이름과 대조 학습)
 - strings(d): (entry, offset, codes) 목록
"""
import sys, os, struct, json, collections
sys.path.insert(0, os.path.dirname(__file__))
from gg import get

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
HIRA = [chr(c) for c in range(ord('ぁ'), ord('ん') + 1) if chr(c) not in 'ゎゐゑ']
KATA = [chr(c) for c in range(ord('ァ'), ord('ヴ') + 1) if chr(c) not in 'ヮヰヱ']


def entries(d):
    n = struct.unpack_from('<I', d, 4)[0]
    return [struct.unpack_from('<II', d, 8 + 8 * k) for k in range(n)]


def strings(d, minlen=1):
    S = []
    for k, (o, s) in enumerate(entries(d)):
        H = struct.unpack_from('<%dH' % (s // 2), d, o)
        i = 0
        while i < len(H):
            j = i
            while j < len(H) and 0 < H[j] < 882:
                j += 1
            if j - i >= minlen and j < len(H) and H[j] == 0 and (i == 0 or H[i - 1] == 0 or H[i - 1] >= 882):
                S.append((k, o + 2 * i, tuple(H[i:j])))
            i = j + 1
    return S


def base_map():
    M = {}
    for i, ch in enumerate(HIRA):
        M[168 + i] = ch
    for i, ch in enumerate(KATA):
        M[252 + i] = ch
    return M


def learn(d, refs, M=None, rounds=8):
    M = dict(M or base_map())
    S = strings(d, 2)
    bylen = collections.defaultdict(list)
    for nm in refs:
        bylen[len(nm)].append(nm)
    for _ in range(rounds):
        votes = collections.defaultdict(collections.Counter)
        for k, o, t in S:
            c2 = [nm for nm in bylen[len(t)] if all(M.get(c, ch) == ch for c, ch in zip(t, nm))]
            if len(c2) == 1:
                for c, ch in zip(t, c2[0]):
                    if c not in M:
                        votes[c][ch] += 1
        if not votes:
            break
        for c, v in votes.items():
            M[c] = v.most_common(1)[0][0]
    return M


def z2h(c):
    o = ord(c)
    if 0xff01 <= o <= 0xff5e:
        return chr(o - 0xfee0)
    return {'　': ' ', '－': '-', 'ー': '-'}.get(c, c)


def sym_table():
    """한글 이외에 쓸 수 있는 글자(반각 기준) -> 코드 (페이지A 0..167)"""
    M = cmap()
    t = {}
    for c, ch in M.items():
        if c < 168:
            t.setdefault(z2h(ch), c)
    t[' '] = 0
    return t


def para_ok(ch):
    if '가' <= ch <= '힣':
        try:
            ch.encode('euc-kr'); return True
        except UnicodeEncodeError:
            return False
    return z2h(ch) in sym_table()


def cmap():
    p = os.path.join(ROOT, 'work', 'para_map.json')
    return {int(k): v for k, v in json.load(open(p, encoding='utf8')).items()}


if __name__ == '__main__':
    d = get('DATA/PARA/PARA.P'); M = cmap()
    for k, o, t in strings(d, 2)[:int(sys.argv[1]) if len(sys.argv) > 1 else 50]:
        print(k, hex(o), ''.join(M.get(c, '〓') for c in t))
