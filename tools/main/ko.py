"""ko.py : 한국어 문자열 → 게임 SJIS 바이트 (한글은 0x889F~ 코드)"""
import re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from kofont import ks2350
from engine import ko_code

KS = ks2350()
KMAP = {c: ko_code(i) for i, c in enumerate(KS)}
# ASCII/한국어 문장부호 → 전각 SJIS
PUNCT = {
    ' ': '　', '.': '．', ',': '，', '!': '！', '?': '？', '~': '～', '-': '－', ':': '：', ';': '；',
    '(': '（', ')': '）', '[': '［', ']': '］', '/': '／', '%': '％', '&': '＆', '+': '＋', '=': '＝',
    '<': '＜', '>': '＞', '*': '＊', '#': '＃', '@': '＠', "'": '’', '"': '”', '·': '・',
    '“': '「', '”': '」', '‘': '『', '’': '』', '…': '…', '♪': '♪', '★': '★', '☆': '☆',
    '○': '○', '●': '●', '◎': '◎', '×': '×', '▲': '▲', '△': '△', '■': '■', '□': '□', '◆': '◆',
    '→': '→', '←': '←', '↑': '↑', '↓': '↓', '「': '「', '」': '」', '『': '『', '』': '』',
    '、': '，', '。': '．', '～': '～', '！': '！', '？': '？', '　': '　', '・': '・', '＝': '＝',
}
CODE = re.compile(r'\$[A-Za-z]+\([^)]*\)|\$[a-z]|\r\n|\n|%[0-9]*[sdx]|[#＃][A-Za-z0-9Ａ-Ｚ０-９_]+')

class EncErr(Exception):
    pass

def enc_char(c):
    if c in KMAP:
        return KMAP[c]
    if c in PUNCT:
        return PUNCT[c].encode('cp932')
    if '0' <= c <= '9' or 'A' <= c <= 'Z' or 'a' <= c <= 'z':
        return chr(ord(c) + 0xFEE0).encode('cp932')
    try:
        b = c.encode('cp932')
    except UnicodeEncodeError:
        raise EncErr('인코딩 불가 글자: %r' % c)
    if len(b) == 2 and 0x889F <= int.from_bytes(b, 'big') <= 0x9872:
        raise EncErr('한자 사용 불가: %r' % c)
    if len(b) == 1:
        raise EncErr('반각 글자: %r' % c)
    if 0x829F <= int.from_bytes(b, 'big') <= 0x8396:
        raise EncErr('가나 사용 불가: %r' % c)
    return b

def encode(s, keep_ascii_codes=True):
    out = bytearray()
    pos = 0
    for m in CODE.finditer(s):
        for c in s[pos:m.start()]:
            out += enc_char(c)
        out += m.group().encode('ascii') if m.group().isascii() else m.group().encode('cp932')
        pos = m.end()
    for c in s[pos:]:
        out += enc_char(c)
    return bytes(out)

def visible_len(line):
    return len(CODE.sub('', line))

def decode(b):
    """게임 바이트 → 한국어(확인용)"""
    inv = {v: k for k, v in KMAP.items()}
    out = []; i = 0
    while i < len(b):
        c = b[i]
        if c >= 0x81 and i + 1 < len(b):
            k = b[i:i + 2]
            out.append(inv.get(k) or k.decode('cp932', 'replace')); i += 2
        else:
            out.append(chr(c)); i += 1
    return ''.join(out)
