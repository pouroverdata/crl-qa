# app/dashboard.py

"""
CRL QA Dashboard
Interactive interface for reviewing and correcting CRL extractions
"""

import streamlit as st
import json
from pathlib import Path
import pandas as pd
from datetime import datetime
import sys
sys.path.append(str(Path(__file__).parent.parent))

from app.crl_parser import CRLParser
import subprocess

# Page config
st.set_page_config(
    page_title="CRL-QA Workbench",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'current_file' not in st.session_state:
    st.session_state.current_file = None
if 'extraction_results' not in st.session_state:
    st.session_state.extraction_results = None
if 'edited_data' not in st.session_state:
    st.session_state.edited_data = None
if 'parser' not in st.session_state:
    st.session_state.parser = CRLParser()


def main():
    st.title("🔬 CRL-QA Workbench")
    st.markdown("*Review and correct FDA Complete Response Letter extractions*")
    
    # Sidebar navigation
    with st.sidebar:
        st.header("Navigation")
        page = st.radio(
            "Select Page",
            ["📤 Upload & Parse", "✏️ Review & Edit", "📊 Analytics", "🔍 Compare Methods"]
        )
    
    # Route to pages
    if page == "📤 Upload & Parse":
        upload_parse_page()
    elif page == "✏️ Review & Edit":
        review_edit_page()
    elif page == "📊 Analytics":
        analytics_page()
    else:
        compare_methods_page()


def upload_parse_page():
    """Upload and parse CRL PDFs"""
    st.header("Upload & Parse CRL")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        uploaded_file = st.file_uploader(
            "Choose a CRL PDF",
            type=['pdf'],
            help="Upload an FDA Complete Response Letter PDF"
        )
        
        if uploaded_file is not None:
            # Save uploaded file temporarily
            temp_path = Path("data/temp") / uploaded_file.name
            temp_path.parent.mkdir(exist_ok=True)
            
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            st.success(f"✅ Uploaded: {uploaded_file.name}")
            st.session_state.current_file = temp_path
            
            # Parse button
            if st.button("🚀 Parse Document", type="primary"):
                with st.spinner("Parsing CRL... (Target: <30s)"):
                    start_time = datetime.now()
                    
                    try:
                        result = st.session_state.parser.parse_pdf(str(temp_path))
                        st.session_state.extraction_results = result
                        
                        elapsed = (datetime.now() - start_time).total_seconds()
                        st.success(f"✅ Parsed in {elapsed:.1f} seconds")
                        
                        # Show quick summary
                        st.subheader("Extraction Summary")
                        metadata = result['metadata']
                        
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Application",
                                     f"{metadata.get('application_type', 'Unknown')} {metadata.get('application_number', 'N/A')}")
                        with col2:
                            st.metric("Company", metadata.get('company_name', 'Not found'))
                        with col3:
                            st.metric("Deficiencies", result['statistics']['total_deficiencies'])
                        
                        st.info("Go to 'Review & Edit' to correct any extraction errors")
                        
                    except Exception as e:
                        st.error(f"❌ Parsing failed: {str(e)}")
    
    with col2:
        st.subheader("Recent Files")
        
        # List recent PDFs
        pdf_dir = Path("data/pdf")
        if pdf_dir.exists():
            pdf_files = list(pdf_dir.glob("*.pdf"))[-5:]  # Last 5 files
            
            for pdf_file in reversed(pdf_files):
                if st.button(f"📄 {pdf_file.name}", key=pdf_file.name):
                    st.session_state.current_file = pdf_file
                    st.rerun()


def review_edit_page():
    """Review and edit extracted data"""
    st.header("Review & Edit Extraction")
    
    if st.session_state.extraction_results is None:
        st.warning("⚠️ No parsed document. Please upload and parse a CRL first.")
        return
    
    # Tabs for different sections
    tab1, tab2, tab3, tab4 = st.tabs(["📝 Metadata", "⚠️ Deficiencies", "📄 Raw JSON", "✅ Approval"])
    
    with tab1:
        edit_metadata()
    
    with tab2:
        edit_deficiencies()
    
    with tab3:
        show_raw_json()
    
    with tab4:
        approval_section()


def edit_metadata():
    """Edit metadata section"""
    st.subheader("Document Metadata")
    
    if 'edited_data' not in st.session_state:
        st.session_state.edited_data = st.session_state.extraction_results.copy()
    
    metadata = st.session_state.edited_data['metadata']
    
    # Create form for editing
    with st.form("metadata_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Application Information**")
            app_type = st.selectbox(
                "Application Type",
                ["BLA", "NDA", "ANDA"],
                index=["BLA", "NDA", "ANDA"].index(metadata.get('application_type', 'BLA'))
                if metadata.get('application_type') in ["BLA", "NDA", "ANDA"] else 0
            )
            app_number = st.text_input("Application Number", value=metadata.get('application_number', ''))
            stn_number = st.text_input("STN Number", value=metadata.get('stn_number', ''))
            
            st.markdown("**Drug Information**")
            drug_name = st.text_input("Drug Name", value=metadata.get('drug_name', ''))
            proprietary_name = st.text_input("Proprietary Name", value=metadata.get('proprietary_name', ''))
            nonproprietary_name = st.text_input("Nonproprietary Name", value=metadata.get('nonproprietary_name', ''))
        
        with col2:
            st.markdown("**Company Information**")
            company = st.text_input("Company Name", value=metadata.get('company_name', ''))
            contact = st.text_input("Contact Person", value=metadata.get('contact_person', ''))
            
            st.markdown("**Dates**")
            submission_date = st.text_input("Submission Date", value=metadata.get('submission_date', ''))
            crl_date = st.text_input("CRL Issue Date", value=metadata.get('crl_issue_date', ''))
            
            st.markdown("**Administrative**")
            division = st.text_input("FDA Division", value=metadata.get('division', ''))
        
        # Confidence score
        confidence = st.session_state.extraction_results['statistics']['extraction_confidence']
        st.metric("Extraction Confidence", f"{confidence:.1f}%")
        
        # Submit button
        if st.form_submit_button("💾 Save Metadata Changes"):
            # Update the edited data
            st.session_state.edited_data['metadata'].update({
                'application_type': app_type,
                'application_number': app_number,
                'stn_number': stn_number,
                'drug_name': drug_name,
                'proprietary_name': proprietary_name,
                'nonproprietary_name': nonproprietary_name,
                'company_name': company,
                'contact_person': contact,
                'submission_date': submission_date,
                'crl_issue_date': crl_date,
                'division': division
            })
            st.success("✅ Metadata updated")


def edit_deficiencies():
    """Edit deficiencies section"""
    st.subheader("Deficiencies")
    
    deficiencies = st.session_state.edited_data.get('deficiencies', [])
    
    if not deficiencies:
        st.warning("No deficiencies found")
        return
    
    # Display deficiencies in expandable sections
    for i, deficiency in enumerate(deficiencies):
        with st.expander(f"Deficiency {i+1}: {deficiency.get('title', 'Untitled')[:50]}..."):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                # Edit fields
                new_title = st.text_input(
                    "Title",
                    value=deficiency.get('title', ''),
                    key=f"title_{i}"
                )
                new_category = st.selectbox(
                    "Category",
                    ["clinical", "cmc", "facility", "labeling", "nonclinical", "other"],
                    index=["clinical", "cmc", "facility", "labeling", "nonclinical", "other"].index(
                        deficiency.get('category', 'other')
                    ),
                    key=f"category_{i}"
                )
                new_severity = st.selectbox(
                    "Severity",
                    ["critical", "major", "minor"],
                    index=["critical", "major", "minor"].index(deficiency.get('severity', 'major')),
                    key=f"severity_{i}"
                )
                new_description = st.text_area(
                    "Description",
                    value=deficiency.get('description', ''),
                    height=150,
                    key=f"description_{i}"
                )
                
                # Update button
                if st.button(f"Update Deficiency {i+1}", key=f"update_{i}"):
                    deficiencies[i].update({
                        'title': new_title,
                        'category': new_category,
                        'severity': new_severity,
                        'description': new_description
                    })
                    st.success(f"✅ Deficiency {i+1} updated")
                    st.rerun()
            
            with col2:
                st.metric("Page", deficiency.get('page_number', 'Unknown'))
                
                # Delete button
                if st.button(f"🗑️ Delete", key=f"delete_{i}"):
                    deficiencies.pop(i)
                    st.success(f"Deleted deficiency {i+1}")
                    st.rerun()
    
    # Add new deficiency
    with st.expander("➕ Add New Deficiency"):
        with st.form("add_deficiency"):
            new_title = st.text_input("Title")
            new_category = st.selectbox("Category",
                                       ["clinical", "cmc", "facility", "labeling", "nonclinical", "other"])
            new_severity = st.selectbox("Severity", ["critical", "major", "minor"])
            new_description = st.text_area("Description")
            new_page = st.number_input("Page Number", min_value=1, value=1)
            
            if st.form_submit_button("Add Deficiency"):
                new_deficiency = {
                    'title': new_title,
                    'category': new_category,
                    'severity': new_severity,
                    'description': new_description,
                    'page_number': new_page,
                    'requires_action': True,
                    'is_complete': True
                }
                deficiencies.append(new_deficiency)
                st.success("✅ New deficiency added")
                st.rerun()


def show_raw_json():
    """Show and allow editing of raw JSON"""
    st.subheader("Raw JSON Data")
    
    # Convert to JSON string
    json_str = json.dumps(st.session_state.edited_data, indent=2)
    
    # Text area for editing
    edited_json = st.text_area(
        "Edit JSON directly (be careful with formatting!)",
        value=json_str,
        height=500
    )
    
    if st.button("🔄 Update from JSON"):
        try:
            st.session_state.edited_data = json.loads(edited_json)
            st.success("✅ JSON updated successfully")
        except json.JSONDecodeError as e:
            st.error(f"❌ Invalid JSON: {str(e)}")


def approval_section():
    """Final approval and save"""
    st.subheader("Review & Approval")
    
    # Summary of changes
    original = st.session_state.extraction_results
    edited = st.session_state.edited_data
    
    # Count changes
    changes = 0
    if original['metadata'] != edited['metadata']:
        changes += sum(1 for k in original['metadata']
                      if original['metadata'].get(k) != edited['metadata'].get(k))
    
    if len(original['deficiencies']) != len(edited['deficiencies']):
        changes += abs(len(original['deficiencies']) - len(edited['deficiencies']))
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Changes", changes)
    with col2:
        st.metric("Deficiencies", len(edited['deficiencies']))
    with col3:
        confidence = st.slider("Review Confidence", 0, 100, 85)
    
    # Reviewer information
    reviewer_name = st.text_input("Reviewer Name")
    review_notes = st.text_area("Review Notes (optional)")
    
    # Save options
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("💾 Save to JSON", type="primary"):
            if not reviewer_name:
                st.error("Please enter reviewer name")
            else:
                # Add review metadata
                edited['review_metadata'] = {
                    'reviewer': reviewer_name,
                    'review_date': datetime.now().isoformat(),
                    'review_confidence': confidence,
                    'notes': review_notes,
                    'changes_made': changes
                }
                
                # Save to file
                output_dir = Path("data/json_manual")
                output_dir.mkdir(exist_ok=True)
                
                filename = st.session_state.current_file.stem if st.session_state.current_file else "manual_review"
                output_file = output_dir / f"{filename}_reviewed.json"
                
                with open(output_file, 'w') as f:
                    json.dump(edited, f, indent=2)
                
                st.success(f"✅ Saved to {output_file}")
                
                # Track with DVC
                if st.checkbox("Track with DVC"):
                    try:
                        subprocess.run(["dvc", "add", str(output_file)], check=True)
                        st.success("✅ Added to DVC tracking")
                    except:
                        st.warning("DVC tracking failed - save manually")
    
    with col2:
        if st.button("📤 Export to CSV"):
            # Create CSV from data
            df_metadata = pd.DataFrame([edited['metadata']])
            df_deficiencies = pd.DataFrame(edited['deficiencies'])
            
            # Save CSVs
            csv_dir = Path("data/export")
            csv_dir.mkdir(exist_ok=True)
            
            df_metadata.to_csv(csv_dir / "metadata.csv", index=False)
            df_deficiencies.to_csv(csv_dir / "deficiencies.csv", index=False)
            
            st.success("✅ Exported to CSV files")


def analytics_page():
    """Show analytics and statistics"""
    st.header("Analytics")
    
    # Load all reviewed JSONs
    json_dir = Path("data/json_manual")
    if not json_dir.exists() or not list(json_dir.glob("*.json")):
        st.warning("No reviewed CRLs found. Complete some reviews first.")
        return
    
    # Aggregate statistics
    all_data = []
    for json_file in json_dir.glob("*.json"):
        with open(json_file) as f:
            data = json.load(f)
            all_data.append(data)
    
    st.metric("Total CRLs Reviewed", len(all_data))
    
    # Deficiency statistics
    all_deficiencies = []
    for data in all_data:
        all_deficiencies.extend(data.get('deficiencies', []))
    
    if all_deficiencies:
        df_def = pd.DataFrame(all_deficiencies)
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Category distribution
            st.subheader("Deficiencies by Category")
            category_counts = df_def['category'].value_counts()
            st.bar_chart(category_counts)
        
        with col2:
            # Severity distribution
            st.subheader("Deficiencies by Severity")
            severity_counts = df_def['severity'].value_counts()
            st.bar_chart(severity_counts)
        
        # Company statistics
        st.subheader("Top Companies with CRLs")
        companies = [d['metadata'].get('company_name') for d in all_data if d['metadata'].get('company_name')]
        if companies:
            company_df = pd.DataFrame({'Company': companies})
            company_counts = company_df['Company'].value_counts().head(10)
            st.bar_chart(company_counts)


def compare_methods_page():
    """Compare different extraction methods"""
    st.header("Compare Extraction Methods")
    st.info("This feature will compare regex parser, local LLM, and cloud LLM extraction methods")
    
    # Placeholder for future implementation
    st.write("Coming in Sprint 4...")


if __name__ == "__main__":
    main()
