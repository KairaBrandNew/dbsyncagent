"""
Application settings and configuration management.
Loads environment variables and provides centralized configuration.
"""

import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables
load_dotenv()


class Settings:
    """Application configuration settings."""
    
    # Azure OpenAI Configuration (try multiple env var names for compatibility)
    AZURE_OPENAI_ENDPOINT: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_API_KEY: str = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_OPENAI_DEPLOYMENT: str = (
        os.getenv("AZURE_OPENAI_DEPLOYMENT") or 
        os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME") or 
        os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME", "")
    )
    AZURE_OPENAI_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
    
    # Set AZURE_OPENAI_CHAT_DEPLOYMENT_NAME for agent framework compatibility
    @classmethod
    def setup_environment(cls):
        """Set up environment variables for dependent libraries."""
        if cls.AZURE_OPENAI_DEPLOYMENT and not os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME"):
            os.environ["AZURE_OPENAI_CHAT_DEPLOYMENT_NAME"] = cls.AZURE_OPENAI_DEPLOYMENT
    
    # Cosmos DB Configuration (try multiple env var names for compatibility)
    COSMOS_URI: str = os.getenv("COSMOS_URI") or os.getenv("COSMOS_ENDPOINT", "")
    COSMOS_KEY: str = os.getenv("COSMOS_KEY", "")
    COSMOS_DB: str = os.getenv("COSMOS_DB") or os.getenv("COSMOS_DATABASE", "")
    
    # SQL Server Configuration
    SQL_SERVER: str = os.getenv("SQL_SERVER", "")
    SQL_DATABASE: str = os.getenv("SQL_DATABASE", "")
    SQL_USERNAME: Optional[str] = os.getenv("SQL_USERNAME")
    SQL_PASSWORD: Optional[str] = os.getenv("SQL_PASSWORD")
    SQL_DRIVER: str = os.getenv("SQL_DRIVER", "ODBC Driver 17 for SQL Server")
    SQL_TRUSTED_CONNECTION: str = os.getenv("SQL_TRUSTED_CONNECTION", "no")
    SQL_TABLE: Optional[str] = os.getenv("SQL_TABLE")
    
    # Application Settings
    CONNECTION_TIMEOUT: int = int(os.getenv("CONNECTION_TIMEOUT", "700"))
    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "700"))
    
    @classmethod
    def validate(cls) -> bool:
        """Validate that required settings are present."""
        required_settings = [
            cls.AZURE_OPENAI_ENDPOINT,
            cls.AZURE_OPENAI_API_KEY,
            cls.AZURE_OPENAI_DEPLOYMENT,
            cls.COSMOS_URI,
            cls.COSMOS_KEY,
            cls.COSMOS_DB,
            cls.SQL_SERVER,
            cls.SQL_DATABASE,
        ]
        return all(required_settings)
    
    @classmethod
    def get_cosmos_connection_string(cls) -> dict:
        """Get Cosmos DB connection parameters."""
        return {
            "uri": cls.COSMOS_URI,
            "key": cls.COSMOS_KEY,
            "database": cls.COSMOS_DB,
            "connection_timeout": cls.CONNECTION_TIMEOUT,
            "request_timeout": cls.REQUEST_TIMEOUT
        }
    
    @classmethod
    def get_sql_connection_string(cls) -> str:
        """Get SQL Server connection string."""
        conn_str = (
            f"DRIVER={{{cls.SQL_DRIVER}}};"
            f"SERVER={cls.SQL_SERVER};"
            f"DATABASE={cls.SQL_DATABASE};"
            f"Trusted_Connection={cls.SQL_TRUSTED_CONNECTION};"
        )
        
        if cls.SQL_TRUSTED_CONNECTION.lower() in ("no", "false", "0"):
            if cls.SQL_USERNAME and cls.SQL_PASSWORD:
                conn_str += f"UID={cls.SQL_USERNAME};PWD={cls.SQL_PASSWORD};"
        
        return conn_str


# Global settings instance
settings = Settings()
