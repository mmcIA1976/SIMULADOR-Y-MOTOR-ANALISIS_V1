# Publicación · ficha v2 para usuarios + costes Hyperliquid (11/12/2026)

**Rama:** `local/pub-ficha-v2`, que parte de producción `44bf057`.
- Avance limpio: producción no ha cambiado desde el 09/12.
- 22 commits y 44 archivos cambiados.

**Railway:** web, `operation-worker` y `botlab-runner` despliegan los tres desde `main`. Subir a `main` es desplegar.

## Qué cambia

| | Antes | Después |
|---|---|---|
| Análisis de usuarios | Motor lab.4 con probabilidades | Solo la ficha, en todos los plazos y también en órdenes LIMIT |
| Bots del concurso | lab.4 | Siguen con lab.4 y sus mismas reglas |
| Contabilidad de cierres | Bruto | Neto con costes Hyperliquid (maker 0,015 %, taker 0,045 %), funding y deslizamiento del SL. También para los bots |
| Motor de aprendizaje | Activo | Parado (`LEARNING_ENABLED`, apagado por defecto) |
| Monitores de observación | Dos monitores | Ninguno (`OBSERVATION_MONITOR_ENABLED`, apagado por defecto). Las rutas de escritura responden 410 |
| Cierre manual | 2 días «en observación» | Cerrado del todo (`MANUAL_CLOSED`) |

- **Variables de Railway:** no hay que añadir ninguna; los interruptores nuevos están apagados si no existen.
- **Mantenimiento al arrancar:** sigue desactivado en Railway.

## Estado de producción (consultado el 11/12)

- **Operaciones:** 3 abiertas, todas de usuarios.
  - Al reiniciarse el worker se cerrarán ya con costes netos.
  - Las cerradas antes conservan su resultado bruto.
- **Observación:**
  - Ninguna operación está «en observación».
  - Las 22 sesiones del monitor están terminadas o canceladas.
- **Columnas de costes y `auto_close`:** no existen todavía.

## Pasos (cada uno con autorización expresa)

1. **Migraciones en Supabase, antes de desplegar:**
   - `20261203090000_operation_cost_model.sql`: 5 columnas de costes que admiten vacío.
   - `20261209150000_operation_auto_close.sql`: 1 columna.
   - Solo añaden columnas, y el código actual de producción las ignora.
   - La app también las crearía al arrancar, pero aplicarlas antes evita que la web y el worker compitan por hacerlo.
   - **No se aplica** `20261210120000_observation_ficha_v2_checkpoints.sql`. Sirve solo al monitor de la ficha, que se ha retirado.
2. **Subir a `main`:** `git push origin local/pub-ficha-v2:main`.
   - Es un avance limpio, sin forzar.
   - Railway redespliega los tres servicios. `botlab-runner` no cambia de código.
3. **Comprobar:**
   - Registros de arranque de la web y del worker: sin errores y con el programador de observación en «disabled».
   - Abrir la web y hacer un análisis: sale la ficha, sin probabilidades ni insignia de motor.
   - Primer cierre: `cost_model_version` relleno.
   - Siguiente escaneo de bots: sin errores.
   - Siguiente ejecución de `botlab-runner` (a los :07 de cada 4 h): correcta.
4. **Después: limpieza 7c** con `tools/limpieza_supabase_20261211.sql`, bloque a bloque.

## Vuelta atrás

- **Inmediata:** en Railway, volver al despliegue anterior de cada servicio.
  - Web: `17e6e012`.
  - Worker: `48d18a29`.
  - botlab: `6ad44a3a`.
- **Después:** `git revert` del avance en `main`, sin forzar, para que el próximo despliegue no traiga de vuelta lo nuevo.
- **Las columnas nuevas pueden quedarse:** el código anterior las ignora.
- **Los cierres ya hechos con costes** conservan su desglose.
- Antes de la limpieza 7c la vuelta atrás es completa. **Después no:** el aprendizaje y la observación antiguos quedarían sin datos.

## Pruebas

- **Batería completa (11/12):** 1.409 correctas, 10 omitidas a propósito, 34 fallos. Los 34 ya fallan en producción (36); ninguno nuevo.
- **Pruebas locales de los puntos 1 a 6:**
  - análisis y ficha;
  - orden LIMIT;
  - cierres manuales netos;
  - worker con bots en modo simulado;
  - monitor desactivado.
