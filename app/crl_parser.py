# app/crl_parser.py

"""
CRL Parser for FDA Complete Response Letters
Extracts structured metadata and deficiencies from PDF documents
"""

import re
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from dataclasses import dataclass, asdict
import fitz  # PyMuPDF

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class CRLMetadata:
    """Structured metadata from CRL"""
    application_number: Optional[str] = None
    application_type: Optional[str] = None  # BLA or NDA
    company_name: Optional[str] = None
    drug_name: Optional[str] = None
    proprietary_name: Optional[str] = None
    submission_date: Optional[str] = None
    crl_issue_date: Optional[str] = None
    review_cycle_days: Optional[int] = None
    filename: Optional[str] = None
    page_count: int = 0
    extraction_date: str = None
    extraction_version: str = "1.0.0"
    
    def __post_init__(self):
        if not self.extraction_date:
            self.extraction_date = datetime.now().isoformat()


@dataclass
class Deficiency:
    """Individual deficiency from CRL"""
    category: str  # clinical, cmc, facility, etc.
    title: str
    description: str
    page_number: int
    severity: Optional[str] = None  # critical, major, minor
    
    
class CRLParser:
    """Extract structured data from FDA Complete Response Letters"""
    
    # Regex patterns for metadata extraction
    PATTERNS = {
        'bla_number': r'BLA\s*(\d{6})',
        'nda_number': r'NDA\s*(\d{6})',
        'submission_date': r'application.*?dated\s+(?:and\s+received\s+)?([A-Z][a-z]+\s+\d{1,2},\s+\d{4})',
        'crl_date': r'([A-Z][a-z]+\s+\d{1,2},\s+\d{4})\s*$',
        'company_line': r'([\w\s,]+(?:Inc\.|LLC|Ltd\.|Corporation|Corp\.|Pharmaceuticals|Therapeutics))',
        'drug_name_patterns': [
            r'for\s+([A-Z][\w\s]+?)\s*\(',  # "for Vyondys 53 ("
            r'PRX-\d+',  # Direct codes
            r'\(([a-z]+)\)',  # Generic in parens
        ]
    }
    
    # Deficiency section headers
    DEFICIENCY_HEADERS = [
        'DEFICIENCIES',
        'CLINICAL',
        'CHEMISTRY, MANUFACTURING',
        'FACILITY INSPECTION',
        'SAFETY',
        'EFFICACY',
        'LABELING',
        'NONCLINICAL',
    ]
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        
    def parse_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Main entry point - parse a CRL PDF
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary with metadata and deficiencies
        """
        try:
            pdf_path = Path(pdf_path)
            if not pdf_path.exists():
                raise FileNotFoundError(f"PDF not found: {pdf_path}")
                
            logger.info(f"Parsing: {pdf_path.name}")
            
            # Open PDF
            doc = fitz.open(str(pdf_path))
            
            # Extract text from all pages
            full_text = ""
            page_texts = []
            for page_num, page in enumerate(doc):
                page_text = page.get_text()
                page_texts.append(page_text)
                full_text += page_text + "\n"
            
            # Extract metadata
            metadata = self._extract_metadata(full_text, pdf_path.name, len(doc))
            
            # Extract deficiencies
            deficiencies = self._extract_deficiencies(full_text, page_texts)
            
            # Close document
            doc.close()
            
            # Compile results
            result = {
                'metadata': asdict(metadata),
                'deficiencies': [asdict(d) for d in deficiencies],
                'statistics': {
                    'total_deficiencies': len(deficiencies),
                    'by_category': self._count_by_category(deficiencies),
                    'extraction_confidence': self._calculate_confidence(metadata, deficiencies)
                }
            }
            
            logger.info(f"Extracted {len(deficiencies)} deficiencies from {pdf_path.name}")
            return result
            
        except Exception as e:
            logger.error(f"Error parsing {pdf_path}: {str(e)}")
            raise
    
    def _extract_metadata(self, text: str, filename: str, page_count: int) -> CRLMetadata:
        """Extract metadata from CRL text"""
        metadata = CRLMetadata(filename=filename, page_count=page_count)
        
        # Extract application number (BLA or NDA)
        bla_match = re.search(self.PATTERNS['bla_number'], text)
        nda_match = re.search(self.PATTERNS['nda_number'], text)
        
        if bla_match:
            metadata.application_type = 'BLA'
            metadata.application_number = bla_match.group(1)
        elif nda_match:
            metadata.application_type = 'NDA'
            metadata.application_number = nda_match.group(1)
        
        # Extract company name
        # Look for lines with company suffixes
        company_matches = re.findall(self.PATTERNS['company_line'], text[:3000])
        if company_matches:
            # Clean and pick the most likely company name
            for match in company_matches:
                if 'Attention' not in match and 'FDA' not in match:
                    metadata.company_name = match.strip()
                    break
        
        # Extract drug name
        for pattern in self.PATTERNS['drug_name_patterns']:
            drug_match = re.search(pattern, text[:5000])  # Look in first part
            if drug_match:
                metadata.drug_name = drug_match.group(1) if '(' in pattern else drug_match.group(0)
                break
        
        # Extract dates
        submission_match = re.search(self.PATTERNS['submission_date'], text, re.IGNORECASE)
        if submission_match:
            metadata.submission_date = submission_match.group(1)
        
        # Look for CRL issue date (usually at the end)
        text_lines = text.split('\n')
        for line in reversed(text_lines[-50:]):  # Check last 50 lines
            date_match = re.search(r'([A-Z][a-z]+\s+\d{1,2},\s+\d{4})', line)
            if date_match:
                metadata.crl_issue_date = date_match.group(1)
                break
        
        # Calculate review cycle if both dates present
        if metadata.submission_date and metadata.crl_issue_date:
            try:
                submit = datetime.strptime(metadata.submission_date, "%B %d, %Y")
                issue = datetime.strptime(metadata.crl_issue_date, "%B %d, %Y")
                metadata.review_cycle_days = (issue - submit).days
            except:
                pass  # Date parsing failed
        
        return metadata
    
    def _extract_deficiencies(self, full_text: str, page_texts: List[str]) -> List[Deficiency]:
        """Extract deficiency sections from CRL"""
        deficiencies = []
        
        # Look for deficiency sections
        for header in self.DEFICIENCY_HEADERS:
            pattern = rf'{header}.*?(?=\n[A-Z]{{15,}}|\n\d+\.\s+[A-Z]|\Z)'
            matches = re.finditer(pattern, full_text, re.DOTALL | re.IGNORECASE)
            
            for match in matches:
                section_text = match.group(0)
                
                # Skip if too short or just a header
                if len(section_text) < 100:
                    continue
                
                # Determine page number
                page_num = self._find_page_number(match.start(), page_texts)
                
                # Parse the deficiency
                deficiency = self._parse_deficiency_section(
                    section_text,
                    header,
                    page_num
                )
                
                if deficiency:
                    deficiencies.append(deficiency)
        
        # Also look for numbered deficiencies (common pattern)
        numbered_pattern = r'\n(\d+)\.\s+([A-Z][^.]+)\n([\s\S]*?)(?=\n\d+\.\s+[A-Z]|\Z)'
        numbered_matches = re.finditer(numbered_pattern, full_text)
        
        for match in numbered_matches:
            title = match.group(2).strip()
            description = match.group(3).strip()[:500]  # First 500 chars
            page_num = self._find_page_number(match.start(), page_texts)
            
            deficiency = Deficiency(
                category=self._categorize_text(title + " " + description),
                title=title,
                description=description,
                page_number=page_num,
                severity=self._assess_severity(description)
            )
            deficiencies.append(deficiency)
        
        return deficiencies
    
    def _parse_deficiency_section(self, text: str, header: str, page_num: int) -> Optional[Deficiency]:
        """Parse a deficiency section into structured format"""
        
        # Clean the text
        lines = text.split('\n')
        title = header.title()
        
        # Get meaningful content (skip headers and reference IDs)
        content_lines = []
        for line in lines[1:]:  # Skip header
            line = line.strip()
            if line and not re.match(r'^Reference ID:', line):
                content_lines.append(line)
        
        if not content_lines:
            return None
        
        description = ' '.join(content_lines[:10])  # First 10 lines
        
        return Deficiency(
            category=self._categorize_text(header),
            title=title,
            description=description[:1000],  # Limit length
            page_number=page_num,
            severity=self._assess_severity(description)
        )
    
    def _categorize_text(self, text: str) -> str:
        """Categorize deficiency based on keywords"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['clinical', 'efficacy', 'safety', 'trial']):
            return 'clinical'
        elif any(word in text_lower for word in ['chemistry', 'manufacturing', 'cmc', 'control']):
            return 'cmc'
        elif any(word in text_lower for word in ['facility', 'inspection', 'cgmp']):
            return 'facility'
        elif any(word in text_lower for word in ['label', 'prescribing']):
            return 'labeling'
        elif any(word in text_lower for word in ['nonclinical', 'animal', 'toxicology']):
            return 'nonclinical'
        else:
            return 'other'
    
    def _assess_severity(self, text: str) -> str:
        """Assess severity based on keywords"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['cannot approve', 'unacceptable', 'major concern']):
            return 'critical'
        elif any(word in text_lower for word in ['deficiency', 'insufficient', 'concern']):
            return 'major'
        else:
            return 'minor'
    
    def _find_page_number(self, char_position: int, page_texts: List[str]) -> int:
        """Find which page a character position falls on"""
        current_pos = 0
        for i, page_text in enumerate(page_texts):
            if current_pos + len(page_text) >= char_position:
                return i + 1
            current_pos += len(page_text)
        return len(page_texts)
    
    def _count_by_category(self, deficiencies: List[Deficiency]) -> Dict[str, int]:
        """Count deficiencies by category"""
        counts = {}
        for d in deficiencies:
            counts[d.category] = counts.get(d.category, 0) + 1
        return counts
    
    def _calculate_confidence(self, metadata: CRLMetadata, deficiencies: List[Deficiency]) -> float:
        """Calculate extraction confidence score"""
        score = 0.0
        checks = 0
        
        # Check metadata completeness
        if metadata.application_number:
            score += 1
        checks += 1
        
        if metadata.company_name:
            score += 1
        checks += 1
        
        if metadata.drug_name:
            score += 1
        checks += 1
        
        if metadata.submission_date:
            score += 1
        checks += 1
        
        # Check deficiencies
        if len(deficiencies) > 0:
            score += 1
        checks += 1
        
        return (score / checks) * 100 if checks > 0 else 0
