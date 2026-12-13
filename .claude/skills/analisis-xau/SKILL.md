---
name: analisis-xau
description: Análisis intradía del oro (XAU/USD) con el método del usuario — niveles, indicadores, sesiones y setups con 3 TP en hora de Madrid, calculados con el capital real N10. Úsalo cuando el usuario pida «analiza el oro», «setups de hoy», «qué hace el XAU», revisar un nivel o recalcular setups con sus precios de Revolut.
---

# Análisis XAU (sesión manual)

Versión interactiva del informe de las 07:00. La fuente de verdad del método es el documento
`prompts/informe_manana` de la base del Simulador de señales XAU
(https://claude.ai/artifact/48SD7N9Jc4pYogFr3T9ELU): si cambia, manda lo de allí.

## Pasos

1. **Datos del gráfico** (no descargues de Binance: la red lo bloquea):
   ```bash
   git -C "$CLAUDE_PROJECT_DIR" fetch -q origin ultimo
   T=$(mktemp -d); git -C "$CLAUDE_PROJECT_DIR" archive FETCH_HEAD | tar -x -C "$T"
   python3 "$CLAUDE_PROJECT_DIR/.claude/skills/analisis-xau/sesiones.py" "$T"
   ```
   El script imprime la antigüedad del paquete, los niveles, las sesiones (Asia de hoy desde la 01:00,
   EE. UU. de ayer 15:30–22:00, movimiento nocturno), el ATR horario y las `lecturas`.
   Mira solo `graficos/xau_1h.png` y `xau_15m.png` con Read. Si el paquete tiene más de 3 h, dilo y no inventes.
2. **Capital**: lee el documento más reciente de la colección `manual` del simulador (`saldo_real_usd`).
   Todos los importes se calculan con ese capital (N10, la cuenta real).
3. **Contexto** (solo si el usuario lo pide o hace falta): pocas búsquedas WebSearch en modo standard
   (Fed, rentabilidades a 10 años, dólar, calendario de hoy en hora de Madrid, Brent).
   Cada dato con su efecto en el oro: «alcista/bajista/neutral — porque…».
4. **Setups** (4–6, al menos una compra y una venta, que no se contradigan):
   - Activación de uno de cuatro tipos: orden límite, vela de rechazo (15 min/1 h), ruptura con retest, ruptura a mercado.
   - Margen 30 % a favor de tendencia en nivel fuerte, 20 % rango o contra tendencia con confirmación, 10 % rupturas contra tendencia.
   - SL más allá del nivel con 1–1,5 × ATR horario; TP1≈1R, TP2≈2R, TP3≈3R, cada TP 1–3 $ antes del nivel.
   - Onzas = margen × 20 / entrada; cada TP cierra un tercio. Da pérdida si salta el SL y ganancia con los 3 TP.
   - Línea «versión manual N10»: 2–5 lotes, SL ≤ 15 $, TP 10–25 $.
   - Todo cerrado antes de las 22:30; sin entradas 5–15 min alrededor de datos importantes.
5. **No guardes** señales en el simulador salvo que el usuario lo pida expresamente; si lo pide,
   sigue el formato de `senales` de `prompts/informe_manana` (con `if_version` si ya existe el día).

Estilo: español de España, directo, conclusión primero, formato para móvil.
Aviso final breve: Revolut puede diferir unos dólares del índice de Binance; no es asesoramiento.
