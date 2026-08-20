"""Secret Detection Module.

Detects hardcoded secrets, credentials, and sensitive data in Terraform code.
Redacts sensitive values in findings.
"""

import re
from typing import List, Dict, Optional
from pathlib import Path

from .schemas import Finding, Severity, FindingCategory, CloudProvider


class SecretDetector:
    """Detects hardcoded secrets in Terraform code."""
    
    # Secret patterns (regex)
    SECRET_PATTERNS = {
        'aws_access_key': {
            'pattern': r'(?i)(A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}',
            'description': 'AWS Access Key ID',
            'severity': Severity.CRITICAL
        },
        'aws_secret_key': {
            'pattern': r'(?i)aws(.{0,20})?[\'"][0-9a-zA-Z/+]{40}[\'"]',
            'description': 'AWS Secret Access Key',
            'severity': Severity.CRITICAL
        },
        'azure_client_secret': {
            'pattern': r'(?i)(client_secret|azure_secret)(.{0,20})?[\'"][0-9a-zA-Z\-_~]{32,}[\'"]',
            'description': 'Azure Client Secret',
            'severity': Severity.CRITICAL
        },
        'gcp_service_account_key': {
            'pattern': r'(?i)(private_key|service_account)(.{0,20})?[\'"]-----BEGIN PRIVATE KEY-----',
            'description': 'GCP Service Account Private Key',
            'severity': Severity.CRITICAL
        },
        'generic_api_key': {
            'pattern': r'(?i)(api_key|apikey|api-key)(.{0,20})?[\'"][0-9a-zA-Z\-_]{20,}[\'"]',
            'description': 'Generic API Key',
            'severity': Severity.HIGH
        },
        'password': {
            'pattern': r'(?i)(password|passwd|pwd)\s*=\s*[\'"][^\'"]+(\$\{|\$\()',
            'description': 'Hardcoded Password',
            'severity': Severity.HIGH,
            'exclude_pattern': r'(var\.|data\.|random_|aws_secretsmanager|azurerm_key_vault|google_secret_manager)'
        },
        'connection_string': {
            'pattern': r'(?i)(connection_string|conn_str)(.{0,20})?[\'"][^\'"]*(password|pwd)=[^;\'"]+(;|[\'"])',
            'description': 'Connection String with Password',
            'severity': Severity.HIGH
        },
        'private_key': {
            'pattern': r'-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----',
            'description': 'Private Key',
            'severity': Severity.CRITICAL
        },
        'token': {
            'pattern': r'(?i)(token|bearer)(.{0,20})?[\'"][0-9a-zA-Z\-_\.]{20,}[\'"]',
            'description': 'Authentication Token',
            'severity': Severity.HIGH,
            'exclude_pattern': r'(var\.|data\.|random_|example|placeholder)'
        },
        'slack_webhook': {
            'pattern': r'https://hooks\.slack\.com/services/T[a-zA-Z0-9_]{8}/B[a-zA-Z0-9_]{8}/[a-zA-Z0-9_]{24}',
            'description': 'Slack Webhook URL',
            'severity': Severity.MEDIUM
        },
        'github_token': {
            'pattern': r'(?i)github(.{0,20})?[\'"]ghp_[0-9a-zA-Z]{36}[\'"]',
            'description': 'GitHub Personal Access Token',
            'severity': Severity.CRITICAL
        },
    }
    
    # Safe patterns to exclude (variable references, data sources, etc.)
    SAFE_PATTERNS = [
        r'var\.',
        r'data\.',
        r'local\.',
        r'module\.',
        r'random_password\.',
        r'random_string\.',
        r'aws_secretsmanager_secret',
        r'azurerm_key_vault_secret',
        r'google_secret_manager_secret',
        r'vault_generic_secret',
        r'\$\{[^}]+\}',  # Terraform interpolation
        r'example',
        r'placeholder',
        r'changeme',
        r'your_',
        r'<.*>',  # Placeholder in angle brackets
    ]
    
    def __init__(self):
        self.findings: List[Finding] = []
    
    def scan_file(self, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Scan a single file for secrets."""
        findings = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            findings = self.scan_content(content, filepath, cloud_provider)
        
        except Exception as e:
            # Skip files that can't be read
            pass
        
        return findings
    
    def scan_directory(self, directory: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Scan all .tf files in directory for secrets."""
        findings = []
        
        dir_path = Path(directory)
        tf_files = list(dir_path.glob('**/*.tf'))
        
        for tf_file in tf_files:
            file_findings = self.scan_file(str(tf_file), cloud_provider)
            findings.extend(file_findings)
        
        return findings
    
    def scan_content(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Scan content for secrets."""
        findings = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, start=1):
            # Skip comments
            if line.strip().startswith('#') or line.strip().startswith('//'):
                continue
            
            # Check each secret pattern
            for secret_type, pattern_config in self.SECRET_PATTERNS.items():
                pattern = pattern_config['pattern']
                
                matches = re.finditer(pattern, line)
                
                for match in matches:
                    # Check if this is a safe pattern (variable reference, etc.)
                    if self._is_safe_pattern(line):
                        continue
                    
                    # Check exclude pattern if specified
                    if 'exclude_pattern' in pattern_config:
                        if re.search(pattern_config['exclude_pattern'], line, re.IGNORECASE):
                            continue
                    
                    # Create finding with redacted value
                    finding = Finding(
                        finding_id=f"secret-{secret_type}-{line_num}",
                        rule_id=f"secret.{secret_type}",
                        category=FindingCategory.SECURITY,
                        severity=pattern_config['severity'],
                        cloud_provider=cloud_provider,
                        cloud_service=None,
                        file=filepath,
                        line=line_num,
                        resource=None,
                        message=f"{pattern_config['description']} detected (REDACTED)",
                        policy_reference="Secret Detection Policy",
                        remediation=self._get_remediation(secret_type, cloud_provider)
                    )
                    findings.append(finding)
        
        return findings
    
    def _is_safe_pattern(self, line: str) -> bool:
        """Check if line contains safe patterns (variable references, etc.)."""
        for safe_pattern in self.SAFE_PATTERNS:
            if re.search(safe_pattern, line, re.IGNORECASE):
                return True
        return False
    
    def _get_remediation(self, secret_type: str, cloud_provider: CloudProvider) -> str:
        """Get remediation guidance for detected secret."""
        base_remediation = "Remove hardcoded secret from code. "
        
        if cloud_provider == CloudProvider.AWS:
            return base_remediation + "Use AWS Secrets Manager, AWS Systems Manager Parameter Store, or Terraform variables with sensitive=true."
        elif cloud_provider == CloudProvider.AZURE:
            return base_remediation + "Use Azure Key Vault or Terraform variables with sensitive=true."
        elif cloud_provider == CloudProvider.GCP:
            return base_remediation + "Use Google Secret Manager or Terraform variables with sensitive=true."
        else:
            return base_remediation + "Use a secrets management solution or Terraform variables with sensitive=true."
    
    def scan_for_insecure_defaults(self, content: str, filepath: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Scan for insecure default configurations."""
        findings = []
        lines = content.split('\n')
        
        # Check for common insecure patterns
        insecure_patterns = [
            {
                'pattern': r'(?i)publicly_accessible\s*=\s*true',
                'message': 'Resource configured with public access',
                'severity': Severity.HIGH,
                'rule_id': 'security.public_access'
            },
            {
                'pattern': r'(?i)enable_encryption\s*=\s*false',
                'message': 'Encryption explicitly disabled',
                'severity': Severity.HIGH,
                'rule_id': 'security.encryption_disabled'
            },
            {
                'pattern': r'(?i)skip_final_snapshot\s*=\s*true',
                'message': 'Final snapshot disabled - data loss risk',
                'severity': Severity.MEDIUM,
                'rule_id': 'policy.backup_disabled'
            },
            {
                'pattern': r'(?i)deletion_protection\s*=\s*false',
                'message': 'Deletion protection disabled',
                'severity': Severity.MEDIUM,
                'rule_id': 'policy.deletion_protection_disabled'
            },
        ]
        
        for line_num, line in enumerate(lines, start=1):
            for pattern_config in insecure_patterns:
                if re.search(pattern_config['pattern'], line):
                    finding = Finding(
                        finding_id=f"{pattern_config['rule_id']}-{line_num}",
                        rule_id=pattern_config['rule_id'],
                        category=FindingCategory.SECURITY,
                        severity=pattern_config['severity'],
                        cloud_provider=cloud_provider,
                        cloud_service=None,
                        file=filepath,
                        line=line_num,
                        resource=None,
                        message=pattern_config['message'],
                        policy_reference="Security Best Practices",
                        remediation="Review and update configuration to follow security best practices"
                    )
                    findings.append(finding)
        
        return findings
