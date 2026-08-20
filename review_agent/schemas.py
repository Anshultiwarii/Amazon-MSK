"""Review Agent Schemas and Data Structures.

Defines all data structures for the Review Agent including:
- ReviewAuditLog
- Finding
- Severity classifications
- Cloud provider enums
- Tool execution results
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional, Any
import json


class CloudProvider(Enum):
    """Supported cloud providers."""
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"
    UNKNOWN = "unknown"


class Severity(Enum):
    """Finding severity levels."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class FindingCategory(Enum):
    """Categories of findings."""
    SECURITY = "security"
    NAMING = "naming"
    METADATA = "metadata"
    DOCUMENTATION = "documentation"
    POLICY = "policy"
    CODE_QUALITY = "code_quality"
    DEPRECATED = "deprecated"
    CONSISTENCY = "consistency"


class GateStatus(Enum):
    """Pipeline gate status."""
    PASS = "PASS"
    FAIL = "FAIL"
    ADVISORY = "ADVISORY"


class GateMode(Enum):
    """Gate enforcement mode."""
    ENFORCING = "enforcing"
    ADVISORY = "advisory"


@dataclass
class ToolExecution:
    """Result of a static analysis tool execution."""
    tool_name: str
    version: Optional[str] = None
    executed: bool = False
    success: bool = False
    error_message: Optional[str] = None
    findings_count: int = 0
    execution_time_ms: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Finding:
    """Individual review finding."""
    finding_id: str
    rule_id: str
    category: FindingCategory
    severity: Severity
    cloud_provider: CloudProvider
    cloud_service: Optional[str]
    file: str
    line: Optional[int]
    resource: Optional[str]
    message: str
    policy_reference: Optional[str] = None
    remediation: Optional[str] = None
    status: str = "active"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with enum values as strings."""
        return {
            "finding_id": self.finding_id,
            "rule_id": self.rule_id,
            "category": self.category.value,
            "severity": self.severity.value,
            "cloud_provider": self.cloud_provider.value,
            "cloud_service": self.cloud_service,
            "file": self.file,
            "line": self.line,
            "resource": self.resource,
            "message": self.message,
            "policy_reference": self.policy_reference,
            "remediation": self.remediation,
            "status": self.status
        }


@dataclass
class SeveritySummary:
    """Summary of findings by severity."""
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0
    
    def total(self) -> int:
        return self.critical + self.high + self.medium + self.low + self.info
    
    def blocking(self, gate_config: Optional[Dict[str, bool]] = None) -> int:
        """Count blocking findings based on gate configuration."""
        if gate_config is None:
            # Default: CRITICAL and HIGH are blocking
            return self.critical + self.high
        
        count = 0
        if gate_config.get("CRITICAL", True):
            count += self.critical
        if gate_config.get("HIGH", True):
            count += self.high
        if gate_config.get("MEDIUM", False):
            count += self.medium
        if gate_config.get("LOW", False):
            count += self.low
        return count
    
    def to_dict(self) -> Dict[str, int]:
        return asdict(self)


@dataclass
class ReviewAuditLog:
    """Complete review audit log output."""
    review_id: str
    timestamp: str
    cloud_provider: CloudProvider
    cloud_service: str
    module_name: Optional[str] = None
    module_version: Optional[str] = None
    terraform_version: Optional[str] = None
    provider_versions: Dict[str, str] = field(default_factory=dict)
    policy_set_version: Optional[str] = None
    standards_version: Optional[str] = None
    standards_available: bool = False
    standards_file: Optional[str] = None
    
    # Tool execution results
    tools_executed: List[ToolExecution] = field(default_factory=list)
    
    # Findings
    findings: List[Finding] = field(default_factory=list)
    severity_summary: SeveritySummary = field(default_factory=SeveritySummary)
    
    # Categorized findings
    security_findings: List[Finding] = field(default_factory=list)
    naming_findings: List[Finding] = field(default_factory=list)
    metadata_findings: List[Finding] = field(default_factory=list)
    documentation_findings: List[Finding] = field(default_factory=list)
    policy_findings: List[Finding] = field(default_factory=list)
    
    # Remediation
    remediation_guidance: List[str] = field(default_factory=list)
    
    # Gating
    gate_mode: GateMode = GateMode.ENFORCING
    gate_status: GateStatus = GateStatus.PASS
    gate_config: Optional[Dict[str, bool]] = None
    human_review_required: bool = False
    
    # Additional metadata
    scanned_files: List[str] = field(default_factory=list)
    review_duration_ms: Optional[int] = None
    
    def add_finding(self, finding: Finding) -> None:
        """Add a finding and update summaries."""
        self.findings.append(finding)
        
        # Update severity summary
        if finding.severity == Severity.CRITICAL:
            self.severity_summary.critical += 1
        elif finding.severity == Severity.HIGH:
            self.severity_summary.high += 1
        elif finding.severity == Severity.MEDIUM:
            self.severity_summary.medium += 1
        elif finding.severity == Severity.LOW:
            self.severity_summary.low += 1
        elif finding.severity == Severity.INFO:
            self.severity_summary.info += 1
        
        # Categorize finding
        if finding.category == FindingCategory.SECURITY:
            self.security_findings.append(finding)
        elif finding.category == FindingCategory.NAMING:
            self.naming_findings.append(finding)
        elif finding.category == FindingCategory.METADATA:
            self.metadata_findings.append(finding)
        elif finding.category == FindingCategory.DOCUMENTATION:
            self.documentation_findings.append(finding)
        elif finding.category == FindingCategory.POLICY:
            self.policy_findings.append(finding)
    
    def determine_gate_status(self) -> None:
        """Determine gate status based on findings and configuration."""
        if self.gate_mode == GateMode.ADVISORY:
            self.gate_status = GateStatus.ADVISORY
            return
        
        blocking_count = self.severity_summary.blocking(self.gate_config)
        
        if blocking_count > 0:
            self.gate_status = GateStatus.FAIL
            self.human_review_required = True
        else:
            self.gate_status = GateStatus.PASS
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "review_id": self.review_id,
            "timestamp": self.timestamp,
            "cloud_provider": self.cloud_provider.value,
            "cloud_service": self.cloud_service,
            "module_name": self.module_name,
            "module_version": self.module_version,
            "terraform_version": self.terraform_version,
            "provider_versions": self.provider_versions,
            "policy_set_version": self.policy_set_version,
            "standards_version": self.standards_version,
            "standards_available": self.standards_available,
            "standards_file": self.standards_file,
            "tools_executed": [t.to_dict() for t in self.tools_executed],
            "findings": [f.to_dict() for f in self.findings],
            "severity_summary": self.severity_summary.to_dict(),
            "security_findings": [f.to_dict() for f in self.security_findings],
            "naming_findings": [f.to_dict() for f in self.naming_findings],
            "metadata_findings": [f.to_dict() for f in self.metadata_findings],
            "documentation_findings": [f.to_dict() for f in self.documentation_findings],
            "policy_findings": [f.to_dict() for f in self.policy_findings],
            "remediation_guidance": self.remediation_guidance,
            "gate_mode": self.gate_mode.value,
            "gate_status": self.gate_status.value,
            "gate_config": self.gate_config,
            "human_review_required": self.human_review_required,
            "scanned_files": self.scanned_files,
            "review_duration_ms": self.review_duration_ms
        }
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=indent)
    
    def save(self, filepath: str) -> None:
        """Save audit log to file."""
        with open(filepath, 'w') as f:
            f.write(self.to_json())
