"""images.py : 이미지(TIM)로 그려진 일본어를 한글로 다시 그리기"""
import sys, os, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import tim

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
import glob
NEO = {p.rsplit('-', 1)[1][:-4]: p for p in glob.glob(os.path.join(ROOT, 'NanumSquareNeo-*.ttf'))}
GAL = os.path.join(ROOT, 'work', 'galmuri', 'Galmuri11.ttf')
GALB = os.path.join(ROOT, 'work', 'galmuri', 'Galmuri11-Bold.ttf')
_fc = {}


def font(p, s):
    p = NEO.get(p, p)
    return _fc.setdefault((p, s), ImageFont.truetype(p, s))


def load(d, t):
    im = t['img']
    px = np.frombuffer(bytes(d), np.uint8, im['w'] * im['h'] * 2, im['off'])
    return np.stack([px & 15, px >> 4], -1).reshape(im['h'], -1).copy()


def store(d, t, a):
    im = t['img']
    d[im['off']:im['off'] + im['w'] * im['h'] * 2] = (a[:, 0::2] | (a[:, 1::2] << 4)).astype(np.uint8).tobytes()


def mask(text, f, w, h, align='c', dy=0, sx=1.0):
    """w x h 영역 중앙(또는 좌/우)에 그린 글자의 농도(0..255)"""
    b = f.getbbox(text)
    ref = f.getbbox('한')  # 세로 기준을 통일
    tw, th = b[2] - b[0], ref[3] - ref[1]
    im = Image.new('L', (tw + 2, h), 0)
    ImageDraw.Draw(im).text((1 - b[0], (h - th) // 2 - ref[1] + dy), text, fill=255, font=f)
    lim = w
    if im.width > lim:
        im = im.resize((lim, h), Image.LANCZOS)
    x = {'c': (w - im.width) // 2, 'l': 0, 'r': w - im.width}[align]
    out = Image.new('L', (w, h), 0)
    out.paste(im, (x, 0))
    return np.array(out)


def grow(m, diag=True):
    g = m.copy()
    p = np.pad(m, 1)
    H, W = m.shape
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if diag or dx * dy == 0:
                g |= p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
    return g


def outlined(a, x, y, w, h, text, f, fill, out, bg=0, th=110, align='c', clear=True, sx=None, dy=0):
    """이진 글자 + 1픽셀 외곽선. fill: 정수 또는 행별 목록"""
    m = mask(text, f, w - 2, h - 2, align, dy) > th
    m = np.pad(m, 1)
    r = a[y:y + h, x:x + w]
    if clear:
        r[:] = bg
    r[grow(m) & ~m] = out
    for j in range(h):
        v = fill if isinstance(fill, int) else fill[min(j, len(fill) - 1)]
        r[j][m[j]] = v


def ramp(a, x, y, w, h, text, f, top=15, bg=0, align='c', dy=0):
    m = mask(text, f, w, h, align, dy).astype(int)
    a[y:y + h, x:x + w] = np.where(m < 24, bg, np.clip((m * top + 127) // 255, 1, top))


def cells(a, x, y, w, h, text, f, fn, **k):
    for i, ch in enumerate(text):
        if ch != ' ':
            fn(a, x + i * w, y, w, h, ch, f, **k)


TITLES = {
 1: ('발단', '풀려난 메기드의 불'), 2: ('건담 대지에 서다', 'V작전 발동'), 3: ('가르마 출격하다', '지온의 위협'),
 4: ('푸른 거성', '격투는 증오 깊이'), 5: ('둘만의 전쟁', '만남'), 6: ('머리 위의 악마', '재회'),
 7: ('최전선', '군무와 이상'), 8: ('떨리는 산', '결의'), 9: ('자브로에 지다', '애전사'),
 10: ('실패작 파괴 지령', '오거스타 강습'), 11: ('전율의 블루', '월하의 출격'), 12: ('푸름을 잇는 자', '지온 소탕 작전'),
 13: ('심판받은 자', 'EXAM 탈환 작전'), 14: ('솔로몬 공략전', '성일호 작전'), 15: ('포켓 속의 전쟁', '루비콘 계획'),
 16: ('빛나는 우주', '라라아의 포옹'), 17: ('우주요새 아 바오아 쿠', '탈출'), 18: ('건담 강탈', '지온의 잔광'),
 19: ('열사의 공방전', '끝없는 추격'), 20: ('책략의 우주', '푸르게 빛나는 불꽃으로'), 21: ('솔로몬의 악몽', '우주의 고동'),
 22: ('질주하는 폭풍', '저지 한계점'), 23: ('검은 건담', '여행의 시작'), 24: ('자브로의 바람', '레코아의 유폐'),
 25: ('하얀 어둠을 뚫고', '카츠의 출격'), 26: ('홍콩 시티', '신데렐라 포우'), 27: ('시로코의 눈', '액시즈에서 온 사자'),
 28: ('영원한 포우', '다카르의 날'), 29: ('우주를 가르다', '생명은 흩어지고'), 30: ('페즌의 반란', '교도단의 남자들'),
 31: ('에어즈 공방', '월면의 꿈'), 32: ('어스 라이트', '네오 지온의 그림자'), 33: ('샹그릴라의 소년', '엔드라의 기사'),
 34: ('사라진 리나', '하만의 검은 그림자'), 35: ('불타는 지구', '다카르의 눈물'), 36: ('더블린의 오후', '떨어진 하늘'),
 37: ('전사 다시', '지온의 혈통'), 38: ('하늘에 불을 뿜는 것', '지구 한랭화 작전'), 39: ('꺼림칙한 기억과 함께', '두 사람의 율동'),
 40: ('이상과 건국', '프런티어 Ⅳ 습격'), 41: ('철가면', '라플레시아 프로젝트'), 42: ('하얀 모빌슈트', '포인트 카사렐리아'),
 43: ('지브롤터 공방', '슈라크대의 방벽'), 44: ('전략위성을 쳐라', '샤크티를 찾아라'), 45: ('적함과 적지로', '우주를 달리는 섬광'),
 46: ('모트라드 발진', '어머니의 건담'), 47: ('거대 롤러 작전', '어머니여 대지로 돌아가라'), 48: ('북해를 불꽃으로 물들이고', '하얀 날개의 노래'),
 49: ('선혈은 빛의 소용돌이에', '아버지가 만든 전장'), 50: ('천사들의 승천', '지는 목숨 피는 목숨'), 51: ('전사의 유대!', '데빌 포위망을 돌파하라'),
 52: ('유혈로 향한 시나리오', ''), 53: ('작전은 일각을 다툰다', '')}


def size_for(fp, H, ref='한'):
    """'한'의 잉크 높이가 H 이하인 가장 큰 크기"""
    s = 6
    while True:
        b = font(fp, s + 1).getbbox(ref)
        if b[3] - b[1] > H:
            return s
        s += 1


def fitmask(text, fp, w, h, H=None, align='c', spread=0.16, size=None):
    """원본 잉크 상자(w x h)에 맞춘 글자 농도. 높이를 맞추고 자간을 벌려 폭도 맞춘다."""
    H = H or h
    for s in ([size] if size else range(size_for(fp, H), 5, -1)):
        f = font(fp, s)
        adv = [f.getlength(c) for c in text]
        b0, b1 = f.getbbox(text[0]), f.getbbox(text[-1])
        ink = sum(adv[:-1]) + b1[2] - b0[0]
        if ink <= w * 1.04 or s == 6:
            break
    gap = max(0, min((w - ink) / max(1, len(text) - 1), s * spread))
    ink += gap * (len(text) - 1)
    x = {'c': (w - ink) / 2, 'l': 0, 'r': w - ink}[align] - b0[0]
    r = f.getbbox('한')
    y = (h - (r[3] - r[1]) + 1) // 2 - r[1]
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    for c, v in zip(text, adv):
        d.text((int(round(x)), y), c, fill=255, font=f)
        x += v + gap
    return np.array(im).astype(int)


def inkbox(r, bg=0):
    ys = np.where((r != bg).any(1))[0]; xs = np.where((r != bg).any(0))[0]
    return xs[0], ys[0], xs[-1] + 1, ys[-1] + 1


def ofit(a, x, y, w, h, text, fp, fill, out, bg=0, th=112, align='c', box=None, H=None, spread=0.16, size=None):
    """칸 안의 원본 글자 상자를 재서 그 자리에 같은 높이로 외곽선 글자를 그린다"""
    r = a[y:y + h, x:x + w]
    x0, y0, x1, y1 = box or inkbox(r, bg)
    r[:] = bg
    m = np.zeros((h, w), bool)
    iw, ih = x1 - x0 - 2, y1 - y0 - 2
    m[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = fitmask(text, fp, iw, ih, H, align, spread, size) > th
    r[grow(m) & ~m] = out
    for j in range(h):
        v = fill if isinstance(fill, int) else fill[min(j, len(fill) - 1)]
        r[j][m[j]] = v


def do_cursor(a):
    g = [14, 14, 14, 14, 13, 13, 12, 12, 11, 11, 10, 10, 9, 9, 9, 9]
    ofit(a, 96, 143, 30, 16, '혼란', GALB, g, 15, size=12, spread=.08)
    ofit(a, 127, 143, 47, 16, '초강세', GALB, g, 15, size=12, spread=.08)
    ofit(a, 176, 143, 28, 16, '폭주', 'dEb', [2, 2, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 6, 6], 1, size=12, spread=.08)
    # 改: 옆의 2·3·ACE처럼 기울인 큰 글자
    r = a[61:89, 222:256]
    r[:] = 0
    f = font('eHv', size_for('eHv', 23))
    b = f.getbbox('개')
    im = Image.new('L', (34, 28), 0)
    ImageDraw.Draw(im).text((3 - b[0], 2 - b[1]), '개', fill=255, font=f)
    im = im.transform((34, 28), Image.AFFINE, (1, .22, -2.8, 0, 1, 0), Image.BICUBIC)
    m = np.array(im) > 120
    r[grow(m) & ~m] = 1
    grad = [2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 8, 8, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 2, 2, 2]
    for j in range(28):
        r[j][m[j]] = grad[j]
    for y, row in [(160, [(0, 32, '반격'), (32, 32, '방어'), (64, 32, '회피')]),
                   (176, [(0, 32, '이동'), (32, 32, '공격'), (64, 32, '출격'), (96, 32, '상승'), (128, 32, '하강'), (160, 32, '부상'), (192, 32, '잠수')]),
                   (192, [(0, 32, '접속'), (32, 32, '폭발'), (64, 32, '후면'), (96, 32, '전면'), (128, 32, '더미'), (160, 32, '확정'), (192, 40, '발사')]),
                   (208, [(0, 32, '분리'), (32, 32, '수리'), (64, 32, '변형'), (96, 32, '회수'), (128, 32, '살포'), (160, 40, '교란막'), (200, 32, '돌입')]),
                   (224, [(0, 32, '발사'), (32, 32, '보급'), (64, 32, '강하'), (96, 32, '출항'), (128, 32, '입항'), (160, 40, '리프트'), (200, 32, '탑승')]),
                   (240, [(0, 32, '귀함'), (32, 32, '격납'), (64, 32, '명령'), (96, 32, '부유'), (128, 32, '착지'), (160, 32, '버그'), (192, 32, '이탈')])]:
        for x, w, t in row:
            ofit(a, x, y, w, 16, t, *((GALB, 5, 1, 0, 112, 'c', (0, 0, w, 16), None, .16, 12) if t == '교란막' else ('bRg', 5, 1, 0, 104, 'c', (0, 0, w, 16), None, .12, 15)))


def rcells(a, x, y, n, text, fp, H):
    """n x n 칸마다 한 글자. 어두운 테두리는 원본처럼 농도 단계로"""
    f = font(fp, size_for(fp, H)); ref = f.getbbox('한')
    for i, ch in enumerate(text):
        if ch == ' ':
            continue
        im = Image.new('L', (n, n), 0); b = f.getbbox(ch)
        ImageDraw.Draw(im).text(((n - b[2] + b[0]) // 2 - b[0], (n - ref[3] + ref[1]) // 2 - ref[1]), ch, fill=255, font=f)
        m = np.array(im).astype(int)
        r = a[y:y + n, x + i * n:x + i * n + n]
        hard = m > 90
        v = np.where(m < 24, 0, np.clip((m * 15 + 127) // 255, 1, 15))
        r[:] = np.where((v == 0) & grow(hard), 1, v)


def do_font_a(a):
    rcells(a, 0, 0, 40, '점령본거지', 'dEb', 36)
    rcells(a, 0, 40, 40, '전멸', 'dEb', 36)
    rcells(a, 0, 80, 24, '상승하강부잠수발사승', 'dEb', 21)
    rcells(a, 0, 104, 24, '구조포획돌입출항귀함', 'dEb', 21)
    rcells(a, 0, 128, 24, '격납설치충낙', 'dEb', 21)
    rcells(a, 168, 128, 24, '회복중', 'dEb', 21)


def do_font_b(a):
    rcells(a, 0, 0, 40, '임무달성', 'dEb', 36)
    rcells(a, 0, 40, 40, '종전협정', 'dEb', 36)


def do_battle(a):
    r = a[96:112, 0:232]
    vals = np.bincount(r.ravel(), minlength=16)
    out = int(a[96:112, 64:96].ravel()[np.argmax(a[96:112, 64:96].ravel() != 0)])
    inner = [int(v) for v in np.argsort(-vals) if v not in (0, out) and vals[v] > 100]
    fill = inner[0] if inner else 1
    a[96:113, 0:233] = 0
    for x, w, t in [(0, 32, '공격'), (32, 32, '방어'), (64, 32, '회피'), (96, 32, '반격'), (128, 64, '원호사격'), (192, 40, '교란막')]:
        ofit(a, x, 96, w, 16, t, *((GALB, fill, out, 0, 112, 'c', (0, 0, w, 16), None, .16, 12) if t == '교란막' else ('bRg', fill, out, 0, 104, 'c', (0, 0, w, 16), None, .12, 15)))


def do_ranking(a):
    f = font(GAL, 12)
    for k, t in enumerate(['생존', '본거지함락', '전멸', '종전협정']):
        r = a[40 + 12 * k:52 + 12 * k, 0:61]
        x1 = int(np.where((r == 1).any(0))[0][-1]) + 1
        r[:] = 0
        m = mask(t, f, 60, 12, 'r') > 127
        xs = np.where(m.any(0))[0]
        m = np.roll(m, x1 - 1 - int(xs[-1]), 1) if xs[-1] < x1 - 1 else m
        r = r[:, :60]
        s = np.zeros_like(m); s[1:, :] = m[:-1, :]
        r[s & ~m] = 2
        r[m] = 1


def do_stgclr(a):
    for y, t in [(112, '적군 전멸'), (128, '적 본거지 점령'), (144, '임무 달성')]:
        ofit(a, 0, y, 96, 16, t, 'dEb', 5, 1, align='l', H=14, spread=0.2)


def do_susub(a, clut):
    for k, (t, idx, iw) in enumerate([('발진 불가', 2, 56), ('발진 중', 2, 42), ('발진 등록', 4, 56), ('대기 중', 6, 42)]):
        c = clut[10 + k]
        lum = np.array([(int(v) & 31) + (int(v) >> 5 & 31) + (int(v) >> 10 & 31) for v in c], float)
        y = 35 + 24 * k
        for j in range(16):
            row = a[y + j, 167:240]
            b = int(np.bincount(row[:4]).argmax())
            row[:] = b
        m = np.zeros((16, 73))
        m[1:15, (73 - iw) // 2:(73 - iw) // 2 + iw] = fitmask(t, 'dEb', iw, 14) / 255.0
        for j in range(16):
            for i in range(73):
                if m[j, i] > 0.2:
                    b = a[y + j, 167 + i]
                    want = lum[b] + (lum[idx] - lum[b]) * m[j, i]
                    a[y + j, 167 + i] = int(np.argmin(np.abs(lum[1:14] - want))) + 1


def do_bwn(a):
    boxes = []
    for y in (90, 106, 122):
        x0, y0, x1, y1 = inkbox(a[y - 3:y + 13, 26:112]); boxes.append((x1 + 26, y1 + y - 3))
    a[87:138, 26:112] = 0
    for (x1, y1), t in zip(boxes, ['빔 코팅', '빔 교란막', '플라네이트-D']):
        m = fitmask(t, 'dEb', 78, 12, align='r', spread=0.1)
        r = a[y1 - 12:y1, x1 - 78:x1]
        r[:] = np.where(m < 60, 0, np.clip(10 + (m - 60) * 5 // 150, 10, 15))


def do_prof(a):
    for k, row in enumerate(['아이우에오카키쿠케코사시스세소', '타치츠테토나니누네노하히후헤호', '마미무메모야유요라리루레로와']):
        for i, ch in enumerate(row):
            ofit(a, i * 16, k * 16, 16, 16, ch, 'cBd', 5, 1, box=(0, 0, 16, 16), H=13)


def title(a, n):
    """원본 제목의 줄 위치(위 20줄·아래 15줄)와 가로 중심을 재서 같은 크기로"""
    t, s = TITLES[n]
    ys = np.where((a > 0).any(1))[0]
    cut = [i for i in range(1, len(ys)) if ys[i] - ys[i - 1] > 3 or (ys[i] != ys[i - 1] + 1 and ys[i] > 23)]
    rows = [(ys[0], ys[-1])] if not cut else [(ys[0], ys[cut[0] - 1]), (ys[cut[0]], ys[-1])]
    info = []
    for y0, y1 in rows:
        xs = np.where((a[y0:y1 + 1] > 0).any(0))[0]
        info.append(((y0 + y1 + 1) / 2, (xs[0] + xs[-1] + 1) / 2))
    a[:] = 0
    def put(cy, cx, text, fp, H, lo, hi):
        f = font(fp, size_for(fp, H)); b = f.getbbox(text)
        w = min(250, b[2] - b[0] + 2); h = H + 3
        m = fitmask(text, fp, w, h, H, spread=0)
        x = int(round(min(max(1, cx - w / 2), 255 - w))); y = int(round(min(max(0, cy - h / 2), 48 - h)))
        hard = np.pad(m > 90, 1); m = np.pad(m, 1)
        g = grow(hard)
        full = np.zeros((50, 258), int); fo = np.zeros((50, 258), bool)
        full[y:y + h + 2, x:x + w + 2] = m; fo[y:y + h + 2, x:x + w + 2] = g
        full = full[1:49, 1:257]; fo = fo[1:49, 1:257]
        v = np.clip(lo + (full - 24) * (hi - lo + 1) // 232, lo, hi)
        a[fo & (a == 0)] = 1
        a[full > 24] = v[full > 24]
    put(*info[0], t, 'cBd', 18, 2, 9)
    if s:
        put(*(info[1] if len(info) > 1 else (35, 128)), s, 'bRg', 13, 10, 15)


# ---- 그림 속 붓글씨(8비트)와 로고 ----
BRUSH = os.path.join(ROOT, 'SeoulHangangEB.ttf')
GAL7 = os.path.join(ROOT, 'work', 'galmuri', 'Galmuri7.ttf')


def pal_rgb(d, t, p=0):
    n = 16 if t['bpp'] == 4 else 256
    c = np.frombuffer(bytes(d), '<u2', n, t['clut']['off'] + p * n * 2).astype(int)
    rgb = np.stack([c & 31, c >> 5 & 31, c >> 10 & 31], -1) * 255 / 31
    rgb[c == 0] = (-999, -999, -999)          # 투명색은 고르지 않는다
    return rgb


def near(rgb, pal, black0=None):
    """RGB 그림을 팔레트 번호로"""
    out = np.empty(rgb.shape[:2], np.uint8)
    for j in range(rgb.shape[0]):
        for k in range(0, rgb.shape[1], 2048):
            e = ((rgb[j, k:k + 2048][:, None, :] - pal[None]) ** 2 @ np.array([.3, .59, .11]))
            out[j, k:k + 2048] = e.argmin(1)
    return out


def edit8(gg, name, nth, fn):
    """8비트 TIM을 RGB로 고친 뒤 바뀐 픽셀만 원래 팔레트로 되돌려 쓴다"""
    d = bytearray(gg.get(name)); o, t = tim.find(bytes(d))[nth]; im = t['img']
    idx = np.frombuffer(bytes(d), np.uint8, im['w'] * im['h'] * 2, im['off']).reshape(im['h'], -1).copy()
    pal = pal_rgb(d, t); rgb = np.where(pal < 0, 0, pal)[idx]
    new, ch = fn(rgb.copy())
    idx[ch] = near(new[ch][None], pal)[0]
    d[im['off']:im['off'] + idx.size] = idx.tobytes()
    gg.put(name, bytes(d))


def brush(ch, w, h, stretch=1.0):
    """붓글씨 한 글자를 w x h 잉크 상자에 꽉 채운 농도(0..1)"""
    f = font(BRUSH, 160); b = f.getbbox(ch)
    im = Image.new('L', (b[2] - b[0] + 4, b[3] - b[1] + 4), 0)
    ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), ch, fill=255, font=f, stroke_width=int(stretch), stroke_fill=255)
    W, H = im.size
    sh = .10                                      # 원본 글씨처럼 살짝 기울임
    im = im.transform((int(W + H * sh), H), Image.AFFINE, (1, sh, -H * sh, 0, 1, 0), Image.BICUBIC)
    return np.array(im.resize((max(1, w), max(1, h)), Image.LANCZOS)) / 255.0


def paint(rgb, m, x, y, col=(255, 255, 255)):
    h, w = m.shape
    H, W = rgb.shape[:2]
    y0, x0 = max(0, y), max(0, x); y1, x1 = min(H, y + h), min(W, x + w)
    k = m[y0 - y:y1 - y, x0 - x:x1 - x, None]
    rgb[y0:y1, x0:x1] = rgb[y0:y1, x0:x1] * (1 - k) + np.array(col) * k


def erase(rgb, box, white=150, spread=2, clean=None, sat=60):
    """상자 안의 흰 글자를 지우고 주변(또는 깨끗한 프레임)으로 메운다. 지운 자리 마스크 반환"""
    import cv2
    x0, y0, x1, y1 = box
    r = rgb[y0:y1, x0:x1]
    w = (r.min(-1) > white) & (r.max(-1) - r.min(-1) < sat)
    w = cv2.dilate(w.astype(np.uint8), np.ones((2 * spread + 1,) * 2, np.uint8)) > 0
    if clean is None:
        pad = 0
        r[:] = cv2.inpaint(np.clip(r, 0, 255).astype(np.uint8), w.astype(np.uint8), 3, cv2.INPAINT_TELEA)
    else:
        r[w] = clean[w]
    m = np.zeros(rgb.shape[:2], bool); m[y0:y1, x0:x1] = w
    return m


def do_kocho(rgb):
    """真流星胡蝶剣 → 진유성호접검 (검은 바탕 세로글)"""
    o = rgb.copy(); W = 55
    col = rgb[:, :W]; on = col.max(-1) > 40
    # 원본 글자 여섯 개의 세로 범위를 그대로 나눠 쓴다
    ys = np.where(on.any(1))[0]; x = np.where(on.any(0))[0]
    y0, y1, x0, x1 = ys[0], ys[-1] + 1, x[0], min(x[-1] + 1, W)
    rgb[y0:y1, x0:x1] = 0
    step = (y1 - y0) / 6
    for i, c in enumerate('진유성호접검'):
        paint(rgb, brush(c, x1 - x0 - 4, int(step) - 5), x0 + 2, int(y0 + step * i + 2), (240, 240, 240))
    return rgb, np.abs(o - rgb).sum(-1) > 0


def do_denei(rgb):
    """超級覇王電影弾 → 초급패왕전영탄 (오른쪽 열 2·3번째 칸)"""
    o = rgb.copy(); ch = np.zeros(rgb.shape[:2], bool)
    for k in (1, 2):
        X, Y = 128, 8 + 80 * k
        ch |= erase(rgb, (X, Y, X + 50, Y + 80), white=105, spread=2, sat=70)
        dim = 205 if k == 1 else 250
        for i, c in enumerate('초급패왕'):
            paint(rgb, brush(c, 17, 17), X + 25, Y + 1 + i * 20, (dim,) * 3)
        for i, c in enumerate('전영탄'):
            paint(rgb, brush(c, 16, 18), X + 3, Y + 11 + i * 22, (dim,) * 3)
    return rgb, np.abs(o - rgb).sum(-1) > 6


def do_ryuha(cells_):
    def f(rgb):
        o = rgb.copy()
        for cx, cy, dim in cells_:
            X, Y = 8 + 120 * cx, 8 + 80 * cy
            erase(rgb, (X, Y, X + 120, Y + 19), white=70, spread=1, sat=130)
            erase(rgb, (X, Y + 60, X + 120, Y + 80), white=70, spread=1, sat=130)
            for c, x in zip('유파', (1, 19)): paint(rgb, brush(c, 14, 14), X + x, Y + 2, dim)
            for c, x in zip('동방불패', (48, 67, 86, 104)): paint(rgb, brush(c, 14, 14), X + x, Y + 2, dim)
            for c, x in zip('최종오의', (2, 35, 69, 102)): paint(rgb, brush(c, 14, 14), X + x, Y + 62, dim)
        return rgb, np.abs(o - rgb).sum(-1) > 6
    return f


def do_sekiha(items):
    """破·石·天·驚·拳 → 파·석·천·경·권 (칸 가득한 흰 붓글씨, 둘레 흐린 빛)"""
    import cv2
    def f(rgb):
        o = rgb.copy()
        for cx, cy, c, ref, box in items:
            X, Y = 8 + 120 * cx, 8 + 80 * cy
            clean = rgb[8 + 80 * ref[1]:88 + 80 * ref[1], 8 + 120 * ref[0]:128 + 120 * ref[0]].copy() if ref else None
            erase(rgb, (X, Y, X + 120, Y + 80), white=135, spread=3, clean=clean, sat=110)
            bx, by, bw, bh = box
            g = np.zeros((80, 120)); g[by:by + bh, bx:bx + bw] = brush(c, bw, bh, 3)
            halo = cv2.GaussianBlur(cv2.dilate(g, np.ones((3, 3))), (0, 0), 2.2) * .75
            cell = rgb[Y:Y + 80, X:X + 120]
            paint(cell, np.clip(halo, 0, 1), 0, 0, (255, 225, 235)); paint(cell, g, 0, 0)
        return rgb, np.abs(o - rgb).sum(-1) > 6
    return f


def small(text, fp, size, ow=1):
    """작은 자막용 이진 글자와 테두리"""
    f = font(fp, size); b = f.getbbox(text)
    im = Image.new('L', (b[2] - b[0] + 2 * ow, b[3] - b[1] + 2 * ow), 0)
    ImageDraw.Draw(im).text((ow - b[0], ow - b[1]), text, fill=255, font=f)
    m = np.array(im) > 127
    return m, grow(m) & ~m


# 작품 로고(256x112) 아래 빈 곳에 다는 작은 한글: (글, x중심, y)
SL = {'0080': ('기동전사 건담 0080 주머니 속의 전쟁', 128, 88), '0083': ('기동전사 건담 0083 스타더스트 메모리', 128, 96),
      '08': ('기동전사 건담 제08MS소대', 128, 88), 'BLUE': ('기동전사 건담 외전 더 블루 데스티니', 128, 94),
      'F91': ('기동전사 건담 F91', 128, 96), 'FIRST': ('기동전사 건담', 178, 84),
      'G_GUN': ('기동무투전 G건담', 128, 94), 'NEW_GUN': ('기동전사 건담 역습의 샤아', 128, 98),
      'SENTINEL': ('건담 센티넬', 128, 99), 'V_GUN': ('기동전사 V건담', 178, 84),
      'W_GUN': ('신기동전기 건담W', 72, 92), 'X_GUN': ('기동신세기\n건담X', 33, 78),
      'Z': ('기동전사 Z건담', 178, 94), 'ZZ': ('기동전사 건담ZZ', 70, 88)}


def bright(d, t, p=0, use=None):
    pal = pal_rgb(d, t, p); s = pal.sum(1)
    cand = [i for i in (range(1, len(pal)) if use is None else use) if i and pal[i][0] >= 0]
    return max(cand, key=lambda i: pal[i] @ [.3, .59, .11] - .25 * (pal[i].max() - pal[i].min()))


def sl_logo(gg, k):
    name = '1SL/%s.TI' % k; d = bytearray(gg.get(name)); o, t = tim.find(bytes(d))[0]
    a = load(d, t); text, cx, y = SL[k]
    bg = a[0, 0]
    for i, s in enumerate(text.split('\n')):
        m, _ = small(s, GAL, 12)
        h, w = m.shape; x = min(max(2, cx - w // 2), 254 - w)
        r = a[y + 13 * i:y + 13 * i + h, x:x + w]
        if (r != bg).any(): print('로고 겹침', k, int((r != bg).sum()))
        r[m] = bright(d, t)
    store(d, t, a); gg.put(name, bytes(d))


# 제목 메뉴의 작은 로고 8칸(88x56): 칸별 팔레트, 글, 위치
MT = [(0, 0, ['기동전사', '건담'], 49, 38), (1, 0, ['기동전사 건담ZZ'], None, 45), (0, 1, ['스타더스트 메모리'], None, 46), (1, 1, ['역습의 샤아'], None, 46),
      (0, 2, ['기동전사 Z건담'], None, 45), (1, 2, ['기동전사 건담F91'], None, 47), (0, 3, ['건담 센티넬'], None, 47), (1, 3, ['기동전사 V건담'], None, 47)]


def title_logo(rgb, text, x, y, fp, size, col=(225, 225, 225), right=False, th=None):
    f = font(fp, size); b = f.getbbox(text); w = b[2] - b[0]
    im = Image.new('L', (w + 6, b[3] - b[1] + 6), 0)
    ImageDraw.Draw(im).text((3 - b[0], 3 - b[1]), text, fill=255, font=f)
    m = np.array(im) / 255.0
    if right: x -= m.shape[1]
    paint(rgb, np.where(grow(m > .25), 1.0, 0), x, y, (0, 0, 0)) if rgb[y:y + m.shape[0], x:x + m.shape[1]].max() > 40 else None
    paint(rgb, m, x, y, col)


def hi_title(rgb):
    o = rgb.copy()
    title_logo(rgb, 'SD건담 G제네레이션 제로', 262, 54, 'dEb', 17, right=True)
    erase(rgb, (384, 418, 622, 442), white=45, spread=2)
    title_logo(rgb, '소츠 에이전시·선라이즈', 385, 416, 'cBd', 20, (190, 190, 190))
    return rgb, np.abs(o - rgb).sum(-1) > 6


def logos(gg):
    for k in SL:
        sl_logo(gg, k)
    edit8(gg, 'D1/TITLE/HI_TITLE.TI', 0, hi_title)
    # 320x240 16비트 타이틀
    n = 'D1/TITLE/TIT_TIM2.P'; d = bytearray(gg.get(n)); o, t = tim.find(bytes(d))[0]; im = t['img']
    a = np.frombuffer(bytes(d), '<u2', im['w'] * im['h'], im['off']).reshape(im['h'], im['w']).copy()
    m, e = small('SD건담 G제네레이션 제로', GAL.replace('11', '9'), 10)
    x, y = 132 - m.shape[1], 27
    print('320 타이틀 자리 밝기', int((a[y:y + m.shape[0], x:132] & 31).max()))
    a[y:y + m.shape[0], x:132][m] = (28 | 28 << 5 | 28 << 10 | int(a[0, 0]) & 0x8000)
    d[im['off']:im['off'] + a.size * 2] = a.tobytes(); gg.put(n, bytes(d))
    # 128x64 로고 두 장
    def lg(rows, x, y):
        def f(rgb):
            q = rgb.copy()
            for i, s in enumerate(rows):
                m, _ = small(s, GAL7, 8); rgb[y + 10 * i:y + 10 * i + m.shape[0], x:x + m.shape[1]][m] = (230, 230, 230)
            return rgb, np.abs(q - rgb).sum(-1) > 0
        return f
    edit8(gg, 'D1/TITLE/TIT_TIM.P', 1, lg(['SD건담', 'G제네레이션'], 72, 42))
    edit8(gg, 'D1/TITLE/TIT_TIM.P', 2, lg(['SD건담', 'G제네'], 1, 42))
    n = 'D1/TITLE/M_TITLE.TI'; d = bytearray(gg.get(n)); o, t = tim.find(bytes(d))[0]; a = load(d, t)
    globals()['_mt'] = [a, d, t]
    for i, (cx, cy, rows, x, y) in enumerate(MT):
        cell = a[cy * 56:cy * 56 + 56, cx * 88:cx * 88 + 88]
        p = MTPAL[i]; c = bright(d, t, p, [int(v) for v in np.flatnonzero(np.bincount(cell.ravel(), minlength=16) > 12)]); dk = dark(d, t, p)
        for j, s in enumerate(rows):
            m, e = small(s, GAL7, 8); h, w = m.shape
            X = x if x is not None else (88 - w) // 2; yy = min(y + 9 * j, 55 - h)
            r = cell[yy:yy + h, X:X + w]
            r[e] = dk; r[m] = c
    store(d, t, a); gg.put(n, bytes(d))


def dark(d, t, p):
    pal = pal_rgb(d, t, p)
    return min((i for i in range(1, 16) if pal[i][0] >= 0), key=lambda i: pal[i].sum())


MTPAL = [0, 4, 1, 5, 2, 6, 3, 7]


YANG = ['.22..2..', '2..2.222', '2..2.2..', '.22..222', '.....2..', '..222...', '.2...2..', '..222...']


def unit_mark(gg):                                   # 지도 아이콘의 量(양산형) → 양
    n = 'D1/UNIT/UNIT_TIM.P'; d = bytearray(gg.get(n)); F = tim.find(bytes(d))
    for k, x, y in ((0, 0, 120), (4, 100, 20)):
        t = F[k][1]; a = load(d, t); r = a[y:y + 10, x:x + 9]
        # 원래 글자와 테두리를 이웃 그림색으로 메운다(글자 밖 첫 열·행 값)
        assert (r[1:8, :8] == 2).sum() > 25, '量 위치'
        m = np.zeros((10, 9), bool); m[1:9, :8] = np.array([[c == '2' for c in q] for q in YANG])
        r[:][(r == 2) | (r == 1)] = 1; r[grow(m)] = 1; r[m] = 2
        store(d, t, a)
    gg.put(n, bytes(d))


def art(gg):
    unit_mark(gg)
    edit8(gg, '2T/632_3.P', 2, do_kocho)
    edit8(gg, '1MD/070.P', 2, do_denei)
    edit8(gg, '1MD/071.P', 1, do_ryuha([(1, 1, (215, 195, 195)), (1, 2, (235, 225, 225))]))
    edit8(gg, '1MD/071.P', 2, do_ryuha([(0, 0, (250, 245, 245))]))
    edit8(gg, '1MD/071.P', 2, do_sekiha([(1, 0, '파', None, (24, 4, 76, 70)), (0, 1, '석', None, (24, 4, 72, 70)), (1, 2, '천', (1, 1), (24, 4, 74, 70))]))
    edit8(gg, '1MD/071.P', 3, do_sekiha([(1, 0, '권', (1, 1), (26, 3, 72, 72)), (0, 1, '경', (0, 2), (24, 3, 72, 72))]))


# ---------- 에이스 문장(1E): 이름판 + 문장 그림 ----------
PLATE = {23: ['-네오 재팬 대표-', '도몬 캇슈'], 45: ['데빌 건담 군단'], 46: ['네오 재팬'], 47: ['-네오 아메리카 대표-', '치보데 크로켓'],
         48: ['-네오 차이나 대표-', '사이 사이시'], 49: ['-네오 프랑스 대표-', '조르주 드 상드'], 50: ['-네오 러시아 대표-', '아르고 가르스키'],
         51: ['-네오 독일 대표-', '슈발츠 브루더'], 52: ['더미'], 53: ['-마스터 아시아-', '동방불패'],
         57: ['전국 모델러 챔피언', '쿄다 시로'], 58: ['전미 모델러 챔피언', '삿키 다케다']}
# 작은 작품 이름: 글, 로고 가로 중심, 로고 바로 아래 y
EMB = {24: ('신기동전기 건담W', 60, 193), 25: ('기동신세기 건담X', 66, 155), 29: ('SD건담 G제네레이션 제로', 68, 139),
       72: ('기동전사 Z건담', 67, 137), 73: ('기동전사 V건담', 74, 148), 74: ('기동무투전 G건담', 66, 131), 75: ('신기동전기 건담W', 69, 137),
       81: ('신기동전기 건담W', 75, 154), 82: ('신기동전기 건담W', 71, 150), 83: ('신기동전기 건담W', 71, 168), 84: ('신기동전기 건담W', 60, 190),
       86: ('신기동전기 건담W', 74, 197)}


def plate(gg, n):
    """검은 이름판: 원본 줄의 위치·높이·폭을 재서 같은 자리에 글자와 물에 비친 그림자를 그린다"""
    name = '1E/%03d.P' % n; d = bytearray(gg.get(name)); o, t = tim.find(bytes(d))[1]
    a = load(d, t); pal = pal_rgb(d, t); rgb = np.where(pal < 0, 0, pal)[a]
    on = (rgb.min(-1) > 95)
    rows = on.sum(1) > 1; G = []; y = 0
    while y < len(rows):
        if rows[y]:
            y1 = y
            while y1 < len(rows) and rows[y1]: y1 += 1
            if y1 - y >= 5: G.append((y, y1))
            y = y1
        y += 1
    assert len(G) == len(PLATE[n]), (n, G)
    out = np.zeros_like(rgb)
    for i, ((y0, y1), text) in enumerate(zip(G, PLATE[n])):
        xs = np.where(on[y0:y1].any(0))[0]; x0, x1 = xs[0], xs[-1] + 1
        H = y1 - y0; end = G[i + 1][0] if i + 1 < len(G) else len(rows)
        wid = max(x1 - x0, 1); cx = (x0 + x1) / 2
        m = fitmask(text, 'bRg', min(166, int(wid)), H, H, 'c', .12) / 255.0
        X = int(round(cx - m.shape[1] / 2)); X = max(0, min(X, a.shape[1] - m.shape[1]))
        out[y0:y1, X:X + m.shape[1]] = np.maximum(out[y0:y1, X:X + m.shape[1]], m[..., None] * 222)
        for k in range(min(H, end - y1)):          # 그림자
            r = rgb[y1 + k]; c = r[r.sum(-1).argsort()[-6:]].mean(0)
            if c.sum() < 12: continue
            out[y1 + k, X:X + m.shape[1]] = np.maximum(out[y1 + k, X:X + m.shape[1]], m[H - 1 - k][:, None] * c)
    new = near(out, pal); new[out.sum(-1) < 8] = a[0, 0]
    store(d, t, new); gg.put(name, bytes(d))


def emb_text(text, cx, y):
    def f(rgb):
        o = rgb.copy(); m, e = small(text, GAL.replace('11', '9'), 10); h, w = m.shape
        x = int(min(max(1, cx - w // 2), rgb.shape[1] - w - 1)); r = rgb[y:y + h, x:x + w]
        r[e] = (16, 16, 16); r[m] = (235, 235, 235)
        return rgb, np.abs(o - rgb).sum(-1) > 0
    return f


def inpaint(rgb, box, sel, spread=1):
    import cv2
    x0, y0, x1, y1 = box; m = np.zeros(rgb.shape[:2], np.uint8); m[y0:y1, x0:x1] = sel(rgb[y0:y1, x0:x1])
    m = cv2.dilate(m, np.ones((2 * spread + 1,) * 2, np.uint8))
    q = cv2.inpaint(np.clip(rgb, 0, 255).astype(np.uint8), m, 3, cv2.INPAINT_TELEA)
    rgb[m > 0] = q[m > 0]


def emb_wolf(rgb):                                   # 白狼 → 백랑
    o = rgb.copy()
    inpaint(rgb, (76, 162, 120, 192), lambda r: r.min(-1) > 185, 2)
    for c, x in (('백', 77), ('랑', 97)):
        g = brush(c, 18, 22, 1); paint(rgb, np.where(grow(g > .3), .55, 0), x, 165, (40, 40, 44)); paint(rgb, g, x, 165, (245, 245, 245))
    return rgb, np.abs(o - rgb).sum(-1) > 6


def emb_ga(rgb):                                     # 仮 → 가
    o = rgb.copy(); inpaint(rgb, (50, 92, 84, 126), lambda r: r.min(-1) > 130, 2)
    paint(rgb, fitmask('가', 'cBd', 28, 26, 26) / 255.0, 53, 96, (250, 250, 250))
    return rgb, np.abs(o - rgb).sum(-1) > 6


def emb_poem(rgb):                                   # 新一派 東方不敗 王者之風 全新招式 石破天驚
    o = rgb.copy()
    for text, x0, x1, y0, y1 in (('신일파', 106, 127, 12, 67), ('동방불패', 82, 102, 27, 104), ('왕자지풍', 58, 81, 58, 134),
                                 ('전신초식', 34, 58, 19, 95), ('석파천경', 10, 34, 41, 117)):
        inpaint(rgb, (x0 - 2, y0 - 2, min(136, x1 + 2), y1 + 2), lambda r: r[..., 2] > 125, 2)
        st = (y1 - y0) / len(text)
        for i, c in enumerate(text):
            paint(rgb, brush(c, x1 - x0 - 4, int(st) - 2), x0 + 1, int(y0 + st * i), (255, 250, 240))
    return rgb, np.abs(o - rgb).sum(-1) > 6


def emb_kyo(rgb):                                    # 狂四郎 → 쿄시로
    o = rgb.copy(); inpaint(rgb, (36, 158, 98, 177), lambda r: r.sum(-1) < 190, 1)
    for i, c in enumerate('쿄시로'):
        paint(rgb, brush(c, 17, 16, 2), 39 + 20 * i, 160, (16, 12, 10))
    return rgb, np.abs(o - rgb).sum(-1) > 6


def emb_dummy(rgb):                                 # 임시 얼굴 그림: 強気 / 普通 / 弱気
    o = rgb.copy()
    for text, x0, y0, x1, y1 in (('강세', 30, 12, 59, 26), ('보통', 33, 92, 60, 107), ('약세', 28, 172, 57, 187)):
        r = rgb[y0:y1, x0:x1]; bg = r[0, 0].copy(); k = np.abs(r - bg).sum(-1) > 60; c = r[k][r[k].sum(-1).argmax()].copy()
        r[k] = bg; r[fitmask(text, GAL, x1 - x0, y1 - y0, 13, size=12) > 110] = c
    return rgb, np.abs(o - rgb).sum(-1) > 6


def emblems(gg):
    edit8(gg, '1F/495.TI', 0, emb_dummy)
    for n in PLATE: plate(gg, n)
    for n, v in EMB.items(): edit8(gg, '1E/%03d.P' % n, 0, emb_text(*v))
    for n, f in ((33, emb_wolf), (52, emb_ga), (53, emb_poem), (57, emb_kyo)): edit8(gg, '1E/%03d.P' % n, 0, f)


def edit(gg, name, fn, nth=0, off=None):
    d = bytearray(gg.get(name))
    T = tim.find(bytes(d))
    o, t = T[nth] if off is None else [x for x in T if x[0] == off][0]
    t = dict(t); t['img'] = dict(t['img'])
    if t['img']['off'] < o:
        t['img']['off'] += o
    a = load(d, t)
    r = fn(a)
    store(d, t, a)
    gg.put(name, bytes(d))
    return r


def build(gg):
    mp = 'D1/MTIMPK/MAPTIM.P'
    edit(gg, 'D1/MAPSYS/CURSOR.TI', do_cursor); edit(gg, mp, do_cursor, off=0x8260)
    edit(gg, 'D1/MAPSYS/M_FONT_A.TI', do_font_a); edit(gg, mp, do_font_a, off=0x10480)
    edit(gg, 'D1/MAPSYS/M_FONT_B.TI', do_font_b)
    edit(gg, mp, do_battle, off=0x186a0)
    edit(gg, '1ME/KANI.TI', do_battle)
    edit(gg, 'D1/ETC/RANKING.TI', do_ranking)
    edit(gg, 'D1/ETC/STGCLR.TI', do_stgclr)
    s = gg.get('D1/ETC/SUSUB.TI')
    cl = np.frombuffer(bytes(s), '<u2', 256, 20).reshape(16, 16)
    edit(gg, 'D1/ETC/SUSUB.TI', lambda a: do_susub(a, cl))
    edit(gg, 'D1/BTLWIN/BWN_TIM.P', do_bwn)
    edit(gg, 'D4/PROFILE/PROF_TIM.P', do_prof, nth=1)
    art(gg)
    logos(gg)
    emblems(gg)
    for n in TITLES:
        edit(gg, '1ML/STAGE%02d.TI' % n, lambda a, n=n: title(a, n))


if __name__ == '__main__':  # 미리보기
    from gg import get
    class G:
        d = {}
        def get(s, n): return s.d.get(n) or get(n)
        def put(s, n, b): s.d[n] = b
    g = G(); build(g)
    S = Image.new('RGB', (1560, 1640), (90, 60, 60))
    def show(n, k, p, x, y, z, box=None):
        d = g.get(n); t = tim.find(d)[k][1]
        i = Image.fromarray(tim.to_rgb(d, t, p)[..., :3])
        if box: i = i.crop(box)
        S.paste(i.resize((i.width * z, i.height * z), 0), (x, y))
    m = 'D1/MTIMPK/MAPTIM.P'
    show(m, 1, 0, 0, 0, 3, (0, 60, 256, 256)); show(m, 2, 0, 780, 0, 3, (0, 0, 256, 156))
    show('D1/MAPSYS/M_FONT_B.TI', 0, 0, 780, 480, 2, (0, 0, 164, 82)); show(m, 3, 0, 0, 600, 3, (0, 92, 256, 114))
    show('D1/ETC/RANKING.TI', 0, 4, 1120, 480, 3, (0, 36, 70, 92)); show('D1/ETC/STGCLR.TI', 0, 0, 780, 650, 3, (0, 108, 100, 164))
    for p in range(4): show('D1/ETC/SUSUB.TI', 0, 10 + p, 1090 + 0, 660 + 76 * p, 3, (160, 30 + 24 * p, 246, 54 + 24 * p))
    show('D1/BTLWIN/BWN_TIM.P', 0, 0, 0, 680, 3, (20, 70, 120, 140)); show('D4/PROFILE/PROF_TIM.P', 1, 0, 0, 900, 3, (0, 0, 256, 50))
    for i, n in enumerate([1, 17, 24, 40, 47, 48, 49, 53]): show('1ML/STAGE%02d.TI' % n, 0, 0, i % 3 * 520, 1060 + i // 3 * 100, 2)
    S.save(os.path.join(ROOT, 'work', '_t.png'))
