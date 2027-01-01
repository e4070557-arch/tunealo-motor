import sys,threading,functools,os,io
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler as H
from playwright.sync_api import sync_playwright
from PIL import Image
class Q(H):
    def log_message(s,*a):pass
sv=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory='juego'));threading.Thread(target=sv.serve_forever,daemon=True).start()
TH='/home/claude/tunealo-motor/motor3d/node_modules/three';FT='/home/claude/tunealo-motor/motor3d/node_modules/@fontsource/lilita-one/files/lilita-one-latin-400-normal.woff2'
def rt(r):
    u=r.request.url
    if 'three@' in u:r.fulfill(path=TH+'/'+u.split('three@0.180.0/')[1],content_type='text/javascript')
    elif 'fonts.googleapis' in u:r.fulfill(body="@font-face{font-family:'Lilita One';src:url(https://fonts.gstatic.com/l.woff2)}",content_type='text/css')
    else:r.fulfill(path=FT,content_type='font/woff2',headers={'access-control-allow-origin':'*'})
p=sync_playwright().start();b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
def abre(w=405,h=720,q='?prueba=1'):
    g=b.new_page(viewport={'width':w,'height':h});g.on('console',lambda m:m.type=='error' and print('CONSOLA',m.text[:300]));g.on('pageerror',lambda e:print('ERROR',str(e)[:400]))
    for d in('**/cdn.jsdelivr.net/**','**/fonts.g*/**'):g.route(d,rt)
    g.goto(f'http://127.0.0.1:{sv.server_port}/index.html{q}');g.wait_for_function('window.JUEGO',timeout=60000);g.evaluate("JUEGO.pausa=true;document.getElementById('inicio').remove()");return g
def av(g,s,paso=.05):g.evaluate(f"(()=>{{for(let i=0;i<{int(s/paso)};i++)JUEGO.tic({paso})}})()")
def foto(g):g.evaluate("JUEGO.tic(.001)");return Image.open(io.BytesIO(g.screenshot(type='jpeg',quality=90)))
def hoja(L,o,c=6):
    w,h=L[0].size;M=Image.new('RGB',(w*c,h*-(-len(L)//c)));[M.paste(x,(i%c*w,i//c*h)) for i,x in enumerate(L)];M.save(o,quality=85)
