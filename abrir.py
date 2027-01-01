#!/usr/bin/env python3
"""Abre o site da árvore no navegador. Só este computador enxerga o endereço.

    python abrir.py                 # a sua família (minha-familia/)
    python abrir.py --exemplo       # a família de mentira, para conhecer o site
    python abrir.py --so-gerar      # gera e sai, sem abrir nada

O site é refeito sozinho quando a página é recarregada e algo mudou na árvore ou nas notas.
"""
from __future__ import annotations

import argparse
import hashlib
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import threading
import urllib.request
from urllib.parse import unquote, urlsplit
import webbrowser

RAIZ = Path(__file__).resolve().parent
PRECISA = ('PIL', 'pypdfium2')
# Tabela própria: no Windows o registro às vezes diz que .js é texto, e o navegador se recusa a rodar.
TIPOS = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
         '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.jpg': 'image/jpeg',
         '.png': 'image/png', '.tif': 'image/tiff', '.pdf': 'application/pdf', '.txt': 'text/plain; charset=utf-8',
         '.otf': 'font/otf', '.ttf': 'font/ttf'}
PORTA = 8765


def garantir_bibliotecas() -> None:
    """Na primeira vez, instala em .venv/ as duas bibliotecas que o site usa e recomeça por lá."""
    if all(importlib.util.find_spec(m) for m in PRECISA):
        return
    py = RAIZ / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if Path(sys.prefix).resolve() == (RAIZ / '.venv').resolve() or not py.exists():
        print('Preparando o site pela primeira vez. Precisa de internet e leva um ou dois minutos…', flush=True)
    try:
        if not py.exists():
            subprocess.run([sys.executable, '-m', 'venv', str(RAIZ / '.venv')], check=True)
        pronto = subprocess.run([str(py), '-c', 'import ' + ', '.join(PRECISA)], capture_output=True).returncode == 0
        if not pronto:
            subprocess.run([str(py), '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check',
                            '-r', str(RAIZ / 'requirements.txt')], check=True)
            subprocess.run([str(py), '-c', 'import ' + ', '.join(PRECISA)], check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f'Não consegui preparar o site: {e}\nAbra esta pasta no Claude e diga: «o abrir.py não preparou o site».')
    try:
        sys.exit(subprocess.run([str(py), str(RAIZ / 'abrir.py'), *sys.argv[1:]]).returncode)
    except KeyboardInterrupt:
        sys.exit(0)


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != 'nt'       # no Windows, reusar deixaria dois programas na mesma porta


def fazer_atendente(pasta: Path, nomes: set, marca: str):
    import gerar
    trava = threading.Lock()

    class Atendente(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def responder(self, codigo: int, tipo: str, corpo: bytes, guardar: bool = False) -> None:
            self.send_response(codigo)
            for k, v in (('Content-Type', tipo), ('Content-Length', str(len(corpo))), ('X-Content-Type-Options', 'nosniff'),
                         ('Referrer-Policy', 'no-referrer'), ('X-Frame-Options', 'DENY'),
                         ('Cache-Control', 'private, max-age=31536000, immutable' if guardar else 'no-store')):
                self.send_header(k, v)
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(corpo)

        def pagina(self, codigo: int, titulo: str, texto: str) -> None:
            self.responder(codigo, TIPOS['.html'], f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>{titulo}</title>'
                           f'<body style="font:18px/1.6 system-ui;max-width:40em;margin:3em auto;padding:0 1em"><h1>{titulo}</h1>{texto}'.encode())

        def do_GET(self) -> None:
            # Sem isto, uma página da internet poderia ler a árvore usando um nome que aponta para este computador.
            if (self.headers.get('Host') or '').lower() not in nomes:
                return self.pagina(403, 'Endereço não permitido', '<p>Abra pelo endereço que apareceu na janela do programa.</p>')
            url = urlsplit(self.path)
            caminho = unquote(url.path).lstrip('/') or 'index.html'
            if caminho == 'identidade':
                return self.responder(200, TIPOS['.txt'], marca.encode())
            if caminho == 'index.html' and url.query != 'antiga':
                try:
                    with trava:
                        gerar.gerar(pasta)
                except Exception as e:                       # a pessoa precisa ver o problema, seja qual for
                    antiga = '<p><a href="/?antiga">Abrir a última versão que funcionou</a></p>' if gerar.current(pasta / 'site') else ''
                    return self.pagina(500, 'A árvore tem um problema', f'<p>O site não pôde ser atualizado. Copie a mensagem abaixo e mostre ao Claude.</p>'
                                       f'<pre style="white-space:pre-wrap">{html.escape(str(e) or repr(e))}</pre>{antiga}')
            base = gerar.current(pasta / 'site')
            alvo = (base / caminho).resolve() if base else None
            if not alvo or not alvo.is_relative_to(base.resolve()) or not alvo.is_file() or alvo.suffix not in TIPOS:
                return self.pagina(404, 'Não encontrado', '<p><a href="/">Voltar ao início</a></p>')
            self.responder(200, TIPOS[alvo.suffix], alvo.read_bytes(), guardar=caminho.startswith('media/') or 'v=' in url.query and alvo.suffix == '.json')

        do_HEAD = do_GET

    return Atendente


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'):
            s.reconfigure(encoding='utf-8', errors='replace')
    if sys.version_info < (3, 10):
        sys.exit('É preciso o Python 3.10 ou mais novo: https://www.python.org/downloads/')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--exemplo', action='store_true', help='mostra a família fictícia')
    ap.add_argument('--so-gerar', action='store_true')
    ap.add_argument('--sem-navegador', action='store_true')
    ap.add_argument('--porta', type=int, default=PORTA)
    ap.add_argument('--nome', action='append', default=[], help='outro nome aceito, para quem usa «tailscale serve» (docs/EXTRAS.md)')
    o = ap.parse_args()
    pasta = RAIZ / ('exemplo' if o.exemplo else 'minha-familia')
    if not (pasta / 'arvore.json').exists():
        print('Ainda não há uma árvore aqui.\nAbra esta pasta no Claude e diga: «Vamos começar.»\nPara conhecer o site, use o ABRIR-EXEMPLO.')
        return 1
    garantir_bibliotecas()
    sys.path.insert(0, str(RAIZ / 'app'))
    import gerar
    try:
        gerar.gerar(pasta)
    except (OSError, ValueError, KeyError) as e:
        print(f'O site não pôde ser atualizado: {e}', file=sys.stderr)
        if o.so_gerar:
            return 2
    if o.so_gerar:
        print(gerar.current(pasta / 'site'))
        return 0
    marca = 'genealogia-' + hashlib.sha256(str(pasta).encode()).hexdigest()[:16]
    for porta in range(o.porta, o.porta + 10):
        endereco = f'http://127.0.0.1:{porta}/'
        nomes = {f'127.0.0.1:{porta}', f'localhost:{porta}', *(n.lower() for n in o.nome)}
        try:
            servidor = Servidor(('127.0.0.1', porta), fazer_atendente(pasta, nomes, marca))
            break
        except OSError:
            try:
                with urllib.request.urlopen(endereco + 'identidade', timeout=2) as r:
                    if r.read(200).decode('ascii', 'replace') == marca:
                        print(f'O site já está aberto em {endereco}')
                        if not o.sem_navegador:
                            webbrowser.open(endereco)
                        return 0
            except (OSError, ValueError):
                pass
    else:
        print('Nenhuma porta livre. Reinicie o computador e tente de novo.', file=sys.stderr)
        return 2
    print(f'Site aberto em {endereco}\nDeixe esta janela aberta enquanto usa o site. Para fechar, feche a janela.', flush=True)
    if not o.sem_navegador:
        threading.Timer(0.5, webbrowser.open, [endereco]).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
