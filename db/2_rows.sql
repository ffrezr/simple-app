-- A few users, because an empty table hides the interesting errors
INSERT INTO users (email, username, full_name, is_active, created_at, updated_at) VALUES
    ('ana@example.com', 'ana', 'Ana Rojas', true, now(), now()),
    ('luis@example.com', 'luis', 'Luis Soto', true, now(), now()),
    ('sofia@example.com', 'sofia', NULL, false, now(), now());
