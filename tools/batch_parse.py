# tools/batch_parse.py

"""
Batch process CRL PDFs
"""

import json
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from app.crl_parser import CRLParser
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def batch_parse(input_dir: str, output_dir: str):
    """Parse all PDFs in directory"""
    
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    parser = CRLParser()
    results = []
    
    pdf_files = list(input_path.glob("*.pdf"))
    logger.info(f"Found {len(pdf_files)} PDFs to process")
    
    for pdf_file in pdf_files:
        try:
            logger.info(f"Processing: {pdf_file.name}")
            
            # Parse PDF
            result = parser.parse_pdf(str(pdf_file))
            
            # Save individual JSON
            json_file = output_path / f"{pdf_file.stem}.json"
            with open(json_file, 'w') as f:
                json.dump(result, f, indent=2)
            
            results.append({
                'file': pdf_file.name,
                'status': 'success',
                'deficiency_count': result['statistics']['total_deficiencies']
            })
            
        except Exception as e:
            logger.error(f"Failed to parse {pdf_file.name}: {e}")
            results.append({
                'file': pdf_file.name,
                'status': 'error',
                'error': str(e)
            })
    
    # Save summary
    summary_file = output_path / "parsing_summary.json"
    with open(summary_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    logger.info(f"Completed. Results saved to {output_path}")
    return results


if __name__ == "__main__":
    batch_parse("data/pdf", "data/json_parser")
