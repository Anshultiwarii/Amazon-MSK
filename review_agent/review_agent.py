#!/usr/bin/env python3
"""Review Agent - Static Code Analysis and Quality Assurance for Terraform.

The Review Agent performs comprehensive static analysis of Terraform code including:
- Cloud provider and service detection
- TFLint static analysis
- TFSec security scanning
- Secret detection
- Naming convention validation
- Metadata/tagging validation (Cost-Center Policy)
- Documentation validation
- Severity classification and gating

Outputs: ReviewAuditLog (JSON)
"""

import sys
import os
import argparse
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import time

from .schemas import (
    ReviewAuditLog, CloudProvider, GateMode, GateStatus,
    Finding, Severity
)
from .cloud_detector import CloudDetector
from .static_analyzers import TFLintAnalyzer, TFSecAnalyzer, TerraformValidator
from .secret_detector import SecretDetector
from .naming_validator import NamingValidator
from .metadata_validator import MetadataValidator
from .documentation_validator import DocumentationValidator


class ReviewAgent:
    """Main Review Agent orchestrator."""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize Review Agent.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.working_dir = self.config.get('working_dir', '.')
        
        # Gate configuration
        self.gate_mode = GateMode(self.config.get('gate_mode', 'enforcing'))
        self.gate_config = self.config.get('gate_config', {
            'CRITICAL': True,  # Block on CRITICAL
            'HIGH': True,      # Block on HIGH
            'MEDIUM': False,   # Don't block on MEDIUM
            'LOW': False,      # Don't block on LOW
        })
        
        # Policy configuration
        self.required_metadata = self.config.get('required_metadata', [
            'cost_center', 'business_unit', 'environment',
            'owner', 'application', 'project'
        ])
        
        # Standards file
        self.standards_file = self.config.get('standards_file', 'Terraform-standards.md')
        
        # Initialize validators
        self.cloud_detector = CloudDetector()
        self.secret_detector = SecretDetector()
        self.naming_validator = NamingValidator(self.config.get('naming_config'))
        self.metadata_validator = MetadataValidator(
            required_metadata=self.required_metadata,
            config=self.config.get('metadata_config')
        )
        self.doc_validator = DocumentationValidator(self.config.get('doc_config'))
    
    def review(self, terraform_dir: str) -> ReviewAuditLog:
        """Perform comprehensive review of Terraform code.
        
        Args:
            terraform_dir: Directory containing Terraform files
            
        Returns:
            ReviewAuditLog with all findings and gate status
        """
        start_time = time.time()
        
        # Initialize audit log
        audit_log = ReviewAuditLog(
            review_id=str(uuid.uuid4()),
            timestamp=datetime.utcnow().isoformat() + 'Z',
            cloud_provider=CloudProvider.UNKNOWN,
            cloud_service="unknown",
            gate_mode=self.gate_mode,
            gate_config=self.gate_config
        )
        
        # Detect cloud provider and service
        print("[Review Agent] Detecting cloud provider and service...")
        cloud_provider, cloud_service = self.cloud_detector.detect_from_directory(terraform_dir)
        audit_log.cloud_provider = cloud_provider
        audit_log.cloud_service = cloud_service or "unknown"
        
        print(f"[Review Agent] Detected: {cloud_provider.value} - {cloud_service}")
        
        # Check for Terraform standards file
        standards_available, standards_path = self._check_standards_file(terraform_dir)
        audit_log.standards_available = standards_available
        audit_log.standards_file = standards_path
        
        if not standards_available:
            print(f"[Review Agent] WARNING: Terraform-standards.md NOT AVAILABLE")
            print(f"[Review Agent] Some checks cannot be verified against project-specific standards")
        
        # Get list of Terraform files
        tf_files = self._get_terraform_files(terraform_dir)
        audit_log.scanned_files = [str(f) for f in tf_files]
        
        print(f"[Review Agent] Found {len(tf_files)} Terraform files")
        
        # Run static analysis tools
        print("\n[Review Agent] Running static analysis tools...")
        self._run_static_analyzers(terraform_dir, cloud_provider, audit_log)
        
        # Run security scanners
        print("\n[Review Agent] Running security scanners...")
        self._run_security_scanners(terraform_dir, cloud_provider, audit_log)
        
        # Run policy validators
        print("\n[Review Agent] Running policy validators...")
        self._run_policy_validators(tf_files, cloud_provider, audit_log)
        
        # Determine gate status
        audit_log.determine_gate_status()
        
        # Calculate review duration
        duration_ms = int((time.time() - start_time) * 1000)
        audit_log.review_duration_ms = duration_ms
        
        # Generate remediation guidance
        self._generate_remediation_guidance(audit_log)
        
        # Print summary
        self._print_summary(audit_log)
        
        return audit_log
    
    def _check_standards_file(self, terraform_dir: str) -> tuple:
        """Check if Terraform-standards.md exists."""
        possible_paths = [
            Path(terraform_dir) / self.standards_file,
            Path(terraform_dir).parent / self.standards_file,
            Path(terraform_dir).parent.parent / self.standards_file,
        ]
        
        for path in possible_paths:
            if path.exists():
                return True, str(path)
        
        return False, None
    
    def _get_terraform_files(self, terraform_dir: str) -> List[Path]:
        """Get all .tf files in directory."""
        dir_path = Path(terraform_dir)
        return list(dir_path.glob('**/*.tf'))
    
    def _run_static_analyzers(self, terraform_dir: str, cloud_provider: CloudProvider,
                              audit_log: ReviewAuditLog) -> None:
        """Run static analysis tools (TFLint, Terraform validate)."""
        
        # TFLint
        print("  - Running TFLint...")
        tflint = TFLintAnalyzer(terraform_dir)
        tflint_exec, tflint_findings = tflint.run(cloud_provider)
        audit_log.tools_executed.append(tflint_exec)
        
        if tflint_exec.executed:
            print(f"    TFLint: {len(tflint_findings)} findings")
            for finding in tflint_findings:
                audit_log.add_finding(finding)
        else:
            print(f"    TFLint: {tflint_exec.error_message}")
        
        # Terraform validate
        print("  - Running Terraform validate...")
        tf_validate = TerraformValidator(terraform_dir)
        validate_exec, validate_findings = tf_validate.run(cloud_provider)
        audit_log.tools_executed.append(validate_exec)
        
        if validate_exec.executed:
            print(f"    Terraform validate: {len(validate_findings)} findings")
            for finding in validate_findings:
                audit_log.add_finding(finding)
        else:
            print(f"    Terraform validate: {validate_exec.error_message}")
    
    def _run_security_scanners(self, terraform_dir: str, cloud_provider: CloudProvider,
                               audit_log: ReviewAuditLog) -> None:
        """Run security scanners (TFSec, secret detection)."""
        
        # TFSec
        print("  - Running TFSec...")
        tfsec = TFSecAnalyzer(terraform_dir)
        tfsec_exec, tfsec_findings = tfsec.run(cloud_provider)
        audit_log.tools_executed.append(tfsec_exec)
        
        if tfsec_exec.executed:
            print(f"    TFSec: {len(tfsec_findings)} findings")
            for finding in tfsec_findings:
                audit_log.add_finding(finding)
        else:
            print(f"    TFSec: {tfsec_exec.error_message}")
        
        # Secret detection
        print("  - Running secret detection...")
        secret_findings = self.secret_detector.scan_directory(terraform_dir, cloud_provider)
        print(f"    Secret detection: {len(secret_findings)} findings")
        
        for finding in secret_findings:
            audit_log.add_finding(finding)
        
        # Insecure defaults detection
        for tf_file in self._get_terraform_files(terraform_dir):
            try:
                with open(tf_file, 'r') as f:
                    content = f.read()
                insecure_findings = self.secret_detector.scan_for_insecure_defaults(
                    content, str(tf_file), cloud_provider
                )
                for finding in insecure_findings:
                    audit_log.add_finding(finding)
            except Exception:
                pass
    
    def _run_policy_validators(self, tf_files: List[Path], cloud_provider: CloudProvider,
                               audit_log: ReviewAuditLog) -> None:
        """Run policy validators (naming, metadata, documentation)."""
        
        # Naming validation
        print("  - Validating naming conventions...")
        naming_findings = []
        for tf_file in tf_files:
            findings = self.naming_validator.validate_terraform_identifiers(
                str(tf_file), cloud_provider
            )
            naming_findings.extend(findings)
            
            findings = self.naming_validator.validate_cloud_resource_names(
                str(tf_file), cloud_provider
            )
            naming_findings.extend(findings)
        
        print(f"    Naming: {len(naming_findings)} findings")
        for finding in naming_findings:
            audit_log.add_finding(finding)
        
        # Metadata/tagging validation
        print("  - Validating metadata/tagging (Cost-Center Policy)...")
        metadata_findings = []
        for tf_file in tf_files:
            findings = self.metadata_validator.validate_file(
                str(tf_file), cloud_provider
            )
            metadata_findings.extend(findings)
        
        print(f"    Metadata: {len(metadata_findings)} findings")
        for finding in metadata_findings:
            audit_log.add_finding(finding)
        
        # Documentation validation
        print("  - Validating documentation...")
        doc_findings = []
        for tf_file in tf_files:
            findings = self.doc_validator.validate_file(
                str(tf_file), cloud_provider
            )
            doc_findings.extend(findings)
        
        # Check for module README
        module_readme_findings = self.doc_validator.validate_module_readme(
            str(tf_files[0].parent) if tf_files else ".",
            cloud_provider
        )
        doc_findings.extend(module_readme_findings)
        
        print(f"    Documentation: {len(doc_findings)} findings")
        for finding in doc_findings:
            audit_log.add_finding(finding)
    
    def _generate_remediation_guidance(self, audit_log: ReviewAuditLog) -> None:
        """Generate high-level remediation guidance."""
        guidance = []
        
        if audit_log.severity_summary.critical > 0:
            guidance.append(
                f"CRITICAL: {audit_log.severity_summary.critical} critical issue(s) must be resolved immediately. "
                "These include hardcoded secrets, critical security misconfigurations, or mandatory policy violations."
            )
        
        if audit_log.severity_summary.high > 0:
            guidance.append(
                f"HIGH: {audit_log.severity_summary.high} high-severity issue(s) require attention. "
                "These include missing encryption, security controls, or required metadata."
            )
        
        if len(audit_log.security_findings) > 0:
            guidance.append(
                f"Security: {len(audit_log.security_findings)} security-related finding(s). "
                "Review all security findings and apply recommended remediations."
            )
        
        if len(audit_log.metadata_findings) > 0:
            guidance.append(
                f"Metadata: {len(audit_log.metadata_findings)} metadata/tagging finding(s). "
                "Ensure all resources have required Cost-Center metadata tags/labels."
            )
        
        if len(audit_log.naming_findings) > 0:
            guidance.append(
                f"Naming: {len(audit_log.naming_findings)} naming convention finding(s). "
                "Follow Terraform and cloud-specific naming standards."
            )
        
        if len(audit_log.documentation_findings) > 0:
            guidance.append(
                f"Documentation: {len(audit_log.documentation_findings)} documentation finding(s). "
                "Add meaningful descriptions to all variables and outputs."
            )
        
        if not audit_log.standards_available:
            guidance.append(
                "WARNING: Terraform-standards.md was not found. "
                "Some checks could not be verified against project-specific standards. "
                "Create Terraform-standards.md to enable full policy validation."
            )
        
        audit_log.remediation_guidance = guidance
    
    def _print_summary(self, audit_log: ReviewAuditLog) -> None:
        """Print review summary."""
        print("\n" + "="*80)
        print("REVIEW AUDIT SUMMARY")
        print("="*80)
        print(f"Review ID: {audit_log.review_id}")
        print(f"Cloud Provider: {audit_log.cloud_provider.value}")
        print(f"Cloud Service: {audit_log.cloud_service}")
        print(f"Files Scanned: {len(audit_log.scanned_files)}")
        print(f"Standards File: {'AVAILABLE' if audit_log.standards_available else 'NOT AVAILABLE'}")
        print()
        
        print("SEVERITY SUMMARY:")
        print(f"  CRITICAL: {audit_log.severity_summary.critical}")
        print(f"  HIGH:     {audit_log.severity_summary.high}")
        print(f"  MEDIUM:   {audit_log.severity_summary.medium}")
        print(f"  LOW:      {audit_log.severity_summary.low}")
        print(f"  INFO:     {audit_log.severity_summary.info}")
        print(f"  TOTAL:    {audit_log.severity_summary.total()}")
        print()
        
        print("CATEGORY SUMMARY:")
        print(f"  Security:       {len(audit_log.security_findings)}")
        print(f"  Metadata:       {len(audit_log.metadata_findings)}")
        print(f"  Naming:         {len(audit_log.naming_findings)}")
        print(f"  Documentation:  {len(audit_log.documentation_findings)}")
        print(f"  Policy:         {len(audit_log.policy_findings)}")
        print()
        
        print("TOOLS EXECUTED:")
        for tool in audit_log.tools_executed:
            status = "✓" if tool.executed and tool.success else "✗"
            print(f"  {status} {tool.tool_name} {f'v{tool.version}' if tool.version else ''}")
            if tool.error_message:
                print(f"    Error: {tool.error_message}")
        print()
        
        print("GATE STATUS:")
        print(f"  Mode:   {audit_log.gate_mode.value.upper()}")
        print(f"  Status: {audit_log.gate_status.value}")
        print(f"  Human Review Required: {audit_log.human_review_required}")
        print()
        
        if audit_log.remediation_guidance:
            print("REMEDIATION GUIDANCE:")
            for idx, guidance in enumerate(audit_log.remediation_guidance, 1):
                print(f"  {idx}. {guidance}")
            print()
        
        print(f"Review Duration: {audit_log.review_duration_ms}ms")
        print("="*80)


def main():
    """Main entry point for Review Agent CLI."""
    parser = argparse.ArgumentParser(
        description='Review Agent - Static Code Analysis for Terraform'
    )
    parser.add_argument(
        'terraform_dir',
        help='Directory containing Terraform files to review'
    )
    parser.add_argument(
        '--output', '-o',
        default='review_audit_log.json',
        help='Output file for ReviewAuditLog (default: review_audit_log.json)'
    )
    parser.add_argument(
        '--gate-mode',
        choices=['enforcing', 'advisory'],
        default='enforcing',
        help='Gate mode (default: enforcing)'
    )
    parser.add_argument(
        '--config',
        help='Path to configuration file (JSON)'
    )
    
    args = parser.parse_args()
    
    # Load configuration
    config = {
        'gate_mode': args.gate_mode
    }
    
    if args.config:
        import json
        with open(args.config, 'r') as f:
            config.update(json.load(f))
    
    # Create and run Review Agent
    agent = ReviewAgent(config)
    audit_log = agent.review(args.terraform_dir)
    
    # Save audit log
    audit_log.save(args.output)
    print(f"\nReview audit log saved to: {args.output}")
    
    # Exit with appropriate code
    if audit_log.gate_status == GateStatus.FAIL:
        print("\n❌ REVIEW FAILED - Gate status: FAIL")
        sys.exit(1)
    elif audit_log.gate_status == GateStatus.ADVISORY:
        print("\n⚠️  REVIEW ADVISORY - Gate status: ADVISORY")
        sys.exit(0)
    else:
        print("\n✅ REVIEW PASSED - Gate status: PASS")
        sys.exit(0)


if __name__ == '__main__':
    main()
