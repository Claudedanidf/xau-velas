#!/usr/bin/env python3
"""Comprueba la calidad de las velas y los indicadores del repositorio.

Uso:
  python3 scripts/validar_datos.py                 # revisa todos los días
  python3 scripts/validar_datos.py velas/2026-12-11.json indicadores/2026-12-11.json ...

Sale con código 1 si encuentra algún error (y lo anota en el resumen de GitHub Actions).
"""
import datetime as dt
import glob
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

MADRID = ZoneInfo('Europe/Madrid')
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_MOV_1M = 0.03          # una vela de 1 minuto que mueve más de un 3 % es sospechosa
CIERRE_MIN = dt.time(22, 30)  # el día debe llegar al menos a las 22:30 de Madrid
EURUSD_RANGO = (0.8, 1.6)

RE_VELAS = re.compile(r'^\d{4}-\d{2}-\d{2}\.json$')
RE_IND = re.compile(r'^\d{4}-\d{2}-\d{2}(_\d{4})?\.json$')


def madrid(ms):
    return dt.datetime.fromtimestamp(ms / 1000, MADRID)


def validar_velas(ruta):
    errores, avisos = [], []
    nombre = os.path.basename(ruta)
    fecha = nombre[:10]
    try:
        d = json.load(open(ruta, encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        return ['%s: no es un JSON válido (%s)' % (nombre, e)], avisos
    if not isinstance(d, list) or not d:
        return ['%s: no contiene velas' % nombre], avisos
    previo = None
    for i, r in enumerate(d):
        try:
            t = int(r[0])
            o, h, l, c = (float(x) for x in r[1:5])
        except Exception:  # noqa: BLE001
            errores.append('%s: vela %d con formato incorrecto' % (nombre, i))
            continue
        hora = madrid(t).strftime('%Y-%m-%d %H:%M')
        if min(o, h, l, c) <= 0:
            errores.append('%s: precio no positivo a las %s' % (nombre, hora))
        if not (l <= min(o, c) and max(o, c) <= h):
            errores.append('%s: OHLC incoherente a las %s' % (nombre, hora))
        if o and abs(c / o - 1) > MAX_MOV_1M:
            errores.append('%s: movimiento de %.1f %% en un minuto a las %s' % (nombre, (c / o - 1) * 100, hora))
        if previo is not None:
            salto = (t - previo) // 60000
            if salto <= 0:
                errores.append('%s: vela repetida o desordenada a las %s' % (nombre, hora))
            elif salto > 1:
                errores.append('%s: faltan %d minuto(s) antes de las %s' % (nombre, salto - 1, hora))
        previo = t
    ini, fin = madrid(int(d[0][0])), madrid(int(d[-1][0]))
    if ini.strftime('%Y-%m-%d') > fecha:
        errores.append('%s: la primera vela (%s) es posterior al inicio del día' % (nombre, ini))
    if fin.strftime('%Y-%m-%d') != fecha:
        errores.append('%s: la última vela es de otro día (%s)' % (nombre, fin.strftime('%Y-%m-%d %H:%M')))
    elif fin.time() < CIERRE_MIN:
        errores.append('%s: el día termina a las %s, antes de las 22:30' % (nombre, fin.strftime('%H:%M')))

    base = ruta[:-5]
    eur = base + '_eurusd.json'
    if not os.path.exists(eur):
        errores.append('%s: falta %s' % (nombre, os.path.basename(eur)))
    else:
        try:
            usd = float(json.load(open(eur, encoding='utf-8'))['rates']['USD'])
            if not EURUSD_RANGO[0] <= usd <= EURUSD_RANGO[1]:
                errores.append('%s: cambio EUR/USD fuera de rango (%s)' % (os.path.basename(eur), usd))
        except Exception as e:  # noqa: BLE001
            errores.append('%s: no se puede leer el cambio (%s)' % (os.path.basename(eur), e))
    if not os.path.exists(base + '_fuente.txt'):
        avisos.append('%s: falta %s_fuente.txt' % (nombre, fecha))
    return errores, avisos


def validar_indicadores(ruta):
    nombre = os.path.basename(ruta)
    try:
        d = json.load(open(ruta, encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        return ['%s: no es un JSON válido (%s)' % (nombre, e)], []
    errores = ['%s: falta el campo «%s»' % (nombre, k) for k in ('fecha', 'niveles', 'indicadores') if k not in d]
    if d.get('fecha') and d['fecha'] != nombre[:10]:
        errores.append('%s: el campo fecha (%s) no coincide con el nombre' % (nombre, d['fecha']))
    for tf in ('5m', '15m', '1h'):
        if tf not in (d.get('indicadores') or {}):
            errores.append('%s: faltan los indicadores de %s' % (nombre, tf))
    precio = (d.get('niveles') or {}).get('precio_ultimo')
    if not isinstance(precio, (int, float)) or precio <= 0:
        errores.append('%s: precio_ultimo no válido (%r)' % (nombre, precio))
    return errores, []


def main(rutas):
    if not rutas:
        rutas = sorted(glob.glob(os.path.join(RAIZ, 'velas', '*.json')) + glob.glob(os.path.join(RAIZ, 'indicadores', '*.json')))
    errores, avisos, revisados = [], [], 0
    for r in rutas:
        nombre, carpeta = os.path.basename(r), os.path.basename(os.path.dirname(os.path.abspath(r)))
        if not os.path.exists(r):
            continue  # archivo borrado en el push
        if carpeta == 'velas' and RE_VELAS.match(nombre):
            e, a = validar_velas(r)
        elif carpeta == 'indicadores' and RE_IND.match(nombre):
            e, a = validar_indicadores(r)
        else:
            continue
        revisados += 1
        errores += e
        avisos += a
    lineas = ['## Validación de datos XAU', '', 'Archivos revisados: %d' % revisados, '']
    lineas += ['- ❌ ' + x for x in errores] + ['- ⚠️ ' + x for x in avisos]
    if not errores and not avisos:
        lineas.append('Todo correcto.')
    texto = '\n'.join(lineas)
    print(texto)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(texto + '\n')
    for x in errores:
        print('::error::' + x)
    return 1 if errores else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
