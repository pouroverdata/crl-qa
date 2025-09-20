# tests/test_parser.py

"""Test CRL parser functionality"""

import json
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent))

from app.crl_parser import CRLParser


def test_single_parse():
    """Test parsing a single CRL"""
    
    parser = CRLParser(debug=True)
    
    # Use a sample PDF if you have one
    test_pdf = Path("data/pdf") / "sample_crl.pdf"
    
    if not test_pdf.exists():
        print(f"Add a test PDF to {test_pdf}")
        return
    
    result = parser.parse_pdf(str(test_pdf))
    
    # Print results
    print("\n=== METADATA ===")
    for key, value in result['metadata'].items():
        print(f"{key}: {value}")
    
    print("\n=== DEFICIENCIES ===")
    for i, deficiency in enumerate(result['deficiencies'], 1):
        print(f"\n{i}. {deficiency['title']}")
        print(f"   Category: {deficiency['category']}")
        print(f"   Severity: {deficiency['severity']}")
        print(f"   Page: {deficiency['page_number']}")
    
    print("\n=== STATISTICS ===")
    print(json.dumps(result['statistics'], indent=2))


if __name__ == "__main__":
    test_single_parse()
