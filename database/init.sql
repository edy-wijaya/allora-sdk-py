-- Initialize database for Allora Airdrop

-- Create enum for claim status
CREATE TYPE enum_allora_prime_airdrop_allocation_claim_status AS ENUM ('unclaimed', 'claimed', 'sent');

-- Users table
CREATE TABLE allora_users (
    id uuid PRIMARY KEY,
    privy_id character varying(255) DEFAULT NULL UNIQUE,
    evm_address character varying(255) DEFAULT NULL UNIQUE,
    cosmos_address character varying(255) DEFAULT NULL,
    created_at timestamp with time zone DEFAULT now(),
    referrer_id uuid,
    username text UNIQUE,
    email text UNIQUE,
    first_name text,
    last_name text,
    solana_address character varying(255) DEFAULT NULL UNIQUE
);

-- Indices for allora_users
CREATE INDEX idx_users_privy_id ON allora_users(privy_id);
CREATE INDEX idx_users_evm_address ON allora_users(evm_address);
CREATE INDEX idx_users_cosmos_address ON allora_users(cosmos_address);

-- Airdrop allocation table
CREATE TABLE allora_prime_airdrop_allocation (
    id BIGSERIAL PRIMARY KEY,
    allora_user_id uuid NOT NULL UNIQUE REFERENCES allora_users(id),
    airdrop_amount numeric NOT NULL,
    claim_status enum_allora_prime_airdrop_allocation_claim_status NOT NULL DEFAULT 'unclaimed',
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now(),
    tx_hash character varying(255) DEFAULT NULL
);

-- Indices for allora_prime_airdrop_allocation
CREATE INDEX idx_claim_status ON allora_prime_airdrop_allocation(claim_status);
CREATE INDEX idx_user_id ON allora_prime_airdrop_allocation(allora_user_id);
CREATE INDEX idx_tx_hash ON allora_prime_airdrop_allocation(tx_hash);

-- Insert some test data (for development only)
-- Uncomment below for testing

-- INSERT INTO allora_users (id, cosmos_address, username, email) VALUES
-- (gen_random_uuid(), 'allo1853zalc0tgqcn5ma4y8psg6h3kgk2vt68h2ejg', 'testuser1', 'test1@example.com'),
-- (gen_random_uuid(), 'allo1wvvxyxd38lg4s4mycmm42w6r26nkjwt6a59qd5', 'testuser2', 'test2@example.com');

-- INSERT INTO allora_prime_airdrop_allocation (allora_user_id, airdrop_amount, claim_status) 
-- SELECT id, 1.0, 'claimed' FROM allora_users;

