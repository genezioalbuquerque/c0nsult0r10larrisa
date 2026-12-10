"""Refaz os PDFs-modelo de docs/ com a identidade da Dra. Larissa Colaço.

Parte dos PDFs-modelo do sistema do Dr. Genézio (mesmo layout) e troca:
  - cores (azul-marinho -> rose gold),
  - logo, papel de fundo e foto,
  - nome, CRO, telefone, e o gênero ("o cirurgião-dentista" -> "a cirurgiã-dentista",
    "o CONTRATADO" -> "a CONTRATADA").
Também tira o que é protocolo do Dr. Genézio (a Dra. Larissa usa o dela e escreve a medicação
na prescrição), tira o termo de implante (ela não faz implante) e põe o dente como marca d'água.
As coordenadas dos campos não mudam (no termo, as páginas depois do implante sobem uma posição);
ainda assim, confira os PDFs gerados.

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


def e(t):
    """Texto -> string PDF (latin-1 com escapes octais)."""
    o = ''
    for ch in t:
        if ch in '()\\':
            o += '\\' + ch
        elif ord(ch) > 126:
            o += '\\%03o' % ord(ch)
        else:
            o += ch
    return o


TX = '0.521569 0.407843 0.423529 rg'   # cinza rosado do texto corrido
NVr = '0.690196 0.439216 0.478431 rg'  # rosé principal


def linhas(*ls):
    return ' Tj T* '.join('(' + e(l) + ')' for l in ls)


SUB = '_' * 99

# trechos de protocolo/medicação -> texto neutro (casam exatamente uma vez cada)
EDICOES = {
    'orientacoes_pos_clareamento.pdf': [
        ('(Com a persist\\352ncia da sensibilidade, voc\\352 pode comprar o creme dental Sensodyne.) Tj T* (Produtos dessensibilizantes podem ajudar a reduzir o desconforto durante o per\\355odo de) Tj T* (clareamento.)',
         linhas('Com a persistência da sensibilidade, use o creme dental para dentes sensíveis indicado',
                'pela dentista. Produtos dessensibilizantes ajudam a reduzir o desconforto durante o',
                'período de clareamento.')),
        ('(Caso a sensibilidade seja intensa ou persistente, entre em contato com o dentista antes de) Tj T* (utilizar analg\\351sicos ou anti-inflamat\\363rios. Vamos seguir o protocolo de tomar ) Tj /F2 10 Tf (1 cetoprofeno) Tj T* -0.106067 Tw (de 150 mg, 1 hora antes do procedimento) Tj /F1 10 Tf (, e ) Tj /F2 10 Tf (dipirona de 1 g ap\\363s as sess\\365es, a cada 8) Tj T* 0 Tw (horas, nas primeiras 24 horas e se houver desconforto) Tj /F1 10 Tf (.) Tj T*',
         '(' + e('Caso a sensibilidade seja intensa ou persistente, entre em contato com a dentista antes de') + ') Tj T* ('
         + e('utilizar analgésicos ou anti-inflamatórios. ') + ') Tj /F2 10 Tf (' + e('Use somente a medicação prescrita') + ') Tj T* ('
         + e('pela cirurgiã-dentista') + ') Tj /F1 10 Tf (' + e(', nas doses e nos horários indicados na prescrição.') + ') Tj T* ('
         + e('Não use sobras de remédios nem indicações de outras pessoas.') + ') Tj T*'),
        ('-0.017632 Tw 14 TL /F2 10 Tf ' + TX + ' (Informe ao dentista antes da sess\\343o) Tj /F1 10 Tf ( se voc\\352 tem alergia a esses medicamentos, gastrite,) Tj T* 0 Tw (\\372lcera ou problemas nos rins.)',
         '0 Tw 14 TL /F2 10 Tf ' + TX + ' (' + e('Informe à dentista') + ') Tj /F1 10 Tf (' + e(' se você tem alergia a algum medicamento, gastrite, úlcera') + ') Tj T* ('
         + e('ou problemas nos rins.') + ')'),
    ],
    'termos_consentimento_por_procedimento.pdf': [
        ('1.223365 Tw 11.3 TL /F2 8.7 Tf ' + NVr + ' (1 - Tratamento proposto e t\\351cnica\\(s\\) escolhida\\(s\\):) Tj /F1 8.7 Tf 0.290196 0.196078 0.211765 rg ( Clareamento dental de consult\\363rio com per\\363xido de hidrog\\352nio a 35%, em) Tj T* 0 Tw 1.574922 Tw (cerca de 3 sess\\365es, com barreira de prote\\347\\343o da gengiva, gel por 45 minutos, aplica\\347\\343o de dessensibilizante e fluoterapia. As) Tj T* 0 Tw (sess\\365es s\\343o semanais ou, conforme a sensibilidade, a cada 15 dias.)',
         '0 Tw 11.3 TL /F2 8.7 Tf ' + NVr + ' (1 - Tratamento proposto e t\\351cnica\\(s\\) escolhida\\(s\\):) Tj /F1 8.7 Tf 0.290196 0.196078 0.211765 rg ('
         + e(' Clareamento de consultório, com protocolo definido pela cirurgiã-dentista.') + ') Tj T* ('
         + e('Produto, concentração, número de sessões e intervalo: ' + '_' * 61) + ') Tj T* (' + e('_' * 106) + ')'),
    ],
    'folder_clareamento_dental.pdf': [
        # página 1: texto de abertura sem concentração do gel
        ('(conservadores: ele clareia os dentes ) Tj /F2 10.5 Tf (sem desgast\\341-los) Tj /F1 10.5 Tf (. Utilizamos o ) Tj /F2 10.5 Tf (per\\363xido de hidrog\\352nio a 35%) Tj /F1 10.5 Tf (,) Tj T* (aplicado exclusivamente no consult\\363rio, com prote\\347\\343o das gengivas e controle total de cada etapa.)',
         '(conservadores: ele clareia os dentes ) Tj /F2 10.5 Tf (' + e('sem desgastá-los') + ') Tj /F1 10.5 Tf (' + e('. É feito no consultório, com proteção das') + ') Tj T* ('
         + e('gengivas e acompanhamento profissional em cada etapa, num plano feito para o seu caso.') + ')'),
        # faixa de destaques: no lugar de 35% / 3 sessões / 45 min
        ('56.30596 0 Td (35%) Tj T* -56.30596 0 Td', 'DEST0'),
        ('69.31096 0 Td (3) Tj T* -69.31096 0 Td', 'DEST1'),
        ('45.80296 0 Td (45 min) Tj T* -45.80296 0 Td', 'DEST2'),
        ('28.54096 0 Td (per\\363xido de hidrog\\352nio) Tj T* -28.54096 0 Td', 'SUBD0'),
        ('38.55346 0 Td (sess\\365es previstas) Tj T* -38.55346 0 Td', 'SUBD1'),
        ('38.79646 0 Td (de gel por sess\\343o) Tj T* -38.79646 0 Td', 'SUBD2'),
        ('(As sess\\365es s\\343o marcadas ) Tj /F2 10.5 Tf (semanalmente) Tj /F1 10.5 Tf (. Se voc\\352 apresentar mais sensibilidade, o intervalo) Tj T* (pode ser ampliado para ) Tj /F2 10.5 Tf (a cada 15 dias) Tj /F1 10.5 Tf (, respeitando a resposta dos seus dentes. A sua) Tj T* (tranquilidade vem em primeiro lugar.)',
         linhas('O número de sessões e o intervalo entre elas são definidos pela dentista e podem ser',
                'ajustados conforme a sensibilidade, respeitando a resposta dos seus dentes. A sua',
                'tranquilidade vem em primeiro lugar.')),
        # página 2: etapas gerais do atendimento, sem protocolo
        ('(Como \\351 cada sess\\343o)', '(' + e('Como funciona o tratamento') + ')'),
        ('(Profilaxia) Tj /F1 10 Tf ' + TX + ' ( limpeza para remover placa e manchas superficiais)',
         '(' + e('Avaliação') + ') Tj /F1 10 Tf ' + TX + ' (' + e(' exame dos dentes e da gengiva antes de começar') + ')'),
        ('(Dessensibilizante dentin\\341rio) Tj /F1 10 Tf ' + TX + ' ( aplicado antes, para proteger seus dentes)',
         '(' + e('Registro da cor') + ') Tj /F1 10 Tf ' + TX + ' (' + e(' para comparar o antes e o depois') + ')'),
        ('(Barreira gengival) Tj /F1 10 Tf ' + TX + ' ( prote\\347\\343o da gengiva contra o contato com o gel)',
         '(' + e('Cuidados prévios') + ') Tj /F1 10 Tf ' + TX + ' (' + e(' tratamento de cáries ou da gengiva, se necessário') + ')'),
        ('(Gel clareador por 45 minutos) Tj /F1 10 Tf ' + TX + ' ( a etapa que promove o clareamento)',
         '(' + e('Plano personalizado') + ') Tj /F1 10 Tf ' + TX + ' (' + e(' sessões e intervalos definidos para o seu caso') + ')'),
        ('(Remo\\347\\343o do gel) Tj /F1 10 Tf ' + TX + ' ( retirada completa do produto)',
         '(' + e('Proteção da gengiva') + ') Tj /F1 10 Tf ' + TX + ' (' + e(' em todas as sessões') + ')'),
        ('(Nova aplica\\347\\343o do dessensibilizante) Tj /F1 10 Tf ' + TX + ' ( refor\\347a o conforto ap\\363s o clareamento)',
         '(' + e('Acompanhamento') + ') Tj /F1 10 Tf ' + TX + ' (' + e(' controle da sensibilidade a cada sessão') + ')'),
        ('(Fluoterapia t\\363pica) Tj /F1 10 Tf ' + TX + ' ( fortalece o esmalte e ajuda no conforto)',
         '(' + e('Avaliação do resultado') + ') Tj /F1 10 Tf ' + TX + ' (' + e(' comparação da cor depois que ela se estabiliza') + ')'),
        ('(Orienta\\347\\365es p\\363s-procedimento) Tj /F1 10 Tf ' + TX + ' ( cuidados e alimenta\\347\\343o nas horas seguintes)',
         '(' + e('Orientações') + ') Tj /F1 10 Tf ' + TX + ' (' + e(' cuidados e alimentação após cada sessão') + ')'),
        ('(Clareamento completo) Tj  T* (3 sess\\365es)', '(Clareamento completo) Tj  T* (' + e('em consultório') + ')'),
        ('(uma das outras duas.)', '(' + e('uma das seguintes.') + ')'),
    ],
}
DESTAQUES = [('Sem desgaste', 'dos dentes'), ('No consultório', 'com segurança'), ('Personalizado', 'para o seu caso')]


def destaques(cont):
    for i, (a, b) in enumerate(DESTAQUES):
        ta = (148.6299 - stringWidth(a, 'Helvetica-Bold', 18)) / 2
        tb = (148.6299 - stringWidth(b, 'Helvetica', 9)) / 2
        cont = cont.replace('DEST%d' % i, '%.4f 0 Td (%s) Tj T* -%.4f 0 Td' % (ta, e(a), ta))
        cont = cont.replace('SUBD%d' % i, '%.4f 0 Td (%s) Tj T* -%.4f 0 Td' % (tb, e(b), tb))
    return cont


# dente como marca d'água (atrás do conteúdo), menos no prontuário
COM_MARCA = {'termos_consentimento_por_procedimento.pdf', 'contrato_prestacao_servicos_odontologicos.pdf',
             'encaminhamento_odontologico_completo.pdf', 'solicitacao_exames_imagem.pdf', 'solicitacao_exames_sangue.pdf',
             'folha_avulsa_procedimentos_realizados.pdf', 'folder_clareamento_dental.pdf',
             'orientacoes_pos_clareamento.pdf', 'orientacoes_pos_exodontia.pdf', 'orientacoes_pos_cirurgia_oral.pdf',
             'orientacoes_pos_restauracoes.pdf', 'orientacoes_pos_restauracoes_sem_anestesia.pdf'}
SEM_IMPLANTE = {'termos_consentimento_por_procedimento.pdf': 2}  # índice da página do termo de implante


def marca_obj(writer):
    im = Image.open(os.path.join(RAIZ, 'marca-dagua.png')).convert('RGBA')
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    s = StreamObject(); s._data = zlib.compress(im.convert('RGB').tobytes(), 9)
    a = StreamObject(); a._data = zlib.compress(im.getchannel('A').tobytes(), 9)
    for o, cs in ((s, '/DeviceRGB'), (a, '/DeviceGray')):
        o.update({NameObject('/Type'): NameObject('/XObject'), NameObject('/Subtype'): NameObject('/Image'),
                  NameObject('/Width'): NumberObject(im.width), NameObject('/Height'): NumberObject(im.height),
                  NameObject('/ColorSpace'): NameObject(cs), NameObject('/BitsPerComponent'): NumberObject(8),
                  NameObject('/Filter'): NameObject('/FlateDecode')})
    s[NameObject('/SMask')] = writer._add_object(a)
    return writer._add_object(s), im.width / im.height


def poe_marca(page, cont, ref, prop):
    from pypdf.generic import DictionaryObject
    res = page['/Resources']
    if '/XObject' not in res:
        res[NameObject('/XObject')] = DictionaryObject()
    res['/XObject'][NameObject('/MarcaDente')] = ref
    h = 330; w = h * prop
    op = 'q %.2f 0 0 %.2f %.2f %.2f cm /MarcaDente Do Q\n' % (w, h, (595.2756 - w) / 2, 250)
    m = re.search(r'595\.2756 0 0 841\.8898 0 0 cm\s*/\S+ Do\s*Q?\n?', cont)  # papel de fundo: a marca vai por cima dele
    if m:
        return cont[:m.end()] + op + cont[m.end():]
    return op + cont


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
    arq = os.path.basename(dest)
    eds = EDICOES.get(arq, [])
    usados = [0] * len(eds)
    marca = marca_obj(w) if arq in COM_MARCA else None
    for ip, page in enumerate(w.pages):
        cont = page.get_contents().get_data().decode('latin1')
        cont = troca_cores(cont)
        cont = preco_grande(cont)
        cont = troca_textos(cont, fontes_da_pagina(page))
        for i, (a, b) in enumerate(eds):
            n = cont.count(a)
            usados[i] += n
            cont = cont.replace(a, b)
        cont = destaques(cont)
        if arq in SEM_IMPLANTE:  # renumera o rodapé (x / 6 -> x / 5)
            k = SEM_IMPLANTE[arq]
            cont = re.sub(r'\((\d+) / (\d+)\)', lambda m: '(%d / %d)' % (ip + 1 - (ip > k), int(m.group(2)) - 1), cont)
        if marca:
            cont = poe_marca(page, cont, *marca)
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
    falhou = [eds[i][0][:60] for i, u in enumerate(usados) if u != 1]
    if falhou:
        sys.exit('%s: trecho não encontrado (ou repetido): %s' % (arq, falhou))
    if arq in SEM_IMPLANTE:
        buf = io.BytesIO(); w.write(buf)
        w2 = PdfWriter()
        for i, pg in enumerate(PdfReader(buf).pages):
            if i != SEM_IMPLANTE[arq]:
                w2.add_page(pg)
        w = w2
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
