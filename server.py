import http.server
import json
import os
import sys
import time
import random
import string
from datetime import datetime

PORT = 3000
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cadastros.json')
HTML_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')

def ler_cadastros():
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def salvar_cadastro(registro):
    lista = ler_cadastros()
    lista.append(registro)
    # Escrita atômica: grava em .tmp e renomeia
    tmp = DATA_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(lista, f, ensure_ascii=False, indent=2)
    # No Windows, rename falha se destino existe — remove primeiro
    if os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)
    os.rename(tmp, DATA_FILE)
    return len(lista)

def gerar_id():
    ts = int(time.time() * 1000)
    rand = ''.join(random.choices(string.ascii_lowercase + string.digits, k=5))
    return f"{ts:x}{rand}"

class Handler(http.server.BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        # Log limpo
        msg = format % args
        if '200' in msg or '304' in msg:
            return  # Não loga requests normais de GET
        print(f"  {msg}")

    def _respond(self, code, content_type, body):
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ('/', '/index.html'):
            with open(HTML_FILE, 'r', encoding='utf-8') as f:
                html = f.read()
            self._respond(200, 'text/html; charset=utf-8', html)

        elif self.path == '/total':
            total = len(ler_cadastros())
            self._respond(200, 'application/json', json.dumps({'total': total}))

        elif self.path == '/cadastros':
            dados = ler_cadastros()
            body = json.dumps({'total': len(dados), 'cadastros': dados}, ensure_ascii=False, indent=2)
            self._respond(200, 'application/json; charset=utf-8', body)

        else:
            self._respond(404, 'text/plain', 'Não encontrado')

    def do_POST(self):
        if self.path == '/cadastro':
            length = int(self.headers.get('Content-Length', 0))
            raw = self.rfile.read(length).decode('utf-8')

            try:
                dados = json.loads(raw)
            except json.JSONDecodeError:
                self._respond(400, 'application/json', json.dumps({'erro': 'JSON inválido'}))
                return

            # Validação server-side
            campos = ['nome', 'telefone', 'idade', 'cidade', 'bairro', 'curso']
            for c in campos:
                if not dados.get(c):
                    self._respond(400, 'application/json',
                        json.dumps({'erro': f'Campo obrigatório faltando: {c}'}))
                    return

            agora = datetime.now()
            registro = {
                'id': gerar_id(),
                'nome': str(dados['nome']).strip(),
                'telefone': str(dados['telefone']).strip(),
                'idade': int(dados['idade']),
                'cidade': str(dados['cidade']).strip(),
                'bairro': str(dados['bairro']).strip(),
                'curso': str(dados['curso']).strip(),
                'dataHora': agora.strftime('%d/%m/%Y, %H:%M:%S'),
                'timestamp': int(agora.timestamp() * 1000)
            }

            total = salvar_cadastro(registro)
            print(f"  ✅ #{total} — {registro['nome']} | {registro['curso']}")

            self._respond(200, 'application/json',
                json.dumps({'sucesso': True, 'total': total, 'registro': registro}, ensure_ascii=False))
        else:
            self._respond(404, 'text/plain', 'Não encontrado')

if __name__ == '__main__':
    # Garante que o JSON existe
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            f.write('[]')

    server = http.server.HTTPServer(('0.0.0.0', PORT), Handler)

    print('')
    print('╔══════════════════════════════════════════╗')
    print('║   🎓 PROZ EDUCAÇÃO — Coleta de Dados     ║')
    print('╠══════════════════════════════════════════╣')
    print(f'║   Abra no navegador:                     ║')
    print(f'║   👉 http://localhost:{PORT}               ║')
    print('║                                          ║')
    print('║   Dados salvos em: cadastros.json        ║')
    print('║   Ctrl+C para parar o servidor           ║')
    print('╚══════════════════════════════════════════╝')
    print('')

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n  Servidor encerrado.')
        server.server_close()
