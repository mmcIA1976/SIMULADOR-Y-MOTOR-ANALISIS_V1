# Laboratorio de bots online (rama `local/f-laboratorio-bots`)

**Qué es:** una sección nueva de la app (`/laboratorio-bots`) donde operan en vivo, con **dinero simulado**, bots que siguen las estrategias validadas en el laboratorio local. **No toca** los 3 bots del concurso, las operaciones de los usuarios, el motor de análisis ni ningún exchange real.

## Piezas

| Pieza | Archivo | Qué hace |
|---|---|---|
| Estrategias y simulador | `botlab/strategy_sim.py`, `botlab/strategy_library.py` | **Copias exactas** de `trading_lab/lab/`. La prueba `SyncTests` comprueba que el hash coincide |
| Bots iniciales | `botlab/bots.py` | C1, C1e, C1f, C1e prudente (0,5 %), C1e agresivo (2 %) y C1e con filtro. Más la referencia "mantener BTC" |
| Motor incremental | `botlab/engine.py` | Procesa lo ocurrido desde la última ejecución con las mismas funciones del lab |
| Datos | `botlab/binance.py` | Velas de 5 m cerradas y funding de Binance, con el mismo control de peticiones de la app y prioridad normal |
| Persistencia | `botlab/store.py` + `supabase/migrations/20261204090000_botlab.sql` | Tablas `botlab_*` separadas, con RLS como las demás |
| Ejecutor | `botlab/runner.py` | `python -m botlab.runner`: ejecuta, guarda y termina. Idempotente y con bloqueo para no solaparse |
| API y pantalla | `botlab/api.py`, `botlab.html`, `botlab.js`, 3 líneas en `app.py`, enlace en `index.html` | Solo lectura y con sesión iniciada |

## Garantía de equivalencia con el laboratorio

`tests/test_botlab.py::EquivalenceTests` comprueba lo siguiente:
- Se ejecuta cada bot hora a hora (o cada 3 o 5 horas) con ventanas recortadas, como en producción.
- El resultado se compara con el simulador del lab ejecutado de una vez.
- Se usan datos sintéticos de 170 días con velas que faltan, funding y salidas por giro.

**Resultado: las mismas operaciones.** Solo cambian las últimas cifras decimales de la σ, por las sumas acumuladas en coma flotante.

## Cómo opera

- **Inicio:** los bots empiezan a las **00:00 UTC siguientes** a la primera ejecución, con 1.000 USDT cada uno.
- **Cada ejecución** (propuesta: cada 4 horas):
  - descarga las velas cerradas necesarias (hasta ~74 días);
  - resuelve TP, SL, cierres por tiempo y por giro;
  - toma las decisiones de las 00:00 pendientes;
  - guarda posiciones, capital diario y un registro de la ejecución.
- **Si se retrasa o falla**, la siguiente ejecución lo recalcula todo igual, porque el resultado depende solo de las velas cerradas.
- **Definición congelada:** si alguien cambia en el código la definición de un bot ya existente, el ejecutor no lo modifica y lo registra como conflicto. Para cambiar una estrategia hay que crear un bot nuevo con otro `id`.

## Despliegue (cada paso requiere autorización expresa del usuario)

1. **Migración:** aplicar `supabase/migrations/20261204090000_botlab.sql` en Supabase. Solo crea tablas nuevas.
2. **Web:** desplegar la rama en el servicio web. Añade `numpy==2.3.4` a `requirements.txt` (también se instala en el worker, sin efecto en él).
3. **Ejecutor:** crear en Railway una **tarea programada** (cron) con:
   - el mismo repositorio y rama;
   - comando de inicio `python -m botlab.runner`;
   - programación `7 */4 * * *` (cada 4 horas, en el minuto 7);
   - variable `SUPABASE_DATABASE_URL` (o `DATABASE_URL`), con la misma referencia que usa el worker.
4. **Comprobar** la primera ejecución en `botlab_runs` y en la página `/laboratorio-bots`.

**Marcha atrás:** pausar o borrar la tarea programada. Las tablas `botlab_*` pueden quedarse sin afectar a nada.

## Pruebas realizadas (04/12/2026)

- **`tests/test_botlab.py` (13 pruebas):** equivalencia con el lab, sincronía de código, API con base simulada y utilidades.
- **`tests/test_botlab_postgres.py` (5 pruebas)**, contra un **PostgreSQL 17 real** (clúster temporal local):
  - la migración se aplica dos veces sin errores;
  - 270 ejecuciones reales del ejecutor cada 8 h sobre 3 meses de datos sintéticos;
  - las operaciones guardadas coinciden con el simulador del lab para los 6 bots;
  - estado, capital y ejecuciones son coherentes;
  - repetir una ejecución no cambia nada;
  - la API lee las tablas reales.
  - Solo se activa con `BOTLAB_TEST_DATABASE_URL` apuntando a `localhost`: borra y recrea las tablas `botlab_*`.
- **Batería completa del simulador:** los mismos 36 fallos heredados que en producción limpia (739556d), ninguno nuevo.
- **Revisión visual** de `/laboratorio-bots` con la app local sobre esa base: comparativa, curvas, detalle, posiciones abiertas y cerradas. Corregidos el orden de los bots y la hora de salida, que ahora es la del cierre de la vela, o la apertura en las salidas por giro.

## Pendiente

- Commit local de la rama (con autorización).
- Despliegue según los pasos anteriores, cada uno con autorización expresa.
