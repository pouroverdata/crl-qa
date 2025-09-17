# CRL-QA Workbench

Reproducible pipeline to parse, curate, and evaluate FDA Complete Response Letters.

## Setup
\`\`\`bash
source .venv/bin/activate
make install
make test
\`\`\`

## Usage
\`\`\`bash
make dashboard  # Launch Streamlit app
make parse      # Batch parse PDFs
\`\`\`

## Project Structure
- `app/`: Dashboard and parsing logic
- `data/`: CRL documents (DVC-tracked)
- `docs/`: Requirements and decisions
- `tools/`: Utility scripts
