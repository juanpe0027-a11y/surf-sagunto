# Diseño 3D de cada personaje para Blender (MPFB): lo que no está en su ficha del juego ni sale de la foto.
# Los colores del neopreno se leen de js/datos/personajes.js; la cara, el pelo, la barba, las gafas y el tono de piel
# salen de su foto (foto_cara.py). Aquí va la complexión, la piel base y, si hace falta, qué foto usar.
#
#   cuerpo: valores de MPFB de 0 a 1 (sexo 1 = hombre, edad 0,5 ≈ 25 años y 0,8 ≈ 55, musculo, peso, altura)
#   piel:   textura base de MakeHuman (luego se tiñe al tono de la foto)
#   foto:   (opcional) qué foto de img/personajes/<id>/ usar; por defecto foto.jpg. Tiene que verse la cara de frente

HOMBRE_JOVEN = 'skins/young_caucasian_male/young_caucasian_male.mhmat'
HOMBRE_MEDIO = 'skins/middleage_caucasian_male/middleage_caucasian_male.mhmat'
HOMBRE_NEGRO = 'skins/young_african_male/young_african_male.mhmat'
MUJER_JOVEN = 'skins/young_caucasian_female/young_caucasian_female.mhmat'

DISENOS = {
    'akeny':   dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.65, peso=0.4, altura=0.65), piel=HOMBRE_NEGRO),    # alto y fibroso
    'alex':    dict(cuerpo=dict(sexo=1, edad=0.45, musculo=0.55, peso=0.4, altura=0.5), piel=HOMBRE_JOVEN),    # delgado (su cara.jpg está de perfil)
    'blanco':  dict(cuerpo=dict(sexo=1, edad=0.4, musculo=0.5, peso=0.35, altura=0.5), piel=HOMBRE_JOVEN),     # joven y delgado
    'bruno':   dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.8, peso=0.55, altura=0.5), piel=HOMBRE_JOVEN),     # fuerte
    'froskin': dict(cuerpo=dict(sexo=0, edad=0.45, musculo=0.5, peso=0.4, altura=0.45), piel=MUJER_JOVEN),
    'gallu':   dict(cuerpo=dict(sexo=1, edad=0.55, musculo=0.65, peso=0.7, altura=0.5), piel=HOMBRE_JOVEN),    # robusto
    'gutty':   dict(cuerpo=dict(sexo=1, edad=0.8, musculo=0.65, peso=0.4, altura=0.55), piel=HOMBRE_MEDIO),    # mayor y fibroso
    'josenl':  dict(cuerpo=dict(sexo=1, edad=0.55, musculo=0.55, peso=0.55, altura=0.5), piel=HOMBRE_JOVEN),
    'jowi':    dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.6, peso=0.5, altura=0.5), piel=HOMBRE_JOVEN),
    'juanp':   dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.6, peso=0.65, altura=0.5), piel=HOMBRE_JOVEN),     # robusto
    'krre':    dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.65, peso=0.5, altura=0.5), piel=HOMBRE_JOVEN),
    'litos':   dict(cuerpo=dict(sexo=1, edad=0.45, musculo=0.6, peso=0.4, altura=0.55), piel=HOMBRE_JOVEN),    # delgado
    'raul':    dict(cuerpo=dict(sexo=1, edad=0.5, musculo=0.6, peso=0.55, altura=0.5), piel=HOMBRE_JOVEN),     # (su cara.jpg está tapada por el casco)
    'ruben':   dict(cuerpo=dict(sexo=1, edad=0.35, musculo=0.5, peso=0.35, altura=0.5), piel=HOMBRE_JOVEN),    # muy joven
    'xitano':  dict(cuerpo=dict(sexo=1, edad=0.75, musculo=0.5, peso=0.5, altura=0.5), piel=HOMBRE_MEDIO),
}
