"""Cloud Provider Detection Module.

Detects cloud provider and service from Terraform code by analyzing:
- Provider blocks
- Resource types
- Data source types
- Module sources
"""

import re
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from .schemas import CloudProvider


class CloudDetector:
    """Detects cloud provider and services from Terraform code."""
    
    # Provider patterns
    AWS_PROVIDERS = ["aws", "awscc"]
    AZURE_PROVIDERS = ["azurerm", "azuread", "azuredevops", "azapi"]
    GCP_PROVIDERS = ["google", "google-beta"]
    
    # Resource prefix patterns
    AWS_RESOURCE_PREFIXES = ["aws_"]
    AZURE_RESOURCE_PREFIXES = ["azurerm_", "azuread_", "azapi_"]
    GCP_RESOURCE_PREFIXES = ["google_"]
    
    # Service mappings
    AWS_SERVICES = {
        "aws_msk_": "Amazon MSK",
        "aws_elasticache_": "Amazon ElastiCache",
        "aws_db_": "Amazon RDS",
        "aws_rds_": "Amazon RDS",
        "aws_eks_": "Amazon EKS",
        "aws_instance": "Amazon EC2",
        "aws_ec2_": "Amazon EC2",
        "aws_vpc": "Amazon VPC",
        "aws_subnet": "Amazon VPC",
        "aws_security_group": "Amazon VPC",
        "aws_s3_": "Amazon S3",
        "aws_lambda_": "AWS Lambda",
        "aws_iam_": "AWS IAM",
        "aws_kms_": "AWS KMS",
        "aws_cloudwatch_": "Amazon CloudWatch",
        "aws_sns_": "Amazon SNS",
        "aws_sqs_": "Amazon SQS",
        "aws_dynamodb_": "Amazon DynamoDB",
    }
    
    AZURE_SERVICES = {
        "azurerm_postgresql_": "Azure Database for PostgreSQL",
        "azurerm_redis_": "Azure Cache for Redis",
        "azurerm_kubernetes_": "Azure Kubernetes Service",
        "azurerm_virtual_network": "Azure Virtual Network",
        "azurerm_subnet": "Azure Virtual Network",
        "azurerm_network_security_group": "Azure Network Security",
        "azurerm_virtual_machine": "Azure Virtual Machines",
        "azurerm_storage_account": "Azure Storage Account",
        "azurerm_cosmosdb_": "Azure Cosmos DB",
        "azurerm_sql_": "Azure SQL Database",
        "azurerm_mysql_": "Azure Database for MySQL",
        "azurerm_mariadb_": "Azure Database for MariaDB",
    }
    
    GCP_SERVICES = {
        "google_sql_": "Cloud SQL",
        "google_container_": "GKE",
        "google_alloydb_": "AlloyDB",
        "google_redis_": "Memorystore",
        "google_compute_instance": "Compute Engine",
        "google_compute_": "Compute Engine",
        "google_storage_": "Cloud Storage",
        "google_pubsub_": "Cloud Pub/Sub",
        "google_bigquery_": "BigQuery",
        "google_bigtable_": "Cloud Bigtable",
        "google_spanner_": "Cloud Spanner",
    }
    
    def __init__(self):
        self.detected_providers: Dict[CloudProvider, int] = {}
        self.detected_services: Dict[str, int] = {}
        self.resource_types: List[str] = []
    
    def detect_from_file(self, filepath: str) -> Tuple[CloudProvider, Optional[str]]:
        """Detect cloud provider and service from a single Terraform file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            return self.detect_from_content(content)
        except Exception as e:
            return CloudProvider.UNKNOWN, None
    
    def detect_from_content(self, content: str) -> Tuple[CloudProvider, Optional[str]]:
        """Detect cloud provider and service from Terraform content."""
        # Extract provider blocks
        self._extract_providers(content)
        
        # Extract resource types
        self._extract_resources(content)
        
        # Determine primary cloud provider
        provider = self._determine_primary_provider()
        
        # Determine primary service
        service = self._determine_primary_service(provider)
        
        return provider, service
    
    def detect_from_directory(self, directory: str) -> Tuple[CloudProvider, Optional[str]]:
        """Detect cloud provider and service from all .tf files in directory."""
        dir_path = Path(directory)
        tf_files = list(dir_path.glob('*.tf'))
        
        if not tf_files:
            return CloudProvider.UNKNOWN, None
        
        # Process all .tf files
        for tf_file in tf_files:
            try:
                with open(tf_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                self._extract_providers(content)
                self._extract_resources(content)
            except Exception:
                continue
        
        provider = self._determine_primary_provider()
        service = self._determine_primary_service(provider)
        
        return provider, service
    
    def _extract_providers(self, content: str) -> None:
        """Extract provider declarations from Terraform content."""
        # Match provider blocks: provider "name" { ... }
        provider_pattern = r'provider\s+"([^"]+)"'
        matches = re.findall(provider_pattern, content)
        
        for provider_name in matches:
            cloud_provider = self._map_provider_to_cloud(provider_name)
            if cloud_provider != CloudProvider.UNKNOWN:
                self.detected_providers[cloud_provider] = \
                    self.detected_providers.get(cloud_provider, 0) + 1
        
        # Also check required_providers in terraform block
        required_pattern = r'required_providers\s*{([^}]+)}'
        required_matches = re.findall(required_pattern, content, re.DOTALL)
        
        for block in required_matches:
            # Extract provider names from the block
            provider_names = re.findall(r'(\w+)\s*=\s*{', block)
            for provider_name in provider_names:
                cloud_provider = self._map_provider_to_cloud(provider_name)
                if cloud_provider != CloudProvider.UNKNOWN:
                    self.detected_providers[cloud_provider] = \
                        self.detected_providers.get(cloud_provider, 0) + 1
    
    def _extract_resources(self, content: str) -> None:
        """Extract resource types from Terraform content."""
        # Match resource blocks: resource "type" "name" { ... }
        resource_pattern = r'resource\s+"([^"]+)"'
        matches = re.findall(resource_pattern, content)
        
        for resource_type in matches:
            self.resource_types.append(resource_type)
            
            # Detect cloud provider from resource prefix
            cloud_provider = self._map_resource_to_cloud(resource_type)
            if cloud_provider != CloudProvider.UNKNOWN:
                self.detected_providers[cloud_provider] = \
                    self.detected_providers.get(cloud_provider, 0) + 1
            
            # Detect service
            service = self._map_resource_to_service(resource_type)
            if service:
                self.detected_services[service] = \
                    self.detected_services.get(service, 0) + 1
    
    def _map_provider_to_cloud(self, provider_name: str) -> CloudProvider:
        """Map provider name to cloud provider enum."""
        provider_lower = provider_name.lower()
        
        if provider_lower in self.AWS_PROVIDERS:
            return CloudProvider.AWS
        elif provider_lower in self.AZURE_PROVIDERS:
            return CloudProvider.AZURE
        elif provider_lower in self.GCP_PROVIDERS:
            return CloudProvider.GCP
        
        return CloudProvider.UNKNOWN
    
    def _map_resource_to_cloud(self, resource_type: str) -> CloudProvider:
        """Map resource type to cloud provider."""
        for prefix in self.AWS_RESOURCE_PREFIXES:
            if resource_type.startswith(prefix):
                return CloudProvider.AWS
        
        for prefix in self.AZURE_RESOURCE_PREFIXES:
            if resource_type.startswith(prefix):
                return CloudProvider.AZURE
        
        for prefix in self.GCP_RESOURCE_PREFIXES:
            if resource_type.startswith(prefix):
                return CloudProvider.GCP
        
        return CloudProvider.UNKNOWN
    
    def _map_resource_to_service(self, resource_type: str) -> Optional[str]:
        """Map resource type to cloud service."""
        # Check AWS services
        for pattern, service in self.AWS_SERVICES.items():
            if resource_type.startswith(pattern) or resource_type == pattern.rstrip('_'):
                return service
        
        # Check Azure services
        for pattern, service in self.AZURE_SERVICES.items():
            if resource_type.startswith(pattern) or resource_type == pattern.rstrip('_'):
                return service
        
        # Check GCP services
        for pattern, service in self.GCP_SERVICES.items():
            if resource_type.startswith(pattern) or resource_type == pattern.rstrip('_'):
                return service
        
        return None
    
    def _determine_primary_provider(self) -> CloudProvider:
        """Determine the primary cloud provider based on detection counts."""
        if not self.detected_providers:
            return CloudProvider.UNKNOWN
        
        # Return the provider with the most occurrences
        return max(self.detected_providers.items(), key=lambda x: x[1])[0]
    
    def _determine_primary_service(self, provider: CloudProvider) -> Optional[str]:
        """Determine the primary cloud service."""
        if not self.detected_services:
            return None
        
        # Return the service with the most occurrences
        return max(self.detected_services.items(), key=lambda x: x[1])[0]
    
    def get_all_services(self) -> List[str]:
        """Get all detected services."""
        return list(self.detected_services.keys())
    
    def get_summary(self) -> Dict[str, any]:
        """Get detection summary."""
        return {
            "providers": {p.value: count for p, count in self.detected_providers.items()},
            "services": dict(self.detected_services),
            "resource_types": self.resource_types
        }
