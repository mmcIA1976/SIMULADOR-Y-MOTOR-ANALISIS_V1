-- Limpieza de datos que ya no sirven (punto 7c, preparado el 11/12/2026).
--
-- Ejecutar SOLO después de publicar la versión «ficha v2» (aprendizaje y
-- monitores de observación apagados) y cada bloque con autorización expresa.
-- Sin copia de seguridad, por decisión del usuario: no se puede deshacer.
--
-- Las tablas se vacían (TRUNCATE) en lugar de eliminarse: el código sigue
-- haciendo referencia a ellas y al arrancar las recrearía. Vacías ocupan
-- unos pocos kB. Los disparadores «append-only» bloquean UPDATE/DELETE fila a
-- fila, no TRUNCATE.
--
-- No toca: users, operations, wallet_events, contest_*, price_ticks,
-- market/order-book/worker state, analysis_attempts, autonomous_* ni botlab_*.

-- ===== Bloque E · experimentos abandonados (~0,3 MB, 14 filas) =====
BEGIN;
TRUNCATE challenger_shadow_runs,
         challenger_shadow_config_events,
         challenger_model_artifacts,
         m6_prospective_runs;
COMMIT;

-- ===== Bloque D · observación eliminada (~10 MB) =====
BEGIN;
TRUNCATE operation_exit_counterfactuals,
         operation_observation_checkpoints,
         operation_observation_session_events,
         operation_observation_numeric_evaluations,
         operation_observation_sessions,
         observational_learning_cases,
         observational_rule_baselines,
         observational_learning_cohorts;
COMMIT;

-- ===== Bloque C · motor de aprendizaje parado (~57 MB) =====
BEGIN;
TRUNCATE learning_legacy_reevaluations,
         learning_evidence_reconstructions,
         learning_economic_normalizations,
         counterfactual_episode_memberships,
         counterfactual_episode_grouping_runs,
         recommendation_counterfactual_evaluations,
         limit_learning_snapshots,
         learning_evaluations;
COMMIT;

-- ===== Bloque B · análisis de usuario que nunca se abrieron (~96 MB) =====
-- Se quedan: todos los de bots y todos los que tienen operación.
-- Las comprobaciones NOT EXISTS lo hacen seguro aunque C/D/E no se hayan vaciado.
BEGIN;
DELETE FROM recommendations r
WHERE r.operation_id IS NULL
  AND r.user_id NOT IN (SELECT user_id FROM autonomous_contest_participants)
  AND NOT EXISTS (SELECT 1 FROM challenger_shadow_runs t WHERE t.recommendation_id = r.id)
  AND NOT EXISTS (SELECT 1 FROM m6_prospective_runs t WHERE t.recommendation_id = r.id)
  AND NOT EXISTS (SELECT 1 FROM limit_learning_snapshots t WHERE t.recommendation_id = r.id)
  AND NOT EXISTS (SELECT 1 FROM recommendation_counterfactual_evaluations t WHERE t.recommendation_id = r.id)
  AND NOT EXISTS (SELECT 1 FROM operation_observation_sessions t WHERE t.opening_recommendation_id = r.id)
  AND NOT EXISTS (SELECT 1 FROM operation_observation_checkpoints t WHERE t.recommendation_id = r.id);
COMMIT;
-- DELETE no devuelve el espacio: compactar fuera de la transacción
-- (bloquea la tabla unos segundos).
VACUUM FULL ANALYZE recommendations;
