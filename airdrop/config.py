"""Configuration for airdrop distribution."""
import os
from dotenv import load_dotenv

load_dotenv()

ENV = os.getenv("ENV", "development")

# Map environment variable names to AWS Parameter Store paths
AWS_PARAM_NAMES = {
    "WALLET_PK": "wallet-private-key",
    "DB_CONNECTION_STRING": "db-connection-string",
}


def get_from_env(key: str) -> str:
    """Get config from environment variable."""
    value = os.getenv(key)
    if not value:
        raise Exception(f"Missing environment variable: {key}")
    return value


def get_from_aws(key: str) -> str:
    """Get config from AWS Parameter Store."""
    import boto3
    param_name = AWS_PARAM_NAMES.get(key, key.lower().replace("_", "-"))
    ssm = boto3.client('ssm', region_name=os.getenv("AWS_REGION", "us-east-1"))
    response = ssm.get_parameter(Name=f"/airdrop/{param_name}", WithDecryption=True)
    return response['Parameter']['Value']


def get_config(key: str) -> str:
    """Get config from AWS Parameter Store in production, .env in development."""
    if ENV == "production":
        return get_from_aws(key)
    else:
        return get_from_env(key)


WALLET_PK = get_config("WALLET_PK").replace("0x", "")
DB_CONNECTION_STRING = get_config("DB_CONNECTION_STRING")

