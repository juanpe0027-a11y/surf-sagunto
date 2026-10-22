// Saca las fichas de los personajes (CHARS de js/datos/personajes.js) como JSON, para el guion de Blender.
//   node herramientas/blender/fichas.mjs > fichas.json
import { readFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const RAIZ = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const src = await readFile(resolve(RAIZ, 'js/datos/personajes.js'), 'utf8');
const ini = src.indexOf('export const CHARS = ['), fin = src.indexOf('\n];', ini);
const CHARS = new Function('return ' + src.slice(ini + 'export const CHARS = '.length, fin + 3))();   // solo datos: números, textos y listas
console.log(JSON.stringify(Object.fromEntries(CHARS.map(c => [c.id, c])), null, 1));
