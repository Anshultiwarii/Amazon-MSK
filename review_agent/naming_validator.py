"""Naming Convention Validator.

Validates Terraform naming conventions for:
- Terraform identifiers (variables, outputs, locals, resources)
- Cloud resource names (AWS, Azure, GCP)
"""

import re
from typing import List, Dict, Optional
from pathlib import Path

from .schemas import Finding, Severity, FindingCategory, CloudProvider


class NamingValidator:
    """Validates naming conventions for Terraform and cloud resources."""
    
    # Terraform identifier naming: lowercase_with_underscores
    TERRAFORM_IDENTIFIER_PATTERN = r'^[a-z][a-z0-9_]*$'
    
    # AWS naming patterns
    AWS_NAMING_PATTERNS = {
        'default': r'^[a-z][a-z0-9-]*$',  # lowercase with hyphens
        'prefix_required': True,
        'environment_required': True,
        'max_length': 63
    }
    
    # Azure naming patterns
    AZURE_NAMING_PATTERNS = {
        'default': r'^[a-z][a-z0-9-]*$',  # lowercase with hyphens
        'prefix_required': True,
        'environment_required': True,
        'max_length': 63
    }
    
    # GCP naming patterns
    GCP_NAMING_PATTERNS = {
        'default': r'^[a-z][a-z0-9-]*$',  # lowercase with hyphens
        'prefix_required': True,
        'environment_required': False,
        'max_length': 63
    }
    
    # Common environment identifiers
    ENVIRONMENT_PATTERNS = ['dev', 'test', 'stage', 'staging', 'prod', 'production', 'uat', 'qa']
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize naming validator.
        
        Args:
            config: Optional configuration for naming standards
        """
        self.config = config or {}
        self.required_prefix = self.config.get('required_prefix')
        self.required_suffix = self.config.get('required_suffix')
        self.environment_required = self.config.get('environment_required', True)
    
    def validate_terraform_identifiers(self, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate Terraform identifier naming conventions."""
        findings = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract and validate variables
            findings.extend(self._validate_variables(content, filepath, cloud_provider))
            
            # Extract and validate outputs
            findings.extend(self._validate_outputs(content, filepath, cloud_provider))
            
            # Extract and validate locals
            findings.extend(self._validate_locals(content, filepath, cloud_provider))
            
            # Extract and validate resource names
            findings.extend(self._validate_resource_identifiers(content, filepath, cloud_provider))
        
        except Exception:
            pass
        
        return findings
    
    def validate_cloud_resource_names(self, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate cloud resource naming conventions."""
        findings = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract resource blocks and validate names
            resource_pattern = r'resource\s+"([^"]+)"\s+"([^"]+)"\s*{([^}]*(?:{[^}]*}[^}]*)*)}'
            matches = re.finditer(resource_pattern, content, re.DOTALL)
            
            for match in matches:
                resource_type = match.group(1)
                resource_name_identifier = match.group(2)
                resource_block = match.group(3)
                
                # Find the actual cloud resource name
                name_findings = self._extract_and_validate_resource_name(
                    resource_type,
                    resource_name_identifier,
                    resource_block,
                    filepath,
                    cloud_provider
                )
                findings.extend(name_findings)
        
        except Exception:
            pass
        
        return findings
    
    def _validate_variables(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate variable naming."""
        findings = []
        
        # Match variable blocks
        variable_pattern = r'variable\s+"([^"]+)"'
        matches = re.finditer(variable_pattern, content)
        
        for match in matches:
            var_name = match.group(1)
            line_num = content[:match.start()].count('\n') + 1
            
            if not re.match(self.TERRAFORM_IDENTIFIER_PATTERN, var_name):
                findings.append(Finding(
                    finding_id=f"naming-variable-{line_num}",
                    rule_id="naming.terraform.variable",
                    category=FindingCategory.NAMING,
                    severity=Severity.MEDIUM,
                    cloud_provider=cloud_provider,
                    cloud_service=None,
                    file=filepath,
                    line=line_num,
                    resource=f"variable.{var_name}",
                    message=f"Variable '{var_name}' does not follow naming convention (lowercase_with_underscores)",
                    policy_reference="Terraform Naming Standards",
                    remediation=f"Rename variable to use lowercase letters, numbers, and underscores only. Example: {self._suggest_terraform_name(var_name)}"
                ))
        
        return findings
    
    def _validate_outputs(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate output naming."""
        findings = []
        
        output_pattern = r'output\s+"([^"]+)"'
        matches = re.finditer(output_pattern, content)
        
        for match in matches:
            output_name = match.group(1)
            line_num = content[:match.start()].count('\n') + 1
            
            if not re.match(self.TERRAFORM_IDENTIFIER_PATTERN, output_name):
                findings.append(Finding(
                    finding_id=f"naming-output-{line_num}",
                    rule_id="naming.terraform.output",
                    category=FindingCategory.NAMING,
                    severity=Severity.MEDIUM,
                    cloud_provider=cloud_provider,
                    cloud_service=None,
                    file=filepath,
                    line=line_num,
                    resource=f"output.{output_name}",
                    message=f"Output '{output_name}' does not follow naming convention (lowercase_with_underscores)",
                    policy_reference="Terraform Naming Standards",
                    remediation=f"Rename output to use lowercase letters, numbers, and underscores only. Example: {self._suggest_terraform_name(output_name)}"
                ))
        
        return findings
    
    def _validate_locals(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate local variable naming."""
        findings = []
        
        # Match locals block
        locals_pattern = r'locals\s*{([^}]*(?:{[^}]*}[^}]*)*)'
        matches = re.finditer(locals_pattern, content, re.DOTALL)
        
        for match in matches:
            locals_block = match.group(1)
            block_start = match.start()
            
            # Extract individual local assignments
            local_pattern = r'(\w+)\s*='
            local_matches = re.finditer(local_pattern, locals_block)
            
            for local_match in local_matches:
                local_name = local_match.group(1)
                line_num = content[:block_start + local_match.start()].count('\n') + 1
                
                if not re.match(self.TERRAFORM_IDENTIFIER_PATTERN, local_name):
                    findings.append(Finding(
                        finding_id=f"naming-local-{line_num}",
                        rule_id="naming.terraform.local",
                        category=FindingCategory.NAMING,
                        severity=Severity.LOW,
                        cloud_provider=cloud_provider,
                        cloud_service=None,
                        file=filepath,
                        line=line_num,
                        resource=f"local.{local_name}",
                        message=f"Local '{local_name}' does not follow naming convention (lowercase_with_underscores)",
                        policy_reference="Terraform Naming Standards",
                        remediation=f"Rename local to use lowercase letters, numbers, and underscores only. Example: {self._suggest_terraform_name(local_name)}"
                    ))
        
        return findings
    
    def _validate_resource_identifiers(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate resource identifier naming (the Terraform name, not cloud name)."""
        findings = []
        
        resource_pattern = r'resource\s+"([^"]+)"\s+"([^"]+)"'
        matches = re.finditer(resource_pattern, content)
        
        for match in matches:
            resource_type = match.group(1)
            resource_identifier = match.group(2)
            line_num = content[:match.start()].count('\n') + 1
            
            if not re.match(self.TERRAFORM_IDENTIFIER_PATTERN, resource_identifier):
                findings.append(Finding(
                    finding_id=f"naming-resource-id-{line_num}",
                    rule_id="naming.terraform.resource_identifier",
                    category=FindingCategory.NAMING,
                    severity=Severity.MEDIUM,
                    cloud_provider=cloud_provider,
                    cloud_service=None,
                    file=filepath,
                    line=line_num,
                    resource=f"{resource_type}.{resource_identifier}",
                    message=f"Resource identifier '{resource_identifier}' does not follow naming convention (lowercase_with_underscores)",
                    policy_reference="Terraform Naming Standards",
                    remediation=f"Rename resource identifier to use lowercase letters, numbers, and underscores only. Example: {self._suggest_terraform_name(resource_identifier)}"
                ))
        
        return findings
    
    def _extract_and_validate_resource_name(self, resource_type: str, resource_identifier: str,
                                           resource_block: str, filepath: str,
                                           cloud_provider: CloudProvider) -> List[Finding]:
        """Extract and validate actual cloud resource name."""
        findings = []
        
        # Look for name attribute
        name_pattern = r'name\s*=\s*"([^"]+)"'
        name_match = re.search(name_pattern, resource_block)
        
        if name_match:
            resource_name = name_match.group(1)
            
            # Skip if it's a variable reference
            if '${' in resource_name or 'var.' in resource_name:
                return findings
            
            # Validate based on cloud provider
            validation_result = self._validate_cloud_name(resource_name, cloud_provider)
            
            if not validation_result['valid']:
                findings.append(Finding(
                    finding_id=f"naming-cloud-resource-{resource_identifier}",
                    rule_id=f"naming.{cloud_provider.value}.resource_name",
                    category=FindingCategory.NAMING,
                    severity=Severity.MEDIUM,
                    cloud_provider=cloud_provider,
                    cloud_service=None,
                    file=filepath,
                    line=None,
                    resource=f"{resource_type}.{resource_identifier}",
                    message=f"Cloud resource name '{resource_name}' does not follow {cloud_provider.value} naming conventions: {validation_result['reason']}",
                    policy_reference=f"{cloud_provider.value.upper()} Naming Standards",
                    remediation=validation_result['remediation']
                ))
        
        return findings
    
    def _validate_cloud_name(self, name: str, cloud_provider: CloudProvider) -> Dict:
        """Validate cloud resource name against provider-specific rules."""
        if cloud_provider == CloudProvider.AWS:
            return self._validate_aws_name(name)
        elif cloud_provider == CloudProvider.AZURE:
            return self._validate_azure_name(name)
        elif cloud_provider == CloudProvider.GCP:
            return self._validate_gcp_name(name)
        
        return {'valid': True}
    
    def _validate_aws_name(self, name: str) -> Dict:
        """Validate AWS resource name."""
        # Check basic pattern
        if not re.match(self.AWS_NAMING_PATTERNS['default'], name):
            return {
                'valid': False,
                'reason': 'Must start with lowercase letter and contain only lowercase letters, numbers, and hyphens',
                'remediation': f"Use lowercase with hyphens. Example: {self._suggest_cloud_name(name)}"
            }
        
        # Check length
        if len(name) > self.AWS_NAMING_PATTERNS['max_length']:
            return {
                'valid': False,
                'reason': f"Exceeds maximum length of {self.AWS_NAMING_PATTERNS['max_length']} characters",
                'remediation': 'Shorten the resource name'
            }
        
        # Check for environment identifier if required
        if self.environment_required:
            has_env = any(env in name for env in self.ENVIRONMENT_PATTERNS)
            if not has_env:
                return {
                    'valid': False,
                    'reason': 'Missing environment identifier (dev, test, stage, prod, etc.)',
                    'remediation': f"Include environment in name. Example: {name}-dev or dev-{name}"
                }
        
        # Check for required prefix
        if self.required_prefix and not name.startswith(self.required_prefix):
            return {
                'valid': False,
                'reason': f"Missing required prefix '{self.required_prefix}'",
                'remediation': f"Add prefix. Example: {self.required_prefix}-{name}"
            }
        
        return {'valid': True}
    
    def _validate_azure_name(self, name: str) -> Dict:
        """Validate Azure resource name."""
        # Similar to AWS but with Azure-specific rules
        if not re.match(self.AZURE_NAMING_PATTERNS['default'], name):
            return {
                'valid': False,
                'reason': 'Must start with lowercase letter and contain only lowercase letters, numbers, and hyphens',
                'remediation': f"Use lowercase with hyphens. Example: {self._suggest_cloud_name(name)}"
            }
        
        if len(name) > self.AZURE_NAMING_PATTERNS['max_length']:
            return {
                'valid': False,
                'reason': f"Exceeds maximum length of {self.AZURE_NAMING_PATTERNS['max_length']} characters",
                'remediation': 'Shorten the resource name'
            }
        
        return {'valid': True}
    
    def _validate_gcp_name(self, name: str) -> Dict:
        """Validate GCP resource name."""
        if not re.match(self.GCP_NAMING_PATTERNS['default'], name):
            return {
                'valid': False,
                'reason': 'Must start with lowercase letter and contain only lowercase letters, numbers, and hyphens',
                'remediation': f"Use lowercase with hyphens. Example: {self._suggest_cloud_name(name)}"
            }
        
        if len(name) > self.GCP_NAMING_PATTERNS['max_length']:
            return {
                'valid': False,
                'reason': f"Exceeds maximum length of {self.GCP_NAMING_PATTERNS['max_length']} characters",
                'remediation': 'Shorten the resource name'
            }
        
        return {'valid': True}
    
    def _suggest_terraform_name(self, name: str) -> str:
        """Suggest a valid Terraform identifier name."""
        # Convert to lowercase and replace invalid characters with underscores
        suggested = re.sub(r'[^a-z0-9_]', '_', name.lower())
        # Ensure it starts with a letter
        if suggested and suggested[0].isdigit():
            suggested = 'var_' + suggested
        return suggested or 'valid_name'
    
    def _suggest_cloud_name(self, name: str) -> str:
        """Suggest a valid cloud resource name."""
        # Convert to lowercase and replace invalid characters with hyphens
        suggested = re.sub(r'[^a-z0-9-]', '-', name.lower())
        # Remove consecutive hyphens
        suggested = re.sub(r'-+', '-', suggested)
        # Ensure it starts with a letter
        if suggested and suggested[0].isdigit():
            suggested = 'resource-' + suggested
        return suggested.strip('-') or 'valid-name'
