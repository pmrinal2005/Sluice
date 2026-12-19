-- E1. Paired modeled runs. Positive reductions favor Sluice; old reports lack tokens.
WITH paired AS (
 SELECT id,seed,n, report AS s, report->'naive' AS b FROM sim_runs
 WHERE tenant='demo' AND report->>'mode'='replay' AND report->>'done'='true'
 AND NOT (report ? 'failed')
)
SELECT id,seed,n,b->>'tokens' AS naive_tokens,s->>'tokens' AS routed_tokens,
 b->>'lpe' AS naive_usd,s->>'lpe' AS routed_usd,
 b->>'p50' AS naive_p50,s->>'p50' AS routed_p50,b->>'p95' AS naive_p95,s->>'p95' AS routed_p95,
 round(100*(1-(s->>'tokens')::numeric/nullif((b->>'tokens')::numeric,0)),2) AS token_reduction_pct,
 round(100*(1-(s->>'lpe')::numeric/nullif((b->>'lpe')::numeric,0)),2) AS lpe_reduction_pct,
 round(100*(1-(s->>'p50')::numeric/nullif((b->>'p50')::numeric,0)),2) AS p50_reduction_pct,
 round(100*(1-(s->>'p95')::numeric/nullif((b->>'p95')::numeric,0)),2) AS p95_reduction_pct
FROM paired ORDER BY id;

SELECT id,key AS tier,value::int AS calls,round(100*value::numeric/n,2) AS share_pct,
 round((report->'savings'->>key)::numeric,6) AS saved_usd
FROM sim_runs CROSS JOIN LATERAL jsonb_each_text(report->'routes')
WHERE tenant='demo' AND report->>'mode'='replay' ORDER BY id,key;

-- All-frontier control: removing memo and routing must reproduce naive cost.
SELECT id, (report#>>'{falsifier,all_frontier_lpe}')::numeric AS control_usd,
 (report#>>'{falsifier,all_frontier_lpe}')::numeric-(report#>>'{naive,lpe}')::numeric AS control_delta,
 (report->>'lpe')::numeric >= (report#>>'{naive,lpe}')::numeric AS no_savings
FROM sim_runs WHERE tenant='demo' AND report->>'mode'='replay';
