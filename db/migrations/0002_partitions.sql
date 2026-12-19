DO $$ DECLARE m date; BEGIN
FOR m IN SELECT generate_series(date_trunc('month',now())-interval '3 months',date_trunc('month',now())+interval '12 months',interval '1 month') LOOP
EXECUTE format('CREATE TABLE IF NOT EXISTS %I PARTITION OF request_ledger FOR VALUES FROM (%L) TO (%L)','request_ledger_'||to_char(m,'YYYY_MM'),m,m+interval '1 month');
END LOOP; END $$;
