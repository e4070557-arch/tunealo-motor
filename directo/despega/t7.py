from prueba import *
g=abre();L=[];g.evaluate("window.SINR=1")
def f():
    g.evaluate("window.SINR=0");L.append(foto(g));g.evaluate("window.SINR=1")
for n in 'Marcos Sofi_23 Adri Iker'.split():g.evaluate(f"JUEGO.suceso({{tipo:'comentario',texto:'azul',nombre:'{n}',id:'{n}'}})")
g.evaluate("JUEGO.suceso({tipo:'regalo',monedas:1,n:9,nombre:'Lucía',id:'l'})");g.evaluate("JUEGO.suceso({tipo:'regalo',monedas:5,n:1,nombre:'Noa',id:'n'})");av(g,14);f()
g.evaluate("JUEGO.despega(true)");av(g,5);import sys
TR=g.evaluate("JUEGO.vuelo().tr.map(s=>[s.t,s.d])")
t=0
def hasta(x):
    global t
    n=max(0,round((x-t)/.05));g.evaluate(f"(()=>{{for(let i=0;i<{n};i++)JUEGO.tic(.05)}})()");t+=n*.05
hasta(1.2);f()
for a,d in TR[1:]:
    for k in(.36,.62):
        hasta(a+d*k);g.evaluate("JUEGO.suceso({tipo:'like',n:30,nombre:'Marcos',id:'Marcos'})");f()
hasta(TR[-1][0]+TR[-1][1]+2);f();hasta(t+6);f();hasta(t+14);f();print(g.evaluate("[JUEGO.vuelo()?.f,document.getElementById('record').textContent]"),TR[-1],len(L));hoja(L,'h4.jpg',8)
