from prueba import *
g=abre();L=[];g.evaluate("window.SINR=1")
for n in 'Marcos Sofi_23 Adri Iker'.split():g.evaluate(f"JUEGO.suceso({{tipo:'comentario',texto:'hola',nombre:'{n}',id:'{n}'}})")
g.evaluate("JUEGO.suceso({tipo:'regalo',monedas:1,n:5,nombre:'Lucía',id:'l'})");av(g,8);g.evaluate("window.SINR=0");L.append(foto(g));g.evaluate("JUEGO.suceso({tipo:'regalo',monedas:99,n:1,nombre:'Noa',id:'n'})");av(g,1);L.append(foto(g));g.click('#abre');g.wait_for_timeout(500);L.append(foto(g))
g.evaluate("window.SINR=1");err=0
# aguante: 40 minutos de directo con mucha gente
for k in range(480):
    g.evaluate("""(()=>{const r=Math.random;for(let i=0;i<6;i++){const n='u'+(r()*40|0);JUEGO.suceso({tipo:'like',n:10,nombre:n,id:n})}const n='u'+(r()*40|0);JUEGO.suceso({tipo:'comentario',texto:r()<.3?'verde':'hola',nombre:n,id:n});if(r()<.4)JUEGO.suceso({tipo:'regalo',monedas:[1,1,1,5,30,99,299,1000][r()*8|0],n:1+(r()*3|0),nombre:n,id:n})})()""");av(g,5,.05)
print(g.evaluate("[JUEGO.G.pts,JUEGO.G.piezas,JUEGO.vuelo()?.f,document.getElementById('record').textContent]"));g.evaluate("window.SINR=0");L.append(foto(g));hoja(L,'h3.jpg',4)
