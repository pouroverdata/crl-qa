# CRL-QA Project Context

## Project Structure
- `app/`: Streamlit dashboard code
- `data/`: CRL PDFs and extracted JSON (DVC-tracked)
- `tools/`: Batch processing scripts
- `docs/`: Requirements and architecture decisions

## Key Files
- `app/crl_parser.py`: Main parsing logic
- `app/dashboard.py`: Streamlit QA interface
- `requirements.txt`: Python dependencies

## Development Workflow
1. Parse PDFs → JSON with CRLParser
2. Review/correct in dashboard
3. Track changes with DVC
4. Evaluate extraction accuracy
