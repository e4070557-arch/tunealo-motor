import sys,time,base64,io,os,subprocess,threading,functools,json
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler as S
from playwright.sync_api import sync_playwright
class H(S):
    def log_message(s,*a):pass
    extensions_map={**S.extensions_map,'.js':'text/javascript'}
sv=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory='/home/claude/casa'));threading.Thread(target=sv.serve_forever,daemon=True).start()
p=sync_playwright().start();b=p.chromium.launch();g=b.new_page();err=[]
g.on('pageerror',lambda e:err.append(str(e)));g.on('console',lambda m:err.append(m.text) if m.type=='error' and '404' not in m.text else None)
g.goto(f'http://127.0.0.1:{sv.server_port}/'+os.environ.get('PG','index.html')+'')
for _ in range(600):
    if err:sys.exit('ERR '+'\n'.join(err)[:1500])
    if g.evaluate('!!window.ready'):break
    time.sleep(.1)
def fr(t):
    d=g.evaluate('t=>window.frame(t)',t)
    if err:sys.exit('ERR '+'\n'.join(err)[:1500])
    return base64.b64decode(d.split(',')[1])
if sys.argv[1]=='m':
    open('mini.png','wb').write(base64.b64decode(g.evaluate('window.mini()').split(',')[1]));b.close();p.stop();sys.exit()
if sys.argv[1]=='s':
    from PIL import Image
    ts=[float(x) for x in sys.argv[2:]];t0=time.time();im=[Image.open(io.BytesIO(fr(t))).resize((960,540)) for t in ts];print(round((time.time()-t0)/len(ts),2),'s/f')
    o=Image.new('RGB',(1920,540*((len(im)+1)//2)))
    for i,x in enumerate(im):o.paste(x,(i%2*960,i//2*540))
    o.save('hoja.jpg',quality=85)
else:
    a,z,out,lim=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],time.time()+9000
    for s in range(a,z,90):
        f=f'{out}/s{s:05d}.mp4'
        if os.path.exists(f):continue
        ff=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','image2pipe','-c:v','mjpeg','-framerate','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','19','-preset','veryfast',f[:-4]+'.tmp.mp4'],stdin=subprocess.PIPE)
        for k in range(s,min(s+90,z)):
            if time.time()>lim:ff.kill();print('sigue en',s);sys.exit(3)
            ff.stdin.write(fr(k/30+1e-4))
        ff.stdin.close();ff.wait();os.replace(f[:-4]+'.tmp.mp4',f)
    print('fin')
b.close();p.stop()
