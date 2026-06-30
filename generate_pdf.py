import os
import sys
import argparse

def generate_pdf(name, email, filename):
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
    except ImportError:
        print("[!] Error: ReportLab is not installed. Please run 'pip install reportlab' first.")
        sys.exit(1)

    print(f"[*] Generating PDF '{filename}' for {name} ({email})...")

    # Set up document with 0.5 inch margins to maximize space for a single page
    margin = 36 # 0.5 inch in points
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin
    )

    styles = getSampleStyleSheet()
    
    # Custom styles to fit on a single page
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=18,
        textColor=colors.HexColor('#0F172A'),
        alignment=1, # Center
        spaceAfter=4
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=12,
        textColor=colors.HexColor('#475569'),
        alignment=1,
        spaceAfter=10
    )
    
    h1_style = ParagraphStyle(
        'Heading1_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=12,
        textColor=colors.HexColor('#1E3A8A'),
        spaceBefore=6,
        spaceAfter=2,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'Body_Custom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor('#334155'),
        spaceAfter=3
    )
    
    bullet_style = ParagraphStyle(
        'Bullet_Custom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor('#334155'),
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2
    )

    story = []

    # Title & Header
    story.append(Paragraph("<b>MULTI-SOURCE CANDIDATE DATA TRANSFORMER</b>", title_style))
    story.append(Paragraph(f"Technical Design Document &nbsp;|&nbsp; Prepared by: <b>{name}</b> ({email})", subtitle_style))
    
    # Horizontal line
    line_table = Table([[""]], colWidths=[540])
    line_table.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E1')),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(line_table)
    story.append(Spacer(1, 4))

    # Section 1: Ingestion & Normalization Pipeline
    story.append(Paragraph("1. Ingestion & Normalization Pipeline", h1_style))
    story.append(Paragraph(
        "The architecture processes diverse incoming data formats via an organized pipeline: "
        "<b>Ingest & Detect</b> (identifies source type by file properties) &rarr; "
        "<b>Extract Fields</b> (extracts raw records via dedicated CSV, JSON, TXT, or PDF regex-parsers) &rarr; "
        "<b>Field Normalization</b> (converts inputs to structured schemas) &rarr; "
        "<b>Entity Deduplication</b> &rarr; "
        "<b>Conflict Resolution</b> &rarr; "
        "<b>Runtime Custom Projection</b> (shapes final formats) &rarr; "
        "<b>Schema Validation</b>.", body_style))
    
    # Section 2: Canonical Output Schema & Normalized Formats
    story.append(Paragraph("2. Canonical Output Schema & Normalized Formats", h1_style))
    story.append(Paragraph(
        "A robust canonical profile is maintained with structured fields normalized as follows:", body_style))
    story.append(Paragraph("&bull; <b>Phones:</b> Standardized to E.164 formatting using regex (e.g., matching local and international prefix notations).", bullet_style))
    story.append(Paragraph("&bull; <b>Dates:</b> Converted to YYYY-MM (e.g. 'June 2021', '06/2021' &rarr; '2021-06'), mapping 'Present' to null for end-dates.", bullet_style))
    story.append(Paragraph("&bull; <b>Countries:</b> Mapped to two-letter ISO-3166-1 alpha-2 codes (e.g., 'United States', 'USA' &rarr; 'US') via lookups.", bullet_style))
    story.append(Paragraph("&bull; <b>Skills:</b> Lowercase forms mapped to canonical capitalization (e.g., 'js' &rarr; 'JavaScript', 'aws' &rarr; 'AWS').", bullet_style))
    story.append(Paragraph("&bull; <b>Provenance:</b> List of modifications tracking the original file source and resolution method per canonical field.", bullet_style))

    # Section 3: Merge & Conflict-Resolution Policy
    story.append(Paragraph("3. Merge & Conflict-Resolution Policy", h1_style))
    story.append(Paragraph(
        "<b>Deduplication:</b> Candidates are matched across sources if they share a normalized email, phone, or name. "
        "Records are compiled using a single-pass grouping routine. <br/>"
        "<b>Weighted Conflict Resolution:</b> For single-value conflicts (e.g., different headlines or current companies), "
        "values from sources with higher assigned weights are selected. Weight hierarchy: <b>ATS JSON (0.9)</b> &gt; "
        "<b>Recruiter CSV (0.7)</b> &gt; <b>Resume (0.5)</b> &gt; <b>Recruiter Notes (0.3)</b>. "
        "Multi-value arrays (emails, phones) undergo list union. Skills and experience histories are merged, "
        "assigning confidence based on max source weight and recording clear provenance trackers.", body_style))

    # Section 4: Runtime Custom-Output Projection
    story.append(Paragraph("4. Runtime Custom-Output Projection & Validation", h1_style))
    story.append(Paragraph(
        "To allow flexible downstream schema changes without code modifications, a projection layer processes a runtime config: "
        "<b>Subsetting & Renaming:</b> Extracts values using path expressions (e.g., <code>emails[0]</code> or <code>skills[].name</code>). "
        "<b>Normalizations:</b> Converts outputs dynamically (e.g. re-formatting phone fields). "
        "<b>Missing Fields:</b> Handles missing data via <code>null</code> padding, property <code>omit</code>, or raising an <code>error</code>. "
        "Required properties are verified to enforce strict schema-level correctness before final JSON generation.", body_style))

    # Section 5: Edge Cases & Descoping Under Time Pressure
    story.append(Paragraph("5. Edge Cases & Descoping Under Time Pressure", h1_style))
    story.append(Paragraph("We address 5 critical edge cases to ensure absolute production readiness:", body_style))
    story.append(Paragraph("&bull; <b>Missing Contact Identifiers:</b> If emails and phones are missing, name matching is used. Names are stripped of punctuation and compared case-insensitively.", bullet_style))
    story.append(Paragraph("&bull; <b>Transitive Matches:</b> If Record A matches B (by email) and Record B matches C (by phone), the grouping routine merges all three into a single profile.", bullet_style))
    story.append(Paragraph("&bull; <b>Company Alias Matching:</b> Identifies and merges overlapping histories where company names slightly differ (e.g. 'Microsoft' vs 'Microsoft Corp') by cleaning corporate designators.", bullet_style))
    story.append(Paragraph("&bull; <b>Malformed / Garbage Inputs:</b> Missing or bad fields do not crash the pipeline. They degrade gracefully to null and are noted in the provenance logs.", bullet_style))
    story.append(Paragraph("&bull; <b>Scale and High Volume:</b> Large batches are structured via memory-efficient list generators. Constant-time index hash lookups prevent O(N^2) comparison bottleneck.", bullet_style))
    story.append(Paragraph("<b>Deliberate Descoping (Time Constraints):</b> Automated machine-learning name matching (e.g., Jaro-Winkler) was replaced with strict equivalence checks; complex NLP text extraction from unstructured notes was simplified to robust regex lookup tables.", bullet_style))

    # Horizontal line
    story.append(Spacer(1, 4))
    story.append(line_table)
    
    # Footer metadata
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=6.5,
        leading=8,
        textColor=colors.HexColor('#94A3B8'),
        alignment=1,
        spaceBefore=4
    )
    story.append(Paragraph("Confidential Assignment Submission &bull; Multi-Source Candidate Data Transformer &bull; Copyright (c) 2026", footer_style))

    # Build PDF
    doc.build(story)
    print(f"[+] Successfully generated PDF: {filename}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the technical design PDF document.")
    parser.add_argument("--name", type=str, default="Bhargavi", help="Candidate full name")
    parser.add_argument("--email", type=str, default="talatambhargavi@gmail.com", help="Candidate email address")
    parser.add_argument("--filename", type=str, help="Output PDF filename")
    
    args = parser.parse_args()
    
    # Construct filename if not provided
    name_clean = args.name.replace(" ", "")
    email_clean = args.email.replace(" ", "")
    filename = args.filename or f"{name_clean}_{email_clean}_Eightfold.pdf"
    
    generate_pdf(args.name, args.email, filename)
