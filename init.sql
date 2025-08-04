-- Initialize Tap2Tip database
-- This script is used by Docker Compose to set up the initial database

-- Create database user (if not exists)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'tap2tip_user') THEN
        CREATE ROLE tap2tip_user WITH LOGIN PASSWORD 'your_secure_password';
    END IF;
END
$$;

-- Grant necessary permissions
GRANT ALL PRIVILEGES ON DATABASE tap2tip TO tap2tip_user;
GRANT ALL PRIVILEGES ON SCHEMA public TO tap2tip_user;

-- Create extension if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Set default privileges for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO tap2tip_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO tap2tip_user;
