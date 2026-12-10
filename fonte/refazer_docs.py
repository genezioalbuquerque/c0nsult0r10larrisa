"""Refaz os PDFs-modelo de docs/ com a identidade da Dra. Larissa Colaço.

Parte dos PDFs-modelo do sistema do Dr. Genézio (mesmo layout) e troca:
  - cores (azul-marinho -> rose gold),
  - logo, papel de fundo e foto,
  - nome, CRO, telefone, e o gênero ("o cirurgião-dentista" -> "a cirurgiã-dentista",
    "o CONTRATADO" -> "a CONTRATADA").
As coordenadas dos campos não mudam; ainda assim, confira com fonte/conferir_mapas.js.

Uso: python3 fonte/refazer_docs.py PASTA_DOS_PDFS_ORIGINAIS
     (gera em docs/; rode antes python3 fonte/gerar_identidade.py)
"""
import os, re, sys, zlib, io
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, NumberObject, StreamObject, DecodedStreamObject
from reportlab.pdfbase.pdfmetrics import stringWidth

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SAIDA = os.path.join(AQUI, 'saida')


def c(r, g, b):
    return '%s %s %s' % tuple(('%.6f' % (v / 255)).rstrip('0').rstrip('.') or '0' for v in (r, g, b))


# cores (operandos rg/RG) -> nova paleta
CORES = {
    '.039216 .145098 .25098': c(176, 112, 122),   # azul-marinho -> rosé principal
    '0.039216 0.145098 0.25098': c(176, 112, 122),
    '.105882 .121569 .137255': c(74, 50, 54),     # texto
    '0.106 0.122 0.137': c(74, 50, 54),
    '.356863 .4 .439216': c(133, 104, 108),       # cinza -> cinza rosado
    '.788235 .811765 .835294': c(232, 204, 203),  # bordas
    '0.788235 0.811765 0.835294': c(232, 204, 203),
    '0 .2 .4': c(190, 128, 125),                  # azul secundário -> rosé metálico
    '.541176 .576471 .607843': c(196, 160, 162),  # cinza claro
    '.92549 .937255 .94902': c(248, 234, 232),    # fundo claro -> rosa-claro
    '.078431 .211765 .360784': c(214, 150, 150),  # azul médio -> rosé de destaque
}

# textos (já no formato de string PDF, com escapes octais)
TEXTOS = [
    ('Dr. Gen\\351zio Albuquerque', 'Dra. Larissa Cola\\347o'),
    ('CRO-PB 8687', 'CRO-PB 12092'),
    ('\\(83\\) 99421-5341', '\\(83\\) 99406-9440'),
    ('Cirurgi\\343o-Dentista', 'Cirurgi\\343-Dentista'),
    ('CIRURGI\\303O-DENTISTA SOLICITANTE', 'CIRURGI\\303-DENTISTA SOLICITANTE'),
    ('AO CIRURGI\\303-DENTISTA SOLICITANTE', '\\300 CIRURGI\\303-DENTISTA SOLICITANTE'),
    ('CIRURGI\\303O-DENTISTA', 'CIRURGI\\303-DENTISTA'),
    ('recebi do cirurgi\\343o-dentista', 'recebi da cirurgi\\343-dentista'),
    ('Sei que o cirurgi\\343o-dentista', 'Sei que a cirurgi\\343-dentista'),
    ('imediatamente o cirurgi\\343o-dentista', 'imediatamente a cirurgi\\343-dentista'),
    ('prescri\\347\\365es do cirurgi\\343o-dentista', 'prescri\\347\\365es da cirurgi\\343-dentista'),
    ('Devolver ao cirurgi\\343o-dentista solicitante', 'Devolver \\340 cirurgi\\343-dentista solicitante'),
    ('Continuidade com o cirurgi\\343o-dentista solicitante', 'Continuidade com a cirurgi\\343-dentista solicitante'),
    ('Assinatura e carimbo do cirurgi\\343o-dentista', 'Assinatura e carimbo da cirurgi\\343-dentista'),
    ('contato com o cirurgi\\343o.', 'contato com a cirurgi\\343-dentista.'),
    ('Cirurgi\\343o-dentista  ____', 'Cirurgi\\343-dentista  ____'),
    # contrato: a dentista é "a CONTRATADA"
    ('Cabe ao CONTRATADO', 'Cabe \\340 CONTRATADA'),
    ('penalidade ao CONTRATADO', 'penalidade \\340 CONTRATADA'),
    ('pelo CONTRATADO ao', 'pela CONTRATADA ao'),
    ('pelo CONTRATADO', 'pela CONTRATADA'),
    ('do CONTRATADO', 'da CONTRATADA'),
    ('O CONTRATADO', 'A CONTRATADA'),
    ('o CONTRATADO', 'a CONTRATADA'),
    ('CONTRATADO |', 'CONTRATADA |'),
    ('do Contratado', 'da Contratada'),
    # folder de clareamento: sem preços fixos (a Dra. define no sistema, na tabela de preços)
    ('R$ 650,00', 'R$ ______'),
    ('R$ 250,00', 'R$ ______'),
    ('R$ 200,00', 'R$ ______'),
]

# imagens por tamanho (largura, altura) -> arquivo novo
IMAGENS = {
    (1150, 379): os.path.join(SAIDA, 'logo-docs.png'),
    (1800, 578): os.path.join(SAIDA, 'logo-docs-cor.png'),
    (800, 859): os.path.join(SAIDA, 'foto-docs.png'),  # foto: cor em JPEG + transparência
    (1240, 1754): os.path.join(SAIDA, 'papel-liso.jpg'),
}


def unesc(s):
    return re.sub(r'\\([0-7]{3}|.)', lambda m: chr(int(m.group(1), 8)) if len(m.group(1)) == 3 else m.group(1), s)


def imagem_stream(w, h, arq, writer):
    im = Image.open(arq)
    cv = Image.new('RGBA', (w, h), (255, 255, 255, 0))
    k = min(w / im.width, h / im.height)
    r = im.convert('RGBA').resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    cv.paste(r, ((w - r.width) // 2, (h - r.height) // 2), r)
    if arq.endswith('.jpg'):
        s = StreamObject()
        buf = io.BytesIO(); Image.open(arq).convert('RGB').resize((w, h), Image.LANCZOS).save(buf, 'JPEG', quality=86)
        s._data = buf.getvalue()
        s.update({NameObject('/Filter'): NameObject('/DCTDecode')})
    elif 'foto' in os.path.basename(arq):
        # foto: cor em JPEG (leve) e transparência em máscara separada
        s = StreamObject()
        buf = io.BytesIO(); cv.convert('RGB').save(buf, 'JPEG', quality=88)
        s._data = buf.getvalue()
        s.update({NameObject('/Filter'): NameObject('/DCTDecode')})
        a = StreamObject(); a._data = zlib.compress(cv.getchannel('A').tobytes(), 9)
        a.update({NameObject('/Type'): NameObject('/XObject'), NameObject('/Subtype'): NameObject('/Image'),
                  NameObject('/Width'): NumberObject(w), NameObject('/Height'): NumberObject(h),
                  NameObject('/ColorSpace'): NameObject('/DeviceGray'), NameObject('/BitsPerComponent'): NumberObject(8),
                  NameObject('/Filter'): NameObject('/FlateDecode')})
        s[NameObject('/SMask')] = writer._add_object(a)
    else:
        rgb = cv.convert('RGB')
        # fundo das áreas transparentes: cor do pixel mais próximo não importa (SMask cobre)
        s = StreamObject(); s._data = zlib.compress(rgb.tobytes(), 9)
        s.update({NameObject('/Filter'): NameObject('/FlateDecode')})
        a = StreamObject(); a._data = zlib.compress(cv.getchannel('A').tobytes(), 9)
        a.update({NameObject('/Type'): NameObject('/XObject'), NameObject('/Subtype'): NameObject('/Image'),
                  NameObject('/Width'): NumberObject(w), NameObject('/Height'): NumberObject(h),
                  NameObject('/ColorSpace'): NameObject('/DeviceGray'), NameObject('/BitsPerComponent'): NumberObject(8),
                  NameObject('/Filter'): NameObject('/FlateDecode')})
        s[NameObject('/SMask')] = writer._add_object(a)
    s.update({NameObject('/Type'): NameObject('/XObject'), NameObject('/Subtype'): NameObject('/Image'),
              NameObject('/Width'): NumberObject(w), NameObject('/Height'): NumberObject(h),
              NameObject('/ColorSpace'): NameObject('/DeviceRGB'), NameObject('/BitsPerComponent'): NumberObject(8)})
    return writer._add_object(s)


def fontes_da_pagina(page):
    out = {}
    res = page.get('/Resources', {})
    for k, v in (res.get('/Font') or {}).items():
        out[k[1:]] = str(v.get_object().get('/BaseFont', '/Helvetica'))[1:]
    return out


def troca_textos(cont, fontes):
    """Troca textos; se a string estava centralizada, recentraliza (mesma linha/centro)."""
    centros = []
    # 1ª passada: centros de todas as strings (para detectar texto centralizado)
    tf = re.compile(r'/(F\d+) ([\d.]+) Tf')
    pat = re.compile(r'1 0 0 1 ([\d.]+) ([\d.]+) Tm \(((?:[^()\\]|\\.)*)\) Tj')
    pos = 0; fonte = ('Helvetica', 10)
    marcas = []
    for m in re.finditer(r'/(F\d+) ([\d.]+) Tf|1 0 0 1 ([\d.]+) ([\d.]+) Tm \(((?:[^()\\]|\\.)*)\) Tj', cont):
        if m.group(1):
            fonte = (fontes.get(m.group(1), 'Helvetica'), float(m.group(2)))
            continue
        x, y, s = float(m.group(3)), float(m.group(4)), m.group(5)
        try:
            w = stringWidth(unesc(s), fonte[0], fonte[1])
        except Exception:
            w = 0
        marcas.append((m, x, y, s, w, fonte))
        centros.append((round(x + w / 2, 1), y))

    def novo(s):
        for a, b in TEXTOS:
            s = s.replace(a, b)
        return s
    pedacos = []; ult = 0
    for m, x, y, s, w, fonte in marcas:
        n = novo(s)
        if n == s:
            continue
        cx = x + w / 2
        # centralizado se outra string (linha vizinha) tem o mesmo centro, ou se está no centro da página
        cent = abs(cx - 297.64) < 1.2 or any(abs(cx - c2) < .8 and abs(y - y2) < 30 and y2 != y for c2, y2 in centros)
        nx = x
        if cent:
            nw = stringWidth(unesc(n), fonte[0], fonte[1])
            nx = cx - nw / 2
        pedacos.append(cont[ult:m.start()])
        pedacos.append('1 0 0 1 %.2f %s Tm (%s) Tj' % (nx, m.group(4), n))
        ult = m.end()
    pedacos.append(cont[ult:])
    cont = ''.join(pedacos)
    # strings em outros formatos (Tj sem Tm, TJ): troca simples
    def sub_str(mm):
        return '(' + novo(mm.group(1)) + ')'
    cont = re.sub(r'\(((?:[^()\\]|\\.)*)\)(?= ?T[jJ])', sub_str, cont)
    return cont


def preco_grande(cont):
    """Folder: o 'R$ 650,00' grande é alinhado à direita via Td; recalcula o Td para o texto novo."""
    def f(m):
        x = float(m.group(1)) + stringWidth('R$ 650,00', 'Helvetica-Bold', 25) - stringWidth('R$ ______', 'Helvetica-Bold', 25)
        return '%.4f 0 Td (R$ ______) Tj T* -%.4f 0 Td' % (x, x)
    return re.sub(r'([\d.]+) 0 Td \(R\$ 650,00\) Tj T\* -[\d.]+ 0 Td', f, cont)


def troca_cores(cont):
    def f(m):
        return CORES.get(m.group(1), m.group(1)) + ' ' + m.group(2)
    return re.sub(r'((?:\d*\.?\d+) (?:\d*\.?\d+) (?:\d*\.?\d+)) (rg|RG)\b', f, cont)


def refaz(orig, dest):
    r = PdfReader(orig)
    w = PdfWriter(clone_from=r)
    feitos = {}
    for page in w.pages:
        cont = page.get_contents().get_data().decode('latin1')
        cont = troca_cores(cont)
        cont = preco_grande(cont)
        cont = troca_textos(cont, fontes_da_pagina(page))
        s = DecodedStreamObject(); s.set_data(cont.encode('latin1'))
        page.replace_contents(s)
        xo = (page.get('/Resources') or {}).get('/XObject') or {}
        for nome in list(xo.keys()):
            ref = xo.raw_get(nome)
            ob = ref.get_object()
            if ob.get('/Subtype') != '/Image':
                continue
            tam = (int(ob['/Width']), int(ob['/Height']))
            if tam not in IMAGENS:
                continue
            chave = getattr(ref, 'idnum', id(ob))
            if chave not in feitos:
                feitos[chave] = imagem_stream(tam[0], tam[1], IMAGENS[tam], w)
            xo[NameObject(nome)] = feitos[chave]
        page.compress_content_streams()
    w.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
    w.add_metadata({'/Producer': 'Consultorio Digital - Dra. Larissa Colaco', '/Author': 'Dra. Larissa Colaco'})
    with open(dest, 'wb') as fh:
        w.write(fh)
    print(os.path.basename(dest), os.path.getsize(dest) // 1024, 'KB')


if __name__ == '__main__':
    src = sys.argv[1]
    os.makedirs(os.path.join(RAIZ, 'docs'), exist_ok=True)
    for f in sorted(os.listdir(src)):
        if f.endswith('.pdf'):
            refaz(os.path.join(src, f), os.path.join(RAIZ, 'docs', f))
