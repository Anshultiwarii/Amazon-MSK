#!/usr/bin/env python3
"""Example usage of the Review Agent.

Demonstrates how to use the Review Agent to analyze Terraform code.
"""

import sys
import os
from pathlib import Path

# Add parent directory to path to import review_agent
sys.path.insert(0, str(Path(__file__).parent))

from review_agent import ReviewAgent, GateStatus


def example_basic_usage():
    """Example: Basic usage with default configuration."""
    print("=" * 80)
    print("Example 1: Basic Usage")
    print("=" * 80)
    
    # Create Review Agent with default configuration
    agent = ReviewAgent()
    
    # Review the Amazon MSK module
    terraform_dir = "./modules/amazon-msk"
    
    if not Path(terraform_dir).exists():
        print(f"Directory {terraform_dir} not found. Skipping example.")
        return
    
    # Run review
    audit_log = agent.review(terraform_dir)
    
    # Save audit log
    audit_log.save("example_basic_audit_log.json")
    print(f"\nAudit log saved to: example_basic_audit_log.json")
    
    # Check results
    if audit_log.gate_status == GateStatus.PASS:
        print("\n✅ Review PASSED")
    elif audit_log.gate_status == GateStatus.FAIL:
        print("\n❌ Review FAILED")
        print(f"Blocking issues: {audit_log.severity_summary.blocking()}")
    else:
        print("\n⚠️  Review ADVISORY")


def example_custom_config():
    """Example: Custom configuration with specific requirements."""
    print("\n" + "=" * 80)
    print("Example 2: Custom Configuration")
    print("=" * 80)
    
    # Custom configuration
    config = {
        'gate_mode': 'enforcing',
        'gate_config': {
            'CRITICAL': True,   # Block on CRITICAL
            'HIGH': True,       # Block on HIGH
            'MEDIUM': True,     # Also block on MEDIUM
            'LOW': False,       # Don't block on LOW
        },
        'required_metadata': [
            'cost_center',
            'business_unit',
            'environment',
            'owner',
            'application',
            'project',
            'data_classification'  # Additional requirement
        ],
        'naming_config': {
            'required_prefix': 'mybank',
            'environment_required': True
        },
        'doc_config': {
            'min_description_length': 20,
            'strict_mode': True
        }
    }
    
    # Create agent with custom config
    agent = ReviewAgent(config)
    
    terraform_dir = "./modules/amazon-msk"
    
    if not Path(terraform_dir).exists():
        print(f"Directory {terraform_dir} not found. Skipping example.")
        return
    
    # Run review
    audit_log = agent.review(terraform_dir)
    
    # Save audit log
    audit_log.save("example_custom_audit_log.json")
    print(f"\nAudit log saved to: example_custom_audit_log.json")
    
    # Print findings by category
    print("\nFindings by Category:")
    print(f"  Security:       {len(audit_log.security_findings)}")
    print(f"  Metadata:       {len(audit_log.metadata_findings)}")
    print(f"  Naming:         {len(audit_log.naming_findings)}")
    print(f"  Documentation:  {len(audit_log.documentation_findings)}")


def example_advisory_mode():
    """Example: Advisory mode (no blocking)."""
    print("\n" + "=" * 80)
    print("Example 3: Advisory Mode")
    print("=" * 80)
    
    # Advisory mode configuration
    config = {
        'gate_mode': 'advisory',  # No blocking, informational only
    }
    
    agent = ReviewAgent(config)
    
    terraform_dir = "./modules/amazon-msk"
    
    if not Path(terraform_dir).exists():
        print(f"Directory {terraform_dir} not found. Skipping example.")
        return
    
    # Run review
    audit_log = agent.review(terraform_dir)
    
    # In advisory mode, gate_status will always be ADVISORY
    print(f"\nGate Status: {audit_log.gate_status.value}")
    print("Note: In advisory mode, findings are reported but do not block the pipeline.")
    
    # Save audit log
    audit_log.save("example_advisory_audit_log.json")


def example_analyze_findings():
    """Example: Analyze findings in detail."""
    print("\n" + "=" * 80)
    print("Example 4: Analyze Findings")
    print("=" * 80)
    
    agent = ReviewAgent()
    
    terraform_dir = "./modules/amazon-msk"
    
    if not Path(terraform_dir).exists():
        print(f"Directory {terraform_dir} not found. Skipping example.")
        return
    
    audit_log = agent.review(terraform_dir)
    
    # Analyze CRITICAL findings
    critical_findings = [f for f in audit_log.findings if f.severity.value == 'CRITICAL']
    if critical_findings:
        print("\n🚨 CRITICAL Findings:")
        for finding in critical_findings:
            print(f"  - {finding.rule_id}: {finding.message}")
            print(f"    File: {finding.file}:{finding.line}")
            print(f"    Remediation: {finding.remediation}")
            print()
    
    # Analyze HIGH findings
    high_findings = [f for f in audit_log.findings if f.severity.value == 'HIGH']
    if high_findings:
        print("\n⚠️  HIGH Findings:")
        for finding in high_findings[:3]:  # Show first 3
            print(f"  - {finding.rule_id}: {finding.message}")
            print(f"    File: {finding.file}")
            print(f"    Remediation: {finding.remediation}")
            print()
        
        if len(high_findings) > 3:
            print(f"  ... and {len(high_findings) - 3} more HIGH findings")
    
    # Show remediation guidance
    if audit_log.remediation_guidance:
        print("\n📋 Remediation Guidance:")
        for guidance in audit_log.remediation_guidance:
            print(f"  • {guidance}")


def example_tool_execution_status():
    """Example: Check which tools were executed."""
    print("\n" + "=" * 80)
    print("Example 5: Tool Execution Status")
    print("=" * 80)
    
    agent = ReviewAgent()
    
    terraform_dir = "./modules/amazon-msk"
    
    if not Path(terraform_dir).exists():
        print(f"Directory {terraform_dir} not found. Skipping example.")
        return
    
    audit_log = agent.review(terraform_dir)
    
    print("\nTool Execution Summary:")
    for tool in audit_log.tools_executed:
        status_icon = "✅" if tool.executed and tool.success else "❌"
        print(f"  {status_icon} {tool.tool_name}")
        
        if tool.version:
            print(f"      Version: {tool.version}")
        
        if tool.executed:
            print(f"      Findings: {tool.findings_count}")
            if tool.execution_time_ms:
                print(f"      Duration: {tool.execution_time_ms}ms")
        else:
            print(f"      Status: Not executed")
            if tool.error_message:
                print(f"      Error: {tool.error_message}")
        print()


def example_export_findings_csv():
    """Example: Export findings to CSV format."""
    print("\n" + "=" * 80)
    print("Example 6: Export Findings to CSV")
    print("=" * 80)
    
    agent = ReviewAgent()
    
    terraform_dir = "./modules/amazon-msk"
    
    if not Path(terraform_dir).exists():
        print(f"Directory {terraform_dir} not found. Skipping example.")
        return
    
    audit_log = agent.review(terraform_dir)
    
    # Export to CSV
    import csv
    
    csv_file = "example_findings.csv"
    with open(csv_file, 'w', newline='') as f:
        writer = csv.writer(f)
        
        # Header
        writer.writerow([
            'Severity', 'Category', 'Rule ID', 'File', 'Line',
            'Resource', 'Message', 'Remediation'
        ])
        
        # Findings
        for finding in audit_log.findings:
            writer.writerow([
                finding.severity.value,
                finding.category.value,
                finding.rule_id,
                finding.file,
                finding.line or '',
                finding.resource or '',
                finding.message,
                finding.remediation or ''
            ])
    
    print(f"\nFindings exported to: {csv_file}")
    print(f"Total findings: {len(audit_log.findings)}")


def main():
    """Run all examples."""
    print("\n" + "#" * 80)
    print("# Review Agent - Example Usage")
    print("#" * 80)
    
    # Run examples
    example_basic_usage()
    example_custom_config()
    example_advisory_mode()
    example_analyze_findings()
    example_tool_execution_status()
    example_export_findings_csv()
    
    print("\n" + "#" * 80)
    print("# Examples completed")
    print("#" * 80)


if __name__ == '__main__':
    main()
