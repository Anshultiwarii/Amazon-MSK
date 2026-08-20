#!/usr/bin/env python3
"""
Improved Terraform variable parser with better validation extraction.
"""

import re
from pathlib import Path
from typing import Dict, List, Any


def extract_variables_improved(module_path: Path) -> Dict[str, Any]:
    """Extract variable definitions with improved validation parsing."""
    variables_file = module_path / "variables.tf"
    if not variables_file.exists():
        return {}
    
    content = variables_file.read_text()
    variables = {}
    
    # Split content by variable blocks
    # Use a more robust approach: find all 'variable "name" {' blocks
    lines = content.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i].strip()
        
        # Look for variable declaration
        var_match = re.match(r'variable\s+"([^"]+)"\s*\{', line)
        if var_match:
            var_name = var_match.group(1)
            
            # Extract the entire variable block
            block_lines = []
            brace_count = 1
            i += 1
            
            while i < len(lines) and brace_count > 0:
                current_line = lines[i]
                block_lines.append(current_line)
                
                # Count braces (simple approach)
                brace_count += current_line.count('{') - current_line.count('}')
                i += 1
            
            # Parse the block
            block_content = '\n'.join(block_lines)
            
            # Extract type
            type_match = re.search(r'type\s*=\s*([^\n]+)', block_content)
            var_type = type_match.group(1).strip() if type_match else "string"
            
            # Extract default
            default_match = re.search(r'default\s*=\s*([^\n]+)', block_content)
            default_value = default_match.group(1).strip() if default_match else None
            
            # Extract description
            desc_match = re.search(r'description\s*=\s*"([^"]+)"', block_content)
            description = desc_match.group(1) if desc_match else ""
            
            # Extract validation blocks - improved approach
            validations = []
            
            # Find all validation blocks within this variable block
            validation_pattern = r'validation\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}'
            for val_match in re.finditer(validation_pattern, block_content, re.DOTALL):
                val_block = val_match.group(1)
                
                # Extract condition
                condition_match = re.search(r'condition\s*=\s*(.+?)(?=error_message|$)', val_block, re.DOTALL)
                condition = condition_match.group(1).strip() if condition_match else ""
                
                # Extract error message
                error_match = re.search(r'error_message\s*=\s*"([^"]+)"', val_block)
                error_message = error_match.group(1) if error_match else ""
                
                if condition:
                    validations.append({
                        'condition': condition,
                        'error_message': error_message
                    })
            
            variables[var_name] = {
                'type': var_type,
                'default': default_value,
                'description': description,
                'validations': validations
            }
        else:
            i += 1
    
    return variables


if __name__ == "__main__":
    # Test the parser
    module_path = Path("/app/temp/p41117a10-a572-43dc-87eb-2f5ddfb8d668/b8671b3e-5ca9-4913-8fe6-95f341fec235/6d000972-f55f-4776-88bc-5a340e04effa/src/modules/amazon-msk")
    variables = extract_variables_improved(module_path)
    
    print(f"Found {len(variables)} variables\n")
    
    for var_name, var_info in list(variables.items())[:5]:
        print(f"Variable: {var_name}")
        print(f"  Type: {var_info['type']}")
        print(f"  Default: {var_info.get('default', 'None')}")
        print(f"  Validations: {len(var_info.get('validations', []))}")
        for i, val in enumerate(var_info.get('validations', []), 1):
            print(f"    {i}. {val['error_message'][:60]}..." if len(val['error_message']) > 60 else f"    {i}. {val['error_message']}")
        print()
