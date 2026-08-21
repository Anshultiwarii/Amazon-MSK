#!/usr/bin/env python3
"""
Test script for Review Agent

Demonstrates the Review Agent analyzing example Terraform configurations
with intentional violations.
"""

import os
import sys
import json
from pathlib import Path

# Add parent directory to path to import review_agent
sys.path.insert(0, str(Path(__file__).parent.parent))

from review_agent import ReviewAgent, CloudProvider


def test_aws_elasticache():
    """
    Test Review Agent on AWS ElastiCache example
    """
    print("="*80)
    print("Testing AWS ElastiCache Example")
    print("="*80)
    
    example_dir = Path(__file__).parent
    
    config = {
        'gate_mode': 'enforce',
        'required_metadata': [
            'cost_center',
            'business_unit',
            'environment',
            'owner',
            'application',
            'project',
            'managed_by'
        ]
    }
    
    agent = ReviewAgent(config=config)
    
    # Create temporary directory with just the AWS example
    import tempfile
    import shutil
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Copy AWS example
        shutil.copy(
            example_dir / 'example_aws_elasticache.tf',
            tmpdir
        )
        
        # Run review
        audit_log = agent.review(
            terraform_path=tmpdir,
            module_name='aws-elasticache-example',
            module_version='1.0.0'
        )
        
        # Print results
        print("\n" + "="*80)
        print("REVIEW RESULTS")
        print("="*80)
        print(f"Cloud Provider: {audit_log.cloud_provider}")
        print(f"Cloud Service: {audit_log.cloud_service}")
        print(f"Gate Status: {audit_log.gate_status}")
        print(f"\nSeverity Summary:")
        for severity, count in audit_log.severity_summary.items():
            if count > 0:
                print(f"  {severity}: {count}")
        
        print(f"\nFindings by Category:")
        print(f"  Security: {len(audit_log.security_findings)}")
        print(f"  Naming: {len(audit_log.naming_findings)}")
        print(f"  Metadata: {len(audit_log.metadata_findings)}")
        print(f"  Documentation: {len(audit_log.documentation_findings)}")
        
        print(f"\nRemediation Guidance:")
        for guidance in audit_log.remediation_guidance:
            print(f"  - {guidance}")
        
        # Save audit log
        output_file = example_dir / 'aws_elasticache_audit_log.json'
        with open(output_file, 'w') as f:
            f.write(audit_log.to_json(indent=2))
        print(f"\nFull audit log saved to: {output_file}")
        
        return audit_log


def test_azure_postgresql():
    """
    Test Review Agent on Azure PostgreSQL example
    """
    print("\n\n" + "="*80)
    print("Testing Azure PostgreSQL Example")
    print("="*80)
    
    example_dir = Path(__file__).parent
    
    config = {
        'gate_mode': 'enforce',
        'required_metadata': [
            'cost_center',
            'business_unit',
            'environment',
            'owner',
            'application',
            'project',
            'managed_by'
        ]
    }
    
    agent = ReviewAgent(config=config)
    
    import tempfile
    import shutil
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Copy Azure example
        shutil.copy(
            example_dir / 'example_azure_postgresql.tf',
            tmpdir
        )
        
        # Run review
        audit_log = agent.review(
            terraform_path=tmpdir,
            module_name='azure-postgresql-example',
            module_version='1.0.0'
        )
        
        # Print results
        print("\n" + "="*80)
        print("REVIEW RESULTS")
        print("="*80)
        print(f"Cloud Provider: {audit_log.cloud_provider}")
        print(f"Cloud Service: {audit_log.cloud_service}")
        print(f"Gate Status: {audit_log.gate_status}")
        print(f"\nSeverity Summary:")
        for severity, count in audit_log.severity_summary.items():
            if count > 0:
                print(f"  {severity}: {count}")
        
        print(f"\nFindings by Category:")
        print(f"  Security: {len(audit_log.security_findings)}")
        print(f"  Naming: {len(audit_log.naming_findings)}")
        print(f"  Metadata: {len(audit_log.metadata_findings)}")
        print(f"  Documentation: {len(audit_log.documentation_findings)}")
        
        print(f"\nRemediation Guidance:")
        for guidance in audit_log.remediation_guidance:
            print(f"  - {guidance}")
        
        # Save audit log
        output_file = example_dir / 'azure_postgresql_audit_log.json'
        with open(output_file, 'w') as f:
            f.write(audit_log.to_json(indent=2))
        print(f"\nFull audit log saved to: {output_file}")
        
        return audit_log


def test_gcp_cloudsql():
    """
    Test Review Agent on GCP Cloud SQL example
    """
    print("\n\n" + "="*80)
    print("Testing GCP Cloud SQL Example")
    print("="*80)
    
    example_dir = Path(__file__).parent
    
    config = {
        'gate_mode': 'enforce',
        'required_metadata': [
            'cost_center',
            'business_unit',
            'environment',
            'owner',
            'application',
            'project',
            'managed_by'
        ]
    }
    
    agent = ReviewAgent(config=config)
    
    import tempfile
    import shutil
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Copy GCP example
        shutil.copy(
            example_dir / 'example_gcp_cloudsql.tf',
            tmpdir
        )
        
        # Run review
        audit_log = agent.review(
            terraform_path=tmpdir,
            module_name='gcp-cloudsql-example',
            module_version='1.0.0'
        )
        
        # Print results
        print("\n" + "="*80)
        print("REVIEW RESULTS")
        print("="*80)
        print(f"Cloud Provider: {audit_log.cloud_provider}")
        print(f"Cloud Service: {audit_log.cloud_service}")
        print(f"Gate Status: {audit_log.gate_status}")
        print(f"\nSeverity Summary:")
        for severity, count in audit_log.severity_summary.items():
            if count > 0:
                print(f"  {severity}: {count}")
        
        print(f"\nFindings by Category:")
        print(f"  Security: {len(audit_log.security_findings)}")
        print(f"  Naming: {len(audit_log.naming_findings)}")
        print(f"  Metadata: {len(audit_log.metadata_findings)}")
        print(f"  Documentation: {len(audit_log.documentation_findings)}")
        
        print(f"\nRemediation Guidance:")
        for guidance in audit_log.remediation_guidance:
            print(f"  - {guidance}")
        
        # Save audit log
        output_file = example_dir / 'gcp_cloudsql_audit_log.json'
        with open(output_file, 'w') as f:
            f.write(audit_log.to_json(indent=2))
        print(f"\nFull audit log saved to: {output_file}")
        
        return audit_log


def main():
    """
    Run all tests
    """
    print("\n" + "#"*80)
    print("# Review Agent Test Suite")
    print("#"*80)
    
    results = {}
    
    # Test AWS
    try:
        results['aws'] = test_aws_elasticache()
    except Exception as e:
        print(f"\nERROR testing AWS: {e}")
        import traceback
        traceback.print_exc()
    
    # Test Azure
    try:
        results['azure'] = test_azure_postgresql()
    except Exception as e:
        print(f"\nERROR testing Azure: {e}")
        import traceback
        traceback.print_exc()
    
    # Test GCP
    try:
        results['gcp'] = test_gcp_cloudsql()
    except Exception as e:
        print(f"\nERROR testing GCP: {e}")
        import traceback
        traceback.print_exc()
    
    # Summary
    print("\n\n" + "#"*80)
    print("# Test Summary")
    print("#"*80)
    
    for cloud, audit_log in results.items():
        if audit_log:
            print(f"\n{cloud.upper()}:")
            print(f"  Gate Status: {audit_log.gate_status}")
            print(f"  Total Findings: {len(audit_log.findings)}")
            print(f"  Critical: {audit_log.severity_summary.get('CRITICAL', 0)}")
            print(f"  High: {audit_log.severity_summary.get('HIGH', 0)}")
            print(f"  Medium: {audit_log.severity_summary.get('MEDIUM', 0)}")
    
    print("\n" + "#"*80)
    print("# Tests Complete")
    print("#"*80 + "\n")


if __name__ == '__main__':
    main()
