-- Optional automatic close when the chosen horizon ends (app.py auto_close_expires_at).
-- Additive and nullable: apply BEFORE deploying the code that reads it (db.py requires the column).
-- NULL/0 = the operation stays open until TP, SL or a manual close (previous behaviour).
ALTER TABLE public.operations ADD COLUMN IF NOT EXISTS auto_close INTEGER;
