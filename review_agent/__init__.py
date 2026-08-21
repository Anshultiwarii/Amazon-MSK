"""
Review_Agent Package

ADLC Phase: Static Code Analysis (SCA) & Quality Assurance

This package provides automated static code analysis and quality assurance
for Terraform implementations across AWS, Azure, and GCP.
"""

from .review_agent import (
    ReviewAgent,
    ReviewAuditLog,
    Finding,
    CloudProvider,
    Severity,
    FindingCategory,
    GateStatus
)

__version__ = "1.0.0"
__author__ = "Platform Engineering Team"
__all__ = [
    "ReviewAgent",
    "ReviewAuditLog",
    "Finding",
    "CloudProvider",
    "Severity",
    "FindingCategory",
    "GateStatus"
]
