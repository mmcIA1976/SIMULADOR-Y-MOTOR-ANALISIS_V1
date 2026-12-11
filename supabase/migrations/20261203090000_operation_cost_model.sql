-- Realized cost breakdown for simulated closes (cost_model.py, cost-model-v1).
-- Additive and nullable: safe to apply BEFORE deploying the code that writes them.
-- final_pnl becomes net (fees + funding) only for rows with cost_model_version set;
-- historical rows keep their original gross final_pnl untouched.
ALTER TABLE public.operations ADD COLUMN IF NOT EXISTS gross_pnl DOUBLE PRECISION;
ALTER TABLE public.operations ADD COLUMN IF NOT EXISTS fee_pnl DOUBLE PRECISION;
ALTER TABLE public.operations ADD COLUMN IF NOT EXISTS funding_pnl DOUBLE PRECISION;
ALTER TABLE public.operations ADD COLUMN IF NOT EXISTS cost_model_version TEXT;
ALTER TABLE public.operations ADD COLUMN IF NOT EXISTS cost_details_json TEXT;
