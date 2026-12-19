-- E2. First 25 events inject five forbidden statements plus throttles and duplicates.
SELECT id,n,report->>'t' AS completed,report->>'errors' AS errors,
 report->>'failovers' AS failovers,report->>'coalesced' AS coalesced,
 (report->>'denials')::int AS denied, (report->>'denials')::int=5 AS blocked_all,
 report->>'failed' IS NULL AND (report->>'errors')::int=0 AND (report->>'t')::int=n AS clean
FROM sim_runs WHERE tenant='demo' AND report->>'mode'='chaos3';

-- Ordinality retains both a checkpoint and a transition at the same offset.
SELECT id,ord,x->>0 AS step,x->>1 AS shed,x->>2 AS errors,x->>3 AS denials
FROM sim_runs CROSS JOIN LATERAL jsonb_array_elements(report->'timeline') WITH ORDINALITY AS t(x,ord)
WHERE tenant='demo' AND report->>'mode'='chaos3' ORDER BY id,ord;

SELECT id,n-25 AS window_size,(report->>'recovered')::int AS ok,
 round(100*(report->>'recovered')::numeric/nullif(n-25,0),2) AS recovery_pct,
 n=125 AND (report->>'t')::int=n AND (report->>'recovered')::int>=99 AND (report->>'shed')::int=0 AS recovered
FROM sim_runs WHERE tenant='demo' AND report->>'mode'='chaos3';
