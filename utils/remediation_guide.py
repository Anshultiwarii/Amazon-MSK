"""Remediation Guidance System.

This module provides detailed remediation guidance for common
security policy violations across AWS, Azure, and GCP.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class RemediationGuidance:
    """Detailed remediation guidance for a policy violation."""
    policy_id: str
    resource_type: str
    cloud_provider: str
    violation_description: str
    remediation_steps: List[str]
    terraform_example: Optional[str]
    documentation_links: List[str]
    estimated_effort: str  # 'LOW', 'MEDIUM', 'HIGH'
    requires_recreation: bool


class RemediationGuideProvider:
    """Provides remediation guidance for security policy violations."""

    def __init__(self):
        """Initialize the remediation guide provider."""
        self.guidance_db = self._build_guidance_database()

    def _build_guidance_database(self) -> Dict[str, RemediationGuidance]:
        """Build the remediation guidance database."""
        return {
            # GCP - GKE Shielded Nodes
            "SEC-GCP-GKE-001": RemediationGuidance(
                policy_id="SEC-GCP-GKE-001",
                resource_type="google_container_cluster",
                cloud_provider="GCP",
                violation_description="GKE cluster does not have Shielded Nodes enabled",
                remediation_steps=[
                    "Add 'enable_shielded_nodes = true' to the google_container_cluster resource",
                    "Note: Shielded Nodes can only be enabled at cluster creation time",
                    "If the cluster already exists, you will need to create a new cluster with Shielded Nodes enabled",
                    "Plan a migration strategy to move workloads to the new cluster",
                    "Update your Terraform configuration before applying"
                ],
                terraform_example="""
resource "google_container_cluster" "primary" {
  name     = "my-gke-cluster"
  location = "us-central1"

  # Enable Shielded Nodes (REQUIRED)
  enable_shielded_nodes = true

  # Other recommended security settings
  network_policy {
    enabled = true
  }

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }
}
                """,
                documentation_links=[
                    "https://cloud.google.com/kubernetes-engine/docs/how-to/shielded-gke-nodes",
                    "https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/container_cluster#enable_shielded_nodes"
                ],
                estimated_effort="HIGH",
                requires_recreation=True
            ),

            # GCP - Cloud SQL Public IP
            "SEC-GCP-SQL-001": RemediationGuidance(
                policy_id="SEC-GCP-SQL-001",
                resource_type="google_sql_database_instance",
                cloud_provider="GCP",
                violation_description="Cloud SQL instance has public IP enabled",
                remediation_steps=[
                    "Disable public IP by setting 'ipv4_enabled = false' in ip_configuration",
                    "Enable private IP by adding 'private_network' configuration",
                    "Ensure VPC peering is configured for private connectivity",
                    "Update application connection strings to use private IP",
                    "Configure Cloud SQL Proxy for secure access if needed",
                    "Test connectivity before removing public IP"
                ],
                terraform_example="""
resource "google_sql_database_instance" "main" {
  name             = "my-database-instance"
  database_version = "POSTGRES_14"
  region           = "us-central1"

  settings {
    tier = "db-f1-micro"

    ip_configuration {
      # Disable public IP (REQUIRED)
      ipv4_enabled = false

      # Enable private IP
      private_network = google_compute_network.private_network.id
      require_ssl     = true
    }

    backup_configuration {
      enabled = true
    }
  }
}
                """,
                documentation_links=[
                    "https://cloud.google.com/sql/docs/mysql/configure-private-ip",
                    "https://cloud.google.com/sql/docs/mysql/private-ip",
                    "https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/sql_database_instance"
                ],
                estimated_effort="MEDIUM",
                requires_recreation=False
            ),

            # AWS - ElastiCache Encryption at Rest
            "SEC-AWS-ENC-001": RemediationGuidance(
                policy_id="SEC-AWS-ENC-001",
                resource_type="aws_elasticache_replication_group",
                cloud_provider="AWS",
                violation_description="ElastiCache replication group does not have encryption at rest enabled",
                remediation_steps=[
                    "Add 'at_rest_encryption_enabled = true' to the aws_elasticache_replication_group resource",
                    "Note: Encryption at rest can only be enabled at creation time",
                    "If the replication group already exists, you must create a new one with encryption enabled",
                    "Plan a migration strategy (e.g., backup/restore or blue-green deployment)",
                    "Ensure your application can handle the transition"
                ],
                terraform_example="""
resource "aws_elasticache_replication_group" "example" {
  replication_group_id       = "my-redis-cluster"
  replication_group_description = "Redis cluster with encryption"
  node_type                  = "cache.t3.micro"
  number_cache_clusters      = 2
  port                       = 6379
  parameter_group_name       = "default.redis7"

  # Enable encryption at rest (REQUIRED)
  at_rest_encryption_enabled = true

  # Enable encryption in transit (REQUIRED)
  transit_encryption_enabled = true

  # Use auth token for additional security
  auth_token = var.redis_auth_token

  # Other security settings
  subnet_group_name = aws_elasticache_subnet_group.example.name
  security_group_ids = [aws_security_group.redis.id]
}
                """,
                documentation_links=[
                    "https://docs.aws.amazon.com/AmazonElastiCache/latest/red-ug/at-rest-encryption.html",
                    "https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/elasticache_replication_group"
                ],
                estimated_effort="HIGH",
                requires_recreation=True
            ),

            # AWS - ElastiCache Transit Encryption
            "SEC-AWS-ENC-002": RemediationGuidance(
                policy_id="SEC-AWS-ENC-002",
                resource_type="aws_elasticache_replication_group",
                cloud_provider="AWS",
                violation_description="ElastiCache replication group does not have transit encryption enabled",
                remediation_steps=[
                    "Add 'transit_encryption_enabled = true' to the resource",
                    "Note: Transit encryption can only be enabled at creation time",
                    "Configure an auth token for authentication",
                    "Update application connection strings to use TLS",
                    "Test application connectivity with TLS enabled"
                ],
                terraform_example="""
resource "aws_elasticache_replication_group" "example" {
  replication_group_id       = "my-redis-cluster"
  replication_group_description = "Redis cluster with encryption"
  node_type                  = "cache.t3.micro"
  number_cache_clusters      = 2

  # Enable encryption in transit (REQUIRED)
  transit_encryption_enabled = true
  auth_token                 = var.redis_auth_token

  # Also enable at-rest encryption
  at_rest_encryption_enabled = true
}
                """,
                documentation_links=[
                    "https://docs.aws.amazon.com/AmazonElastiCache/latest/red-ug/in-transit-encryption.html",
                    "https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/elasticache_replication_group"
                ],
                estimated_effort="HIGH",
                requires_recreation=True
            ),

            # Azure - PostgreSQL Public Access
            "SEC-AZURE-PG-001": RemediationGuidance(
                policy_id="SEC-AZURE-PG-001",
                resource_type="azurerm_postgresql_flexible_server",
                cloud_provider="AZURE",
                violation_description="Azure PostgreSQL server allows public network access",
                remediation_steps=[
                    "Set 'public_network_access_enabled = false' in the resource configuration",
                    "Configure private endpoint or VNet integration for secure access",
                    "Update connection strings to use private endpoint",
                    "Configure DNS for private endpoint resolution",
                    "Test connectivity from your application",
                    "Remove any firewall rules allowing public access"
                ],
                terraform_example="""
resource "azurerm_postgresql_flexible_server" "example" {
  name                = "my-postgresql-server"
  resource_group_name = azurerm_resource_group.example.name
  location            = azurerm_resource_group.example.location
  version             = "14"
  
  # Disable public network access (REQUIRED)
  public_network_access_enabled = false
  
  # Configure private access
  delegated_subnet_id = azurerm_subnet.example.id
  private_dns_zone_id = azurerm_private_dns_zone.example.id
  
  administrator_login    = "psqladmin"
  administrator_password = var.admin_password
  
  storage_mb = 32768
  sku_name   = "GP_Standard_D2s_v3"
}

# Private DNS Zone
resource "azurerm_private_dns_zone" "example" {
  name                = "privatelink.postgres.database.azure.com"
  resource_group_name = azurerm_resource_group.example.name
}
                """,
                documentation_links=[
                    "https://docs.microsoft.com/en-us/azure/postgresql/flexible-server/concepts-networking",
                    "https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/postgresql_flexible_server"
                ],
                estimated_effort="MEDIUM",
                requires_recreation=False
            )
        }

    def get_guidance(self, policy_id: str) -> Optional[RemediationGuidance]:
        """Get remediation guidance for a specific policy.
        
        Args:
            policy_id: Policy identifier
            
        Returns:
            RemediationGuidance or None if not found
        """
        return self.guidance_db.get(policy_id)

    def get_guidance_for_resource(
        self,
        policy_id: str,
        resource_type: str,
        cloud_provider: str
    ) -> Optional[RemediationGuidance]:
        """Get remediation guidance for a specific resource type and provider.
        
        Args:
            policy_id: Policy identifier
            resource_type: Terraform resource type
            cloud_provider: Cloud provider (AWS, AZURE, GCP)
            
        Returns:
            RemediationGuidance or None
        """
        guidance = self.guidance_db.get(policy_id)
        if guidance and guidance.resource_type == resource_type:
            return guidance
        return None

    def format_guidance(self, guidance: RemediationGuidance) -> str:
        """Format remediation guidance as a human-readable string.
        
        Args:
            guidance: RemediationGuidance object
            
        Returns:
            Formatted guidance string
        """
        lines = []
        lines.append("="*70)
        lines.append(f"REMEDIATION GUIDANCE: {guidance.policy_id}")
        lines.append("="*70)
        lines.append("")
        lines.append(f"Cloud Provider: {guidance.cloud_provider}")
        lines.append(f"Resource Type: {guidance.resource_type}")
        lines.append(f"Estimated Effort: {guidance.estimated_effort}")
        lines.append(f"Requires Resource Recreation: {'Yes' if guidance.requires_recreation else 'No'}")
        lines.append("")
        lines.append("Violation:")
        lines.append(f"  {guidance.violation_description}")
        lines.append("")
        lines.append("Remediation Steps:")
        for i, step in enumerate(guidance.remediation_steps, 1):
            lines.append(f"  {i}. {step}")
        lines.append("")
        
        if guidance.terraform_example:
            lines.append("Terraform Example:")
            lines.append(guidance.terraform_example)
            lines.append("")
        
        if guidance.documentation_links:
            lines.append("Documentation:")
            for link in guidance.documentation_links:
                lines.append(f"  - {link}")
            lines.append("")
        
        lines.append("="*70)
        return "\n".join(lines)

    def list_all_policies(self) -> List[str]:
        """List all policy IDs with available guidance.
        
        Returns:
            List of policy IDs
        """
        return list(self.guidance_db.keys())

    def get_guidance_by_provider(self, cloud_provider: str) -> List[RemediationGuidance]:
        """Get all remediation guidance for a specific cloud provider.
        
        Args:
            cloud_provider: Cloud provider (AWS, AZURE, GCP)
            
        Returns:
            List of RemediationGuidance objects
        """
        return [
            guidance for guidance in self.guidance_db.values()
            if guidance.cloud_provider == cloud_provider
        ]
