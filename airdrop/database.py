"""Database operations for airdrop distribution."""
from dataclasses import dataclass
import psycopg2
from psycopg2.extras import RealDictCursor


@dataclass
class AirdropRecipient:
    user_id: str
    address: str
    airdrop_amount: float
    claim_status: str


class AirdropDB:
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
    
    def fetch_claimed_recipients(self) -> list[AirdropRecipient]:
        """Fetch all airdrop recipients with 'claimed' status."""
        conn = psycopg2.connect(self.connection_string)
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT 
                        a.allora_user_id as user_id,
                        u.cosmos_address as address,
                        a.airdrop_amount,
                        a.claim_status
                    FROM allora_prime_airdrop_allocation a
                    JOIN allora_users u ON a.allora_user_id = u.id
                    WHERE a.claim_status = 'claimed'
                    AND u.cosmos_address IS NOT NULL
                    ORDER BY a.created_at
                """)
                rows = cur.fetchall()
                return [
                    AirdropRecipient(
                        user_id=str(row['user_id']),
                        address=row['address'],
                        airdrop_amount=float(row['airdrop_amount']),
                        claim_status=row['claim_status']
                    )
                    for row in rows
                ]
        finally:
            conn.close()
    
    def mark_as_sent(self, user_ids: list[str], tx_hash: str) -> int:
        """Mark airdrop allocations as 'sent' and store the transaction hash."""
        conn = psycopg2.connect(self.connection_string)
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE allora_prime_airdrop_allocation
                    SET 
                        claim_status = 'sent',
                        tx_hash = %s,
                        updated_at = NOW()
                    WHERE allora_user_id::text = ANY(%s)
                """, (tx_hash, user_ids))
                conn.commit()
                return cur.rowcount
        finally:
            conn.close()

