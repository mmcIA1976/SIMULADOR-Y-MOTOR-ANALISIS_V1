# Publicación prevista · laboratorio de bots + correcciones de seguridad

**Rama:** `local/g-publicacion` (parte de `local/f-laboratorio-bots`, que parte de producción 739556d).
**Decisión del usuario (04/12/2026):** publicar el laboratorio de bots y **solo** las correcciones de seguridad de la auditoría. **No se modifican los bots del concurso.** Los costes reales (comisiones, funding, deslizamiento del SL) y el ×2 con dimensionado v5 se quedan en la rama `local/e-correcciones-auditoria`, sin publicar.

## Qué incluye

### 1 · Laboratorio de bots (`/laboratorio-bots`)

- Página, API de solo lectura y ejecutor programado.
- Tablas nuevas `botlab_*`.
- Detalle completo en `LABORATORIO_BOTS.md`.

### 2 · Correcciones de seguridad (de la auditoría del 03/12)

| Id | Corrección | Efecto visible |
|---|---|---|
| A1 | El cierre manual usa el precio del servidor (worker), no el que envía el navegador. El precio del cliente queda solo como evidencia | Nadie puede fijarse un beneficio enviando un precio falso. El resultado sigue siendo **bruto**, como hoy |
| A3 | Al arrancar en producción, se niega a servir si `TRADING_TRAINER_SECRET` falta, es un valor publicado o tiene menos de 16 caracteres | **Ver el requisito previo 1** |
| M1 | Rechaza planes de usuario cuyo SL queda más allá de la liquidación aproximada | Solo al crear operaciones de usuarios. Los bots no pasan por esa ruta |
| M2 | Caché de 30 s en el historial de precios. Las rutas de diagnóstico de Binance y de "top activos" exigen sesión iniciada | Menos peticiones a Binance |
| M3 | Límite de intentos de acceso (10 por usuario y 30 por IP cada 15 min; 5 registros por IP y hora) y contraseñas nuevas de al menos 10 caracteres | Las contraseñas existentes siguen valiendo |
| M4 | Cookie de sesión `Secure` en producción | – |

## Qué NO incluye (sigue en la rama e)

- `cost_model.py`, columnas de costes y su migración.
- PnL neto.
- Deslizamiento del SL.
- Cambios en `autonomous_contest.py` (×2, dimensionado v5).

**Comprobación:** `git diff --stat 739556d` no toca `autonomous_contest.py`, `operation_worker.py` ni ningún módulo de los bots del concurso.

## Pruebas

- **Seguridad:** `tests/test_security_fixes_20261204.py`, 9 pruebas. El cierre manual se comprueba con resultado bruto.
- **Laboratorio:** `tests/test_botlab.py`, 13 pruebas, y `tests/test_botlab_postgres.py`, 5 pruebas contra PostgreSQL real.
- **Batería completa:** los mismos 36 fallos heredados que producción (739556d) y ninguno nuevo. Se adaptó una prueba antigua del cierre manual para simular el precio del worker.

## Requisitos previos

1. **El secreto `TRADING_TRAINER_SECRET` del servicio web** debe tener al menos 16 caracteres.
   - **Confirmado por el usuario el 04/12/2026.**
   - El worker no lo usa ni lo comprueba: la verificación solo se hace al arrancar la web.
2. **La migración** `supabase/migrations/20261204090000_botlab.sql`. Solo crea tablas nuevas.

## Orden de publicación (cada paso con autorización expresa)

Railway despliega **web y worker automáticamente** desde GitHub `mmcIA1976/SIMULADOR-Y-MOTOR-ANALISIS_V1`, rama `main`, que hoy está en 739556d. Publicar = subir esta rama a `main`. Es un avance limpio de 4 commits, sin reescribir historia.

1. Longitud del secreto: confirmada.
2. Aplicar la migración del laboratorio en Supabase.
3. Subir `local/g-publicacion` a `main` en GitHub. Railway despliega web y worker.
4. Crear en Railway, en el proyecto `fabulous-education`, la tarea programada del laboratorio:
   - mismo repositorio y rama `main`;
   - comando `python -m botlab.runner`;
   - programación `7 */4 * * *`;
   - variable `SUPABASE_DATABASE_URL = ${{SIMULADOR-Y-MOTOR-ANALISIS_V1.SUPABASE_DATABASE_URL}}` (referencia de Railway: nadie copia el valor).
5. Comprobar:
   - inicio de sesión;
   - cierre manual de una operación de prueba;
   - página `/laboratorio-bots`;
   - primera fila en `botlab_runs`.

**Marcha atrás:** volver a desplegar 739556d. Las tablas `botlab_*` pueden quedarse sin efecto.
