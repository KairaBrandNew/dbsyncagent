"""Cosmos DB client and operations."""

from typing import List, Optional, Any
from azure.cosmos import CosmosClient as AzureCosmosClient
from azure.cosmos.exceptions import CosmosHttpResponseError

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Cache for auto-discovered container
_container_cache: Optional[str] = None


class CosmosClient:
    """Cosmos DB client wrapper."""
    
    def __init__(self):
        """Initialize Cosmos DB client."""
        self.uri = settings.COSMOS_URI
        self.key = settings.COSMOS_KEY
        self.database_name = settings.COSMOS_DB
        self._client: Optional[AzureCosmosClient] = None
        self._container = None
        # Container name will be auto-discovered on first use
        self.container_name = None
    
    @property
    def client(self) -> AzureCosmosClient:
        """Get or create Cosmos client."""
        if self._client is None:
            # Use higher timeout values for reliable connections (in seconds)
            timeout = max(settings.CONNECTION_TIMEOUT, 700)
            
            self._client = AzureCosmosClient(
                self.uri,
                self.key,
                timeout=timeout,  # Total timeout for requests
                connection_timeout=timeout,  # Connection timeout
                request_timeout=timeout  # Request timeout
            )
        return self._client
    
    @property
    def container(self):
        """Get container client."""
        if self._container is None:
            database = self.client.get_database_client(self.database_name)
            self._container = database.get_container_client(self.container_name)
        return self._container
    
    def get_container_name(self) -> Optional[str]:
        """Get the configured or auto-discovered container name."""
        return self.container_name
    
    def _auto_discover_container(self) -> Optional[str]:
        """Auto-discover the first available container."""
        global _container_cache
        
        if _container_cache:
            return _container_cache
        
        try:
            # Only try auto-discovery if we have valid credentials
            if not self.uri or not self.key or not self.database_name:
                logger.warning("⚠️ Cosmos credentials incomplete - skipping auto-discovery")
                return None
            
            logger.info("🔍 Auto-discovering Cosmos container...")
            database = self.client.get_database_client(self.database_name)
            containers = list(database.list_containers())
            if containers:
                container_name = containers[0]['id']
                _container_cache = container_name
                logger.info(f"📦 Auto-discovered Cosmos container: {container_name}")
                return container_name
            else:
                logger.warning(f"⚠️ No containers found in database '{self.database_name}'")
        except Exception as e:
            logger.warning(f"⚠️ Could not auto-discover Cosmos container (timeout or network issue): {e}")
        
        return None
    
    async def test_connection(self) -> bool:
        """Test Cosmos DB connection."""
        try:
            database = self.client.get_database_client(self.database_name)
            list(database.list_containers())
            logger.info("✅ Cosmos DB connection successful")
            return True
        except Exception as e:
            logger.error(f"❌ Cosmos DB connection failed: {e}")
            return False
    
    def query(self, query: str, enable_cross_partition: bool = True) -> List[dict]:
        """
        Execute a Cosmos DB SQL API query.
        
        Args:
            query: SQL API query string
            enable_cross_partition: Enable cross-partition query
            
        Returns:
            List of query results
        """
        try:
            # Auto-discover container if not already done
            if not self.container_name:
                self.container_name = self._auto_discover_container()
            
            # Validate that we have a container
            if not self.container_name:
                error_msg = (
                    "❌ Cosmos container could not be auto-discovered.\n"
                    f"   No containers found in database '{self.database_name}'.\n"
                    "   Please ensure your database has at least one container."
                )
                logger.error(error_msg)
                raise ValueError(f"Cosmos container not found in database '{self.database_name}'.")
            
            # Remove trailing semicolon (not supported in Cosmos)
            query = query.rstrip(';').strip()
            
            items = list(self.container.query_items(
                query=query,
                enable_cross_partition_query=enable_cross_partition
            ))
            logger.info(f"✅ Cosmos query returned {len(items)} items")
            return items
        except CosmosHttpResponseError as e:
            logger.error(f"❌ Cosmos query failed: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Unexpected error in Cosmos query: {e}")
            raise
    
    def read_item(self, item_id: str, partition_key: str) -> Optional[dict]:
        """
        Read a single item from Cosmos DB.
        
        Args:
            item_id: Item ID
            partition_key: Partition key value
            
        Returns:
            Item data or None
        """
        try:
            # Auto-discover container if not already done
            if not self.container_name:
                self.container_name = self._auto_discover_container()
            item = self.container.read_item(item=item_id, partition_key=partition_key)
            return item
        except CosmosHttpResponseError:
            return None
        except Exception as e:
            logger.error(f"❌ Error reading item {item_id}: {e}")
            return None
    
    def upsert_item(self, item: dict) -> dict:
        """
        Upsert an item to Cosmos DB.
        
        Args:
            item: Item data
            
        Returns:
            Upserted item
        """
        try:
            result = self.container.upsert_item(item)
            logger.info(f"✅ Upserted item with id: {item.get('id')}")
            return result
        except Exception as e:
            logger.error(f"❌ Error upserting item: {e}")
            raise
    
    def get_container_name(self) -> Optional[str]:
        """Get the container name."""
        return self.container_name


# Global instance
cosmos_client = CosmosClient()
