#!/usr/bin/env python3
"""
Example usage of Review_Agent

Demonstrates how to use the Review Agent to analyze Terraform code
and generate a ReviewAuditLog.
"""

import json
from pathlib import Path
from review_agent import ReviewAgent


def example_basic_review():
    """
    Example 1: Basic review with default configuration
    """
    print("="*80)
    print("Example 1: Basic Review")
    print("="*80)
    
    # Path to Terraform module
    terraform_dir = "../modules/terraform-gcp-alloydb"
    
    # Create Review Agent
    agent = ReviewAgent(
        terraform_dir=terraform_dir,
        gate_mode="enforcement"
    )
    
    # Run review
    audit_log = agent.review()
    
    # Display results
    print(f"\nGate Status: {audit_log.gate_status}")
    print(f"Total Findings: {len(audit_log.findings)}")
    print(f"Critical: {audit_log.severity_summary['CRITICAL']}")
    print(f"High: {audit_log.severity_summary['HIGH']}")
    print(f"Medium: {audit_log.severity_summary['MEDIUM']}")
    print(f"Low: {audit_log.severity_summary['LOW']}")
    
    return audit_log


def example_advisory_mode():
    """
    Example 2: Review in advisory mode (no hard gate)
    """
    print("\n" + "="*80)
    print("Example 2: Advisory Mode Review")
    print("="*80)
    
    terraform_dir = "../modules/terraform-gcp-alloydb"
    
    # Create Review Agent in advisory mode
    agent = ReviewAgent(
        terraform_dir=terraform_dir,
        gate_mode="advisory"
    )
    
    # Run review
    audit_log = agent.review()
    
    print(f"\nGate Status: {audit_log.gate_status} (advisory - no hard gate)")
    print(f"Total Findings: {len(audit_log.findings)}")
    
    return audit_log


def example_custom_policy():
    """
    Example 3: Review with custom policy configuration
    """
    print("\n" + "="*80)
    print("Example 3: Custom Policy Configuration")
    print("="*80)
    
    terraform_dir = "../modules/terraform-gcp-alloydb"
    
    # Custom policy configuration
    custom_policy = {
        "gating_thresholds": {
            "CRITICAL": "FAIL",
            "HIGH": "FAIL",
            "MEDIUM": "FAIL",  # Stricter: fail on MEDIUM
            "LOW": "WARNING",
            "INFO": "PASS"
        },
        "required_tags": {
            "gcp": [
                "cost-center",
                "business-unit",
                "environment",
                "owner",
                "application",
                "data-classification",  # Additional required tag
                "compliance-scope"      # Additional required tag
            ]
        },
        "encryption_required": True,
        "public_access_prohibited": True,
        "logging_required": True,
        "backup_required": True
    }
    
    # Create Review Agent with custom policy
    agent = ReviewAgent(
        terraform_dir=terraform_dir,
        gate_mode="enforcement",
        policy_config=custom_policy
    )
    
    # Run review
    audit_log = agent.review()
    
    print(f"\nGate Status: {audit_log.gate_status}")
    print(f"Total Findings: {len(audit_log.findings)}")
    print(f"\nRequired GCP Labels: {custom_policy['required_tags']['gcp']}")
    
    return audit_log


def example_save_audit_log():
    """
    Example 4: Save ReviewAuditLog to file
    """
    print("\n" + "="*80)
    print("Example 4: Save ReviewAuditLog")
    print("="*80)
    
    terraform_dir = "../modules/terraform-gcp-alloydb"
    
    # Create Review Agent
    agent = ReviewAgent(
        terraform_dir=terraform_dir,
        gate_mode="enforcement"
    )
    
    # Run review
    audit_log = agent.review()
    
    # Save to file
    output_file = Path("ReviewAuditLog.json")
    output_file.write_text(audit_log.to_json())
    
    print(f"\nReviewAuditLog saved to: {output_file}")
    print(f"File size: {output_file.stat().st_size} bytes")
    
    return audit_log


def example_analyze_findings():
    """
    Example 5: Analyze findings by category
    """
    print("\n" + "="*80)
    print("Example 5: Analyze Findings by Category")
    print("="*80)
    
    terraform_dir = "../modules/terraform-gcp-alloydb"
    
    # Create Review Agent
    agent = ReviewAgent(
        terraform_dir=terraform_dir,
        gate_mode="enforcement"
    )
    
    # Run review
    audit_log = agent.review()
    
    # Analyze findings by category
    print(f"\nFindings by Category:")
    print(f"  Security: {len(audit_log.security_findings)}")
    print(f"  Naming: {len(audit_log.naming_findings)}")
    print(f"  Metadata: {len(audit_log.metadata_findings)}")
    print(f"  Documentation: {len(audit_log.documentation_findings)}")
    print(f"  Policy: {len(audit_log.policy_findings)}")
    
    # Show sample findings from each category
    if audit_log.security_findings:
        print("\nSample Security Finding:")
        finding = audit_log.security_findings[0]
        print(f"  Rule: {finding.rule_id}")
        print(f"  Severity: {finding.severity}")
        print(f"  File: {finding.file}:{finding.line}")
        print(f"  Message: {finding.message}")
        print(f"  Remediation: {finding.remediation}")
    
    if audit_log.metadata_findings:
        print("\nSample Metadata Finding:")
        finding = audit_log.metadata_findings[0]
        print(f"  Rule: {finding.rule_id}")
        print(f"  Severity: {finding.severity}")
        print(f"  Resource: {finding.resource}")
        print(f"  Message: {finding.message}")
        print(f"  Remediation: {finding.remediation}")
    
    return audit_log


def example_remediation_guidance():
    """
    Example 6: Display remediation guidance
    """
    print("\n" + "="*80)
    print("Example 6: Remediation Guidance")
    print("="*80)
    
    terraform_dir = "../modules/terraform-gcp-alloydb"
    
    # Create Review Agent
    agent = ReviewAgent(
        terraform_dir=terraform_dir,
        gate_mode="enforcement"
    )
    
    # Run review
    audit_log = agent.review()
    
    # Display remediation guidance
    print("\nRemediation Guidance:")
    for i, guidance in enumerate(audit_log.remediation_guidance, 1):
        print(f"  {i}. {guidance}")
    
    # Display tools executed
    print("\nTools Executed:")
    for tool in audit_log.tools_executed:
        print(f"  - {tool}")
    
    return audit_log


def example_multi_cloud_comparison():
    """
    Example 7: Compare reviews across different cloud providers
    """
    print("\n" + "="*80)
    print("Example 7: Multi-Cloud Comparison")
    print("="*80)
    
    # This example would compare AWS, Azure, and GCP modules
    # For demonstration, we'll show the concept
    
    cloud_modules = {
        "GCP AlloyDB": "../modules/terraform-gcp-alloydb",
        # "AWS RDS": "../modules/terraform-aws-rds",
        # "Azure PostgreSQL": "../modules/terraform-azure-postgresql"
    }
    
    results = {}
    
    for name, terraform_dir in cloud_modules.items():
        if Path(terraform_dir).exists():
            print(f"\nReviewing {name}...")
            agent = ReviewAgent(
                terraform_dir=terraform_dir,
                gate_mode="advisory"
            )
            audit_log = agent.review()
            results[name] = audit_log
            
            print(f"  Cloud Provider: {audit_log.cloud_provider}")
            print(f"  Cloud Service: {audit_log.cloud_service}")
            print(f"  Total Findings: {len(audit_log.findings)}")
            print(f"  Gate Status: {audit_log.gate_status}")
    
    return results


def example_ci_cd_integration():
    """
    Example 8: CI/CD pipeline integration pattern
    """
    print("\n" + "="*80)
    print("Example 8: CI/CD Pipeline Integration")
    print("="*80)
    
    terraform_dir = "../modules/terraform-gcp-alloydb"
    
    # Create Review Agent
    agent = ReviewAgent(
        terraform_dir=terraform_dir,
        gate_mode="enforcement"
    )
    
    # Run review
    audit_log = agent.review()
    
    # Save audit log for pipeline artifact
    audit_log_file = Path("ReviewAuditLog.json")
    audit_log_file.write_text(audit_log.to_json())
    
    # Create pipeline status file
    pipeline_status = {
        "review_id": audit_log.review_id,
        "gate_status": audit_log.gate_status,
        "gate_mode": audit_log.gate_mode,
        "human_review_required": audit_log.human_review_required,
        "severity_summary": audit_log.severity_summary,
        "total_findings": len(audit_log.findings),
        "cloud_provider": audit_log.cloud_provider,
        "cloud_service": audit_log.cloud_service,
        "timestamp": audit_log.timestamp
    }
    
    status_file = Path("pipeline_gate_status.json")
    status_file.write_text(json.dumps(pipeline_status, indent=2))
    
    print(f"\nPipeline Artifacts Created:")
    print(f"  - {audit_log_file} (full audit log)")
    print(f"  - {status_file} (gate status)")
    print(f"\nPipeline Gate Decision: {audit_log.gate_status}")
    
    if audit_log.gate_status == "FAIL":
        print("\n⛔ Pipeline BLOCKED - Review findings and remediate issues")
        return 1  # Exit code for CI/CD failure
    elif audit_log.human_review_required:
        print("\n⚠️  Human review required before proceeding")
        return 0
    else:
        print("\n✅ Pipeline may proceed")
        return 0


if __name__ == "__main__":
    # Run all examples
    print("Review_Agent Example Usage\n")
    
    try:
        # Example 1: Basic review
        example_basic_review()
        
        # Example 2: Advisory mode
        example_advisory_mode()
        
        # Example 3: Custom policy
        example_custom_policy()
        
        # Example 4: Save audit log
        example_save_audit_log()
        
        # Example 5: Analyze findings
        example_analyze_findings()
        
        # Example 6: Remediation guidance
        example_remediation_guidance()
        
        # Example 7: Multi-cloud comparison
        example_multi_cloud_comparison()
        
        # Example 8: CI/CD integration
        exit_code = example_ci_cd_integration()
        
        print("\n" + "="*80)
        print("All examples completed successfully!")
        print("="*80)
        
    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback
        traceback.print_exc()
