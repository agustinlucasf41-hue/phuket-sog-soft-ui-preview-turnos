from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
import datetime,json,sys,webbrowser,urllib.request,threading

PORT=8779
BASE=f'http://127.0.0.1:{PORT}'
HOST=f'127.0.0.1:{PORT}'
HERE=Path(__file__).resolve().parent
CARTA_ASSETS={route:(HERE/name,mime) for route,(name,mime) in {'/carta-logo': ('logo-local.png', 'image/png'), '/fotos/logo-phuket-oscuro.png': ('logo-oscuro.png', 'image/png'), '/carta-momos': ('carta-alpha-momos.svg', 'image/svg+xml'), '/carta-dossier-pad-thai': ('carta-alpha-pad-thai.svg', 'image/svg+xml'), '/carta-dossier-curry-rojo': ('carta-alpha-curry-rojo.svg', 'image/svg+xml'), '/carta-dossier-pannacotta': ('carta-alpha-pannacotta.svg', 'image/svg+xml')}.items()}
PAGE_FILE=HERE/'Phuket Soft UI.html'
SAVE=HERE/'respaldo-aislado.json'
TYPE='respaldo-sistema-operativo-gastronomico'
VERSION='phuket-soft-ui-turnos-8779'
month=datetime.date.today().isoformat()[:7]
empty={'version':0,'cierres':[],'stock':{},'movimientos':[],'recepciones':{},'localCerrado':{}}
data={'lista':[], 'operacion':empty,'sii':None,'integraciones':{'nombre':'Phuket · muestra','version':0,'caja':{},'mapa':{}},'presupuesto':{'version':0,'meses':{}},'cierres':{'informes':[]},'control':[[],empty,{'version':0,'meses':{}}]}
class Preview(BaseHTTPRequestHandler):
    def respond(self,status,body,content_type='application/json; charset=utf-8'):
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        self.send_header('X-DNS-Prefetch-Control','off')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' blob:; style-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'self'")
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def js(self,status,obj):
        self.respond(status,json.dumps(obj,ensure_ascii=False).encode('utf-8'))
    def do_GET(self):
        if self.headers.get('Host')!=HOST:return self.js(403,{'error':'Solo este PC'})
        path=urlsplit(self.path).path
        if path=='/identidad':return self.js(200,{'preview':VERSION})
        if path in ('/turnos/cocina','/turnos/salon'):
            return self.respond(200,(HERE/'Turnos.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/favicon.ico':return self.respond(204,b'','image/x-icon')
        if path=='/carta-comensales':
            try:return self.respond(200,(HERE/'Carta Phuket.html').read_bytes(),'text/html; charset=utf-8')
            except (OSError,ValueError,KeyError):return self.js(503,{'error':'La carta de muestra no está disponible.'})
        if path in CARTA_ASSETS:
            asset,kind=CARTA_ASSETS[path]
            try:return self.respond(200,asset.read_bytes(),kind)
            except OSError:return self.js(404,{'error':'Foto no disponible.'})

        if path=='/':
            start='<script>window.__PH_SERVIDOR=true;</script>'
            if SAVE.exists():
                try:
                    obj=json.loads(SAVE.read_text(encoding='utf-8'))
                    if obj.get('tipo')==TYPE and isinstance(obj.get('datos'),dict):
                        start+='<script>window.__CG_ARCHIVO='+json.dumps(obj,ensure_ascii=True).replace('<','\\u003c')+';</script>'
                except (OSError,ValueError,AttributeError):pass
            return self.respond(200,PAGE_FILE.read_text(encoding='utf-8').replace('</head>',start+'</head>',1).encode('utf-8'),'text/html; charset=utf-8')
        if path.startswith('/compras/') and path[9:] in data:return self.js(200,data[path[9:]])
        self.js(404,{'error':'Esta función no está conectada en la copia de prueba.'})
    def do_POST(self):
        if self.headers.get('Host')!=HOST or self.headers.get('Origin')!=BASE:
            return self.js(403,{'error':'Solo se acepta la vista previa de este PC.'})
        if self.path!='/respaldo':
            return self.js(403,{'error':'Operación desactivada en esta copia de prueba.'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=16*1024*1024:return self.js(413,{'error':'Respaldo demasiado grande.'})
            obj=json.loads(self.rfile.read(n))
            if obj.get('tipo')!=TYPE or not isinstance(obj.get('datos'),dict):
                return self.js(400,{'error':'Respaldo inválido.'})
            with guard:
                tmp=SAVE.with_suffix('.tmp')
                tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')
                tmp.replace(SAVE)
            self.respond(204,b'')
        except (OSError,ValueError,AttributeError):self.js(400,{'error':'No se pudo guardar.'})
    def log_message(self,*_):pass
guard=threading.Lock()
class PreviewServer(ThreadingHTTPServer):
    allow_reuse_address=False
    def server_bind(self):
        if sys.platform=='win32':
            import socket
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()
if __name__=='__main__':
    try:server=PreviewServer(('127.0.0.1',PORT),Preview)
    except OSError:
        if '--open' in sys.argv:
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(BASE+'/identidad',timeout=2) as r:
                    if json.load(r).get('preview')==VERSION:webbrowser.open(BASE+'/#personal')
            except (OSError,ValueError):pass
        raise SystemExit(1)
    if '--open' in sys.argv:threading.Timer(.3,lambda:webbrowser.open(BASE+'/#personal')).start()
    server.serve_forever()
