-- E3. run_experiments supplies session-local holdout predictions and recomputed hashes.
SELECT count(*) AS cases, count(*) FILTER(WHERE predicted AND expected) AS tp,
 avg(expected::int) FILTER(WHERE predicted) AS precision,
 avg(predicted::int) FILTER(WHERE expected) AS recall
FROM pg_temp.predictions WHERE kind='rule';
SELECT count(*) AS benign,avg(predicted::int) AS false_positive_rate
FROM pg_temp.predictions WHERE kind='dfa' AND NOT expected;

-- LEFT joins deliberately retain missing audit links.
SELECT r.id,d.trace,l.seq,l.verdict,l.rule_id,
 l.verdict='stop' AND f.id IS NOT NULL AS linked
FROM sim_runs r CROSS JOIN LATERAL jsonb_array_elements_text(r.report->'denied_traces') d(trace)
LEFT JOIN request_ledger l ON l.tenant=r.tenant AND l.trace_id=d.trace::uuid
LEFT JOIN rule_firings f ON (f.tenant,f.trace_id,f.seq,f.rule_id,f.verdict)=(l.tenant,l.trace_id,l.seq,l.rule_id,l.verdict)
WHERE r.tenant='demo' AND r.report->>'mode'='chaos3' ORDER BY r.id,l.seq;

WITH classes AS (SELECT unnest(ARRAY['EMAIL','PHONE_IN','PAN_IND','AADHAAR','IFSC','UPI_VPA','CARD','IPV4','DOB','API_KEY']) AS class)
SELECT class,coalesce(sum(count),0) AS detected,count(DISTINCT trace_id) AS traces
FROM classes LEFT JOIN pii_events p USING(class) GROUP BY class ORDER BY class;

WITH chain AS (
 SELECT l.*,lag(row_hash,1,''::bytea) OVER(PARTITION BY tenant ORDER BY ts,seq) AS previous,
 row_number() OVER(PARTITION BY tenant ORDER BY ts,seq)-1 AS idx
 FROM request_ledger l WHERE tenant='demo'
)
SELECT count(*) AS rows_checked, bool_and(previous=prev_hash AND row_hash IS NOT DISTINCT FROM h.digest) AS valid,
 min(idx) FILTER(WHERE previous<>prev_hash OR row_hash IS DISTINCT FROM h.digest) AS first_bad_index
FROM chain LEFT JOIN pg_temp.hashes h USING(trace_id,seq);
