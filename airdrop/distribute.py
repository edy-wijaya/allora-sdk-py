import asyncio
from dataclasses import dataclass
import csv
import logging
import os
from datetime import datetime
from pathlib import Path
from allora_sdk.rpc_client.client import AlloraRPCClient
from allora_sdk.rpc_client.client_bank import SendOutput
from allora_sdk.rpc_client.config import AlloraWalletConfig, uallo_to_allo, allo_to_uallo
from allora_sdk.rpc_client.tx_manager import FeeTier

# Import configuration and database
from config import WALLET_PK, DB_CONNECTION_STRING, ENV
from .database import AirdropDB

# Set logging level to INFO to hide DEBUG messages
logging.basicConfig(level=logging.INFO)
logging.getLogger('allora_sdk').setLevel(logging.INFO)


@dataclass
class SendEntry:
    """Prepared send entry with all necessary information."""
    user_id: str
    address: str
    amount_allo: float
    amount_uallo: str


def export_send_entries_to_csv(send_entries: list[SendEntry], output_dir: str = "./exports") -> str:
    """
    Export airdrop recipients to CSV before processing.
    This is a REQUIRED safety step.
    
    Returns:
        Path to the exported CSV file
    """
    # Create exports directory if it doesn't exist
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"airdrop_recipients_{timestamp}.csv"
    filepath = os.path.join(output_dir, filename)
    
    # Write to CSV
    with open(filepath, 'w', newline='') as csvfile:
        fieldnames = ['user_id', 'address', 'amount_uallo', 'amount_allo']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        writer.writeheader()
        for entry in send_entries:
            writer.writerow({
                'user_id': entry.user_id,
                'address': entry.address,
                'amount_uallo': entry.amount_uallo,
                'amount_allo': f"{entry.amount_allo:.18f}"
            })
    
    return filepath


def get_user_confirmation(prompt: str) -> bool:
    """Get yes/no confirmation from user."""
    while True:
        response = input(f"{prompt} (yes/no): ").strip().lower()
        if response in ['yes', 'y']:
            return True
        elif response in ['no', 'n']:
            return False
        else:
            print("Please enter 'yes' or 'no'")


async def get_wallet_balance(client: AlloraRPCClient) -> int:
    """Get wallet balance in uallo."""
    from allora_sdk.protos.cosmos.bank.v1beta1 import QueryBalanceRequest
    
    balance_req = QueryBalanceRequest(
        address=client.address,
        denom="uallo"
    )
    balance_resp = client.bank.query.balance(balance_req)
    
    if balance_resp.balance:
        return int(balance_resp.balance.amount)
    return 0


async def main():
    """
    Main airdrop distribution flow with safety checks.
    """
    print("\n" + "=" * 70)
    print("ALLORA NETWORK AIRDROP DISTRIBUTION TOOL")
    print("=" * 70 + "\n")
    
    # Initialize database
    db = AirdropDB(DB_CONNECTION_STRING)
    
    # Step 1: Create wallet client
    print("Step 1: Initializing wallet client...")
    client = AlloraRPCClient.testnet(
        wallet=AlloraWalletConfig(private_key=WALLET_PK),
    )
    print(f"✅ Wallet Address: {client.address}\n")
    
    # Step 2: Fetch receiver entries from DB
    print(f"Step 2: Fetching airdrop recipients ({ENV})...")
    airdrop_recipients = db.fetch_claimed_recipients()
    print(f"✅ Found {len(airdrop_recipients)} airdrop recipients\n")
    
    if not airdrop_recipients:
        print("❌ No airdrop recipients found. Exiting.")
        return
    
    # Step 3: Prepare send entries (map out user_id, address, amounts)
    print("Step 3: Preparing send entries...")
    send_entries = [
        SendEntry(
            user_id=r.user_id,
            address=r.address,
            amount_allo=r.airdrop_amount,
            amount_uallo=allo_to_uallo(r.airdrop_amount)
        )
        for r in airdrop_recipients
    ]
    print(f"✅ Prepared {len(send_entries)} send entries\n")
    
    # Calculate total distribution amount
    total_distribution_uallo = sum(int(e.amount_uallo) for e in send_entries)
    total_distribution_allo = uallo_to_allo(total_distribution_uallo)
    
    # Step 4: Check wallet balance
    print("Step 4: Checking wallet balance...")
    wallet_balance_uallo = await get_wallet_balance(client)
    wallet_balance_allo = uallo_to_allo(wallet_balance_uallo)
    
    print(f"\n💰 Balance Summary:")
    print(f"   - Current Wallet Balance: {wallet_balance_allo:.6f} ALLO ({wallet_balance_uallo} uallo)")
    print(f"   - Total Distribution Needed: {total_distribution_allo:.18f} ALLO ({total_distribution_uallo} uallo)")
    print(f"   - Recipients: {len(send_entries)}")
    
    if wallet_balance_uallo < total_distribution_uallo:
        shortage_allo = total_distribution_allo - wallet_balance_allo
        shortage_uallo = total_distribution_uallo - wallet_balance_uallo
        print(f"\n⚠️  WARNING: Insufficient balance!")
        print(f"   Short by: {shortage_allo:.18f} ALLO ({shortage_uallo} uallo)")
        print("❌ Insufficient balance. Exiting.")
        return
    else:
        print(f"\n✅ Sufficient balance (excluding fees)")
    
    print()
    
    # SAFETY CHECK: Export to CSV first (REQUIRED)
    print("🔒 SAFETY CHECK: Exporting recipients to CSV...")
    csv_path = export_send_entries_to_csv(send_entries)
    print(f"✅ Recipients exported to: {csv_path}")
    print(f"   📋 Review this file before proceeding!\n")
    
    # Ask user to continue
    if not get_user_confirmation("Continue to simulate the transaction?"):
        print("❌ Aborted by user. CSV file has been saved for review.")
        return
    
    # Step 5: Simulate transaction
    print("\nStep 5: Simulating transaction...")
    try:
        outputs = [SendOutput(to_addr=e.address, amount_uallo=e.amount_uallo) for e in send_entries]
        fee_tier = FeeTier.PRIORITY
        estimated_gas, estimated_fee_uallo = await client.bank.tx.simulate_send(outputs=outputs, fee_tier=fee_tier)
        
        # Get fee calculation details for display
        gas_price = client.network.fee_minimum_gas_price
        fee_tier_multiplier = 2.5  # PRIORITY tier
        
        print(f"\n⛽ Gas Estimation:")
        print(f"   - Estimated Gas: {estimated_gas:,} units")
        print(f"   - Gas Price: {gas_price} uallo/unit")
        print(f"   - Fee Tier: PRIORITY ({fee_tier_multiplier}x)")
        print(f"   - Calculation: {estimated_gas:,} × {gas_price} × {fee_tier_multiplier} = {estimated_fee_uallo} uallo")
        print(f"   - Estimated Fee: {estimated_fee_uallo} uallo ({uallo_to_allo(estimated_fee_uallo):.12f} ALLO)")
        
        wallet_balance_needed_uallo = estimated_fee_uallo + total_distribution_uallo
        # Check if balance covers distribution + fees
        if wallet_balance_uallo < wallet_balance_needed_uallo:
            shortage = wallet_balance_needed_uallo - wallet_balance_uallo
            shortage_allo = uallo_to_allo(shortage)
            print(f"\n❌ INSUFFICIENT BALANCE!")
            print(f"   Short by: {shortage_allo:.18f} ALLO ({shortage} uallo)")
            print(f"   Cannot proceed with transaction.")
            return
        else:
            remaining_uallo = wallet_balance_uallo - wallet_balance_needed_uallo
            remaining_allo = uallo_to_allo(remaining_uallo)
            print(f"\n✅ Balance check passed!")
            print(f"   Estimated Remaining after tx: {remaining_allo:.6f} ALLO ({remaining_uallo} uallo)")
        
    except Exception as e:
        print(f"\n❌ Simulation failed: {e}")
        return
    
    print()
    
    # Step 6: Ask to proceed with actual transaction
    if not get_user_confirmation("⚠️  Proceed with ACTUAL batch send transaction?"):
        print("❌ Transaction cancelled by user.")
        return
    
    # Step 7: Execute transaction
    print("\nStep 7: Executing transaction...")
    try:
        print("📤 Broadcasting transaction...")
        pending_tx = await client.bank.tx.send(outputs=outputs, gas_limit=estimated_gas, fee_tier=fee_tier)
        print(f"✅ Transaction broadcasted!")
        print(f"   ⏳ Waiting for confirmation...\n")
        
        result = await pending_tx.wait()
        
        # Check if successful
        if result.code != 0:
            print(f"❌ Transaction failed!")
            print(f"   - Error Code: {result.code}")
            print(f"   - Codespace: {result.codespace}")
            print(f"   - Error: {result.raw_log}")
            return
        
        # Calculate actual fee paid from transaction result
        actual_fee_uallo = pending_tx.last_fee.amount if pending_tx.last_fee else estimated_fee_uallo
        
        print(f"✅ Transaction confirmed!")
        print(f"   - Tx Hash: {result.txhash}")
        print(f"   - Block Height: {result.height}")
        print(f"   - Gas Used: {result.gas_used:,}")
        print(f"   - Gas Wanted: {result.gas_wanted:,}")
        print(f"   - Gas Efficiency: {(result.gas_used / result.gas_wanted * 100):.1f}%")
        
        # Step 8: Update database
        print("\nStep 8: Updating database...")
        print(f"   - Marking {len(send_entries)} addresses as 'sent'")
        print(f"   - Storing transaction hash: {result.txhash}")
        user_ids = [e.user_id for e in send_entries]
        updated_count = db.mark_as_sent(user_ids, result.txhash)
        print(f"✅ Database updated successfully ({updated_count} records)\n")
        
        print("=" * 70)
        print("🎉 AIRDROP DISTRIBUTION COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        print(f"\n📄 CSV Export: {csv_path}")
        print(f"🔗 Transaction: {result.txhash}")
        print(f"👥 Recipients: {len(send_entries)}")
        print(f"💸 Total Distributed: {total_distribution_allo:.18f} ALLO ({total_distribution_uallo} uallo)")
        print(f"⛽ Fee Paid (actual): {uallo_to_allo(actual_fee_uallo):.18f} ALLO ({actual_fee_uallo} uallo)")
        print(f"⛽ Fee Estimated: {uallo_to_allo(estimated_fee_uallo):.18f} ALLO ({estimated_fee_uallo} uallo)\n")
        
    except Exception as e:
        print(f"\n❌ Transaction execution failed: {e}")
        return


if __name__ == "__main__":
    asyncio.run(main())