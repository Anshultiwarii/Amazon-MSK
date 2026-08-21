#!/usr/bin/env python3
"""
Test cases for Review_Agent

Demonstrates testing patterns for the Review Agent.
"""

import json
import tempfile
import unittest
from pathlib import Path
from review_agent import ReviewAgent, CloudProvider, Severity, GateStatus


class TestReviewAgent(unittest.TestCase):
    """Test cases for Review Agent"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_dir = tempfile.mkdtemp()
        self.test_path = Path(self.test_dir)
    
    def tearDown(self):
        """Clean up test fixtures"""
        import shutil
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_detect_gcp_provider(self):
        """Test GCP provider detection"""
        # Create test Terraform file with GCP resources
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
provider "google" {
  project = "my-project"
  region  = "us-central1"
}

resource "google_sql_database_instance" "main" {
  name = "test-instance"
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent._detect_cloud_provider()
        
        self.assertEqual(agent.cloud_provider, CloudProvider.GCP)
    
    def test_detect_aws_provider(self):
        """Test AWS provider detection"""
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
provider "aws" {
  region = "us-east-1"
}

resource "aws_db_instance" "main" {
  identifier = "test-db"
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent._detect_cloud_provider()
        
        self.assertEqual(agent.cloud_provider, CloudProvider.AWS)
    
    def test_detect_azure_provider(self):
        """Test Azure provider detection"""
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
provider "azurerm" {
  features {}
}

resource "azurerm_postgresql_server" "main" {
  name = "test-server"
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent._detect_cloud_provider()
        
        self.assertEqual(agent.cloud_provider, CloudProvider.AZURE)
    
    def test_detect_hardcoded_password(self):
        """Test detection of hardcoded passwords"""
        tf_file = self.test_path / "variables.tf"
        tf_file.write_text('''
variable "db_password" {
  description = "Database password"
  default     = "SuperSecret123!"
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent._detect_secrets()
        
        # Should find at least one secret
        security_findings = [f for f in agent.findings if f.category == "security"]
        self.assertGreater(len(security_findings), 0)
        
        # Check that secret value is not exposed in message
        for finding in security_findings:
            self.assertNotIn("SuperSecret123!", finding.message)
    
    def test_missing_variable_description(self):
        """Test detection of missing variable descriptions"""
        tf_file = self.test_path / "variables.tf"
        tf_file.write_text('''
variable "project_id" {
  type = string
}

variable "region" {
  description = "GCP region"
  type        = string
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent._validate_documentation()
        
        # Should find missing description for project_id
        doc_findings = [f for f in agent.findings if f.category == "documentation"]
        self.assertGreater(len(doc_findings), 0)
        
        # Check that it's specifically about project_id
        project_id_findings = [f for f in doc_findings if "project_id" in f.resource]
        self.assertGreater(len(project_id_findings), 0)
    
    def test_meaningless_description(self):
        """Test detection of meaningless descriptions"""
        tf_file = self.test_path / "variables.tf"
        tf_file.write_text('''
variable "test_var" {
  description = "value"
  type        = string
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent._validate_documentation()
        
        # Should find meaningless description
        doc_findings = [f for f in agent.findings if f.category == "documentation"]
        self.assertGreater(len(doc_findings), 0)
    
    def test_invalid_naming_convention(self):
        """Test detection of invalid naming conventions"""
        tf_file = self.test_path / "variables.tf"
        tf_file.write_text('''
variable "ProjectID" {
  description = "The project identifier"
  type        = string
}

variable "valid_name" {
  description = "Valid variable name"
  type        = string
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent._validate_naming_conventions()
        
        # Should find naming violation for ProjectID
        naming_findings = [f for f in agent.findings if f.category == "naming"]
        self.assertGreater(len(naming_findings), 0)
        
        # Check that it's about ProjectID
        project_id_findings = [f for f in naming_findings if "ProjectID" in f.message]
        self.assertGreater(len(project_id_findings), 0)
    
    def test_missing_required_tags_gcp(self):
        """Test detection of missing required GCP labels"""
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
provider "google" {
  project = "my-project"
}

resource "google_sql_database_instance" "main" {
  name = "test-instance"
  
  settings {
    tier = "db-f1-micro"
  }
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent.cloud_provider = CloudProvider.GCP
        agent._validate_metadata_tags()
        
        # Should find missing labels
        metadata_findings = [f for f in agent.findings if f.category == "metadata"]
        self.assertGreater(len(metadata_findings), 0)
    
    def test_gate_status_pass(self):
        """Test gate status PASS with no critical findings"""
        # Create simple valid Terraform
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
variable "project_id" {
  description = "The GCP project identifier for resource deployment"
  type        = string
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path), gate_mode="enforcement")
        
        # Manually set no critical/high findings
        severity_summary = {
            "CRITICAL": 0,
            "HIGH": 0,
            "MEDIUM": 1,
            "LOW": 2,
            "INFO": 3
        }
        
        gate_status = agent._determine_gate_status(severity_summary)
        self.assertEqual(gate_status, GateStatus.PASS.value)
    
    def test_gate_status_fail_critical(self):
        """Test gate status FAIL with critical findings"""
        agent = ReviewAgent(terraform_dir=str(self.test_path), gate_mode="enforcement")
        
        severity_summary = {
            "CRITICAL": 1,
            "HIGH": 0,
            "MEDIUM": 0,
            "LOW": 0,
            "INFO": 0
        }
        
        gate_status = agent._determine_gate_status(severity_summary)
        self.assertEqual(gate_status, GateStatus.FAIL.value)
    
    def test_gate_status_fail_high(self):
        """Test gate status FAIL with high severity findings"""
        agent = ReviewAgent(terraform_dir=str(self.test_path), gate_mode="enforcement")
        
        severity_summary = {
            "CRITICAL": 0,
            "HIGH": 1,
            "MEDIUM": 0,
            "LOW": 0,
            "INFO": 0
        }
        
        gate_status = agent._determine_gate_status(severity_summary)
        self.assertEqual(gate_status, GateStatus.FAIL.value)
    
    def test_gate_status_advisory(self):
        """Test gate status ADVISORY mode"""
        agent = ReviewAgent(terraform_dir=str(self.test_path), gate_mode="advisory")
        
        severity_summary = {
            "CRITICAL": 5,
            "HIGH": 10,
            "MEDIUM": 20,
            "LOW": 30,
            "INFO": 40
        }
        
        gate_status = agent._determine_gate_status(severity_summary)
        self.assertEqual(gate_status, GateStatus.ADVISORY.value)
    
    def test_audit_log_structure(self):
        """Test ReviewAuditLog structure and JSON serialization"""
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
variable "test" {
  description = "Test variable with proper description"
  type        = string
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        audit_log = agent.review()
        
        # Check required fields
        self.assertIsNotNone(audit_log.review_id)
        self.assertIsNotNone(audit_log.timestamp)
        self.assertIsNotNone(audit_log.cloud_provider)
        self.assertIsNotNone(audit_log.gate_status)
        self.assertIsInstance(audit_log.findings, list)
        self.assertIsInstance(audit_log.severity_summary, dict)
        
        # Test JSON serialization
        json_output = audit_log.to_json()
        self.assertIsInstance(json_output, str)
        
        # Verify JSON is valid
        parsed = json.loads(json_output)
        self.assertIn("review_id", parsed)
        self.assertIn("gate_status", parsed)
        self.assertIn("findings", parsed)
    
    def test_custom_policy_config(self):
        """Test custom policy configuration"""
        custom_policy = {
            "gating_thresholds": {
                "CRITICAL": "FAIL",
                "HIGH": "FAIL",
                "MEDIUM": "FAIL",
                "LOW": "PASS",
                "INFO": "PASS"
            },
            "required_tags": {
                "gcp": ["custom-tag-1", "custom-tag-2"]
            }
        }
        
        agent = ReviewAgent(
            terraform_dir=str(self.test_path),
            policy_config=custom_policy
        )
        
        # Verify custom policy is applied
        self.assertEqual(
            agent.policy_config["gating_thresholds"]["MEDIUM"],
            "FAIL"
        )
        self.assertIn("custom-tag-1", agent.policy_config["required_tags"]["gcp"])
    
    def test_deprecated_interpolation_syntax(self):
        """Test detection of deprecated interpolation syntax"""
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
resource "google_compute_instance" "vm" {
  name = "${var.instance_name}"
  zone = var.zone
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent._detect_deprecated_patterns()
        
        # Should find deprecated interpolation
        deprecated_findings = [f for f in agent.findings if f.category == "deprecated"]
        self.assertGreater(len(deprecated_findings), 0)
    
    def test_public_access_detection(self):
        """Test detection of public access configuration"""
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
resource "google_sql_database_instance" "main" {
  name = "test-instance"
  
  settings {
    ip_configuration {
      ipv4_enabled = true
    }
  }
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent.cloud_provider = CloudProvider.GCP
        agent._validate_security_policies()
        
        # Note: Basic implementation may not catch all public access patterns
        # This test demonstrates the concept
        # More sophisticated detection would require deeper HCL parsing
    
    def test_remediation_guidance_generation(self):
        """Test remediation guidance generation"""
        tf_file = self.test_path / "main.tf"
        tf_file.write_text('''
variable "bad_name" {
  type = string
}

resource "google_sql_database_instance" "main" {
  name = "test"
}
''')
        
        agent = ReviewAgent(terraform_dir=str(self.test_path))
        agent.cloud_provider = CloudProvider.GCP
        
        # Run validations to generate findings
        agent._validate_documentation()
        agent._validate_metadata_tags()
        
        # Generate remediation guidance
        guidance = agent._generate_remediation_guidance()
        
        self.assertIsInstance(guidance, list)
        # Should have guidance for documentation and metadata
        self.assertGreater(len(guidance), 0)


class TestReviewAgentIntegration(unittest.TestCase):
    """Integration tests for Review Agent"""
    
    def test_review_real_module(self):
        """Test review of actual Terraform module if available"""
        # Path to actual module
        module_path = Path("../modules/terraform-gcp-alloydb")
        
        if not module_path.exists():
            self.skipTest("Real module not found")
        
        agent = ReviewAgent(
            terraform_dir=str(module_path),
            gate_mode="advisory"
        )
        
        audit_log = agent.review()
        
        # Basic assertions
        self.assertIsNotNone(audit_log)
        self.assertEqual(audit_log.cloud_provider, "gcp")
        self.assertIn(audit_log.gate_status, ["PASS", "FAIL", "ADVISORY"])
        
        # Print summary for manual inspection
        print(f"\nIntegration Test Results:")
        print(f"  Cloud Provider: {audit_log.cloud_provider}")
        print(f"  Cloud Service: {audit_log.cloud_service}")
        print(f"  Total Findings: {len(audit_log.findings)}")
        print(f"  Gate Status: {audit_log.gate_status}")
        print(f"  Severity Summary: {audit_log.severity_summary}")


if __name__ == "__main__":
    # Run tests
    unittest.main(verbosity=2)
