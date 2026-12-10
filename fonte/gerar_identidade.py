"""Gera a identidade visual da Dra. Larissa Colaço (imagens da raiz do repositório).

Uso:  python3 fonte/gerar_identidade.py
Saída (mármore a partir de fonte/marmore-base.jpg): logo.png, logo-branca.png, logo-horizontal.png, marmore.jpg, marca-dagua.png, monograma.png, foto.png
       e fonte/saida/logo-docs.png (logo branca no formato dos cabeçalhos dos PDFs de docs/)
Fontes (OFL, em fonte/fontes): Cinzel, Montserrat, Great Vibes.
"""
import os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
from dente import mask as dente_mask  # noqa: E402

# Paleta escolhida: rose gold (opção B). Nomes antigos mantidos para não mexer no resto do script.
DOURADO_ESC = (176, 112, 122)   # #B0707A  rosé principal (barras, títulos)
DOURADO = (190, 128, 125)       # #BE807D  rosé metálico (filetes)
DOURADO_CLA = (240, 212, 200)   # #F0D4C8
SALMAO = (227, 179, 176)        # #E3B3B0  rosé de destaque
ROSA = (248, 234, 232)          # #F8EAE8
PAPEL = (252, 245, 244)         # #FCF5F4

FT = os.path.join(AQUI, 'fontes')


def fonte(nome, tam, peso=None):
    f = ImageFont.truetype(os.path.join(FT, nome), tam)
    if peso:
        try:
            f.set_variation_by_axes([peso])
        except Exception:
            pass
    return f


def gradiente(w, h, cores, ang=True):
    """Gradiente dourado metálico (diagonal)."""
    x = np.linspace(0, 1, w)[None, :]
    y = np.linspace(0, 1, h)[:, None]
    t = (x * .65 + y * .35) if ang else y + 0 * x
    pos = np.linspace(0, 1, len(cores))
    out = np.zeros((h, w, 3))
    for c in range(3):
        out[..., c] = np.interp(t, pos, [k[c] for k in cores])
    return Image.fromarray(out.astype('uint8'), 'RGB')


# gradiente metálico da logo (rose gold)
OURO = [(218, 166, 156), (176, 110, 112), (234, 190, 178), (158, 96, 100), (204, 146, 140)]
# cores do papel de fundo e da marca d'água
ONDA1, ONDA2, ONDA3, ONDA4 = (228, 181, 176), (238, 200, 196), (240, 212, 200), (209, 150, 150)
FILETE, MONO, MARCA = DOURADO, DOURADO, (246, 223, 222)


def pinta(mask, cor):
    """Aplica cor sólida ou gradiente a uma máscara L -> RGBA."""
    if cor == 'ouro':
        rgb = gradiente(mask.width, mask.height, OURO)
    else:
        rgb = Image.new('RGB', mask.size, cor)
    rgb.putalpha(mask)
    return rgb


def texto_espacado(txt, f, track):
    """Máscara de texto com espaçamento entre letras (track em px)."""
    larg = sum(f.getlength(c) for c in txt) + track * (len(txt) - 1)
    asc, desc = f.getmetrics()
    im = Image.new('L', (int(larg) + 4, asc + desc + 4), 0)
    d = ImageDraw.Draw(im)
    x = 2
    for c in txt:
        d.text((x, 2), c, font=f, fill=255)
        x += f.getlength(c) + track
    return im.crop(im.getbbox())


def dente(alt):
    m = dente_mask(scale=8, w=9.5, pad=8)
    m = m.crop(m.getbbox())
    k = alt / m.height
    return m.resize((max(1, int(m.width * k)), alt), Image.LANCZOS)


def logo_empilhada(S=1.0, cro=True):
    """Dente em cima, nome embaixo (como o material original)."""
    nome = texto_espacado('LARISSA COLAÇO', fonte('Cinzel.ttf', int(150 * S), 420), int(16 * S))
    dra = texto_espacado('DRA.', fonte('Montserrat.ttf', int(40 * S), 500), int(10 * S))
    prof = texto_espacado('CIRURGIÃ-DENTISTA', fonte('Montserrat.ttf', int(44 * S), 500), int(15 * S))
    crot = texto_espacado('CRO-PB 12092', fonte('Montserrat.ttf', int(38 * S), 500), int(12 * S))
    dt = dente(int(240 * S))
    W = nome.width + int(40 * S)
    gap = int(30 * S)
    lin_w = int((nome.width - prof.width) / 2 - 40 * S)
    H = dt.height + gap + dra.height + int(16 * S) + nome.height + int(40 * S) + prof.height + (int(30 * S) + crot.height if cro else 0) + int(20 * S)
    m = Image.new('L', (W, H), 0)
    y = 0
    m.paste(dt, ((W - dt.width) // 2, y)); y += dt.height + gap
    x0 = (W - nome.width) // 2
    m.paste(dra, (x0 + int(6 * S), y)); y += dra.height + int(16 * S)
    m.paste(nome, (x0, y)); y += nome.height + int(40 * S)
    m.paste(prof, ((W - prof.width) // 2, y))
    d = ImageDraw.Draw(m)
    ly = y + prof.height // 2
    d.rectangle((x0, ly - int(1.5 * S), x0 + lin_w, ly + int(1.5 * S)), fill=255)
    d.rectangle((x0 + nome.width - lin_w, ly - int(1.5 * S), x0 + nome.width, ly + int(1.5 * S)), fill=255)
    y += prof.height
    if cro:
        y += int(30 * S)
        m.paste(crot, ((W - crot.width) // 2, y)); y += crot.height
    return m.crop(m.getbbox())


def logo_horizontal(S=1.0, cro=True):
    """Dente à esquerda, nome à direita (para barras e cabeçalhos)."""
    nome = texto_espacado('LARISSA COLAÇO', fonte('Cinzel.ttf', int(150 * S), 420), int(16 * S))
    dra = texto_espacado('DRA.', fonte('Montserrat.ttf', int(40 * S), 500), int(10 * S))
    prof = texto_espacado('CIRURGIÃ-DENTISTA', fonte('Montserrat.ttf', int(44 * S), 500), int(15 * S))
    crot = texto_espacado('CRO-PB 12092', fonte('Montserrat.ttf', int(36 * S), 500), int(12 * S))
    bloco_h = dra.height + int(16 * S) + nome.height + int(34 * S) + prof.height + (int(24 * S) + crot.height if cro else 0)
    dt = dente(int(bloco_h * 1.0))
    gap = int(60 * S)
    W = dt.width + gap + nome.width
    m = Image.new('L', (W, bloco_h), 0)
    m.paste(dt, (0, 0))
    x0 = dt.width + gap
    y = 0
    m.paste(dra, (x0 + int(6 * S), y)); y += dra.height + int(16 * S)
    m.paste(nome, (x0, y)); y += nome.height + int(34 * S)
    lw = int(150 * S)
    d = ImageDraw.Draw(m)
    ly = y + prof.height // 2
    d.rectangle((x0, ly - int(1.5 * S), x0 + lw, ly + int(1.5 * S)), fill=255)
    m.paste(prof, (x0 + lw + int(28 * S), y)); y += prof.height
    if cro:
        y += int(24 * S)
        m.paste(crot, (x0 + lw + int(28 * S), y))
    return m.crop(m.getbbox())


def com_margem(im, mx, my):
    out = Image.new('RGBA', (im.width + 2 * mx, im.height + 2 * my), (0, 0, 0, 0))
    out.paste(im, (mx, my), im)
    return out


def salva_png(im, nome, larg=None):
    if larg and im.width != larg:
        im = im.resize((larg, int(im.height * larg / im.width)), Image.LANCZOS)
    p = os.path.join(RAIZ, nome)
    im.save(p, optimize=True)
    print(nome, im.size, os.path.getsize(p) // 1024, 'KB')
    return im


def papel(w=1240, h=1754):
    """Papel timbrado de fundo: rosa-claro com ondas salmão/douradas no topo e no rodapé."""
    random.seed(7)
    base = Image.new('RGB', (w, h), PAPEL)
    rnd = np.random.default_rng(7).normal(0, 2.2, (h, w, 1))
    arr = np.clip(np.asarray(base).astype(float) + rnd, 0, 255).astype('uint8')
    base = Image.fromarray(arr)
    S = 3
    lay = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    W, H = w * S, h * S

    def onda(pontos, cor):
        d.polygon([(x * W, y * H) for x, y in pontos], fill=cor)

    def curva(xs, f):
        return [(x, f(x)) for x in xs]
    xs = np.linspace(0, 1, 120)
    # topo: duas faixas suaves nas laterais, finas no centro
    onda([(0, 0)] + curva(xs[:70], lambda x: .048 - .046 * np.sin(np.pi * x / .58 / 2) ** 2) + [(.58, 0)], ONDA1 + (235,))
    onda([(.42, 0)] + curva(np.linspace(.42, 1, 70), lambda x: .040 * np.sin(np.pi * (x - .42) / .58 / 2) ** 1.6) + [(1, 0)], ONDA2 + (235,))
    onda([(.55, 0)] + curva(np.linspace(.55, 1, 60), lambda x: .022 * np.sin(np.pi * (x - .55) / .45 / 2) ** 1.4) + [(1, 0)], ONDA3 + (200,))
    # rodapé: faixa contínua e onda à direita
    onda([(0, 1)] + curva(xs, lambda x: .983 - .006 * np.sin(np.pi * x)) + [(1, 1)], ONDA1 + (240,))
    onda([(0, 1)] + curva(xs, lambda x: 1.0 - .025 * np.sin(np.pi * x / 2) ** 2.2) + [(1, 1)], ONDA4 + (235,))
    # filete dourado no rodapé
    pts = [(x * W, (.968 - .004 * np.sin(np.pi * x)) * H) for x in np.linspace(.08, .92, 120)]
    d.line(pts, fill=FILETE + (150,), width=int(1.6 * S))
    lay = lay.resize((w, h), Image.LANCZOS)
    base.paste(lay, (0, 0), lay)
    # monograma "LC" bem claro, no canto superior direito (como na declaração antiga)
    mono = texto_espacado('LC', fonte('Cinzel.ttf', 330, 400), -40)
    mono = mono.point(lambda v: v * 0.10)
    cor = Image.new('RGB', mono.size, MONO)
    base.paste(cor, (w - mono.width - 70, 120), mono)
    return base


def marca_dagua(lado=1400):
    m = dente_mask(scale=6, w=9.5, pad=10)
    m = m.crop(m.getbbox())
    k = lado / max(m.size)
    m = m.resize((int(m.width * k), int(m.height * k)), Image.LANCZOS)
    m = m.point(lambda v: int(v * 0.55))
    rgb = Image.new('RGB', m.size, MARCA)
    rgb.putalpha(m)
    return rgb


def foto_placeholder():
    """Card provisório (monograma), até a Dra. enviar a foto profissional."""
    W, H = 900, 1100
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((60, 160, W - 60, 160 + W - 120), fill=ROSA + (255,))
    d.ellipse((90, 190, W - 90, 130 + W - 120), outline=DOURADO_CLA + (255,), width=4)
    lg = pinta(logo_empilhada(1.0, cro=False), 'ouro')
    k = 600 / lg.width
    lg = lg.resize((600, int(lg.height * k)), Image.LANCZOS)
    im.paste(lg, ((W - lg.width) // 2, 160 + (W - 120 - lg.height) // 2), lg)
    return im


def foto_circular(arq, lado=560, cx=.505, cy=.25, frac=.62):
    """Foto profissional em círculo, com aro rosé (centro do rosto em cx, cy; frac = largura do recorte)."""
    im = Image.open(arq).convert('RGB')
    L = int(im.width * frac); x0 = int(im.width * cx - L / 2); y0 = int(im.height * cy - L * .42)
    im = im.crop((x0, y0, x0 + L, y0 + L)).resize((lado, lado), Image.LANCZOS)
    S = 4; m = Image.new('L', (lado * S, lado * S), 0); d = ImageDraw.Draw(m)
    b = int(lado * .035) * S
    d.ellipse((b, b, lado * S - b, lado * S - b), fill=255)
    m = m.resize((lado, lado), Image.LANCZOS)
    out = Image.new('RGBA', (lado, lado), (0, 0, 0, 0))
    aro = Image.new('L', (lado * S, lado * S), 0); ImageDraw.Draw(aro).ellipse((0, 0, lado * S - 1, lado * S - 1), fill=255)
    aro = aro.resize((lado, lado), Image.LANCZOS)
    out.paste(pinta(aro, 'ouro'), (0, 0))
    im.putalpha(m); out.paste(im, (0, 0), im)
    return out

def marmore(w=1240, h=1754):
    """Papel mármore: veios do mármore do Dr. Genézio (fonte/marmore-base.jpg) recoloridos,
    bem suaves (marca d'água), nos tons rosé/rose gold, sobre fundo branco. Só o mármore (o LC fica no papel Padrão)."""
    g = Image.open(os.path.join(AQUI, 'marmore-base.jpg')).convert('L').resize((w, h), Image.LANCZOS)
    L = np.asarray(g).astype(float)
    fundo, escuro = np.percentile(L, 60), np.percentile(L, 0.3)
    d = np.clip((fundo - L) / (fundo - escuro), 0, 1)[..., None]
    pap, sal, ros = (np.array(c, float) for c in ((255, 255, 255), SALMAO, DOURADO))  # fundo branco
    a = np.clip(d * 1.5, 0, 1)            # veios claros: salmão
    b = np.clip((d - .55) / .45, 0, 1)    # miolo dos veios: rose gold
    cor = pap * (1 - a * .13) + sal * a * .13
    cor = cor * (1 - b * .04) + ros * b * .04
    cor += np.random.default_rng(5).normal(0, .6, (h, w, 1))
    base = Image.fromarray(np.clip(cor, 0, 255).astype('uint8'))
    return base


def monograma():
    """Monograma "LC" bem claro (PNG transparente), no meio da página do papel Padrão."""
    m = texto_espacado('LC', fonte('Cinzel.ttf', 560, 400), -60)
    m = m.crop(m.getbbox())
    im = Image.new('RGBA', m.size, MONO + (0,))
    im.putalpha(m.point(lambda v: int(v * 0.13)))
    return im


if __name__ == '__main__':
    emp = logo_empilhada(1.0)
    hor = logo_horizontal(1.0)
    hor_s = logo_horizontal(1.0, cro=False)
    salva_png(com_margem(pinta(emp, 'ouro'), 20, 20), 'logo.png', 1400)
    salva_png(com_margem(pinta(hor_s, (255, 255, 255)), 16, 16), 'logo-branca.png', 1400)
    salva_png(com_margem(pinta(hor, 'ouro'), 16, 16), 'logo-horizontal.png', 1600)
    p = marmore()
    p.save(os.path.join(RAIZ, 'marmore.jpg'), quality=86, optimize=True, progressive=True)
    print('marmore.jpg', p.size, os.path.getsize(os.path.join(RAIZ, 'marmore.jpg')) // 1024, 'KB')
    salva_png(marca_dagua(), 'marca-dagua.png')
    salva_png(monograma(), 'monograma.png')
    # foto: python3 fonte/gerar_identidade.py --foto CAMINHO.jpg  (sem --foto, mantém o foto.png atual)
    if '--foto' in sys.argv:
        salva_png(foto_circular(sys.argv[sys.argv.index('--foto') + 1]), 'foto.png')
    elif not os.path.exists(os.path.join(RAIZ, 'foto.png')):
        salva_png(foto_placeholder(), 'foto.png', 800)
    # versão para os cards dos PDFs de docs/ (fundo do card, sem transparência, em JPEG leve)
    os.makedirs(os.path.join(AQUI, 'saida'), exist_ok=True)
    f = Image.open(os.path.join(RAIZ, 'foto.png')).convert('RGBA').resize((600, 600), Image.LANCZOS)
    cv = Image.new('RGBA', (800, 859), (248, 234, 232, 0)); cv.paste(f, (100, 859 - 600 - 30), f)
    cv.save(os.path.join(AQUI, 'saida', 'foto-docs.png'))
    # logo para os cabeçalhos dos PDFs de docs/ (mesma proporção da imagem original: 1150x379)
    os.makedirs(os.path.join(AQUI, 'saida'), exist_ok=True)
    lg = pinta(hor_s, (255, 255, 255))
    cv = Image.new('RGBA', (1150, 379), (0, 0, 0, 0))
    k = min(1140 / lg.width, 370 / lg.height)
    lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.LANCZOS)
    cv.paste(lg, (0, (379 - lg.height) // 2), lg)
    cv.save(os.path.join(AQUI, 'saida', 'logo-docs.png'))
    # logo colorida para os PDFs com fundo claro (formato 1800x578)
    lg = pinta(hor_s, 'ouro')
    cv = Image.new('RGBA', (1800, 578), (0, 0, 0, 0))
    k = min(1790 / lg.width, 570 / lg.height)
    lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.LANCZOS)
    cv.paste(lg, ((1800 - lg.width) // 2, (578 - lg.height) // 2), lg)
    cv.save(os.path.join(AQUI, 'saida', 'logo-docs-cor.png'))
    # papel liso (sem ondas) para os PDFs de docs/ que tinham fundo de mármore
    arr = np.clip(np.full((1754, 1240, 3), (252, 247, 246), float) + np.random.default_rng(3).normal(0, 1.6, (1754, 1240, 1)), 0, 255)
    Image.fromarray(arr.astype('uint8')).save(os.path.join(AQUI, 'saida', 'papel-liso.jpg'), quality=86)
    print('ok')
