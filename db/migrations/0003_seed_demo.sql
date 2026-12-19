INSERT INTO tenants(id) VALUES ('demo') ON CONFLICT DO NOTHING;
INSERT INTO eval_items VALUES ('arith','demo','7 + 8','15'),('sort','demo','Sort 3,1,2','1,2,3') ON CONFLICT DO NOTHING;
