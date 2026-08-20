"""Cloud Provider and Service Identification.

This module identifies the cloud provider and specific cloud services
from Terraform resources to enable appropriate policy selection.
"""

from typing import Dict, List, Optional, Set
from dataclasses import dataclass
from enum import Enum
import re


class CloudProvider(Enum):
    """Supported cloud providers."""
    AWS = "AWS"
    AZURE = "AZURE"
    GCP = "GCP"
    UNKNOWN = "UNKNOWN"


@dataclass
class CloudService:
    """Identified cloud service."""
    provider: CloudProvider
    service_name: str
    service_category: str  # e.g., 'compute', 'database', 'storage', 'networking'
    resource_types: List[str]


@dataclass
class IdentificationResult:
    """Result of cloud provider and service identification."""
    primary_provider: CloudProvider
    providers: Set[CloudProvider]
    services: List[CloudService]
    resource_count_by_provider: Dict[CloudProvider, int]


class CloudIdentifier:
    """Identifies cloud providers and services from Terraform resources."""

    # Provider identification patterns
    PROVIDER_PATTERNS = {
        CloudProvider.AWS: [
            r'^aws_',
            r'registry\.terraform\.io/hashicorp/aws',
            r'hashicorp/aws'
        ],
        CloudProvider.AZURE: [
            r'^azurerm_',
            r'^azuread_',
            r'^azapi_',
            r'registry\.terraform\.io/hashicorp/azurerm',
            r'hashicorp/azurerm'
        ],
        CloudProvider.GCP: [
            r'^google_',
            r'registry\.terraform\.io/hashicorp/google',
            r'hashicorp/google'
        ]
    }

    # AWS Service Mappings
    AWS_SERVICES = {
        'msk': {
            'name': 'Amazon MSK',
            'category': 'streaming',
            'resource_types': ['aws_msk_cluster', 'aws_msk_configuration', 'aws_msk_scram_secret_association']
        },
        'elasticache': {
            'name': 'Amazon ElastiCache',
            'category': 'database',
            'resource_types': ['aws_elasticache_cluster', 'aws_elasticache_replication_group', 'aws_elasticache_parameter_group']
        },
        'rds': {
            'name': 'Amazon RDS',
            'category': 'database',
            'resource_types': ['aws_db_instance', 'aws_db_cluster', 'aws_rds_cluster', 'aws_db_subnet_group']
        },
        'eks': {
            'name': 'Amazon EKS',
            'category': 'compute',
            'resource_types': ['aws_eks_cluster', 'aws_eks_node_group', 'aws_eks_addon']
        },
        'ec2': {
            'name': 'Amazon EC2',
            'category': 'compute',
            'resource_types': ['aws_instance', 'aws_launch_template', 'aws_ami']
        },
        'vpc': {
            'name': 'Amazon VPC',
            'category': 'networking',
            'resource_types': ['aws_vpc', 'aws_subnet', 'aws_security_group', 'aws_route_table']
        },
        's3': {
            'name': 'Amazon S3',
            'category': 'storage',
            'resource_types': ['aws_s3_bucket', 'aws_s3_bucket_policy', 'aws_s3_object']
        },
        'lambda': {
            'name': 'AWS Lambda',
            'category': 'compute',
            'resource_types': ['aws_lambda_function', 'aws_lambda_layer_version']
        },
        'dynamodb': {
            'name': 'Amazon DynamoDB',
            'category': 'database',
            'resource_types': ['aws_dynamodb_table']
        },
        'kms': {
            'name': 'AWS KMS',
            'category': 'security',
            'resource_types': ['aws_kms_key', 'aws_kms_alias']
        }
    }

    # Azure Service Mappings
    AZURE_SERVICES = {
        'postgresql': {
            'name': 'Azure Database for PostgreSQL',
            'category': 'database',
            'resource_types': ['azurerm_postgresql_server', 'azurerm_postgresql_flexible_server', 'azurerm_postgresql_database']
        },
        'redis': {
            'name': 'Azure Cache for Redis',
            'category': 'database',
            'resource_types': ['azurerm_redis_cache', 'azurerm_redis_firewall_rule']
        },
        'aks': {
            'name': 'Azure Kubernetes Service',
            'category': 'compute',
            'resource_types': ['azurerm_kubernetes_cluster', 'azurerm_kubernetes_cluster_node_pool']
        },
        'vnet': {
            'name': 'Azure Virtual Network',
            'category': 'networking',
            'resource_types': ['azurerm_virtual_network', 'azurerm_subnet', 'azurerm_network_security_group']
        },
        'vm': {
            'name': 'Azure Virtual Machines',
            'category': 'compute',
            'resource_types': ['azurerm_virtual_machine', 'azurerm_linux_virtual_machine', 'azurerm_windows_virtual_machine']
        },
        'storage': {
            'name': 'Azure Storage',
            'category': 'storage',
            'resource_types': ['azurerm_storage_account', 'azurerm_storage_container', 'azurerm_storage_blob']
        },
        'sql': {
            'name': 'Azure SQL Database',
            'category': 'database',
            'resource_types': ['azurerm_mssql_server', 'azurerm_mssql_database', 'azurerm_sql_server']
        }
    }

    # GCP Service Mappings
    GCP_SERVICES = {
        'gke': {
            'name': 'Google Kubernetes Engine',
            'category': 'compute',
            'resource_types': ['google_container_cluster', 'google_container_node_pool']
        },
        'cloudsql': {
            'name': 'Cloud SQL',
            'category': 'database',
            'resource_types': ['google_sql_database_instance', 'google_sql_database', 'google_sql_user']
        },
        'alloydb': {
            'name': 'AlloyDB',
            'category': 'database',
            'resource_types': ['google_alloydb_cluster', 'google_alloydb_instance']
        },
        'memorystore': {
            'name': 'Memorystore',
            'category': 'database',
            'resource_types': ['google_redis_instance', 'google_memcache_instance']
        },
        'compute': {
            'name': 'Compute Engine',
            'category': 'compute',
            'resource_types': ['google_compute_instance', 'google_compute_instance_template']
        },
        'storage': {
            'name': 'Cloud Storage',
            'category': 'storage',
            'resource_types': ['google_storage_bucket', 'google_storage_bucket_object']
        },
        'vpc': {
            'name': 'Virtual Private Cloud',
            'category': 'networking',
            'resource_types': ['google_compute_network', 'google_compute_subnetwork', 'google_compute_firewall']
        },
        'functions': {
            'name': 'Cloud Functions',
            'category': 'compute',
            'resource_types': ['google_cloudfunctions_function', 'google_cloudfunctions2_function']
        },
        'kms': {
            'name': 'Cloud KMS',
            'category': 'security',
            'resource_types': ['google_kms_key_ring', 'google_kms_crypto_key']
        }
    }

    def __init__(self):
        """Initialize the Cloud Identifier."""
        # Build reverse lookup maps
        self.resource_type_to_aws_service = self._build_resource_type_map(self.AWS_SERVICES)
        self.resource_type_to_azure_service = self._build_resource_type_map(self.AZURE_SERVICES)
        self.resource_type_to_gcp_service = self._build_resource_type_map(self.GCP_SERVICES)

    def _build_resource_type_map(self, service_map: Dict) -> Dict[str, str]:
        """Build a reverse lookup map from resource type to service key."""
        result = {}
        for service_key, service_info in service_map.items():
            for resource_type in service_info['resource_types']:
                result[resource_type] = service_key
        return result

    def identify_provider(self, resource_type: str, provider_name: str) -> CloudProvider:
        """Identify cloud provider from resource type and provider name.
        
        Args:
            resource_type: Terraform resource type (e.g., 'google_container_cluster')
            provider_name: Provider name from Terraform plan
            
        Returns:
            CloudProvider enum
        """
        # Check provider name first
        for provider, patterns in self.PROVIDER_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, provider_name, re.IGNORECASE):
                    return provider

        # Check resource type
        for provider, patterns in self.PROVIDER_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, resource_type, re.IGNORECASE):
                    return provider

        return CloudProvider.UNKNOWN

    def identify_service(self, resource_type: str, provider: CloudProvider) -> Optional[CloudService]:
        """Identify cloud service from resource type.
        
        Args:
            resource_type: Terraform resource type
            provider: Cloud provider
            
        Returns:
            CloudService or None
        """
        if provider == CloudProvider.AWS:
            service_key = self.resource_type_to_aws_service.get(resource_type)
            if service_key:
                service_info = self.AWS_SERVICES[service_key]
                return CloudService(
                    provider=provider,
                    service_name=service_info['name'],
                    service_category=service_info['category'],
                    resource_types=service_info['resource_types']
                )

        elif provider == CloudProvider.AZURE:
            service_key = self.resource_type_to_azure_service.get(resource_type)
            if service_key:
                service_info = self.AZURE_SERVICES[service_key]
                return CloudService(
                    provider=provider,
                    service_name=service_info['name'],
                    service_category=service_info['category'],
                    resource_types=service_info['resource_types']
                )

        elif provider == CloudProvider.GCP:
            service_key = self.resource_type_to_gcp_service.get(resource_type)
            if service_key:
                service_info = self.GCP_SERVICES[service_key]
                return CloudService(
                    provider=provider,
                    service_name=service_info['name'],
                    service_category=service_info['category'],
                    resource_types=service_info['resource_types']
                )

        return None

    def identify_from_plan(self, parsed_plan) -> IdentificationResult:
        """Identify all providers and services from a parsed Terraform plan.
        
        Args:
            parsed_plan: ParsedTerraformPlan object
            
        Returns:
            IdentificationResult
        """
        providers = set()
        services = []
        service_names_seen = set()
        resource_count_by_provider = {}

        for resource in parsed_plan.resources:
            # Identify provider
            provider = self.identify_provider(resource.resource_type, resource.provider)
            providers.add(provider)

            # Count resources by provider
            resource_count_by_provider[provider] = resource_count_by_provider.get(provider, 0) + 1

            # Identify service
            service = self.identify_service(resource.resource_type, provider)
            if service and service.service_name not in service_names_seen:
                services.append(service)
                service_names_seen.add(service.service_name)

        # Determine primary provider (most resources)
        primary_provider = CloudProvider.UNKNOWN
        max_count = 0
        for provider, count in resource_count_by_provider.items():
            if provider != CloudProvider.UNKNOWN and count > max_count:
                primary_provider = provider
                max_count = count

        return IdentificationResult(
            primary_provider=primary_provider,
            providers=providers,
            services=services,
            resource_count_by_provider=resource_count_by_provider
        )

    def get_service_name(self, resource_type: str) -> Optional[str]:
        """Get the service name for a given resource type.
        
        Args:
            resource_type: Terraform resource type
            
        Returns:
            Service name or None
        """
        # Try AWS
        service_key = self.resource_type_to_aws_service.get(resource_type)
        if service_key:
            return self.AWS_SERVICES[service_key]['name']

        # Try Azure
        service_key = self.resource_type_to_azure_service.get(resource_type)
        if service_key:
            return self.AZURE_SERVICES[service_key]['name']

        # Try GCP
        service_key = self.resource_type_to_gcp_service.get(resource_type)
        if service_key:
            return self.GCP_SERVICES[service_key]['name']

        return None
