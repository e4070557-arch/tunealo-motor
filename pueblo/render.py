"""python3 render.py pNN LANG s t1 t2…  (hoja en pNN/hoja_LANG.jpg)  |  pNN LANG r [segundos]  (vídeo entero; repite hasta «fin»)  |  pNN LANG une"""
import sys,time,base64,io,os,subprocess,threading,functools,json
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler as S
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));PU=ROOT+'/pueblo';ep,lg=sys.argv[1:3];DD=f'{PU}/{ep}';sys.argv=[sys.argv[0]]+sys.argv[3:];SG=f'{DD}/seg_{lg}';os.makedirs(SG,exist_ok=True)
DUR=json.load(open(f'{DD}/plan_{lg}.json'))['DUR'];NF=int(DUR*30)
if sys.argv[1]=='r' and len(sys.argv)<4:  # dos procesos a la vez
    m=NF//180*90;lim=sys.argv[2] if len(sys.argv)>2 else '540';ps=[subprocess.Popen([sys.executable,__file__,ep,lg,'r',str(a),str(z),lim]) for a,z in((0,m),(m,NF))];c=[p.wait() for p in ps];print('fin' if not any(c) else 'repite la orden');sys.exit(max(c))
if sys.argv[1]=='une':
    L=sorted(x for x in os.listdir(SG) if x.startswith('s') and 'tmp' not in x);assert len(L)==-(-NF//90),(len(L),NF);open(SG+'/l.txt','w').write(''.join(f"file '{x}'\n" for x in L));o=f'{DD}/PUEBLO_{ep[1:]}_{lg}.mp4'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',SG+'/l.txt','-i',f'{DD}/mix_{lg}.wav','-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-14:TP=-1.5','-ar','44100','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',o],check=True)
    q=subprocess.run(['ffprobe','-v','error','-select_streams','v','-count_frames','-show_entries','stream=nb_read_frames,width,height,duration','-of','json',o],capture_output=True,text=True);print(q.stdout);sys.exit()
class H(S):
    def log_message(s,*a):pass
    extensions_map={**S.extensions_map,'.js':'text/javascript'}
sv=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=ROOT));threading.Thread(target=sv.serve_forever,daemon=True).start()
p=sync_playwright().start();b=p.chromium.launch();g=b.new_page();err=[]
g.on('pageerror',lambda e:err.append(str(e)));g.on('console',lambda m:err.append(m.text) if m.type=='error' and '404' not in m.text else None)
g.goto(f'http://127.0.0.1:{sv.server_port}/'+f'pueblo/index.html?ep={ep}&lang={lg}')
for _ in range(600):
    if err:sys.exit('ERR '+'\n'.join(err)[:1500])
    if g.evaluate('!!window.ready'):break
    time.sleep(.1)
def fr(t):
    d=g.evaluate('t=>window.frame(t)',t)
    if err:sys.exit('ERR '+'\n'.join(err)[:1500])
    return base64.b64decode(d.split(',')[1])
if sys.argv[1]=='s':
    from PIL import Image
    ts=[float(x) for x in sys.argv[2:]];t0=time.time();im=[Image.open(io.BytesIO(fr(t))).resize((360,640)) for t in ts];print(round((time.time()-t0)/len(ts),2),'s/f')
    o=Image.new('RGB',(360*5,640*((len(im)+4)//5)))
    for i,x in enumerate(im):o.paste(x,(i%5*360,i//5*640))
    o.save(f'{DD}/hoja_{lg}.jpg',quality=85)
else:
    a,z,out,lim=int(sys.argv[2]),int(sys.argv[3]),SG,time.time()+int(sys.argv[4])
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
