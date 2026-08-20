"""Documentation Validator.

Validates that Terraform code has proper documentation:
- Variable descriptions
- Output descriptions
- Module documentation
"""

import re
from typing import List, Dict, Optional
from pathlib import Path

from .schemas import Finding, Severity, FindingCategory, CloudProvider


class DocumentationValidator:
    """Validates Terraform documentation requirements."""
    
    # Meaningless description patterns to flag
    MEANINGLESS_DESCRIPTIONS = [
        r'^\s*$',  # Empty or whitespace only
        r'^(value|test|var|variable|output|description|todo|tbd|fixme)\s*$',  # Generic placeholders
        r'^\.\.\.$',  # Ellipsis
        r'^n/?a$',  # N/A
    ]
    
    # Minimum description length
    MIN_DESCRIPTION_LENGTH = 10
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize documentation validator.
        
        Args:
            config: Optional configuration
        """
        self.config = config or {}
        self.min_length = self.config.get('min_description_length', self.MIN_DESCRIPTION_LENGTH)
        self.strict_mode = self.config.get('strict_mode', True)
    
    def validate_file(self, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate documentation in a Terraform file."""
        findings = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Validate variable descriptions
            findings.extend(self._validate_variables(content, filepath, cloud_provider))
            
            # Validate output descriptions
            findings.extend(self._validate_outputs(content, filepath, cloud_provider))
        
        except Exception:
            pass
        
        return findings
    
    def _validate_variables(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate variable descriptions."""
        findings = []
        
        # Match variable blocks with optional description
        variable_pattern = r'variable\s+"([^"]+)"\s*{([^}]*(?:{[^}]*}[^}]*)*)}'
        matches = re.finditer(variable_pattern, content, re.DOTALL)
        
        for match in matches:
            var_name = match.group(1)
            var_block = match.group(2)
            line_num = content[:match.start()].count('\n') + 1
            
            # Look for description
            desc_pattern = r'description\s*=\s*"([^"]*)"'
            desc_match = re.search(desc_pattern, var_block)
            
            if not desc_match:
                # No description found
                findings.append(Finding(
                    finding_id=f"doc-var-missing-{var_name}",
                    rule_id="documentation.variable.description_missing",
                    category=FindingCategory.DOCUMENTATION,
                    severity=Severity.MEDIUM,
                    cloud_provider=cloud_provider,
                    cloud_service=None,
                    file=filepath,
                    line=line_num,
                    resource=f"variable.{var_name}",
                    message=f"Variable '{var_name}' is missing a description",
                    policy_reference="Documentation Standards",
                    remediation=f'Add description field: description = "Describe the purpose of {var_name}"'
                ))
            else:
                description = desc_match.group(1)
                
                # Check if description is meaningful
                if self._is_meaningless_description(description):
                    findings.append(Finding(
                        finding_id=f"doc-var-meaningless-{var_name}",
                        rule_id="documentation.variable.description_meaningless",
                        category=FindingCategory.DOCUMENTATION,
                        severity=Severity.LOW,
                        cloud_provider=cloud_provider,
                        cloud_service=None,
                        file=filepath,
                        line=line_num,
                        resource=f"variable.{var_name}",
                        message=f"Variable '{var_name}' has a meaningless or placeholder description: '{description}'",
                        policy_reference="Documentation Standards",
                        remediation=f"Provide a meaningful description that explains the purpose and usage of {var_name}"
                    ))
                elif len(description.strip()) < self.min_length:
                    findings.append(Finding(
                        finding_id=f"doc-var-short-{var_name}",
                        rule_id="documentation.variable.description_too_short",
                        category=FindingCategory.DOCUMENTATION,
                        severity=Severity.LOW,
                        cloud_provider=cloud_provider,
                        cloud_service=None,
                        file=filepath,
                        line=line_num,
                        resource=f"variable.{var_name}",
                        message=f"Variable '{var_name}' description is too short (minimum {self.min_length} characters)",
                        policy_reference="Documentation Standards",
                        remediation=f"Expand the description to provide more context about {var_name}"
                    ))
        
        return findings
    
    def _validate_outputs(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate output descriptions."""
        findings = []
        
        # Match output blocks with optional description
        output_pattern = r'output\s+"([^"]+)"\s*{([^}]*(?:{[^}]*}[^}]*)*)}'
        matches = re.finditer(output_pattern, content, re.DOTALL)
        
        for match in matches:
            output_name = match.group(1)
            output_block = match.group(2)
            line_num = content[:match.start()].count('\n') + 1
            
            # Look for description
            desc_pattern = r'description\s*=\s*"([^"]*)"'
            desc_match = re.search(desc_pattern, output_block)
            
            if not desc_match:
                # No description found
                findings.append(Finding(
                    finding_id=f"doc-output-missing-{output_name}",
                    rule_id="documentation.output.description_missing",
                    category=FindingCategory.DOCUMENTATION,
                    severity=Severity.MEDIUM,
                    cloud_provider=cloud_provider,
                    cloud_service=None,
                    file=filepath,
                    line=line_num,
                    resource=f"output.{output_name}",
                    message=f"Output '{output_name}' is missing a description",
                    policy_reference="Documentation Standards",
                    remediation=f'Add description field: description = "Describe what {output_name} provides"'
                ))
            else:
                description = desc_match.group(1)
                
                # Check if description is meaningful
                if self._is_meaningless_description(description):
                    findings.append(Finding(
                        finding_id=f"doc-output-meaningless-{output_name}",
                        rule_id="documentation.output.description_meaningless",
                        category=FindingCategory.DOCUMENTATION,
                        severity=Severity.LOW,
                        cloud_provider=cloud_provider,
                        cloud_service=None,
                        file=filepath,
                        line=line_num,
                        resource=f"output.{output_name}",
                        message=f"Output '{output_name}' has a meaningless or placeholder description: '{description}'",
                        policy_reference="Documentation Standards",
                        remediation=f"Provide a meaningful description that explains what {output_name} returns and how it should be used"
                    ))
                elif len(description.strip()) < self.min_length:
                    findings.append(Finding(
                        finding_id=f"doc-output-short-{output_name}",
                        rule_id="documentation.output.description_too_short",
                        category=FindingCategory.DOCUMENTATION,
                        severity=Severity.LOW,
                        cloud_provider=cloud_provider,
                        cloud_service=None,
                        file=filepath,
                        line=line_num,
                        resource=f"output.{output_name}",
                        message=f"Output '{output_name}' description is too short (minimum {self.min_length} characters)",
                        policy_reference="Documentation Standards",
                        remediation=f"Expand the description to provide more context about {output_name}"
                    ))
        
        return findings
    
    def validate_module_readme(self, module_dir: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate that module has a README file."""
        findings = []
        
        module_path = Path(module_dir)
        readme_files = [
            module_path / 'README.md',
            module_path / 'readme.md',
            module_path / 'README',
            module_path / 'readme'
        ]
        
        readme_exists = any(f.exists() for f in readme_files)
        
        if not readme_exists:
            findings.append(Finding(
                finding_id="doc-module-no-readme",
                rule_id="documentation.module.readme_missing",
                category=FindingCategory.DOCUMENTATION,
                severity=Severity.MEDIUM,
                cloud_provider=cloud_provider,
                cloud_service=None,
                file=str(module_path),
                line=None,
                resource="module",
                message="Module is missing a README.md file",
                policy_reference="Documentation Standards",
                remediation="Create a README.md file documenting the module's purpose, usage, inputs, and outputs"
            ))
        else:
            # Check if README has meaningful content
            for readme_file in readme_files:
                if readme_file.exists():
                    try:
                        with open(readme_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Check minimum content length
                        if len(content.strip()) < 100:
                            findings.append(Finding(
                                finding_id="doc-module-readme-empty",
                                rule_id="documentation.module.readme_insufficient",
                                category=FindingCategory.DOCUMENTATION,
                                severity=Severity.LOW,
                                cloud_provider=cloud_provider,
                                cloud_service=None,
                                file=str(readme_file),
                                line=None,
                                resource="module",
                                message="Module README.md is too short or lacks meaningful content",
                                policy_reference="Documentation Standards",
                                remediation="Expand README.md to include module description, usage examples, inputs, outputs, and requirements"
                            ))
                        
                        # Check for key sections
                        required_sections = ['usage', 'input', 'output']
                        content_lower = content.lower()
                        missing_sections = []
                        
                        for section in required_sections:
                            if section not in content_lower:
                                missing_sections.append(section)
                        
                        if missing_sections:
                            findings.append(Finding(
                                finding_id="doc-module-readme-incomplete",
                                rule_id="documentation.module.readme_incomplete",
                                category=FindingCategory.DOCUMENTATION,
                                severity=Severity.LOW,
                                cloud_provider=cloud_provider,
                                cloud_service=None,
                                file=str(readme_file),
                                line=None,
                                resource="module",
                                message=f"Module README.md is missing recommended sections: {', '.join(missing_sections)}",
                                policy_reference="Documentation Standards",
                                remediation=f"Add sections for: {', '.join(missing_sections)}"
                            ))
                    
                    except Exception:
                        pass
                    
                    break  # Only check the first existing README
        
        return findings
    
    def _is_meaningless_description(self, description: str) -> bool:
        """Check if a description is meaningless or a placeholder."""
        desc_lower = description.lower().strip()
        
        # Check against meaningless patterns
        for pattern in self.MEANINGLESS_DESCRIPTIONS:
            if re.match(pattern, desc_lower, re.IGNORECASE):
                return True
        
        # Check if it's just the variable/output name repeated
        if len(desc_lower.split()) <= 2:
            return True
        
        return False
    
    def validate_resource_documentation(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Validate that complex resources have inline documentation comments."""
        findings = []
        
        # This is an optional advanced check
        # Check for resources without any comments
        resource_pattern = r'resource\s+"([^"]+)"\s+"([^"]+)"\s*{'
        matches = re.finditer(resource_pattern, content)
        
        for match in matches:
            resource_type = match.group(1)
            resource_name = match.group(2)
            line_num = content[:match.start()].count('\n') + 1
            
            # Look for comments before the resource (within 5 lines)
            lines_before = content[:match.start()].split('\n')
            recent_lines = lines_before[-5:] if len(lines_before) >= 5 else lines_before
            
            has_comment = any(
                line.strip().startswith('#') or line.strip().startswith('//')
                for line in recent_lines
            )
            
            # Only flag if it's a complex resource type (databases, clusters, etc.)
            complex_resource_patterns = [
                'cluster', 'database', 'instance', 'server', 'cache',
                'kubernetes', 'container', 'sql', 'redis', 'msk'
            ]
            
            is_complex = any(pattern in resource_type.lower() for pattern in complex_resource_patterns)
            
            if is_complex and not has_comment and self.strict_mode:
                findings.append(Finding(
                    finding_id=f"doc-resource-no-comment-{resource_name}",
                    rule_id="documentation.resource.comment_recommended",
                    category=FindingCategory.DOCUMENTATION,
                    severity=Severity.INFO,
                    cloud_provider=cloud_provider,
                    cloud_service=None,
                    file=filepath,
                    line=line_num,
                    resource=f"{resource_type}.{resource_name}",
                    message=f"Complex resource '{resource_name}' would benefit from inline documentation",
                    policy_reference="Documentation Best Practices",
                    remediation=f"Add a comment above the resource explaining its purpose and configuration"
                ))
        
        return findings
