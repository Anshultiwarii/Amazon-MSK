"""Static Analysis Tool Integrations.

Integrates with:
- TFLint
- TFSec
- Trivy
- Terraform validate
"""

import json
import subprocess
import re
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import time

from .schemas import (
    Finding, Severity, FindingCategory, CloudProvider,
    ToolExecution
)


class TFLintAnalyzer:
    """TFLint static analysis integration."""
    
    def __init__(self, working_dir: str):
        self.working_dir = working_dir
        self.tool_name = "tflint"
    
    def is_available(self) -> bool:
        """Check if TFLint is installed."""
        try:
            result = subprocess.run(
                ["tflint", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def get_version(self) -> Optional[str]:
        """Get TFLint version."""
        try:
            result = subprocess.run(
                ["tflint", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                # Extract version from output
                match = re.search(r'version\s+([\d.]+)', result.stdout)
                if match:
                    return match.group(1)
            return None
        except Exception:
            return None
    
    def run(self, cloud_provider: CloudProvider) -> Tuple[ToolExecution, List[Finding]]:
        """Run TFLint and parse results."""
        start_time = time.time()
        findings = []
        
        execution = ToolExecution(
            tool_name=self.tool_name,
            version=self.get_version(),
            executed=False,
            success=False
        )
        
        if not self.is_available():
            execution.error_message = "TFLint not installed or not in PATH"
            return execution, findings
        
        try:
            # Initialize TFLint if .tflint.hcl doesn't exist
            self._ensure_initialized()
            
            # Run TFLint with JSON output
            result = subprocess.run(
                ["tflint", "--format=json", "--force"],
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            execution.executed = True
            execution_time = int((time.time() - start_time) * 1000)
            execution.execution_time_ms = execution_time
            
            # Parse JSON output
            if result.stdout:
                findings = self._parse_output(result.stdout, cloud_provider)
                execution.findings_count = len(findings)
            
            # TFLint returns non-zero if issues found, but that's still success
            execution.success = True
            
        except subprocess.TimeoutExpired:
            execution.error_message = "TFLint execution timeout"
        except Exception as e:
            execution.error_message = f"TFLint execution error: {str(e)}"
        
        return execution, findings
    
    def _ensure_initialized(self) -> None:
        """Initialize TFLint if needed."""
        config_file = Path(self.working_dir) / ".tflint.hcl"
        if not config_file.exists():
            # Create basic config
            try:
                subprocess.run(
                    ["tflint", "--init"],
                    cwd=self.working_dir,
                    capture_output=True,
                    timeout=30
                )
            except Exception:
                pass  # Continue even if init fails
    
    def _parse_output(self, output: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Parse TFLint JSON output into findings."""
        findings = []
        
        try:
            data = json.loads(output)
            
            # TFLint output is an array of issues
            if isinstance(data, list):
                for idx, issue in enumerate(data):
                    finding = self._create_finding_from_issue(issue, idx, cloud_provider)
                    if finding:
                        findings.append(finding)
            elif isinstance(data, dict) and 'issues' in data:
                for idx, issue in enumerate(data['issues']):
                    finding = self._create_finding_from_issue(issue, idx, cloud_provider)
                    if finding:
                        findings.append(finding)
        
        except json.JSONDecodeError:
            pass  # Return empty findings if JSON parse fails
        
        return findings
    
    def _create_finding_from_issue(self, issue: Dict, idx: int, cloud_provider: CloudProvider) -> Optional[Finding]:
        """Create Finding from TFLint issue."""
        try:
            rule = issue.get('rule', {}) if isinstance(issue.get('rule'), dict) else {'name': issue.get('rule', 'unknown')}
            rule_name = rule.get('name', 'unknown')
            
            severity = self._map_severity(issue.get('severity', 'warning'))
            
            return Finding(
                finding_id=f"tflint-{idx}",
                rule_id=f"tflint.{rule_name}",
                category=FindingCategory.CODE_QUALITY,
                severity=severity,
                cloud_provider=cloud_provider,
                cloud_service=None,
                file=issue.get('range', {}).get('filename', 'unknown'),
                line=issue.get('range', {}).get('start', {}).get('line'),
                resource=None,
                message=issue.get('message', 'TFLint issue detected'),
                policy_reference="TFLint Rule",
                remediation=f"Review TFLint rule: {rule_name}"
            )
        except Exception:
            return None
    
    def _map_severity(self, tflint_severity: str) -> Severity:
        """Map TFLint severity to our Severity enum."""
        severity_map = {
            'error': Severity.HIGH,
            'warning': Severity.MEDIUM,
            'notice': Severity.LOW,
            'info': Severity.INFO
        }
        return severity_map.get(tflint_severity.lower(), Severity.MEDIUM)


class TFSecAnalyzer:
    """TFSec security scanner integration."""
    
    def __init__(self, working_dir: str):
        self.working_dir = working_dir
        self.tool_name = "tfsec"
    
    def is_available(self) -> bool:
        """Check if TFSec is installed."""
        try:
            result = subprocess.run(
                ["tfsec", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def get_version(self) -> Optional[str]:
        """Get TFSec version."""
        try:
            result = subprocess.run(
                ["tfsec", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                match = re.search(r'v([\d.]+)', result.stdout)
                if match:
                    return match.group(1)
            return None
        except Exception:
            return None
    
    def run(self, cloud_provider: CloudProvider) -> Tuple[ToolExecution, List[Finding]]:
        """Run TFSec and parse results."""
        start_time = time.time()
        findings = []
        
        execution = ToolExecution(
            tool_name=self.tool_name,
            version=self.get_version(),
            executed=False,
            success=False
        )
        
        if not self.is_available():
            execution.error_message = "TFSec not installed or not in PATH"
            return execution, findings
        
        try:
            # Run TFSec with JSON output
            result = subprocess.run(
                ["tfsec", "--format=json", "--soft-fail", "."],
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            execution.executed = True
            execution_time = int((time.time() - start_time) * 1000)
            execution.execution_time_ms = execution_time
            
            # Parse JSON output
            if result.stdout:
                findings = self._parse_output(result.stdout, cloud_provider)
                execution.findings_count = len(findings)
            
            execution.success = True
            
        except subprocess.TimeoutExpired:
            execution.error_message = "TFSec execution timeout"
        except Exception as e:
            execution.error_message = f"TFSec execution error: {str(e)}"
        
        return execution, findings
    
    def _parse_output(self, output: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Parse TFSec JSON output into findings."""
        findings = []
        
        try:
            data = json.loads(output)
            
            results = data.get('results', [])
            for idx, result in enumerate(results):
                finding = self._create_finding_from_result(result, idx, cloud_provider)
                if finding:
                    findings.append(finding)
        
        except json.JSONDecodeError:
            pass
        
        return findings
    
    def _create_finding_from_result(self, result: Dict, idx: int, cloud_provider: CloudProvider) -> Optional[Finding]:
        """Create Finding from TFSec result."""
        try:
            rule_id = result.get('rule_id', 'unknown')
            severity = self._map_severity(result.get('severity', 'MEDIUM'))
            
            location = result.get('location', {})
            
            return Finding(
                finding_id=f"tfsec-{idx}",
                rule_id=f"tfsec.{rule_id}",
                category=FindingCategory.SECURITY,
                severity=severity,
                cloud_provider=cloud_provider,
                cloud_service=None,
                file=location.get('filename', 'unknown'),
                line=location.get('start_line'),
                resource=result.get('resource', None),
                message=result.get('description', 'Security issue detected'),
                policy_reference=f"TFSec Rule: {rule_id}",
                remediation=result.get('resolution', 'Review TFSec documentation')
            )
        except Exception:
            return None
    
    def _map_severity(self, tfsec_severity: str) -> Severity:
        """Map TFSec severity to our Severity enum."""
        severity_map = {
            'CRITICAL': Severity.CRITICAL,
            'HIGH': Severity.HIGH,
            'MEDIUM': Severity.MEDIUM,
            'LOW': Severity.LOW,
            'INFO': Severity.INFO
        }
        return severity_map.get(tfsec_severity.upper(), Severity.MEDIUM)


class TerraformValidator:
    """Terraform validate integration."""
    
    def __init__(self, working_dir: str):
        self.working_dir = working_dir
        self.tool_name = "terraform"
    
    def is_available(self) -> bool:
        """Check if Terraform is installed."""
        try:
            result = subprocess.run(
                ["terraform", "version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def get_version(self) -> Optional[str]:
        """Get Terraform version."""
        try:
            result = subprocess.run(
                ["terraform", "version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                match = re.search(r'Terraform v([\d.]+)', result.stdout)
                if match:
                    return match.group(1)
            return None
        except Exception:
            return None
    
    def run(self, cloud_provider: CloudProvider) -> Tuple[ToolExecution, List[Finding]]:
        """Run terraform validate and parse results."""
        start_time = time.time()
        findings = []
        
        execution = ToolExecution(
            tool_name=f"{self.tool_name} validate",
            version=self.get_version(),
            executed=False,
            success=False
        )
        
        if not self.is_available():
            execution.error_message = "Terraform not installed or not in PATH"
            return execution, findings
        
        try:
            # Initialize Terraform first
            init_result = subprocess.run(
                ["terraform", "init", "-backend=false"],
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if init_result.returncode != 0:
                execution.error_message = f"Terraform init failed: {init_result.stderr}"
                return execution, findings
            
            # Run terraform validate with JSON output
            result = subprocess.run(
                ["terraform", "validate", "-json"],
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            execution.executed = True
            execution_time = int((time.time() - start_time) * 1000)
            execution.execution_time_ms = execution_time
            
            # Parse JSON output
            if result.stdout:
                findings = self._parse_output(result.stdout, cloud_provider)
                execution.findings_count = len(findings)
            
            execution.success = result.returncode == 0
            
        except subprocess.TimeoutExpired:
            execution.error_message = "Terraform validate timeout"
        except Exception as e:
            execution.error_message = f"Terraform validate error: {str(e)}"
        
        return execution, findings
    
    def _parse_output(self, output: str, cloud_provider: CloudProvider) -> List[Finding]:
        """Parse terraform validate JSON output."""
        findings = []
        
        try:
            data = json.loads(output)
            
            if not data.get('valid', True):
                diagnostics = data.get('diagnostics', [])
                for idx, diagnostic in enumerate(diagnostics):
                    finding = self._create_finding_from_diagnostic(diagnostic, idx, cloud_provider)
                    if finding:
                        findings.append(finding)
        
        except json.JSONDecodeError:
            pass
        
        return findings
    
    def _create_finding_from_diagnostic(self, diagnostic: Dict, idx: int, cloud_provider: CloudProvider) -> Optional[Finding]:
        """Create Finding from terraform diagnostic."""
        try:
            severity = Severity.HIGH if diagnostic.get('severity') == 'error' else Severity.MEDIUM
            
            range_info = diagnostic.get('range', {})
            
            return Finding(
                finding_id=f"terraform-validate-{idx}",
                rule_id="terraform.validate",
                category=FindingCategory.CODE_QUALITY,
                severity=severity,
                cloud_provider=cloud_provider,
                cloud_service=None,
                file=range_info.get('filename', 'unknown'),
                line=range_info.get('start', {}).get('line'),
                resource=None,
                message=diagnostic.get('summary', 'Terraform validation error'),
                policy_reference="Terraform Validation",
                remediation=diagnostic.get('detail', 'Fix Terraform syntax or configuration error')
            )
        except Exception:
            return None
