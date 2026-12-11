# Publicación prevista · ficha del plan (motor v2 beta) + costes reales

**Rama:** `local/h-ficha-costes`, que parte de producción `e5e9752` (`local/g-publicacion`).
**Decisión del usuario (03/12/2026):** publicar la ficha **y** los costes reales.

## Qué incluye

### 1 · Costes reales en todos los cierres (de la rama `e`, `cost_model.py`)

Perfil Kraken EEA para perpetuos: maker 0,02 %, taker 0,05 %.

| Concepto | Qué se cobra |
|---|---|
| Entrada a mercado | taker |
| Entrada LIMIT ejecutada | maker |
| Cierre por TP | maker |
| Cierre por SL, manual o fin de concurso | taker |
| Funding | Histórico de Binance del mismo par mientras la operación está abierta (aproximación) |
| Deslizamiento del SL | Si el precio ya ha atravesado el nivel cuando el worker lo detecta, se cierra al precio observado |

- `final_pnl` pasa a ser **neto** en los cierres nuevos.
- El bruto y el desglose se guardan en las columnas nuevas `gross_pnl`, `fee_pnl`, `funding_pnl`, `cost_model_version` y `cost_details_json`.
- **Las operaciones ya cerradas no cambian:** conservan su `final_pnl` bruto, con las columnas nuevas vacías.

### 2 · Ficha del plan · beta (motor v2, fase 1)

En cada análisis, debajo de las probabilidades del motor actual:
- neto en el TP y en el SL;
- % del capital en riesgo y comisiones;
- % de aciertos necesario para no perder;
- beneficio/riesgo tras costes;
- tamaño para arriesgar un 1 %;
- avisos de cálculo.

**Detalles técnicos:**
- `decision_kit.py` es una copia byte a byte de `trading_lab/lab/decision_kit.py`, con prueba de hash. `decision_sheet.py` la adapta al simulador.
- **Sin llamadas nuevas a Binance:** el funding sale del propio análisis (`last_settled_funding_rate`).
- **Unos 1,4 kB por análisis** dentro de `analysis_json`, que ya ocupa unos 176 kB por análisis.
- **Si la ficha falla, el análisis sigue igual:** devuelve `available: false`.

## Qué NO incluye

- **Cambios en cómo operan los bots del concurso.** Siguen como hoy: ×10, dimensionado v4 y objetivo de 20/25 USDT **bruto**. El ×2 y el dimensionado v5 se quedan en la rama `e`.
- **Límite ×2 para usuarios.** Siguen pudiendo usar hasta ×10; la ficha avisa por encima de ×2. Está pendiente de tu decisión.
- Probabilidad de toque a 24 h (fase 2).

## Efecto visible a tener en cuenta

- **Los bots del concurso pasan a mostrar resultados netos**, igual que los usuarios. Es lo justo para el concurso.
- **Ese resultado baja.** Con las cifras de septiembre a noviembre, el bruto era +486 USDT y el neto estimado −525 USDT.
- **No cambia ninguna decisión de los bots,** solo su contabilidad.
- Su objetivo de 20/25 USDT sigue siendo bruto, así que **un TP "mínimo" dejará algo menos neto.**

## Pruebas

- Costes: `tests/test_cost_model_20261203.py`. Se han quitado de la rama `e` las pruebas del ×2 de los bots, porque aquí no aplican.
- Ficha: `tests/test_decision_sheet.py`, 7 pruebas. Coincide con `cost_model`, encuentra el funding real y nunca rompe el análisis.
- Ajustadas a resultado neto: `test_security_fixes_20261204.py`, `test_operation_worker.py`, `test_operation_observation_learning.py` y `test_limit_lifecycle_runtime.py`.
- **Batería completa (03/12):** 1.348 correctas. Fallan las mismas 36 pruebas heredadas de producción y ninguna nueva.
  - La única diferencia fue `test_limit_production_analysis`: contaba las consultas a la base de datos y la ficha añade lecturas del capital. Se ha ajustado para contar solo escrituras y comprobar que la ficha está presente.
- **Prueba local real** con PostgreSQL temporal y precios de Binance: análisis BTC LONG 24 h con ×10.
  - La ficha aparece en el panel con neto TP 43,77, SL −24,55 (comprobado a mano) y punto de equilibrio 35,9 %.
  - Aparecen los avisos de riesgo 2,5 % y ×10.

## Orden de publicación (cada paso con autorización expresa)

1. **Aplicar en Supabase la migración** `supabase/migrations/20261203090000_operation_cost_model.sql`.
   - Solo añade 5 columnas que admiten vacío.
   - Es **obligatoria antes del despliegue:** web y worker comprueban esas columnas al arrancar y se niegan a servir sin ellas.
   - Comprobado el 03/12: hoy no existen.
2. **Subir `local/h-ficha-costes` a `main`** (avance limpio desde `e5e9752`). Railway despliega web y worker.
3. **Comprobar:**
   - arranque de web y worker;
   - un análisis con su ficha;
   - el primer cierre con `cost_model_version` relleno;
   - el laboratorio de bots sigue funcionando.

**Vuelta atrás:**
- Revertir el commit en `main`.
- Las columnas nuevas pueden quedarse: el código anterior las ignora.
- Los cierres hechos con costes conservan su desglose.
