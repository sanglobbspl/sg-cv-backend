-- MySQL grants to enable remote access for the application user
-- IMPORTANT: Replace placeholders before executing in phpMyAdmin (SQL tab)
-- :APP_USER, :APP_PASSWORD, :CLIENT_HOST

-- Option A: Allow access only from a specific client IP
-- Use your machine's public IP (e.g., 106.215.177.245)
CREATE USER ':APP_USER'@':CLIENT_HOST' IDENTIFIED BY ':APP_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, ALTER ON `u422319652_sgportal`.* TO ':APP_USER'@':CLIENT_HOST';
FLUSH PRIVILEGES;

-- Option B: Allow from any host (use with caution)
-- This is convenient for development, but restrict in production
CREATE USER ':APP_USER'@'%' IDENTIFIED BY ':APP_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, ALTER ON `u422319652_sgportal`.* TO ':APP_USER'@'%';
FLUSH PRIVILEGES;

-- If your server uses MySQL 8 and the default plugin differs, you can set it explicitly.
-- Uncomment ONE line below to choose the auth plugin the server supports:
-- ALTER USER ':APP_USER'@':CLIENT_HOST' IDENTIFIED WITH mysql_native_password BY ':APP_PASSWORD';
-- ALTER USER ':APP_USER'@':CLIENT_HOST' IDENTIFIED WITH caching_sha2_password BY ':APP_PASSWORD';

-- To modify an existing user host (if created as 'localhost' previously):
-- UPDATE mysql.user SET Host='%' WHERE User=':APP_USER' AND Host='localhost';
-- FLUSH PRIVILEGES;