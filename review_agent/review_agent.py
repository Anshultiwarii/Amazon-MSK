#!/usr/bin/env python3
"""
Review_Agent - Static Code Analysis & Quality Assurance for Terraform

ADLC Phase: Static Code Analysis (SCA) & Quality Assurance

This agent audits generated Terraform/HCL against:
- Terraform standards
- Platform Engineering Standards
- Cloud-specific standards (AWS/Azure/GCP)
- Security policies
- Cost-Center Metadata Policy
- Naming conventions
- Documentation requirements
- TFLint rules
- TFSec/Trivy security rules

Outputs: ReviewAuditLog (gating signal for CI/CD pipeline)
"""

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Dict, Optional, Any, Set
import hashlib


class CloudProvider(Enum):
    """Supported cloud providers"""
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"
    UNKNOWN = "unknown"


class Severity(Enum):
    """Finding severity levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class FindingCategory(Enum):
    """Categories of findings"""
    SECURITY = "security"
    NAMING = "naming"
    METADATA = "metadata"
    DOCUMENTATION = "documentation"
    POLICY = "policy"
    CODE_QUALITY = "code_quality"
    DEPRECATED = "deprecated"
    CONSISTENCY = "consistency"


class GateStatus(Enum):
    """Pipeline gate status"""
    PASS = "PASS"
    FAIL = "FAIL"
    ADVISORY = "ADVISORY"


@dataclass
class Finding:
    """Represents a single review finding"""
    finding_id: str
    rule_id: str
    category: str
    severity: str
    cloud_provider: str
    cloud_service: str
    file: str
    line: int
    resource: str
    message: str
    policy_reference: str
    remediation: str
    status: str = "open"
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ReviewAuditLog:
    """Complete review audit log output"""
    review_id: str
    timestamp: str
    cloud_provider: str
    cloud_service: str
    module_name: str
    module_version: str
    terraform_version: str
    provider_versions: Dict[str, str]
    policy_set_version: str
    standards_version: str
    tools_executed: List[str]
    findings: List[Finding]
    severity_summary: Dict[str, int]
    security_findings: List[Finding]
    naming_findings: List[Finding]
    metadata_findings: List[Finding]
    documentation_findings: List[Finding]
    policy_findings: List[Finding]
    remediation_guidance: List[str]
    gate_mode: str
    gate_status: str
    human_review_required: bool
    terraform_standards_available: bool
    standards_file_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['findings'] = [f.to_dict() for f in self.findings]
        result['security_findings'] = [f.to_dict() for f in self.security_findings]
        result['naming_findings'] = [f.to_dict() for f in self.naming_findings]
        result['metadata_findings'] = [f.to_dict() for f in self.metadata_findings]
        result['documentation_findings'] = [f.to_dict() for f in self.documentation_findings]
        result['policy_findings'] = [f.to_dict() for f in self.policy_findings]
        return result
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


class ReviewAgent:
    """Main Review Agent implementation"""
    
    def __init__(self, 
                 terraform_dir: str,
                 standards_file: Optional[str] = None,
                 gate_mode: str = "enforcement",
                 policy_config: Optional[Dict[str, Any]] = None):
        """
        Initialize Review Agent
        
        Args:
            terraform_dir: Directory containing Terraform files
            standards_file: Path to Terraform-standards.md (optional)
            gate_mode: "enforcement" or "advisory"
            policy_config: Policy configuration dictionary
        """
        self.terraform_dir = Path(terraform_dir)
        self.standards_file = Path(standards_file) if standards_file else None
        self.gate_mode = gate_mode
        self.policy_config = policy_config or self._default_policy_config()
        
        self.findings: List[Finding] = []
        self.cloud_provider: CloudProvider = CloudProvider.UNKNOWN
        self.cloud_service: str = "unknown"
        self.module_name: str = "unknown"
        self.terraform_version: str = "unknown"
        self.provider_versions: Dict[str, str] = {}
        
        # Tool execution tracking
        self.tools_executed: List[str] = []
        
    def _default_policy_config(self) -> Dict[str, Any]:
        """Default policy configuration"""
        return {
            "gating_thresholds": {
                "CRITICAL": "FAIL",
                "HIGH": "FAIL",
                "MEDIUM": "WARNING",
                "LOW": "PASS",
                "INFO": "PASS"
            },
            "required_tags": {
                "aws": ["CostCenter", "BusinessUnit", "Environment", "Owner", "Application"],
                "azure": ["CostCenter", "BusinessUnit", "Environment", "Owner", "Application"],
                "gcp": ["cost-center", "business-unit", "environment", "owner", "application"]
            },
            "naming_patterns": {
                "terraform_identifiers": r"^[a-z][a-z0-9_]*$",
                "aws_resources": r"^[a-z0-9-]+$",
                "azure_resources": r"^[a-zA-Z0-9-]+$",
                "gcp_resources": r"^[a-z0-9-]+$"
            },
            "encryption_required": True,
            "public_access_prohibited": True,
            "logging_required": True,
            "backup_required": True
        }
    
    def review(self) -> ReviewAuditLog:
        """
        Execute complete review process
        
        Returns:
            ReviewAuditLog with all findings and gate status
        """
        print("[Review_Agent] Starting Static Code Analysis...")
        
        # Step 1: Check Terraform standards file
        standards_available = self._check_terraform_standards()
        
        # Step 2: Detect cloud provider and service
        self._detect_cloud_provider()
        self._detect_cloud_service()
        
        # Step 3: Detect Terraform and provider versions
        self._detect_versions()
        
        # Step 4: Run static analysis tools
        self._run_terraform_validate()
        self._run_tflint()
        self._run_tfsec()
        
        # Step 5: Perform custom validations
        self._validate_naming_conventions()
        self._validate_metadata_tags()
        self._validate_documentation()
        self._detect_secrets()
        self._detect_deprecated_patterns()
        self._validate_security_policies()
        
        # Step 6: Aggregate findings and determine gate status
        audit_log = self._generate_audit_log(standards_available)
        
        print(f"[Review_Agent] Review complete. Gate Status: {audit_log.gate_status}")
        return audit_log
    
    def _check_terraform_standards(self) -> bool:
        """Check if Terraform-standards.md is available"""
        if self.standards_file and self.standards_file.exists():
            print(f"[Review_Agent] Terraform-standards.md found: {self.standards_file}")
            return True
        else:
            # Search for standards file in common locations
            search_paths = [
                self.terraform_dir / "Terraform-standards.md",
                self.terraform_dir / "terraform-standards.md",
                self.terraform_dir.parent / "Terraform-standards.md",
                self.terraform_dir.parent / "terraform-standards.md",
            ]
            
            for path in search_paths:
                if path.exists():
                    self.standards_file = path
                    print(f"[Review_Agent] Terraform-standards.md found: {path}")
                    return True
            
            print("[Review_Agent] WARNING: Terraform-standards.md NOT AVAILABLE")
            print("[Review_Agent] Some checks cannot be verified against project-specific standards")
            
            # Add finding about missing standards
            self._add_finding(
                rule_id="STANDARDS-001",
                category=FindingCategory.POLICY,
                severity=Severity.MEDIUM,
                file="N/A",
                line=0,
                resource="N/A",
                message="Terraform-standards.md not found in project",
                policy_reference="Project Standards",
                remediation="Create Terraform-standards.md to define project-specific standards"
            )
            return False
    
    def _detect_cloud_provider(self) -> None:
        """Detect cloud provider from Terraform files"""
        print("[Review_Agent] Detecting cloud provider...")
        
        tf_files = list(self.terraform_dir.rglob("*.tf"))
        
        provider_patterns = {
            CloudProvider.AWS: [r'provider\s+"aws"', r'resource\s+"aws_', r'data\s+"aws_'],
            CloudProvider.AZURE: [r'provider\s+"azurerm"', r'resource\s+"azurerm_', r'data\s+"azurerm_'],
            CloudProvider.GCP: [r'provider\s+"google"', r'resource\s+"google_', r'data\s+"google_']
        }
        
        for tf_file in tf_files:
            content = tf_file.read_text()
            for provider, patterns in provider_patterns.items():
                if any(re.search(pattern, content) for pattern in patterns):
                    self.cloud_provider = provider
                    print(f"[Review_Agent] Detected cloud provider: {provider.value}")
                    return
        
        print("[Review_Agent] WARNING: Could not detect cloud provider")
        self.cloud_provider = CloudProvider.UNKNOWN
    
    def _detect_cloud_service(self) -> None:
        """Detect cloud service from Terraform resources"""
        print("[Review_Agent] Detecting cloud service...")
        
        tf_files = list(self.terraform_dir.rglob("*.tf"))
        
        service_patterns = {
            CloudProvider.AWS: {
                r'aws_msk_': 'Amazon MSK',
                r'aws_elasticache_': 'Amazon ElastiCache',
                r'aws_db_': 'Amazon RDS',
                r'aws_rds_': 'Amazon RDS',
                r'aws_eks_': 'Amazon EKS',
                r'aws_instance': 'Amazon EC2',
                r'aws_vpc': 'Amazon VPC',
                r'aws_s3_': 'Amazon S3'
            },
            CloudProvider.AZURE: {
                r'azurerm_postgresql_': 'Azure Database for PostgreSQL',
                r'azurerm_redis_': 'Azure Cache for Redis',
                r'azurerm_kubernetes_': 'Azure Kubernetes Service',
                r'azurerm_virtual_network': 'Azure Virtual Network',
                r'azurerm_virtual_machine': 'Azure Virtual Machines',
                r'azurerm_storage_': 'Azure Storage Account'
            },
            CloudProvider.GCP: {
                r'google_sql_': 'Cloud SQL',
                r'google_container_': 'GKE',
                r'google_alloydb_': 'AlloyDB',
                r'google_redis_': 'Memorystore',
                r'google_compute_': 'Compute Engine',
                r'google_storage_': 'Cloud Storage'
            }
        }
        
        if self.cloud_provider in service_patterns:
            for tf_file in tf_files:
                content = tf_file.read_text()
                for pattern, service in service_patterns[self.cloud_provider].items():
                    if re.search(pattern, content):
                        self.cloud_service = service
                        print(f"[Review_Agent] Detected cloud service: {service}")
                        return
        
        self.cloud_service = "unknown"
        print("[Review_Agent] Could not detect specific cloud service")
    
    def _detect_versions(self) -> None:
        """Detect Terraform and provider versions"""
        print("[Review_Agent] Detecting versions...")
        
        # Try to get Terraform version
        try:
            result = subprocess.run(
                ["terraform", "version", "-json"],
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                version_data = json.loads(result.stdout)
                self.terraform_version = version_data.get("terraform_version", "unknown")
                print(f"[Review_Agent] Terraform version: {self.terraform_version}")
        except Exception as e:
            print(f"[Review_Agent] Could not detect Terraform version: {e}")
            self.terraform_version = "unknown"
        
        # Parse provider versions from .terraform.lock.hcl or terraform files
        lock_file = self.terraform_dir / ".terraform.lock.hcl"
        if lock_file.exists():
            content = lock_file.read_text()
            provider_pattern = r'provider\s+"registry\.terraform\.io/([^"]+)"\s*{[^}]*version\s*=\s*"([^"]+)"'
            for match in re.finditer(provider_pattern, content):
                provider = match.group(1)
                version = match.group(2)
                self.provider_versions[provider] = version
                print(f"[Review_Agent] Provider {provider}: {version}")
    
    def _run_terraform_validate(self) -> None:
        """Run terraform validate"""
        print("[Review_Agent] Running terraform validate...")
        
        try:
            # Initialize if needed
            init_result = subprocess.run(
                ["terraform", "init", "-backend=false"],
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            # Run validate
            result = subprocess.run(
                ["terraform", "validate", "-json"],
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            self.tools_executed.append("terraform validate")
            
            if result.returncode != 0:
                try:
                    validation_data = json.loads(result.stdout)
                    if not validation_data.get("valid", False):
                        for diagnostic in validation_data.get("diagnostics", []):
                            severity_map = {
                                "error": Severity.HIGH,
                                "warning": Severity.MEDIUM
                            }
                            
                            self._add_finding(
                                rule_id="TF-VALIDATE",
                                category=FindingCategory.CODE_QUALITY,
                                severity=severity_map.get(diagnostic.get("severity", "error"), Severity.MEDIUM),
                                file=diagnostic.get("range", {}).get("filename", "unknown"),
                                line=diagnostic.get("range", {}).get("start", {}).get("line", 0),
                                resource="N/A",
                                message=diagnostic.get("summary", "Terraform validation error"),
                                policy_reference="Terraform Validation",
                                remediation=diagnostic.get("detail", "Fix validation error")
                            )
                except json.JSONDecodeError:
                    print(f"[Review_Agent] terraform validate failed: {result.stderr}")
            else:
                print("[Review_Agent] terraform validate: PASS")
                
        except FileNotFoundError:
            print("[Review_Agent] terraform command not found - skipping validation")
        except Exception as e:
            print(f"[Review_Agent] terraform validate error: {e}")
    
    def _run_tflint(self) -> None:
        """Run TFLint static analysis"""
        print("[Review_Agent] Running TFLint...")
        
        try:
            result = subprocess.run(
                ["tflint", "--format=json"],
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            self.tools_executed.append("tflint")
            
            if result.stdout:
                try:
                    tflint_data = json.loads(result.stdout)
                    
                    severity_map = {
                        "error": Severity.HIGH,
                        "warning": Severity.MEDIUM,
                        "notice": Severity.LOW
                    }
                    
                    for issue in tflint_data.get("issues", []):
                        self._add_finding(
                            rule_id=f"TFLINT-{issue.get('rule', {}).get('name', 'UNKNOWN')}",
                            category=FindingCategory.CODE_QUALITY,
                            severity=severity_map.get(issue.get("rule", {}).get("severity", "warning"), Severity.MEDIUM),
                            file=issue.get("range", {}).get("filename", "unknown"),
                            line=issue.get("range", {}).get("start", {}).get("line", 0),
                            resource=issue.get("callers", [{}])[0].get("name", "N/A") if issue.get("callers") else "N/A",
                            message=issue.get("message", "TFLint issue"),
                            policy_reference=f"TFLint Rule: {issue.get('rule', {}).get('name', 'unknown')}",
                            remediation=issue.get("rule", {}).get("link", "See TFLint documentation")
                        )
                    
                    print(f"[Review_Agent] TFLint found {len(tflint_data.get('issues', []))} issues")
                except json.JSONDecodeError:
                    print(f"[Review_Agent] Could not parse TFLint output")
            else:
                print("[Review_Agent] TFLint: PASS")
                
        except FileNotFoundError:
            print("[Review_Agent] tflint command not found - skipping TFLint analysis")
        except Exception as e:
            print(f"[Review_Agent] TFLint error: {e}")
    
    def _run_tfsec(self) -> None:
        """Run TFSec security analysis"""
        print("[Review_Agent] Running TFSec...")
        
        try:
            result = subprocess.run(
                ["tfsec", "--format=json", "."],
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            self.tools_executed.append("tfsec")
            
            if result.stdout:
                try:
                    tfsec_data = json.loads(result.stdout)
                    
                    severity_map = {
                        "CRITICAL": Severity.CRITICAL,
                        "HIGH": Severity.HIGH,
                        "MEDIUM": Severity.MEDIUM,
                        "LOW": Severity.LOW,
                        "INFO": Severity.INFO
                    }
                    
                    for issue in tfsec_data.get("results", []):
                        self._add_finding(
                            rule_id=f"TFSEC-{issue.get('rule_id', 'UNKNOWN')}",
                            category=FindingCategory.SECURITY,
                            severity=severity_map.get(issue.get("severity", "MEDIUM"), Severity.MEDIUM),
                            file=issue.get("location", {}).get("filename", "unknown"),
                            line=issue.get("location", {}).get("start_line", 0),
                            resource=issue.get("resource", "N/A"),
                            message=issue.get("description", "Security issue detected"),
                            policy_reference=f"TFSec Rule: {issue.get('rule_id', 'unknown')}",
                            remediation=issue.get("resolution", "See TFSec documentation")
                        )
                    
                    print(f"[Review_Agent] TFSec found {len(tfsec_data.get('results', []))} security issues")
                except json.JSONDecodeError:
                    print(f"[Review_Agent] Could not parse TFSec output")
            else:
                print("[Review_Agent] TFSec: PASS")
                
        except FileNotFoundError:
            print("[Review_Agent] tfsec command not found - skipping TFSec analysis")
        except Exception as e:
            print(f"[Review_Agent] TFSec error: {e}")
    
    def _validate_naming_conventions(self) -> None:
        """Validate naming conventions for Terraform identifiers and resources"""
        print("[Review_Agent] Validating naming conventions...")
        
        tf_files = list(self.terraform_dir.rglob("*.tf"))
        
        # Pattern for Terraform identifiers (variables, outputs, resources, etc.)
        tf_identifier_pattern = self.policy_config["naming_patterns"]["terraform_identifiers"]
        
        for tf_file in tf_files:
            content = tf_file.read_text()
            lines = content.split('\n')
            
            # Check variable names
            for line_num, line in enumerate(lines, 1):
                # Variable declarations
                var_match = re.search(r'variable\s+"([^"]+)"', line)
                if var_match:
                    var_name = var_match.group(1)
                    if not re.match(tf_identifier_pattern, var_name):
                        self._add_finding(
                            rule_id="NAMING-001",
                            category=FindingCategory.NAMING,
                            severity=Severity.MEDIUM,
                            file=str(tf_file.relative_to(self.terraform_dir)),
                            line=line_num,
                            resource=f"variable.{var_name}",
                            message=f"Variable name '{var_name}' does not follow naming convention (lowercase_with_underscores)",
                            policy_reference="Terraform Naming Standards",
                            remediation=f"Rename variable to use lowercase letters, numbers, and underscores only"
                        )
                
                # Output declarations
                output_match = re.search(r'output\s+"([^"]+)"', line)
                if output_match:
                    output_name = output_match.group(1)
                    if not re.match(tf_identifier_pattern, output_name):
                        self._add_finding(
                            rule_id="NAMING-002",
                            category=FindingCategory.NAMING,
                            severity=Severity.MEDIUM,
                            file=str(tf_file.relative_to(self.terraform_dir)),
                            line=line_num,
                            resource=f"output.{output_name}",
                            message=f"Output name '{output_name}' does not follow naming convention (lowercase_with_underscores)",
                            policy_reference="Terraform Naming Standards",
                            remediation=f"Rename output to use lowercase letters, numbers, and underscores only"
                        )
                
                # Resource names (local identifiers)
                resource_match = re.search(r'resource\s+"[^"]+"\s+"([^"]+)"', line)
                if resource_match:
                    resource_name = resource_match.group(1)
                    if not re.match(tf_identifier_pattern, resource_name):
                        self._add_finding(
                            rule_id="NAMING-003",
                            category=FindingCategory.NAMING,
                            severity=Severity.MEDIUM,
                            file=str(tf_file.relative_to(self.terraform_dir)),
                            line=line_num,
                            resource=resource_name,
                            message=f"Resource identifier '{resource_name}' does not follow naming convention (lowercase_with_underscores)",
                            policy_reference="Terraform Naming Standards",
                            remediation=f"Rename resource identifier to use lowercase letters, numbers, and underscores only"
                        )
    
    def _validate_metadata_tags(self) -> None:
        """Validate required metadata tags/labels according to Cost-Center Metadata Policy"""
        print("[Review_Agent] Validating metadata tags/labels...")
        
        if self.cloud_provider == CloudProvider.UNKNOWN:
            print("[Review_Agent] Skipping metadata validation - cloud provider unknown")
            return
        
        required_tags = self.policy_config["required_tags"].get(self.cloud_provider.value, [])
        
        if not required_tags:
            print(f"[Review_Agent] No required tags configured for {self.cloud_provider.value}")
            return
        
        tf_files = list(self.terraform_dir.rglob("*.tf"))
        
        for tf_file in tf_files:
            content = tf_file.read_text()
            lines = content.split('\n')
            
            # Find resource blocks
            in_resource = False
            resource_type = ""
            resource_name = ""
            resource_start_line = 0
            resource_content = []
            brace_count = 0
            
            for line_num, line in enumerate(lines, 1):
                # Detect resource start
                resource_match = re.search(r'resource\s+"([^"]+)"\s+"([^"]+)"\s*{', line)
                if resource_match:
                    in_resource = True
                    resource_type = resource_match.group(1)
                    resource_name = resource_match.group(2)
                    resource_start_line = line_num
                    resource_content = [line]
                    brace_count = 1
                    continue
                
                if in_resource:
                    resource_content.append(line)
                    brace_count += line.count('{') - line.count('}')
                    
                    if brace_count == 0:
                        # End of resource block
                        self._check_resource_tags(
                            resource_type,
                            resource_name,
                            '\n'.join(resource_content),
                            str(tf_file.relative_to(self.terraform_dir)),
                            resource_start_line,
                            required_tags
                        )
                        in_resource = False
                        resource_content = []
    
    def _check_resource_tags(self, resource_type: str, resource_name: str, 
                            resource_content: str, file: str, line: int,
                            required_tags: List[str]) -> None:
        """Check if a resource has all required tags/labels"""
        
        # Skip non-taggable resources
        non_taggable = ['data', 'locals', 'variable', 'output', 'module']
        if any(resource_type.startswith(nt) for nt in non_taggable):
            return
        
        # Determine tag/label attribute name based on cloud provider
        tag_attribute = "tags"
        if self.cloud_provider == CloudProvider.GCP:
            tag_attribute = "labels"
        
        # Check if tags/labels block exists
        if tag_attribute not in resource_content:
            self._add_finding(
                rule_id="METADATA-001",
                category=FindingCategory.METADATA,
                severity=Severity.HIGH,
                file=file,
                line=line,
                resource=f"{resource_type}.{resource_name}",
                message=f"Resource missing required '{tag_attribute}' block",
                policy_reference="Cost-Center Metadata Policy",
                remediation=f"Add '{tag_attribute}' block with required metadata: {', '.join(required_tags)}"
            )
            return
        
        # Extract tags/labels content
        tag_pattern = rf'{tag_attribute}\s*=\s*{{([^}}]*?)}}'
        tag_match = re.search(tag_pattern, resource_content, re.DOTALL)
        
        if not tag_match:
            self._add_finding(
                rule_id="METADATA-001",
                category=FindingCategory.METADATA,
                severity=Severity.HIGH,
                file=file,
                line=line,
                resource=f"{resource_type}.{resource_name}",
                message=f"Resource has empty '{tag_attribute}' block",
                policy_reference="Cost-Center Metadata Policy",
                remediation=f"Add required metadata tags: {', '.join(required_tags)}"
            )
            return
        
        tags_content = tag_match.group(1)
        
        # Check for each required tag
        for required_tag in required_tags:
            # Handle both AWS/Azure style (CostCenter) and GCP style (cost-center)
            tag_patterns = [
                rf'["\']?{re.escape(required_tag)}["\']?\s*=',
                rf'["\']?{re.escape(required_tag.lower())}["\']?\s*=',
                rf'["\']?{re.escape(required_tag.replace("-", "_"))}["\']?\s*='
            ]
            
            if not any(re.search(pattern, tags_content) for pattern in tag_patterns):
                self._add_finding(
                    rule_id="METADATA-002",
                    category=FindingCategory.METADATA,
                    severity=Severity.HIGH,
                    file=file,
                    line=line,
                    resource=f"{resource_type}.{resource_name}",
                    message=f"Resource missing required tag/label: {required_tag}",
                    policy_reference="Cost-Center Metadata Policy",
                    remediation=f"Add required tag/label '{required_tag}' to the {tag_attribute} block"
                )
    
    def _validate_documentation(self) -> None:
        """Validate that all variables and outputs have meaningful descriptions"""
        print("[Review_Agent] Validating documentation...")
        
        tf_files = list(self.terraform_dir.rglob("*.tf"))
        
        for tf_file in tf_files:
            content = tf_file.read_text()
            lines = content.split('\n')
            
            # Track variable/output blocks
            in_block = False
            block_type = ""
            block_name = ""
            block_start_line = 0
            block_content = []
            brace_count = 0
            
            for line_num, line in enumerate(lines, 1):
                # Detect variable or output block
                var_match = re.search(r'(variable|output)\s+"([^"]+)"\s*{', line)
                if var_match:
                    in_block = True
                    block_type = var_match.group(1)
                    block_name = var_match.group(2)
                    block_start_line = line_num
                    block_content = [line]
                    brace_count = 1
                    continue
                
                if in_block:
                    block_content.append(line)
                    brace_count += line.count('{') - line.count('}')
                    
                    if brace_count == 0:
                        # End of block
                        self._check_documentation(
                            block_type,
                            block_name,
                            '\n'.join(block_content),
                            str(tf_file.relative_to(self.terraform_dir)),
                            block_start_line
                        )
                        in_block = False
                        block_content = []
    
    def _check_documentation(self, block_type: str, block_name: str,
                            block_content: str, file: str, line: int) -> None:
        """Check if a variable or output has a meaningful description"""
        
        # Check if description exists
        desc_pattern = r'description\s*=\s*"([^"]*?)"'
        desc_match = re.search(desc_pattern, block_content)
        
        if not desc_match:
            self._add_finding(
                rule_id="DOC-001",
                category=FindingCategory.DOCUMENTATION,
                severity=Severity.MEDIUM,
                file=file,
                line=line,
                resource=f"{block_type}.{block_name}",
                message=f"{block_type.capitalize()} '{block_name}' missing description",
                policy_reference="Documentation Requirements",
                remediation=f"Add a meaningful description field to explain the purpose of this {block_type}"
            )
            return
        
        description = desc_match.group(1).strip()
        
        # Check if description is meaningful
        meaningless_descriptions = [
            "",
            "value",
            "test",
            "test variable",
            "test output",
            "variable",
            "output",
            "description",
            "todo",
            "tbd",
            "n/a"
        ]
        
        if description.lower() in meaningless_descriptions or len(description) < 10:
            self._add_finding(
                rule_id="DOC-002",
                category=FindingCategory.DOCUMENTATION,
                severity=Severity.MEDIUM,
                file=file,
                line=line,
                resource=f"{block_type}.{block_name}",
                message=f"{block_type.capitalize()} '{block_name}' has meaningless description: '{description}'",
                policy_reference="Documentation Requirements",
                remediation=f"Provide a clear, detailed description that explains the purpose and usage of this {block_type}"
            )
    
    def _detect_secrets(self) -> None:
        """Detect hardcoded secrets in Terraform files"""
        print("[Review_Agent] Detecting hardcoded secrets...")
        
        tf_files = list(self.terraform_dir.rglob("*.tf"))
        
        # Secret patterns (basic detection)
        secret_patterns = [
            (r'(?i)(password|passwd|pwd)\s*=\s*"([^"]{8,})"', "Password"),
            (r'(?i)(api[_-]?key|apikey)\s*=\s*"([^"]{20,})"', "API Key"),
            (r'(?i)(access[_-]?key|accesskey)\s*=\s*"(AKIA[0-9A-Z]{16})"', "AWS Access Key"),
            (r'(?i)(secret[_-]?key|secretkey)\s*=\s*"([^"]{20,})"', "Secret Key"),
            (r'(?i)(token)\s*=\s*"([^"]{20,})"', "Token"),
            (r'(?i)(private[_-]?key)\s*=\s*"([^"]+)"', "Private Key"),
            (r'(?i)(connection[_-]?string)\s*=\s*"([^"]*password[^"]+)"', "Connection String with Password"),
        ]
        
        for tf_file in tf_files:
            content = tf_file.read_text()
            lines = content.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                for pattern, secret_type in secret_patterns:
                    match = re.search(pattern, line)
                    if match:
                        # Don't expose the actual secret value
                        self._add_finding(
                            rule_id="SECURITY-001",
                            category=FindingCategory.SECURITY,
                            severity=Severity.CRITICAL,
                            file=str(tf_file.relative_to(self.terraform_dir)),
                            line=line_num,
                            resource="N/A",
                            message=f"Hardcoded {secret_type} detected (value redacted for security)",
                            policy_reference="Security Policy - No Hardcoded Secrets",
                            remediation="Use secure secret injection methods (e.g., AWS Secrets Manager, Azure Key Vault, GCP Secret Manager, Terraform variables with sensitive=true)"
                        )
    
    def _detect_deprecated_patterns(self) -> None:
        """Detect deprecated Terraform patterns and syntax"""
        print("[Review_Agent] Detecting deprecated patterns...")
        
        tf_files = list(self.terraform_dir.rglob("*.tf"))
        
        deprecated_patterns = [
            (r'\$\{[^}]+\}', "Interpolation-only expressions are deprecated in Terraform 0.12+", "Remove ${ } wrapper for simple variable references"),
            (r'ignore_changes\s*=\s*\[\s*"\*"\s*\]', "Using ignore_changes = [\"*\"] is discouraged", "Specify explicit attributes to ignore"),
        ]
        
        for tf_file in tf_files:
            content = tf_file.read_text()
            lines = content.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                for pattern, message, remediation in deprecated_patterns:
                    if re.search(pattern, line):
                        self._add_finding(
                            rule_id="DEPRECATED-001",
                            category=FindingCategory.DEPRECATED,
                            severity=Severity.LOW,
                            file=str(tf_file.relative_to(self.terraform_dir)),
                            line=line_num,
                            resource="N/A",
                            message=message,
                            policy_reference="Terraform Best Practices",
                            remediation=remediation
                        )
    
    def _validate_security_policies(self) -> None:
        """Validate security policy requirements"""
        print("[Review_Agent] Validating security policies...")
        
        if self.cloud_provider == CloudProvider.UNKNOWN:
            print("[Review_Agent] Skipping security policy validation - cloud provider unknown")
            return
        
        tf_files = list(self.terraform_dir.rglob("*.tf"))
        
        for tf_file in tf_files:
            content = tf_file.read_text()
            lines = content.split('\n')
            
            # Check for public access (basic patterns)
            if self.policy_config.get("public_access_prohibited", False):
                public_patterns = [
                    (r'publicly_accessible\s*=\s*true', "Public access enabled"),
                    (r'public_network_access_enabled\s*=\s*true', "Public network access enabled"),
                    (r'enable_public_ip\s*=\s*true', "Public IP enabled"),
                ]
                
                for line_num, line in enumerate(lines, 1):
                    for pattern, message in public_patterns:
                        if re.search(pattern, line, re.IGNORECASE):
                            self._add_finding(
                                rule_id="SECURITY-002",
                                category=FindingCategory.SECURITY,
                                severity=Severity.HIGH,
                                file=str(tf_file.relative_to(self.terraform_dir)),
                                line=line_num,
                                resource="N/A",
                                message=message,
                                policy_reference="Security Policy - No Public Access",
                                remediation="Disable public access and use private networking"
                            )
    
    def _add_finding(self, rule_id: str, category: FindingCategory, severity: Severity,
                    file: str, line: int, resource: str, message: str,
                    policy_reference: str, remediation: str) -> None:
        """Add a finding to the findings list"""
        
        finding_id = hashlib.md5(
            f"{rule_id}:{file}:{line}:{resource}:{message}".encode()
        ).hexdigest()[:12]
        
        finding = Finding(
            finding_id=finding_id,
            rule_id=rule_id,
            category=category.value,
            severity=severity.value,
            cloud_provider=self.cloud_provider.value,
            cloud_service=self.cloud_service,
            file=file,
            line=line,
            resource=resource,
            message=message,
            policy_reference=policy_reference,
            remediation=remediation
        )
        
        self.findings.append(finding)
    
    def _generate_audit_log(self, standards_available: bool) -> ReviewAuditLog:
        """Generate complete ReviewAuditLog"""
        print("[Review_Agent] Generating ReviewAuditLog...")
        
        # Categorize findings
        security_findings = [f for f in self.findings if f.category == FindingCategory.SECURITY.value]
        naming_findings = [f for f in self.findings if f.category == FindingCategory.NAMING.value]
        metadata_findings = [f for f in self.findings if f.category == FindingCategory.METADATA.value]
        documentation_findings = [f for f in self.findings if f.category == FindingCategory.DOCUMENTATION.value]
        policy_findings = [f for f in self.findings if f.category == FindingCategory.POLICY.value]
        
        # Count by severity
        severity_summary = {
            "CRITICAL": len([f for f in self.findings if f.severity == Severity.CRITICAL.value]),
            "HIGH": len([f for f in self.findings if f.severity == Severity.HIGH.value]),
            "MEDIUM": len([f for f in self.findings if f.severity == Severity.MEDIUM.value]),
            "LOW": len([f for f in self.findings if f.severity == Severity.LOW.value]),
            "INFO": len([f for f in self.findings if f.severity == Severity.INFO.value])
        }
        
        # Determine gate status
        gate_status = self._determine_gate_status(severity_summary)
        
        # Generate remediation guidance
        remediation_guidance = self._generate_remediation_guidance()
        
        # Determine if human review is required
        human_review_required = (
            severity_summary["CRITICAL"] > 0 or
            severity_summary["HIGH"] > 5 or
            gate_status == GateStatus.FAIL.value
        )
        
        # Generate review ID
        review_id = f"review-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{hashlib.md5(str(self.terraform_dir).encode()).hexdigest()[:8]}"
        
        audit_log = ReviewAuditLog(
            review_id=review_id,
            timestamp=datetime.now().isoformat(),
            cloud_provider=self.cloud_provider.value,
            cloud_service=self.cloud_service,
            module_name=self.module_name,
            module_version="unknown",
            terraform_version=self.terraform_version,
            provider_versions=self.provider_versions,
            policy_set_version="1.0.0",
            standards_version="unknown" if not standards_available else "project-specific",
            tools_executed=self.tools_executed,
            findings=self.findings,
            severity_summary=severity_summary,
            security_findings=security_findings,
            naming_findings=naming_findings,
            metadata_findings=metadata_findings,
            documentation_findings=documentation_findings,
            policy_findings=policy_findings,
            remediation_guidance=remediation_guidance,
            gate_mode=self.gate_mode,
            gate_status=gate_status,
            human_review_required=human_review_required,
            terraform_standards_available=standards_available,
            standards_file_path=str(self.standards_file) if self.standards_file else None
        )
        
        return audit_log
    
    def _determine_gate_status(self, severity_summary: Dict[str, int]) -> str:
        """Determine gate status based on severity thresholds"""
        
        if self.gate_mode == "advisory":
            return GateStatus.ADVISORY.value
        
        gating_thresholds = self.policy_config.get("gating_thresholds", {})
        
        # Check each severity level
        if severity_summary["CRITICAL"] > 0 and gating_thresholds.get("CRITICAL") == "FAIL":
            return GateStatus.FAIL.value
        
        if severity_summary["HIGH"] > 0 and gating_thresholds.get("HIGH") == "FAIL":
            return GateStatus.FAIL.value
        
        if severity_summary["MEDIUM"] > 0 and gating_thresholds.get("MEDIUM") == "FAIL":
            return GateStatus.FAIL.value
        
        return GateStatus.PASS.value
    
    def _generate_remediation_guidance(self) -> List[str]:
        """Generate high-level remediation guidance"""
        guidance = []
        
        # Group findings by category
        category_counts = {}
        for finding in self.findings:
            category_counts[finding.category] = category_counts.get(finding.category, 0) + 1
        
        if category_counts.get(FindingCategory.SECURITY.value, 0) > 0:
            guidance.append("Address security findings by removing hardcoded secrets, disabling public access, and enabling encryption")
        
        if category_counts.get(FindingCategory.METADATA.value, 0) > 0:
            guidance.append("Add required metadata tags/labels according to Cost-Center Metadata Policy")
        
        if category_counts.get(FindingCategory.NAMING.value, 0) > 0:
            guidance.append("Fix naming convention violations to use lowercase_with_underscores for Terraform identifiers")
        
        if category_counts.get(FindingCategory.DOCUMENTATION.value, 0) > 0:
            guidance.append("Add meaningful descriptions to all variables and outputs")
        
        if category_counts.get(FindingCategory.DEPRECATED.value, 0) > 0:
            guidance.append("Update deprecated Terraform syntax to modern patterns")
        
        return guidance


def main():
    """Main entry point for Review Agent"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Review Agent - Terraform Static Code Analysis")
    parser.add_argument("terraform_dir", help="Directory containing Terraform files")
    parser.add_argument("--standards-file", help="Path to Terraform-standards.md")
    parser.add_argument("--gate-mode", choices=["enforcement", "advisory"], default="enforcement",
                       help="Gate mode: enforcement (default) or advisory")
    parser.add_argument("--output", help="Output file for ReviewAuditLog (JSON)")
    
    args = parser.parse_args()
    
    # Create Review Agent
    agent = ReviewAgent(
        terraform_dir=args.terraform_dir,
        standards_file=args.standards_file,
        gate_mode=args.gate_mode
    )
    
    # Run review
    audit_log = agent.review()
    
    # Output results
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(audit_log.to_json())
        print(f"\n[Review_Agent] ReviewAuditLog written to: {output_path}")
    else:
        print("\n" + "="*80)
        print("REVIEW AUDIT LOG")
        print("="*80)
        print(audit_log.to_json())
    
    # Print summary
    print("\n" + "="*80)
    print("REVIEW SUMMARY")
    print("="*80)
    print(f"Review ID: {audit_log.review_id}")
    print(f"Cloud Provider: {audit_log.cloud_provider}")
    print(f"Cloud Service: {audit_log.cloud_service}")
    print(f"Terraform Version: {audit_log.terraform_version}")
    print(f"Tools Executed: {', '.join(audit_log.tools_executed)}")
    print(f"\nSeverity Summary:")
    for severity, count in audit_log.severity_summary.items():
        print(f"  {severity}: {count}")
    print(f"\nGate Mode: {audit_log.gate_mode}")
    print(f"Gate Status: {audit_log.gate_status}")
    print(f"Human Review Required: {audit_log.human_review_required}")
    print(f"Terraform Standards Available: {audit_log.terraform_standards_available}")
    
    # Exit with appropriate code
    if audit_log.gate_status == GateStatus.FAIL.value:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
