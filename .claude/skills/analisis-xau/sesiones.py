#!/usr/bin/env python3
"""Resumen rápido del paquete de la rama `ultimo` (uso: sesiones.py CARPETA)."""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

MAD = ZoneInfo('Europe/Madrid')


def main(carpeta):
    est = json.load(open(os.path.join(carpeta, 'estado.json'), encoding='utf-8'))
    velas = json.load(open(os.path.join(carpeta, 'reciente_1m.json'), encoding='utf-8'))
    ahora = dt.datetime.now(MAD)
    act = est.get('actualizado_madrid')
    if act:
        edad = ahora - dt.datetime.strptime(act, '%Y-%m-%d %H:%M').replace(tzinfo=MAD)
        print('Paquete actualizado %s (hace %.1f h)' % (act, edad.total_seconds() / 3600))
    v = [(dt.datetime.fromtimestamp(r[0] / 1000, MAD), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in velas]
    if not v:
        print('Sin velas recientes')
        return
    ult = v[-1][0]
    hoy, ayer = ult.date(), None
    for t, *_ in reversed(v):
        if t.date() < hoy:
            ayer = t.date()
            break

    def tramo(nombre, dia, h0, h1):
        sel = [x for x in v if x[0].date() == dia and h0 <= x[0].strftime('%H:%M') < h1]
        if not sel:
            print('%s: sin datos' % nombre)
            return
        hi, lo = max(x[2] for x in sel), min(x[3] for x in sel)
        o, c = sel[0][1], sel[-1][4]
        print('%s: máx %.2f mín %.2f rango %.2f, %.2f→%.2f (%s)' % (
            nombre, hi, lo, hi - lo, o, c, 'alcista' if c > o else 'bajista' if c < o else 'plano'))

    if ayer:
        tramo('EE. UU. ayer 15:30–22:00', ayer, '15:30', '22:00')
        tramo('Noche (ayer 22:00–24:00)', ayer, '22:00', '24:00')
    tramo('Asia hoy desde 01:00', hoy, '01:00', '09:00')
    tramo('Hoy 09:00 en adelante', hoy, '09:00', '24:00')
    print('Última vela %s · cierre %.2f' % (ult.strftime('%Y-%m-%d %H:%M'), v[-1][4]))
    print('Niveles:', json.dumps(est.get('niveles', {}), ensure_ascii=False))
    h1 = (est.get('indicadores') or {}).get('1h') or {}
    print('ATR 1h: %s · RSI 1h: %s' % (h1.get('atr14'), h1.get('rsi14')))
    print('Lecturas:', ', '.join(est.get('lecturas') or []))


if __name__ == '__main__':
    main(sys.argv[1])
