-- Observation controls computed with the decision sheet (ficha v2): exact
-- market facts (net if closed now, net at TP/SL, sigma of the time left,
-- driftless TP-first odds) without an old-engine prediction, so they carry no
-- recommendation and are not formal predictive cases.
ALTER TABLE public.operation_observation_checkpoints
    DROP CONSTRAINT IF EXISTS operation_observation_checkpoints_contract_quality_check;
ALTER TABLE public.operation_observation_checkpoints
    ADD CONSTRAINT operation_observation_checkpoints_contract_quality_check
    CHECK (contract_quality IN ('exact', 'reconstructed_partial', 'ficha_v2'));

ALTER TABLE public.operation_observation_checkpoints
    DROP CONSTRAINT IF EXISTS operation_observation_checkpoints_check1;
ALTER TABLE public.operation_observation_checkpoints
    ADD CONSTRAINT operation_observation_checkpoints_check1
    CHECK (
        (contract_quality = 'exact'
            AND formal_learning_eligible
            AND recommendation_id IS NOT NULL)
        OR (contract_quality IN ('reconstructed_partial', 'ficha_v2')
            AND NOT formal_learning_eligible
            AND recommendation_id IS NULL)
    );

ALTER TABLE public.operation_exit_counterfactuals
    DROP CONSTRAINT IF EXISTS operation_exit_counterfactuals_contract_quality_check;
ALTER TABLE public.operation_exit_counterfactuals
    ADD CONSTRAINT operation_exit_counterfactuals_contract_quality_check
    CHECK (contract_quality IN ('exact', 'reconstructed_partial', 'ficha_v2'));
