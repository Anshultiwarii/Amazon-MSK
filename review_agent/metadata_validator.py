"""Metadata and Tagging Validator.

Validates Cost-Center Metadata Policy compliance for:
- AWS tags
- Azure tags  
- GCP labels
"""

import re
from typing import List, Dict, Optional, Set
from pathlib import Path

from .schemas import Finding, Severity, FindingCategory, CloudProvider


class MetadataValidator:
    """Validates metadata/tagging requirements for cloud resources."""
    
    # Default required tags/labels (Cost-Center Metadata Policy)
    DEFAULT_REQUIRED_METADATA = [
        'cost_center',
        'business_unit',
        'environment',
        'owner',
        'application',
        'project'
    ]
    
    # AWS resources that support tags
    AWS_TAGGABLE_RESOURCES = [
        'aws_instance', 'aws_db_instance', 'aws_rds_cluster', 'aws_elasticache_cluster',
        'aws_elasticache_replication_group', 'aws_msk_cluster', 'aws_eks_cluster',
        'aws_s3_bucket', 'aws_vpc', 'aws_subnet', 'aws_security_group',
        'aws_lambda_function', 'aws_dynamodb_table', 'aws_kms_key'
    ]
    
    # Azure resources that support tags
    AZURE_TAGGABLE_RESOURCES = [
        'azurerm_virtual_machine', 'azurerm_postgresql_flexible_server',
        'azurerm_postgresql_server', 'azurerm_redis_cache', 'azurerm_kubernetes_cluster',
        'azurerm_storage_account', 'azurerm_virtual_network', 'azurerm_subnet',
        'azurerm_network_security_group', 'azurerm_sql_server', 'azurerm_cosmosdb_account'
    ]
    
    # GCP resources that support labels
    GCP_LABELABLE_RESOURCES = [
        'google_compute_instance', 'google_sql_database_instance', 'google_container_cluster',
        'google_redis_instance', 'google_storage_bucket', 'google_compute_network',
        'google_compute_subnetwork', 'google_bigquery_dataset', 'google_pubsub_topic'
    ]
    
    def __init__(self, required_metadata: Optional[List[str]] = None, config: Optional[Dict] = None):
        """
        Initialize metadata validator.
        
        Args:
            required_metadata: List of required metadata keys
            config: Optional configuration
        """
        self.required_metadata = required_metadata or self.DEFAULT_REQUIRED_METADATA
        self.config = config or {}
        self.strict_mode = self.config.get('strict_mode', True)
    
    def validate_file(self, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate metadata/tagging in a Terraform file."""
        findings = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if cloud_provider == CloudProvider.AWS:
                findings = self._validate_aws_tags(content, filepath)
            elif cloud_provider == CloudProvider.AZURE:
                findings = self._validate_azure_tags(content, filepath)
            elif cloud_provider == CloudProvider.GCP:
                findings = self._validate_gcp_labels(content, filepath)
        
        except Exception:
            pass
        
        return findings
    
    def _validate_aws_tags(self, content: str, filepath: str) -> List[Finding]:
        """Validate AWS resource tags."""
        findings = []
        
        # Extract all resource blocks
        resource_pattern = r'resource\s+"([^"]+)"\s+"([^"]+)"\s*{([^}]*(?:{[^}]*}[^}]*)*)}'
        matches = re.finditer(resource_pattern, content, re.DOTALL)
        
        for match in matches:
            resource_type = match.group(1)
            resource_name = match.group(2)
            resource_block = match.group(3)
            
            # Check if this resource type should have tags
            if resource_type in self.AWS_TAGGABLE_RESOURCES:
                tag_findings = self._check_aws_resource_tags(
                    resource_type,
                    resource_name,
                    resource_block,
                    filepath
                )
                findings.extend(tag_findings)
        
        return findings
    
    def _check_aws_resource_tags(self, resource_type: str, resource_name: str,
                                 resource_block: str, filepath: str) -> List[Finding]:
        """Check tags on an AWS resource."""
        findings = []
        
        # Look for tags block
        tags_pattern = r'tags\s*=\s*{([^}]*(?:{[^}]*}[^}]*)*)'
        tags_match = re.search(tags_pattern, resource_block, re.DOTALL)
        
        if not tags_match:
            # No tags block found
            findings.append(Finding(
                finding_id=f"metadata-aws-missing-tags-{resource_name}",
                rule_id="metadata.aws.tags_required",
                category=FindingCategory.METADATA,
                severity=Severity.HIGH,
                cloud_provider=CloudProvider.AWS,
                cloud_service=None,
                file=filepath,
                line=None,
                resource=f"{resource_type}.{resource_name}",
                message=f"Resource '{resource_name}' is missing required tags block",
                policy_reference="Cost-Center Metadata Policy",
                remediation=f"Add tags block with required metadata: {', '.join(self.required_metadata)}"
            ))
            return findings
        
        tags_block = tags_match.group(1)
        
        # Extract existing tags
        existing_tags = self._extract_tags_from_block(tags_block)
        
        # Check for missing required tags
        missing_tags = []
        for required_tag in self.required_metadata:
            # Check both exact match and case-insensitive
            tag_found = any(
                tag.lower() == required_tag.lower() or
                tag.replace('-', '_').lower() == required_tag.lower()
                for tag in existing_tags
            )
            
            if not tag_found:
                missing_tags.append(required_tag)
        
        if missing_tags:
            findings.append(Finding(
                finding_id=f"metadata-aws-incomplete-tags-{resource_name}",
                rule_id="metadata.aws.required_tags_missing",
                category=FindingCategory.METADATA,
                severity=Severity.MEDIUM,
                cloud_provider=CloudProvider.AWS,
                cloud_service=None,
                file=filepath,
                line=None,
                resource=f"{resource_type}.{resource_name}",
                message=f"Resource '{resource_name}' is missing required tags: {', '.join(missing_tags)}",
                policy_reference="Cost-Center Metadata Policy",
                remediation=f"Add missing tags to the tags block: {', '.join(missing_tags)}"
            ))
        
        return findings
    
    def _validate_azure_tags(self, content: str, filepath: str) -> List[Finding]:
        """Validate Azure resource tags."""
        findings = []
        
        resource_pattern = r'resource\s+"([^"]+)"\s+"([^"]+)"\s*{([^}]*(?:{[^}]*}[^}]*)*)}'
        matches = re.finditer(resource_pattern, content, re.DOTALL)
        
        for match in matches:
            resource_type = match.group(1)
            resource_name = match.group(2)
            resource_block = match.group(3)
            
            if resource_type in self.AZURE_TAGGABLE_RESOURCES:
                tag_findings = self._check_azure_resource_tags(
                    resource_type,
                    resource_name,
                    resource_block,
                    filepath
                )
                findings.extend(tag_findings)
        
        return findings
    
    def _check_azure_resource_tags(self, resource_type: str, resource_name: str,
                                   resource_block: str, filepath: str) -> List[Finding]:
        """Check tags on an Azure resource."""
        findings = []
        
        # Azure uses 'tags' similar to AWS
        tags_pattern = r'tags\s*=\s*{([^}]*(?:{[^}]*}[^}]*)*)'
        tags_match = re.search(tags_pattern, resource_block, re.DOTALL)
        
        if not tags_match:
            findings.append(Finding(
                finding_id=f"metadata-azure-missing-tags-{resource_name}",
                rule_id="metadata.azure.tags_required",
                category=FindingCategory.METADATA,
                severity=Severity.HIGH,
                cloud_provider=CloudProvider.AZURE,
                cloud_service=None,
                file=filepath,
                line=None,
                resource=f"{resource_type}.{resource_name}",
                message=f"Resource '{resource_name}' is missing required tags block",
                policy_reference="Cost-Center Metadata Policy",
                remediation=f"Add tags block with required metadata: {', '.join(self.required_metadata)}"
            ))
            return findings
        
        tags_block = tags_match.group(1)
        existing_tags = self._extract_tags_from_block(tags_block)
        
        missing_tags = []
        for required_tag in self.required_metadata:
            tag_found = any(
                tag.lower() == required_tag.lower() or
                tag.replace('-', '_').lower() == required_tag.lower()
                for tag in existing_tags
            )
            
            if not tag_found:
                missing_tags.append(required_tag)
        
        if missing_tags:
            findings.append(Finding(
                finding_id=f"metadata-azure-incomplete-tags-{resource_name}",
                rule_id="metadata.azure.required_tags_missing",
                category=FindingCategory.METADATA,
                severity=Severity.MEDIUM,
                cloud_provider=CloudProvider.AZURE,
                cloud_service=None,
                file=filepath,
                line=None,
                resource=f"{resource_type}.{resource_name}",
                message=f"Resource '{resource_name}' is missing required tags: {', '.join(missing_tags)}",
                policy_reference="Cost-Center Metadata Policy",
                remediation=f"Add missing tags to the tags block: {', '.join(missing_tags)}"
            ))
        
        return findings
    
    def _validate_gcp_labels(self, content: str, filepath: str) -> List[Finding]:
        """Validate GCP resource labels."""
        findings = []
        
        resource_pattern = r'resource\s+"([^"]+)"\s+"([^"]+)"\s*{([^}]*(?:{[^}]*}[^}]*)*)}'
        matches = re.finditer(resource_pattern, content, re.DOTALL)
        
        for match in matches:
            resource_type = match.group(1)
            resource_name = match.group(2)
            resource_block = match.group(3)
            
            if resource_type in self.GCP_LABELABLE_RESOURCES:
                label_findings = self._check_gcp_resource_labels(
                    resource_type,
                    resource_name,
                    resource_block,
                    filepath
                )
                findings.extend(label_findings)
        
        return findings
    
    def _check_gcp_resource_labels(self, resource_type: str, resource_name: str,
                                   resource_block: str, filepath: str) -> List[Finding]:
        """Check labels on a GCP resource."""
        findings = []
        
        # GCP uses 'labels' instead of 'tags'
        labels_pattern = r'labels\s*=\s*{([^}]*(?:{[^}]*}[^}]*)*)'
        labels_match = re.search(labels_pattern, resource_block, re.DOTALL)
        
        if not labels_match:
            findings.append(Finding(
                finding_id=f"metadata-gcp-missing-labels-{resource_name}",
                rule_id="metadata.gcp.labels_required",
                category=FindingCategory.METADATA,
                severity=Severity.HIGH,
                cloud_provider=CloudProvider.GCP,
                cloud_service=None,
                file=filepath,
                line=None,
                resource=f"{resource_type}.{resource_name}",
                message=f"Resource '{resource_name}' is missing required labels block",
                policy_reference="Cost-Center Metadata Policy",
                remediation=f"Add labels block with required metadata: {', '.join(self.required_metadata)}"
            ))
            return findings
        
        labels_block = labels_match.group(1)
        existing_labels = self._extract_tags_from_block(labels_block)
        
        missing_labels = []
        for required_label in self.required_metadata:
            # GCP labels must be lowercase and use underscores or hyphens
            label_found = any(
                label.lower().replace('-', '_') == required_label.lower().replace('-', '_')
                for label in existing_labels
            )
            
            if not label_found:
                missing_labels.append(required_label)
        
        if missing_labels:
            findings.append(Finding(
                finding_id=f"metadata-gcp-incomplete-labels-{resource_name}",
                rule_id="metadata.gcp.required_labels_missing",
                category=FindingCategory.METADATA,
                severity=Severity.MEDIUM,
                cloud_provider=CloudProvider.GCP,
                cloud_service=None,
                file=filepath,
                line=None,
                resource=f"{resource_type}.{resource_name}",
                message=f"Resource '{resource_name}' is missing required labels: {', '.join(missing_labels)}",
                policy_reference="Cost-Center Metadata Policy",
                remediation=f"Add missing labels to the labels block: {', '.join(missing_labels)}"
            ))
        
        return findings
    
    def _extract_tags_from_block(self, tags_block: str) -> Set[str]:
        """Extract tag/label keys from a tags/labels block."""
        tags = set()
        
        # Match key-value pairs
        # Handles: key = "value" or key = value or "key" = "value"
        tag_pattern = r'[\"\']?([a-zA-Z0-9_-]+)[\"\']?\s*='
        matches = re.finditer(tag_pattern, tags_block)
        
        for match in matches:
            tag_key = match.group(1)
            tags.add(tag_key)
        
        return tags
    
    def validate_module_metadata_propagation(self, module_dir: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate that metadata propagates through module hierarchy."""
        findings = []
        
        # This is a more advanced check that would require analyzing
        # module inputs/outputs and how tags are passed through
        # For now, we'll do a basic check
        
        try:
            module_path = Path(module_dir)
            
            # Check if module has variables for required metadata
            variables_file = module_path / 'variables.tf'
            if variables_file.exists():
                with open(variables_file, 'r') as f:
                    content = f.read()
                
                # Check for tags/labels variable
                if cloud_provider == CloudProvider.GCP:
                    if 'variable "labels"' not in content and 'variable "tags"' not in content:
                        findings.append(Finding(
                            finding_id="metadata-module-no-labels-var",
                            rule_id="metadata.module.labels_variable_missing",
                            category=FindingCategory.METADATA,
                            severity=Severity.MEDIUM,
                            cloud_provider=cloud_provider,
                            cloud_service=None,
                            file=str(variables_file),
                            line=None,
                            resource="module",
                            message="Module does not expose a labels/tags variable for metadata propagation",
                            policy_reference="Cost-Center Metadata Policy",
                            remediation="Add a variable for labels/tags to allow metadata to be passed to the module"
                        ))
                else:
                    if 'variable "tags"' not in content:
                        findings.append(Finding(
                            finding_id="metadata-module-no-tags-var",
                            rule_id="metadata.module.tags_variable_missing",
                            category=FindingCategory.METADATA,
                            severity=Severity.MEDIUM,
                            cloud_provider=cloud_provider,
                            cloud_service=None,
                            file=str(variables_file),
                            line=None,
                            resource="module",
                            message="Module does not expose a tags variable for metadata propagation",
                            policy_reference="Cost-Center Metadata Policy",
                            remediation="Add a variable for tags to allow metadata to be passed to the module"
                        ))
        
        except Exception:
            pass
        
        return findings
