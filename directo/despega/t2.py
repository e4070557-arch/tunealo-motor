from prueba import *
g=abre();L=[];g.evaluate("window.SINR=1")
def f():
    g.evaluate("window.SINR=0");L.append(foto(g));g.evaluate("window.SINR=1")
S=lambda j:g.evaluate(f"JUEGO.suceso({j})")
R=lambda m,n=1,q='Lucía':S(f"{{tipo:'regalo',monedas:{m},n:{n},nombre:'{q}',id:'{q}'}}")
av(g,8);f()
for n in 'Marcos Sofi_23 Adri Iker Vera'.split():S(f"{{tipo:'comentario',texto:'hola',nombre:'{n}',id:'{n}'}}")
S("{tipo:'like',n:90,nombre:'Marcos',id:'Marcos'}");R(1,10);av(g,5);f();g.evaluate("JUEGO.G.t=900")
for m,t in((5,1.5),(5,2.6),(5,2.5),(30,3),(30,3.5),(99,3.5),(99,4),(99,4.4),(299,3.5),(299,4),(1000,5.8),(1000,4)):
    R(m,1,'Noa');av(g,.9)
    if m==99 and t==3.5:f()
    n=0
    while not g.evaluate("JUEGO.act()?.fase=='ef'") and n<80:av(g,.1);n+=1
    av(g,t);f();n=0
    while g.evaluate("!!JUEGO.act()") and n<300:av(g,.1);n+=1
R(1,9,'Hugo');av(g,8);f()
g.evaluate("JUEGO.G.t=.01");av(g,3);f();av(g,5);f();av(g,8);f();av(g,24);f();n=0
while g.evaluate("JUEGO.vuelo()?.f=='sube'") and n<99:av(g,.5);n+=1
av(g,3);f();hoja(L,'h2.jpg',7);print(len(L),n)
