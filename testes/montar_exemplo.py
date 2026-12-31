#!/usr/bin/env python3
"""Refaz a pasta exemplo/: uma família inventada, com lugares e documentos inventados.

Só interessa a quem mexe no kit. Precisa do Pillow e da fonte Z003 (pacote fonts-urw-base35).
    python testes/montar_exemplo.py
"""
from pathlib import Path
import random
import shutil
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'ferramentas'))
import arvore  # noqa: E402
import arvore_local as al  # noqa: E402
import pontas  # noqa: E402

EX = RAIZ / 'exemplo'
MAO = '/usr/share/fonts/opentype/urw-base35/Z003-MediumItalic.otf'
MAQ = '/usr/share/fonts/opentype/urw-base35/NimbusMonoPS-Regular.otf'
SERIFA = '/usr/share/fonts/opentype/urw-base35/P052-Roman.otf'


# -- imagens -------------------------------------------------------------------
def papel(w, h, semente, tom=(236, 222, 190)):
    r = random.Random(semente)
    grao = Image.effect_noise((w, h), 26).convert('L')
    im = Image.composite(Image.new('RGB', (w, h), tom), Image.new('RGB', (w, h), tuple(c - 38 for c in tom)), grao.point(lambda v: min(255, v + 90)))
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(14):
        x, y, s = r.randrange(w), r.randrange(h), r.randrange(20, 130)
        d.ellipse((x, y, x + s, y + s * .7), fill=(120, 80, 30, 16))
    return im.filter(ImageFilter.GaussianBlur(.8))


def carimbo(im):
    f = ImageFont.truetype(SERIFA, max(26, im.width // 26))
    t = 'DOCUMENTO FICTÍCIO'
    c = Image.new('RGBA', (int(f.getlength(t)) + 50, f.size + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rectangle((3, 3, c.width - 4, c.height - 4), outline=(170, 30, 30, 200), width=4)
    d.text((25, 14), t, font=f, fill=(170, 30, 30, 200))
    c = c.rotate(8, expand=True)
    im.paste(c, (im.width - c.width - 40, im.height - c.height - 40), c)
    return im


def manuscrito(nome, margem, texto, semente, titulo=''):
    im = papel(1300, 1500, semente)
    d = ImageDraw.Draw(im)
    f, g = ImageFont.truetype(MAO, 46), ImageFont.truetype(MAO, 40)
    r, tinta = random.Random(semente), (62, 38, 20)
    d.line((290, 60, 290, 1440), fill=(150, 110, 80), width=2)
    if titulo:
        d.text((560, 50), titulo, font=f, fill=tinta)
    for i, l in enumerate(margem):
        d.text((50, 160 + i * 52), l, font=g, fill=tinta)
    for i, l in enumerate(textwrap.wrap(texto, 50)):
        d.text((320 + r.randrange(-5, 6), 150 + i * 64 + r.randrange(-3, 4)), l, font=f, fill=tinta)
    salvar(im.rotate(.6, fillcolor=(205, 190, 155)), nome)


def datilografado(nome, titulo, linhas, semente, fonte=MAQ, tom=(240, 236, 222)):
    im = papel(1300, 1000, semente, tom)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(SERIFA, 46)
    d.text(((1300 - f.getlength(titulo)) / 2, 60), titulo, font=f, fill=(40, 40, 40))
    d.line((80, 135, 1220, 135), fill=(60, 60, 60), width=3)
    f = ImageFont.truetype(fonte, 30)
    y = 180
    for l in linhas:
        for p in textwrap.wrap(l, 62) or ['']:
            d.text((90, y), p, font=f, fill=(35, 35, 45))
            y += 44
    salvar(im, nome)


def salvar(im, nome):
    carimbo(im).save(EX / 'documentos' / nome, quality=72, optimize=True)


# -- dados ---------------------------------------------------------------------
L = {'pessoas': {}, 'familias': {}, 'eventos': {}, 'lugares': {}, 'fontes': {}, 'citacoes': {}, 'midias': {}}


def lugar(k, nome, lat, long):
    L['lugares']['+' + k] = {'nome': nome, 'lat': lat, 'long': long, 'fonte_coordenadas': 'Inventadas: o lugar não existe.'}


def fonte(k, titulo, autor, **x):
    L['fontes']['+' + k] = {'titulo': titulo, 'autor': autor, **x}


def cita(k, fonte, ref, quando, conf, prova, texto='', img=None, obs=''):
    c = {'fonte': '+' + fonte, 'referencia': ref, 'data': quando, 'confianca': conf,
         'prova': dict(zip(('fonte', 'informante', 'evidencia'), prova.split()))}
    if texto:
        c['transcricao'] = texto
    if obs:
        c['observacao'] = obs
    if img:
        L['midias'][f'+o{k}'] = {'arquivo': f'documentos/{img[0]}', 'descricao': img[1]}
        c['midias'] = [f'+o{k}']
    L['citacoes']['+' + k] = c


def pessoa(k, nome, sobrenome, sexo, *cits, **x):
    L['pessoas']['+' + k] = {'nome': nome, 'sobrenome': sobrenome, 'sexo': sexo, 'citacoes': ['+' + c for c in cits], **x}


def familia(k, pai, mae, **filhos):
    f = {'filhos': {'+' + c: {'citacoes': ['+' + x for x in cs.split()]} for c, cs in filhos.items()}}
    if pai:
        f['pai'] = '+' + pai
    if mae:
        f['mae'] = '+' + mae
    L['familias']['+' + k] = f


def evento(tipo, quem, quando, onde, *cits, desc='', outros=None):
    e = {'tipo': tipo, 'data': quando, 'citacoes': ['+' + c for c in cits]}
    if onde:
        e['lugar'] = '+' + onde
    if desc:
        e['descricao'] = desc
    if '+' + quem in L['familias']:
        e['familia'] = '+' + quem
    else:
        e['pessoas'] = {'+' + quem: 'principal'}
    for p, papel_ in (outros or {}).items():
        e.setdefault('pessoas', {})['+' + p] = papel_
    L['eventos'][f'+e{len(L["eventos"]) + 1}'] = e


BATISMO = ('Aos vinte e tres dias do mez de outubro de mil oito centos noventa e oito, nesta igreja de Santa Invenção do Monte, '
           'baptizei solemnemente um individuo do sexo masculino a quem dei o nome de Joaquim, que nasceu no dia quatro do dito mez, '
           'filho legitimo de Manoel Serralva, lavrador, e de Anna do Carmo, naturaes desta freguezia. Neto paterno de Antonio Serralva '
           'e Thereza Vidalonga, e materno de avós incognitos. Foi padrinho Thomaz Serralva, solteiro, tio do baptizado, e madrinha '
           'Rita Vidalonga, viuva. E para constar lavrei este assento, que assigno. O parocho, Bento Imaginario.')
CASAMENTO = ('Aos doze de fevereiro de mil oito centos noventa e cinco, na igreja de Santa Invenção do Monte, compareceram os '
             'nubentes Manoel Serralva, de vinte e seis annos, solteiro, lavrador, filho legitimo de Antonio Serralva e de Thereza '
             'Vidalonga, e Anna do Carmo, de vinte e dois annos, exposta, creada nesta freguezia, os quaes recebi por marido e mulher. '
             'Foram testemunhas Thomaz Serralva, lavrador, e Simão Vidalonga, moleiro. O parocho, Bento Imaginario.')
NASC = ('Aos nove dias do mez de março de mil novecentos e trinta e dois, nesta Vila Faz de Conta, compareceu Joaquim Serralva, '
        'portuguez, commerciante, e declarou que no dia sete do corrente, às cinco horas, em sua casa à rua do Meio, nasceu uma '
        'criança do sexo masculino, a quem deu o nome de Otavio, filho legitimo delle declarante e de Rosa Campoverde, brasileira. '
        'Avós paternos Manoel Serralva e Anna do Carmo; maternos Theodoro Campoverde e Maria Rita.')
CASAM2 = ('Aos trinta de julho de mil novecentos e vinte e nove, em Vila Faz de Conta, receberam-se em matrimonio Joaquim Serralva, '
          'de trinta annos, natural de Portugal, filho de Manoel Serralva e Anna do Carmo, e Rosa Campoverde, de vinte e quatro annos, '
          'natural desta vila, filha de Theodoro Campoverde e de Maria Rita.')
IRACEMA = ('Aos dois de junho de mil novecentos e quarenta, em Porto Imaginário, compareceu Josefa Valmorim, solteira, costureira, e '
           'declarou que no dia trinta de maio nasceu uma criança do sexo feminino, de nome Iracema, filha natural da declarante.')


def dados():
    lugar('monte', 'Santa Invenção do Monte, Portugal (fictício)', 40.42, -7.95)
    lugar('vila', 'Vila Faz de Conta, Brasil (fictício)', -20.35, -45.1)
    lugar('porto', 'Porto Imaginário, Brasil (fictício)', -22.6, -47.4)
    lugar('serra', 'São Nunca da Serra, Brasil (fictício)', -18.9, -47.6)
    fonte('bat', 'Paróquia de Santa Invenção do Monte, livro de batismos 9', 'Paróquia fictícia', publicacao='Arquivo Imaginário')
    fonte('cas', 'Paróquia de Santa Invenção do Monte, livro de casamentos 4', 'Paróquia fictícia', publicacao='Arquivo Imaginário')
    fonte('rcv', 'Registro civil de Vila Faz de Conta, nascimentos', 'Cartório fictício')
    fonte('rcp', 'Registro civil de Porto Imaginário, nascimentos', 'Cartório fictício')
    fonte('casv', 'Paróquia de Vila Faz de Conta, casamentos 2', 'Paróquia fictícia')
    fonte('des', 'Lista de desembarque do vapor Miragem', 'Porto fictício', publicacao='Relação de imigrantes, 1921')
    fonte('jor', 'Jornal «O Fantasioso»', 'Vila Faz de Conta')
    fonte('rel', 'Relato de Beatriz Serralva', 'Entrevista à família')
    fonte('arv', 'Árvore on-line «Família Ribafonte e parentes»', 'Usuário fictício')
    fonte('obi', 'Registro civil de Vila Faz de Conta, óbitos', 'Cartório fictício')
    cita('cbat', 'bat', 'folha 31, imagem 34', '23/10/1898', 4, 'original primario direta', BATISMO, ('batismo-joaquim-1898.jpg', 'Batismo de Joaquim Serralva, 1898'))
    cita('ccas', 'cas', 'folha 12, imagem 14', '12/02/1895', 3, 'original secundario direta', CASAMENTO, ('casamento-manuel-ana-1895.jpg', 'Casamento de Manuel e Ana, 1895'))
    cita('cman', 'bat', 'livro anterior (7), folha 88', '14/06/1868', 2, 'original primario indireta',
         'Manoel, filho legitimo de Antonio Serralva e de Thereza Vidalonga, nasceu a trinta e um de maio de mil oito centos sessenta e oito.',
         obs='Há outro Manuel Serralva, batizado em 1871, filho de outro António. A escolha está explicada na conclusão sobre os pais de Manuel.')
    cita('cota', 'rcv', 'livro 6, folha 40, termo 77', '09/03/1932', 4, 'original primario direta', NASC, ('nascimento-otavio-1932.jpg', 'Nascimento de Otávio Serralva, 1932'))
    cita('cjr', 'casv', 'folha 71', '30/07/1929', 3, 'original secundario direta', CASAM2)
    cita('cdes', 'des', 'linha 118', '19/09/1921', 3, 'original secundario direta',
         'SERRALVA, Joaquim, 22 annos, solteiro, portuguez, lavrador, sabe ler. Procedencia: Santa Invenção. Destino: Vila Faz de Conta.',
         ('desembarque-miragem-1921.jpg', 'Lista de desembarque do vapor Miragem, 1921'))
    cita('cjor', 'jor', 'ano 14, número 702, página 3', '18/11/1969', 2, 'autoral desconhecido direta',
         'Faleceu no dia 15 o comerciante Joaquim Serralva, aos 71 anos, natural de Portugal. Deixa viúva d. Rosa e o filho Otávio.',
         ('jornal-joaquim-1969.jpg', 'Notícia da morte de Joaquim Serralva, 1969'))
    cita('cira', 'rcp', 'livro 11, folha 5, termo 9', '02/06/1940', 4, 'original primario direta', IRACEMA, ('nascimento-iracema-1940.jpg', 'Nascimento de Iracema Valmorim, 1940'))
    fonte('cer', 'Certidões da família, registro civil (nascimentos)', 'Cartórios fictícios')
    for k, ref, d in (('ccla', 'certidão de Clara', '1996'), ('cdav', 'certidão de Davi', '1999'), ('cmar', 'certidão de Marcos', '1965'), ('chel', 'certidão de Helena', '1968')):
        cita(k, 'cer', ref, d, 4, 'original primario direta')
    cita('cluc', 'obi', 'livro 31, folha 90', '2015', 3, 'original secundario direta', 'Lúcia Pedraluz Serralva, viúva, filha de Amadeu Pedraluz e de Zulmira Fontenova. Declarante: Beatriz Serralva, filha.')
    cita('crel', 'rel', 'conversa gravada', '10/01/2026', 2, 'autoral secundario direta', obs='Beatriz conta o que ouviu do pai, Otávio.')
    cita('carv', 'arv', 'sem indicar documento', '', 1, 'arvore desconhecido direta', obs='Incerto: a árvore não cita documento.')
    cita('cobi', 'obi', 'livro 9, folha 2', '04/08/1980', 3, 'original secundario direta', 'Rosa Serralva, viúva, de setenta e cinco anos, filha de Teodoro Campoverde e de Maria Rita. Declarante: Otávio Serralva, filho.')

    pessoa('clara', 'Clara', 'Ribafonte Serralva', 'F', 'crel', vivo=True)
    pessoa('davi', 'Davi', 'Ribafonte Serralva', 'M', 'crel', vivo=True)
    pessoa('marcos', 'Marcos', 'Serralva', 'M', 'crel', vivo=True)
    pessoa('helena', 'Helena', 'Ribafonte', 'F', 'crel', vivo=True)
    pessoa('otavio', 'Otávio', 'Serralva', 'M', 'cota')
    pessoa('lucia', 'Lúcia', 'Pedraluz', 'F', 'crel')
    pessoa('bento', 'Bento', 'Ribafonte', 'M', 'crel')
    pessoa('iracema', 'Iracema', 'Valmorim', 'F', 'cira')
    pessoa('joaquim', 'Joaquim', 'Serralva', 'M', 'cbat', 'cdes', notas=['Emigrou em 1921 e abriu um armazém em Vila Faz de Conta.'])
    pessoa('rosa', 'Rosa', 'Campoverde', 'F', 'cjr', outros_nomes=[{'nome': 'Rosa', 'sobrenome': 'Serralva', 'citacoes': ['+cobi']}])
    pessoa('amadeu', 'Amadeu', 'Pedraluz', 'M', 'crel')
    pessoa('zulmira', 'Zulmira', 'Fontenova', 'F', 'crel')
    pessoa('firmino', 'Firmino', 'Ribafonte', 'M', 'carv')
    pessoa('celeste', 'Celeste', 'Moinhavel', 'F', 'carv')
    pessoa('josefa', 'Josefa', 'Valmorim', 'F', 'cira')
    pessoa('manuel', 'Manuel', 'Serralva', 'M', 'ccas', 'cbat', outros_nomes=[{'nome': 'Manoel', 'sobrenome': 'Serralva', 'citacoes': ['+cbat']}])
    pessoa('ana', 'Ana', 'do Carmo', 'F', 'ccas', 'cbat', notas=['Exposta (criança deixada aos cuidados da paróquia) e criada na freguesia.'])
    pessoa('teodoro', 'Teodoro', 'Campoverde', 'M', 'cjr', 'cota')
    pessoa('mrita', 'Maria Rita', '', 'F', 'cjr', 'cota')
    pessoa('vicente', 'Vicente', 'Ribafonte', 'M', 'carv')
    pessoa('francisca', 'Francisca', 'Belarmonte', 'F', 'carv')
    pessoa('antonio', 'António', 'Serralva', 'M', 'ccas', 'cman')
    pessoa('teresa', 'Teresa', 'Vidalonga', 'F', 'ccas', 'cman')
    pessoa('tomas', 'Tomás', 'Serralva', 'M', 'cbat', notas=['Padrinho de Joaquim em 1898, onde é chamado tio do batizado.'])
    pessoa('beatriz', 'Beatriz', 'Serralva', 'F', 'crel', vivo=True)

    familia('f1', 'marcos', 'helena', clara='ccla', davi='cdav')
    familia('f2', 'otavio', 'lucia', marcos='cmar', beatriz='crel')
    familia('f3', 'bento', 'iracema', helena='chel')
    familia('f4', 'joaquim', 'rosa', otavio='cota cjor')
    familia('f5', 'amadeu', 'zulmira', lucia='cluc')
    familia('f6', 'firmino', 'celeste', bento='carv')
    familia('f7', None, 'josefa', iracema='cira')
    familia('f8', 'manuel', 'ana', joaquim='cbat cjr')
    familia('f9', 'teodoro', 'mrita', rosa='cjr cobi')
    familia('f10', 'vicente', 'francisca', firmino='carv')
    familia('f11', 'antonio', 'teresa', manuel='ccas cman', tomas='cbat')

    N, O, C = 'Nascimento', 'Óbito', 'Casamento'
    for q, d, l, c in (('clara', '1996', 'porto', 'crel'), ('davi', '1999', 'porto', 'crel'), ('marcos', '1965', 'vila', 'crel'),
                       ('beatriz', '1970', 'vila', 'crel'), ('helena', '1968', 'porto', 'crel'), ('otavio', '07/03/1932', 'vila', 'cota'),
                       ('lucia', 'c. 1937', 'serra', 'crel'), ('bento', '1935', 'porto', 'crel'), ('iracema', '30/05/1940', 'porto', 'cira'),
                       ('joaquim', '04/10/1898', 'monte', 'cbat'), ('rosa', 'c. 1905', 'vila', 'cjr'), ('amadeu', 'c. 1909', 'serra', 'crel'),
                       ('firmino', '1901', '', 'carv'), ('manuel', '31/05/1868', 'monte', 'cman'), ('ana', 'c. 1873', 'monte', 'ccas'),
                       ('vicente', '1870', '', 'carv')):
        evento(N, q, d, l, c)
    evento('Batismo', 'joaquim', '23/10/1898', 'monte', 'cbat', outros={'tomas': 'Padrinho'})
    evento('Batismo', 'manuel', '14/06/1868', 'monte', 'cman')
    for q, d, l, c in (('otavio', '2004', 'vila', 'crel'), ('lucia', '2015', 'vila', 'cluc'), ('bento', '2010', 'porto', 'crel'),
                       ('iracema', '2019', 'porto', 'crel'), ('joaquim', '15/11/1969', 'vila', 'cjor'), ('rosa', '03/08/1980', 'vila', 'cobi'),
                       ('firmino', '1958', '', 'carv'), ('manuel', 'depois de 1898', '', 'cbat')):
        evento(O, q, d, l, c)
    evento(C, 'f8', '12/02/1895', 'monte', 'ccas', outros={'tomas': 'Testemunha'})
    evento(C, 'f4', '30/07/1929', 'vila', 'cjr')
    evento(C, 'f2', '1962', 'vila', 'crel')
    evento(C, 'f3', 'c. 1965', 'porto', 'crel')
    evento('Imigração', 'joaquim', '19/09/1921', 'porto', 'cdes', desc='Vapor Miragem')
    evento('Ocupação', 'joaquim', '1932', 'vila', 'cota', desc='Comerciante')
    evento('Ocupação', 'josefa', '1940', 'porto', 'cira', desc='Costureira')
    return {**{k: v for k, v in L.items()}, 'titulo': 'Família Serralva (exemplo fictício)', 'raizes': ['+clara'], 'motivo': 'família de mentira'}


PONTAS = {   # chave -> o que se sabe, próximo passo, achado e validação, revisto
    'I0022+I0023': ('Citados no casamento do filho, em 1895, e no batismo do neto, em 1898.', 'Ler os casamentos de Santa Invenção de 1855 a 1868.', 'Encontrado por Claude em 2026-01-12. Validado por Clara em 2026-01-13.', '2026-01-13'),
    'I0017': ('Exposta, criada na freguesia. O batismo do filho diz «avós incógnitos».', 'Procurar o livro de expostos de 1872 a 1874.', 'Encontrado por Claude em 2026-01-12.', '2026-01-13'),
    'I0018+I0019': ('Pais de Rosa no casamento dela e avós no registro de Otávio.', 'Pedir ao cartório o casamento deles, por volta de 1900.', '—', '2026-01-15'),
    'I0008:pai': ('O registro de 1940 traz só a mãe.', 'Ler o batismo de Iracema em Porto Imaginário. Tratar com cuidado: é assunto da família.', 'Encontrado por Claude em 2026-01-14.', '2026-01-15'),
    'I0015': ('Costureira e solteira em 1940.', 'Procurar o óbito de Josefa, que pode trazer os pais.', '—', '2026-01-15'),
    'I0011+I0012': ('Citados no óbito da filha, em 2015.', 'Pedir a certidão de casamento deles em São Nunca da Serra, por volta de 1935.', '—', '2026-01-15'),
    'I0014': ('Só uma árvore on-line, sem documento.', 'Pedir a certidão de óbito de Bento (2010) para confirmar a mãe.', '—', '2026-01-15'),
    'I0020+I0021': ('Só uma árvore on-line, sem documento.', 'Antes de subir, confirmar que Firmino é pai de Bento.', '—', '2026-01-15'),
}
ELOS = """| Manuel Serralva (I0016) filho de António e Teresa (I0022+I0023) | Há dois Manuel Serralva batizados em 1868 e 1871 | Óbito de Manuel com o nome da mulher e dos pais | I0022+I0023 |
| Bento (I0007) filho de Firmino (I0013) e Celeste (I0014) | Só uma árvore on-line | Certidão de óbito de Bento, 2010 | I0014, I0020+I0021 |
"""
NOTAS = {
 'conclusoes/pais-de-manuel-serralva.md': """# Quem eram os pais de Manuel Serralva (I0016)?

**Conclusão:** Manuel, casado em 1895 com Ana do Carmo, é o filho de António Serralva e Teresa Vidalonga batizado em 1868. · **Certeza:** provável · **Data e autor:** 2026-01-13, Claude e Clara

## Buscas feitas

| Conjunto que poderia responder | Lido? | Resultado, ou por que não foi lido |
|---|---|---|
| Batismos de Santa Invenção, 1860 a 1880 | sim | Dois Manuel Serralva: 1868 e 1871 |
| Casamentos, 1890 a 1900 | sim | O de 1895 diz os pais e a idade |
| Óbitos, 1898 a 1940 | não | O arquivo ainda não publicou as imagens |

## Evidências

| Documento | O que diz | Fonte | Informante | Evidência |
|---|---|---|---|---|
| Casamento de 1895, folha 12 | 26 anos, filho de António e Teresa Vidalonga | original | secundário | direta |
| Batismo de 1868, livro 7, folha 88 | Filho de António e Teresa Vidalonga | original | primário | indireta |
| Batismo de 1871, livro 7, folha 131 | Filho de António Serralva e Luzia Brandoval | original | primário | negativa |

## Conflitos

Nenhum entre o casamento e o batismo de 1868: 26 anos em fevereiro de 1895 leva a nascimento entre 1868 e 1869.

## Raciocínio

O outro Manuel tem mãe com outro nome e teria 23 anos em 1895. O padrinho do neto, Tomás Serralva, é chamado tio e também foi testemunha do casamento.

## O que mudaria a conclusão

Um óbito do Manuel de 1868 ainda criança, ou um segundo filho de António e Teresa com o mesmo nome.
""",
 'pesquisas/serralva-de-santa-invencao.md': """# Serralva de Santa Invenção do Monte, 1868 a 1898

**Aberta em:** 2026-01-10 · **Situação:** respondida

## Pessoas citadas nos documentos

| Nome | Papel | Evento | Data | Lugar | Parentesco | Documento |
|---|---|---|---|---|---|---|
| Thomaz Serralva | testemunha | casamento de Manuel e Ana | 1895 | Santa Invenção | — | casamentos 4, folha 12 |
| Simão Vidalonga | testemunha | casamento de Manuel e Ana | 1895 | Santa Invenção | — | casamentos 4, folha 12 |
| Thomaz Serralva | padrinho | batismo de Joaquim | 1898 | Santa Invenção | tio do batizado | batismos 9, folha 31 |
| Rita Vidalonga | madrinha | batismo de Joaquim | 1898 | Santa Invenção | — | batismos 9, folha 31 |
| Simão Vidalonga | padrinho | batismo de Manuel | 1868 | Santa Invenção | — | batismos 7, folha 88 |

Simão Vidalonga aparece no batismo de 1868 e no casamento de 1895. É um indício de que se trata do mesmo Manuel, e não uma prova.
""",
 'historias/a-viagem-de-joaquim.md': """---
titulo: A viagem de Joaquim
estado: revisado
pessoas: I0009, I0010, I0005
resumo: De lavrador em Santa Invenção a comerciante em Vila Faz de Conta.
data: 2026-01-15
autor: Claude
---
Joaquim Serralva nasceu em 4 de outubro de 1898 em Santa Invenção do Monte. O pai era lavrador.

Em 19 de setembro de 1921 ele desembarcou do vapor Miragem. A lista diz que tinha 22 anos, era solteiro, sabia ler e ia para Vila Faz de Conta.

Oito anos depois casou-se ali com Rosa Campoverde. Em 1932, ao registrar o filho Otávio, já se declarou comerciante. **Não sabemos** por que escolheu aquela vila: nenhum documento lido até agora cita parentes no destino.
""",
 'curiosidades/o-sobrenome-de-ana.md': """---
titulo: O sobrenome de Ana
estado: revisado
pessoas: I0017
resumo: «Do Carmo» não veio dos pais.
tema: nome
tom: triste
data: 2026-01-12
autor: Claude
---
O casamento de 1895 diz que Ana era exposta, isto é, foi deixada ainda bebê aos cuidados da paróquia. «Do Carmo» deve ser um nome de devoção. Procurar uma família Carmo não levaria aos pais dela.
""",
 'lugares/santa-invencao.md': """---
lugar: P0001
estado: revisado
resumo: A freguesia inventada de onde veio Joaquim.
data: 2026-01-12
autor: Claude
---
Este lugar não existe. Numa família de verdade, esta nota contaria o que era a freguesia na época e diria de onde veio cada informação.
"""}
COBERTURA = """| Santa Invenção do Monte | Batismos, livro 7 | Batismos | 1860 | 1880 | 1 a 210 | sim | Dois Manuel Serralva, 1868 e 1871 |
| Santa Invenção do Monte | Batismos, livro 9 | Batismos | 1895 | 1901 | 1 a 60 | não | Joaquim, 1898 |
| Santa Invenção do Monte | Casamentos, livro 4 | Casamentos | 1890 | 1900 | 1 a 48 | sim | Manuel e Ana, 1895 |
| Vila Faz de Conta | Nascimentos, livro 6 | Nascimentos | 1931 | 1933 | 1 a 120 | sim | Otávio, 1932 |
| Porto Imaginário | Óbitos, livro 2 | Óbitos | 1941 | 1955 | 1 a 90 | não | Nada sobre Josefa Valmorim |
"""
BUSCAS = "| 2026-01-14 | Índice de óbitos fictício | Josefa Valmorim | Josefa/Jozefa, Valmorim/Balmorim, 1940–1990 | «Silva» trouxe 312 | zero | Livros de 1956 em diante |\n"
DIARIO = """
## 2026-01-15

- Beatriz contou a história da família; o relato entrou com confiança 2.
- Aberto: o pai de Iracema e o óbito de Josefa.

## 2026-01-12

- Lidos os batismos do livro 9. Achado o de Joaquim, com os avós paternos.
"""


def main():
    shutil.rmtree(EX, ignore_errors=True)
    arvore.preparar(EX, None)
    manuscrito('batismo-joaquim-1898.jpg', ['Nº 27', 'Joaquim'], BATISMO, 1, '1898')
    manuscrito('casamento-manuel-ana-1895.jpg', ['Nº 3', 'Manoel', 'Serralva', 'e Anna', 'do Carmo'], CASAMENTO, 2, '1895')
    manuscrito('nascimento-otavio-1932.jpg', ['Termo 77', 'Otavio'], NASC, 3)
    manuscrito('nascimento-iracema-1940.jpg', ['Termo 9', 'Iracema'], IRACEMA, 4)
    datilografado('desembarque-miragem-1921.jpg', 'VAPOR MIRAGEM — RELAÇÃO DE PASSAGEIROS', [
        '19 de setembro de 1921', '', '116  BRANDOVAL, Luzia      41  viuva     portugueza',
        '117  IMAGINARIO, Pedro     19  solteiro  portuguez', '118  SERRALVA, Joaquim     22  solteiro  portuguez  lavrador',
        '     sabe ler. Procedencia: Santa Invenção', '     Destino: Vila Faz de Conta', '119  VIDALONGA, Rosaura    30  casada    portugueza'], 5)
    datilografado('jornal-joaquim-1969.jpg', 'O FANTASIOSO', ['Vila Faz de Conta, 18 de novembro de 1969', '', 'NECROLOGIA', '',
        'Faleceu no dia 15 o comerciante Joaquim Serralva, aos 71 anos, natural de Portugal. Deixa viúva d. Rosa e o filho Otávio.'], 6, SERIFA)
    a, _ = al.aplicar(al.vazia(), dados())
    if not arvore.gravar_conferido(a, EX):
        sys.exit(1)
    shutil.rmtree(EX / 'copias', ignore_errors=True)
    for n, t in NOTAS.items():
        (EX / 'notas' / n).write_text(t, encoding='utf-8')
    f = EX / 'PONTAS.md'
    linhas = []
    for l in f.read_text(encoding='utf-8').splitlines():
        c = l.split(' | ')
        k = c[0].lstrip('| ')
        if l.startswith('| I') and k in PONTAS:
            l = ' | '.join(c[:4] + list(PONTAS[k])) + ' |'
        linhas.append(l)
    t = '\n'.join(linhas) + '\n' + ELOS
    f.write_text(t.replace('A definir.', 'Pedir a certidão de óbito de Bento Ribafonte (2010), que deve dizer os pais.'), encoding='utf-8')
    for n, t in (('COBERTURA.md', COBERTURA), ('BUSCAS.md', BUSCAS), ('DIARIO.md', DIARIO)):
        with (EX / n).open('a', encoding='utf-8') as g:
            g.write(t)
    (EX / 'transcricoes/batismo-joaquim-1898.md').write_text(
        '# Batismo de Joaquim, 1898 (batismos 9, folha 31)\n\n- **Imagem:** documentos/batismo-joaquim-1898.jpg\n- **Alcance:** integral\n'
        f'- **Lido por:** Claude, 2026-01-12\n- **Conferido por:** Clara, 2026-01-13\n\n## Transcrição literal\n\n{BATISMO}\n', encoding='utf-8')
    (EX / 'LEIA-ME.md').write_text('# Exemplo\n\nTudo aqui é inventado: pessoas, lugares, documentos e imagens. Serve para conhecer o site '
                                   'e como modelo de notas. A sua família fica em `minha-familia/`.\n', encoding='utf-8')
    arvore.atualizar_pontas(al.ler(EX), EX, True)


if __name__ == '__main__':
    al.utf8()
    main()
