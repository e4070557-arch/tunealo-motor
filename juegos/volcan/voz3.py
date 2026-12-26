import re
s=open('voz2.py').read()
i=s.index("L=dict(");j=s.index("D=json.load")
s=s[:i]+'L=dict(pille="¡Que no te pille la lava!",podras="¿Podrás pasar los cinco mundos?",detras="¿Qué hay detrás?",descubre="¡Descúbrelo en el vídeo completo!")\n'+s[j:]
exec(s)
