#!/usr/bin/env python3
"""
Simple test runner to demonstrate Unit Testing Agent functionality.
"""

import sys
import os

# Suppress deprecation warnings for demo
import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from unit_testing_agent import UnitTestingAgent

def main():
    module_path = "/app/temp/p41117a10-a572-43dc-87eb-2f5ddfb8d668/b8671b3e-5ca9-4913-8fe6-95f341fec235/6d000972-f55f-4776-88bc-5a340e04effa/src/modules/amazon-msk"
    output_path = "/app/temp/p41117a10-a572-43dc-87eb-2f5ddfb8d668/b8671b3e-5ca9-4913-8fe6-95f341fec235/6d000972-f55f-4776-88bc-5a340e04effa/src/unit_test_results.json"
    
    # Initialize and run Unit Testing Agent
    agent = UnitTestingAgent(module_path)
    summary = agent.run_unit_tests()
    
    # Export summary
    agent.export_summary_json(summary, output_path)
    
    return 0 if summary.logic_pass_fail == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())
