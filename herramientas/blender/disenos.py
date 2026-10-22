# Diseño 3D de cada personaje para Blender (MPFB): lo que no está en su ficha del juego y sale de mirar sus fotos.
# Los colores (piel, pelo, neopreno) se leen de js/datos/personajes.js; aquí va la complexión, el peinado, la barba,
# los accesorios y, si la foto de la cara está de frente, dónde están sus ojos en img/personajes/<id>/cara.jpg (256×320).
#
#   cuerpo: valores de MPFB de 0 a 1 (sexo 1 = hombre, edad 0,5 ≈ 25 años y 0,8 ≈ 55, musculo, peso, altura)
#   piel:   textura base de MakeHuman (luego se tiñe al color de piel de la ficha)
#   pelo:   peinado del paquete de MakeHuman (None = calvo)
#   barba:  None, 'sombra' (de pocos días), 'perilla' o 'poblada'
#   gafas, gorra, casco: accesorios
#   ojos_foto: ((x, y) del ojo que sale a la izquierda de la foto, (x, y) del de la derecha), o None si la foto no sirve

HOMBRE_JOVEN = 'skins/young_caucasian_male/young_caucasian_male.mhmat'
HOMBRE_MEDIO = 'skins/middleage_caucasian_male/middleage_caucasian_male.mhmat'
HOMBRE_NEGRO = 'skins/young_african_male/young_african_male.mhmat'
MUJER_JOVEN = 'skins/young_caucasian_female/young_caucasian_female.mhmat'

DISENOS = {
    # calvo, alto y fibroso; piel oscura
    'akeny':   dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.65, peso=0.4, altura=0.65), piel=HOMBRE_NEGRO, pelo=None, barba=None, ojos_foto=None),
    # melena larga morena y barba; delgado (la foto de la cara está de perfil)
    'alex':    dict(cuerpo=dict(sexo=1, edad=0.45, musculo=0.55, peso=0.4, altura=0.5), piel=HOMBRE_JOVEN, pelo='long01', barba='poblada', ojos_foto=None),
    # joven y delgado, pelo corto (foto oscura y borrosa)
    'blanco':  dict(cuerpo=dict(sexo=1, edad=0.4, musculo=0.5, peso=0.35, altura=0.5), piel=HOMBRE_JOVEN, pelo='short04', barba=None, ojos_foto=None),
    # fuerte, pelo negro corto, barba negra poblada y gafas de sol en su foto
    'bruno':   dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.8, peso=0.55, altura=0.5), piel=HOMBRE_JOVEN, pelo='short04', barba='poblada', ojos_foto=((75, 142), (189, 142))),
    # rubia con melena larga
    'froskin': dict(cuerpo=dict(sexo=0, edad=0.45, musculo=0.5, peso=0.4, altura=0.45), piel=MUJER_JOVEN, pelo='long01', barba=None, ojos_foto=None),
    # calvo con barba poblada, robusto
    'gallu':   dict(cuerpo=dict(sexo=1, edad=0.55, musculo=0.65, peso=0.7, altura=0.5), piel=HOMBRE_JOVEN, pelo=None, barba='poblada', ojos_foto=None),
    # canoso, mayor y fibroso
    'gutty':   dict(cuerpo=dict(sexo=1, edad=0.8, musculo=0.65, peso=0.4, altura=0.55), piel=HOMBRE_MEDIO, pelo='short04', barba='sombra', ojos_foto=((60, 114), (144, 109))),
    # pelo moreno corto
    'josenl':  dict(cuerpo=dict(sexo=1, edad=0.55, musculo=0.55, peso=0.55, altura=0.5), piel=HOMBRE_JOVEN, pelo='short04', barba='sombra', ojos_foto=((50, 102), (129, 104))),
    # pelo despeinado, barba de pocos días; gafas de sol en su foto
    'jowi':    dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.6, peso=0.5, altura=0.5), piel=HOMBRE_JOVEN, pelo='short01', barba='sombra', ojos_foto=((70, 127), (177, 109))),
    # pelo rizado, barba poblada y gafas de sol; robusto
    'juanp':   dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.6, peso=0.65, altura=0.5), piel=HOMBRE_JOVEN, pelo='afro01', barba='poblada', ojos_foto=None),
    # casco rojo y gafas de sol; perilla
    'krre':    dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.65, peso=0.5, altura=0.5), piel=HOMBRE_JOVEN, pelo='short04', barba='perilla', ojos_foto=((55, 75), (169, 75))),
    # melena castaña, sonriente, delgado
    'litos':   dict(cuerpo=dict(sexo=1, edad=0.45, musculo=0.6, peso=0.4, altura=0.55), piel=HOMBRE_JOVEN, pelo='long01', barba='sombra', ojos_foto=((82, 149), (164, 149))),
    # casco blanco y barba (la foto de la cara está tapada por el casco)
    'raul':    dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.6, peso=0.55, altura=0.5), piel=HOMBRE_JOVEN, pelo='short04', barba='poblada', ojos_foto=None),
    # muy joven, pelo rizado, sin neopreno
    'ruben':   dict(cuerpo=dict(sexo=1, edad=0.35, musculo=0.5, peso=0.35, altura=0.5), piel=HOMBRE_JOVEN, pelo='afro01', barba=None, ojos_foto=((75, 134), (164, 129))),
    # gorra, gafas de espejo, perilla canosa y melena
    'xitano':  dict(cuerpo=dict(sexo=1, edad=0.75, musculo=0.5, peso=0.5, altura=0.5), piel=HOMBRE_MEDIO, pelo='long01', barba='perilla', ojos_foto=((55, 40), (164, 40))),
}
