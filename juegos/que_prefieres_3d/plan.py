import json
D=json.load(open('voz/dur.json'));t=0;seg=[]
# fracción de la frase en que empieza «…o B»
I=[('1',['CABEZA GIGANTE'],['BRAZOS DE','3 METROS'],'q1',.58),('2',['QUE LLUEVA PIZZA'],['QUE NIEVE HELADO'],'q2',.5),('3',['VOLAR','A UN PALMO DEL SUELO'],['CORRER RAPIDÍSIMO','PERO SOLO HACIA ATRÁS'],'q3',.36),('4',['SER DIMINUTO'],['SER GIGANTE'],'q4',.5),('5',['1 MILLÓN DE €','PERO TE SIGUE UNA GALLINA'],['NADA','PERO TRANQUILO'],'q5',.86)]
GT={'1':[[300,390,.5,'¡PLOF!'],[785,1560,.25,'¡HELICÓPTERO!']],'2':[[290,420,.2,'¡PLAF!'],[790,1350,.2,'¡CHOF!']],'3':[[760,420,.5,'¡QUÉ LENTO!'],[790,1560,.32,'¡AAAY!']],'4':[[300,400,.28,'¡UY!'],[830,1330,.5,'¡PUM!']],'5':[[790,420,.42,'¡COCOCÓ!'],[255,1320,.4,'¿¡OTRA!?']]}
for n,A,B,v,f in I:
    d=D[v];a=t;q=a+.12+d+.02;g=q+1.45;b=g+1.15;s=dict(n=n,A=A,B=B,a=round(a,3),b=round(b,3),q=round(q,3),g=round(g,3),t2=round(.12+d*f,3),v=v,gt=GT[n])
    if n=='5':s['gal']=round(.12+d*.42,3)
    seg.append(s);t=b
seg.append(dict(fin=1,a=round(t,3),b=round(t+3.0,3),v='cta'));json.dump(dict(DUR=round(t+3.0,3),seg=seg),open('plan.json','w'),ensure_ascii=False)
print([(s['a'],s['b']) for s in seg])
