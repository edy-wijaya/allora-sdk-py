"""
Example: Transaction Gas Simulation

This example demonstrates how to simulate a transaction to estimate gas usage
before actually sending it. This is useful for:
- Estimating transaction costs
- Avoiding out-of-gas errors
- Optimizing batch operations
"""

import asyncio
import os
from allora_sdk.rpc_client.client import AlloraRPCClient
from allora_sdk.rpc_client.client_bank import SendOutput
from allora_sdk.rpc_client.config import AlloraWalletConfig, allo_to_uallo, uallo_to_allo
from dotenv import load_dotenv

load_dotenv()

async def example_basic_simulation():
    """Example 1: Basic transaction simulation"""
    print("\n" + "=" * 70)
    print("Example 1: Basic Transaction Simulation")
    print("=" * 70 + "\n")
    
    # Initialize client
    client = AlloraRPCClient.testnet(
        wallet=AlloraWalletConfig(private_key=os.getenv("WALLET_PK", "").replace("0x", "")),
        debug=True
    )
    print(f"📍 Wallet Address: {client.address}\n")
    
    # Define transfer
    recipient = "allo1853zalc0tgqcn5ma4y8psg6h3kgk2vt68h2ejg"
    amount = allo_to_uallo(1.0)  # 1 ALLO
    
    # Simulate the transaction
    print("🔍 Simulating transaction...")
    estimated_gas = await client.bank.tx.simulate_send(
        outputs=[SendOutput(to_addr=recipient, amount_uallo=amount)]
    )
    
    # Calculate estimated fee
    gas_price = client.network.fee_minimum_gas_price
    estimated_fee = int(estimated_gas * gas_price)
    
    print(f"✅ Simulation Results:")
    print(f"   - Estimated Gas: {estimated_gas} units")
    print(f"   - Gas Price: {gas_price} uallo/unit")
    print(f"   - Estimated Fee: {estimated_fee} uallo ({uallo_to_allo(estimated_fee):.12f} ALLO)")


async def example_batch_simulation():
    """Example 2: Batch transaction simulation - 1000 recipients"""
    print("\n" + "=" * 70)
    print("Example 2: Batch Transaction Simulation (1000 Recipients)")
    print("=" * 70 + "\n")
    
    client = AlloraRPCClient.testnet(
        wallet=AlloraWalletConfig(private_key=os.getenv("WALLET_PK", "").replace("0x", "")),
        debug=False  # Disable debug for cleaner output
    )
    
    # Generate 1000 recipients - each receiving 1 uallo (smallest unit)
    # Using valid sample addresses (in practice, you'd have real recipient addresses)
    # For simulation purposes, we're using the same addresses multiple times
    sample_addresses = [
        "allo1853zalc0tgqcn5ma4y8psg6h3kgk2vt68h2ejg",
        "allo1wvvxyxd38lg4s4mycmm42w6r26nkjwt6a59qd5",
    ]
    
    # Create 1000 recipients (cycling through valid sample addresses)
    recipients = []
    for i in range(1000):
        addr = sample_addresses[i % len(sample_addresses)]
        recipients.append(SendOutput(to_addr=addr, amount_uallo="1"))  # 1 uallo (smallest unit)
    
    print(f"📦 Simulating batch transfer to {len(recipients)} recipients...")
    print(f"   Each recipient: 1 uallo (smallest unit)")
    print(f"   Preparing simulation...\n")
    
    # Simulate batch transaction
    import time
    start_time = time.time()
    estimated_gas = await client.bank.tx.simulate_send(outputs=recipients)
    simulation_time = time.time() - start_time
    
    # Calculate costs
    gas_price = client.network.fee_minimum_gas_price
    estimated_fee = int(estimated_gas * gas_price)
    total_amount = sum(int(r.amount_uallo) for r in recipients)
    
    print(f"✅ Batch Simulation Results:")
    print(f"   - Recipients: {len(recipients)}")
    print(f"   - Amount per recipient: 1 uallo")
    print(f"   - Total Amount: {total_amount:,} uallo")
    print(f"   - Estimated Gas: {estimated_gas:,} units")
    print(f"   - Gas Price: {gas_price} uallo/unit")
    print(f"   - Estimated Fee: {estimated_fee:,} uallo")
    print(f"   - Total Cost: {total_amount + estimated_fee:,} uallo")
    print(f"   - Gas per transfer: {estimated_gas / len(recipients):.2f} units")
    print(f"   - Simulation Time: {simulation_time:.2f} seconds")
    print(f"\n   Note: With ALLO having 18 decimals, uallo amounts are very small:")
    print(f"         1 uallo = {uallo_to_allo(1)} ALLO")
    print(f"         Fee = {uallo_to_allo(estimated_fee)} ALLO")


async def example_with_actual_send():
    """Example 3: Simulate then send with estimated gas"""
    print("\n" + "=" * 70)
    print("Example 3: Simulate Then Send (Complete Flow)")
    print("=" * 70 + "\n")
    
    client = AlloraRPCClient.testnet(
        wallet=AlloraWalletConfig(private_key=os.getenv("WALLET_PK", "").replace("0x", "")),
        debug=True
    )
    
    recipient = "allo1853zalc0tgqcn5ma4y8psg6h3kgk2vt68h2ejg"
    amount = "1"  # Minimal amount for testing
    
    # Step 1: Simulate
    print("🔍 Step 1: Simulating transaction...")
    estimated_gas = await client.bank.tx.simulate_send(
        outputs=[SendOutput(to_addr=recipient, amount_uallo=amount)]
    )
    print(f"   ✅ Estimated gas: {estimated_gas} units\n")
    
    # Step 2: Send with estimated gas
    print("📤 Step 2: Sending transaction with estimated gas...")
    pending_tx = await client.bank.tx.send(
        outputs=[SendOutput(to_addr=recipient, amount_uallo=amount)],
        gas_limit=estimated_gas  # Use the simulated gas estimate
    )
    
    # Step 3: Wait for confirmation
    print("⏳ Step 3: Waiting for confirmation...")
    result = await pending_tx.wait()
    
    print(f"\n✅ Transaction Confirmed!")
    print(f"   - Tx Hash: {result.txhash}")
    print(f"   - Block Height: {result.height}")
    print(f"   - Gas Wanted: {result.gas_wanted}")
    print(f"   - Gas Used: {result.gas_used}")
    print(f"   - Gas Efficiency: {(result.gas_used / result.gas_wanted * 100):.2f}%")


async def main():
    """Run all examples"""
    try:
        # Example 1: Basic simulation
        await example_basic_simulation()
        
        # Example 2: Batch simulation
        await example_batch_simulation()
        
        # Example 3: Full flow with actual transaction (commented out by default)
        # Uncomment the line below to test actual transaction sending
        # await example_with_actual_send()
        
        print("\n" + "=" * 70)
        print("✨ All examples completed!")
        print("=" * 70 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())

