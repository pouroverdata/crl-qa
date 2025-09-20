#!/bin/bash
source .venv/bin/activate
streamlit run app/dashboard.py --server.port 8501 --server.address localhost
