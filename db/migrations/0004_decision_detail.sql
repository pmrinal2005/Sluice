ALTER TABLE contract_events ADD COLUMN IF NOT EXISTS elapsed_us int;
CREATE INDEX IF NOT EXISTS contract_trace ON contract_events(trace_id);
