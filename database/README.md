# Airdrop Distributor Setup

## Quick Start

### 1. Start Database
```bash
docker-compose up -d
```

### 2. Configure Environment
Create `.env` file:
```env
ENV=development
WALLET_PK=your_private_key_here
DB_CONNECTION_STRING=postgresql://airdrop_user:airdrop_password@localhost:5433/allora_airdrop
AWS_REGION=us-east-1
```

### 3. Run Distribution
```bash
cd airdrop
python distribute.py
```

## Production

Set `ENV=production` to read from AWS Parameter Store:
- `/airdrop/WALLET_PK`
- `/airdrop/DB_CONNECTION_STRING`

