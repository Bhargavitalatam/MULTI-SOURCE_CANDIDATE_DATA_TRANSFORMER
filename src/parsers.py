import os
import csv
import json
import re
import datetime
from src.normalizers import COUNTRY_MAP, normalize_country

try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

# Known skills list for scanning text
KNOWN_SKILLS = [
    "python", "javascript", "js", "react", "reactjs", "aws", "amazon web services",
    "product management", "pm", "scrum", "agile", "sql", "mysql", "postgresql",
    "docker", "go", "golang", "jira", "tableau", "csm"
]

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts text content from a PDF file using pypdf.
    """
    if not HAS_PYPDF:
        print(f"Warning: pypdf not installed. Cannot parse PDF file {pdf_path}.")
        return ""
    try:
        reader = pypdf.PdfReader(pdf_path)
        text_content = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_content.append(text)
        return "\n".join(text_content)
    except Exception as e:
        print(f"Error parsing PDF {pdf_path}: {e}")
        return ""

def extract_phones_from_text(text: str) -> list:
    """
    Extracts phone numbers from unstructured text.
    Removes URLs before searching to avoid extracting digit sequences from links.
    """
    # Clean standard HTTP/HTTPS links and LinkedIn/GitHub handle URLs
    cleaned = re.sub(r"https?://\S+|www\.\S+|linkedin\.com/\S+|github\.com/\S+", "", text)
    return re.findall(r"\+?\b\d{1,4}[-.\s]?\(?\d{1,3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", cleaned)

def parse_csv_export(file_path: str) -> list:
    """
    Parses recruiter CSV export.
    Columns: name, email, phone, current_company, title
    """
    results = []
    if not os.path.exists(file_path):
        return results

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                raw_record = {
                    "full_name": row.get("name", "").strip(),
                    "emails": [row.get("email", "").strip()] if row.get("email") else [],
                    "phones": [row.get("phone", "").strip()] if row.get("phone") else [],
                    "current_company": row.get("current_company", "").strip(),
                    "headline": row.get("title", "").strip(),
                    "experience": []
                }
                # Create a simple experience item from current job
                if raw_record["current_company"] or raw_record["headline"]:
                    raw_record["experience"].append({
                        "company": raw_record["current_company"],
                        "title": raw_record["headline"],
                        "start": "",
                        "end": "Present",
                        "summary": "Current position"
                    })
                
                results.append({
                    "source_file": os.path.basename(file_path),
                    "source_type": "recruiter_csv",
                    "record_index": idx,
                    "raw_data": raw_record
                })
    except Exception as e:
        print(f"Error reading CSV {file_path}: {e}")
    return results

def parse_ats_json(file_path: str) -> list:
    """
    Parses ATS JSON export.
    Keys: first_name, last_name, email_address, phone_number, employer, job_title, skills_list, city, state, country_name
    """
    results = []
    if not os.path.exists(file_path):
        return results

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, list):
                data = [data]
            
            for idx, item in enumerate(data):
                first = item.get("first_name", "").strip()
                last = item.get("last_name", "").strip()
                full_name = f"{first} {last}".strip()
                
                raw_record = {
                    "full_name": full_name,
                    "emails": [item.get("email_address", "").strip()] if item.get("email_address") else [],
                    "phones": [item.get("phone_number", "").strip()] if item.get("phone_number") else [],
                    "current_company": item.get("employer", "").strip(),
                    "headline": item.get("job_title", "").strip(),
                    "location": {
                        "city": item.get("city", "").strip(),
                        "region": item.get("state", "").strip(),
                        "country": item.get("country_name", "").strip()
                    },
                    "skills": [s.strip() for s in item.get("skills_list", []) if s],
                    "experience": []
                }
                
                # Add current job as experience
                if raw_record["current_company"] or raw_record["headline"]:
                    raw_record["experience"].append({
                        "company": raw_record["current_company"],
                        "title": raw_record["headline"],
                        "start": "",
                        "end": "Present",
                        "summary": "Current position"
                    })
                
                results.append({
                    "source_file": os.path.basename(file_path),
                    "source_type": "ats_json",
                    "record_index": idx,
                    "raw_data": raw_record
                })
    except Exception as e:
        print(f"Error reading ATS JSON {file_path}: {e}")
    return results

def parse_recruiter_notes(file_path: str) -> list:
    """
    Parses Recruiter Notes text.
    Extracts fields like email, phone, location, links, experience, and skills from free text.
    """
    results = []
    if not os.path.exists(file_path):
        return results

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        # Split into candidates
        chunks = re.split(r"Candidate\s+\d+:", content)
        # First chunk might be a header, skip if it doesn't contain candidate details
        for idx, chunk in enumerate(chunks):
            if idx == 0 and "candidate" not in chunk.lower():
                continue
            if not chunk.strip():
                continue
                
            lines = chunk.strip().split("\n")
            # Extract name: usually the first line
            full_name = lines[0].strip()
            
            # Extract emails
            emails = re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", chunk)
            
            # Extract phones
            phones = extract_phones_from_text(chunk)
            
            # Extract location: "lives in [City], [Region]" or "Based in [City], [Region]"
            location = {"city": "", "region": "", "country": ""}
            loc_match = re.search(r"(?:lives in|based in)\s+([^.\n]+)", chunk, re.IGNORECASE)
            if loc_match:
                parts = [p.strip() for p in loc_match.group(1).split(",")]
                if len(parts) >= 1:
                    location["city"] = parts[0]
                if len(parts) >= 2:
                    location["region"] = parts[1]
                if len(parts) >= 3:
                    location["country"] = parts[2]
                elif len(parts) == 2:
                    # check if the second part is a country or region
                    if parts[1].lower() in ["us", "usa", "united states", "india", "uk", "canada"]:
                        location["country"] = parts[1]
                        location["region"] = ""
            
            # Extract LinkedIn
            linkedin = ""
            li_match = re.search(r"linkedin\.com/in/[\w\-]+", chunk, re.IGNORECASE)
            if li_match:
                linkedin = "https://" + li_match.group(0)
                
            # Years experience
            years_exp = None
            exp_match = re.search(r"(\d+)\s*(?:years? of experience|yrs? of exp)", chunk, re.IGNORECASE)
            if exp_match:
                years_exp = int(exp_match.group(1))
                
            # Scan for known skills
            skills = []
            for skill in KNOWN_SKILLS:
                if re.search(r"\b" + re.escape(skill) + r"\b", chunk, re.IGNORECASE):
                    skills.append(skill)
                    
            # Extract experience records: "at [Company] from [Start] to [End]"
            experience = []
            job_matches = re.finditer(r"(?:at|with)\s+([\w\s]+)\s+from\s+([\w\s',]+)\s+to\s+([\w\s',]+)", chunk, re.IGNORECASE)
            for m in job_matches:
                company = m.group(1).strip()
                # filter out non-company words
                if len(company.split()) > 3:
                    continue
                experience.append({
                    "company": company,
                    "title": "",
                    "start": m.group(2).strip(),
                    "end": m.group(3).strip(),
                    "summary": "Extracted from notes"
                })
                
            # Extract education: "Graduated from [University] with a [Degree] in [Field] in [Year]"
            education = []
            edu_matches = re.finditer(r"graduated from\s+([\w\s]+)\s+with a\s+([\w\s]+)\s+in\s+([\w\s]+)\s+in\s+(\d{4})", chunk, re.IGNORECASE)
            for m in edu_matches:
                education.append({
                    "institution": m.group(1).strip(),
                    "degree": m.group(2).strip(),
                    "field": m.group(3).strip(),
                    "end_year": int(m.group(4))
                })
                
            raw_record = {
                "full_name": full_name,
                "emails": emails,
                "phones": phones,
                "location": location,
                "links": {"linkedin": linkedin, "github": "", "portfolio": "", "other": []},
                "years_experience": years_exp,
                "skills": skills,
                "experience": experience,
                "education": education
            }
            
            results.append({
                "source_file": os.path.basename(file_path),
                "source_type": "recruiter_notes",
                "record_index": idx,
                "raw_data": raw_record
            })
    except Exception as e:
        print(f"Error reading Recruiter Notes {file_path}: {e}")
    return results

def parse_resume(file_path: str) -> list:
    """
    Parses resume text files or PDF files.
    """
    results = []
    if not os.path.exists(file_path):
        return results
        
    content = ""
    if file_path.lower().endswith(".pdf"):
        content = extract_text_from_pdf(file_path)
    else:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            print(f"Error reading resume text {file_path}: {e}")
            return results

    if not content.strip():
        return results
        
    # Split by separator if multiple resumes are in one file (our resume.txt uses '---')
    chunks = content.split("---")
    for idx, chunk in enumerate(chunks):
        if not chunk.strip():
            continue
            
        lines = [line.strip() for line in chunk.strip().split("\n") if line.strip()]
        if not lines:
            continue
            
        # First line is usually name
        full_name = lines[0].strip()
        # Verify it doesn't look like a header
        if full_name.upper() in ["SUMMARY", "EXPERIENCE", "EDUCATION", "SKILLS"]:
            full_name = "Unknown Candidate"
            
        emails = re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", chunk)
        phones = extract_phones_from_text(chunk)
        
        # Parse github and linkedin links
        links = {"linkedin": "", "github": "", "portfolio": "", "other": []}
        github_match = re.search(r"github\.com/[\w\-]+", chunk, re.IGNORECASE)
        if github_match:
            links["github"] = "https://" + github_match.group(0)
        linkedin_match = re.search(r"linkedin\.com/in/[\w\-]+", chunk, re.IGNORECASE)
        if linkedin_match:
            links["linkedin"] = "https://" + linkedin_match.group(0)
            
        # Parse skills
        skills = []
        # Find skills section if it exists
        skills_section = ""
        skills_match = re.search(r"SKILLS\s*\n(.*?)(?:\n\n|\n[A-Z]{3,}|$)", chunk, re.IGNORECASE | re.DOTALL)
        if skills_match:
            skills_section = skills_match.group(1)
            # Split by newline first, then by comma
            # Each line may start with a sub-header label like "Languages:", "Web Technologies:", etc.
            for line in skills_section.split("\n"):
                line = line.strip()
                if not line:
                    continue
                # Strip any leading section-label prefix: e.g. "Languages:", "Tools & Platforms:"
                # A label is one or more words (possibly with &, spaces) followed by a colon
                line = re.sub(r"^[\w\s&,/\-]+:\s*", "", line, count=1)
                for part in line.split(","):
                    part_clean = part.strip().strip(":")
                    if part_clean:
                        skills.append(part_clean)
        else:
            # Fallback to scanning text for known skills
            for skill in KNOWN_SKILLS:
                if re.search(r"\b" + re.escape(skill) + r"\b", chunk, re.IGNORECASE):
                    skills.append(skill)
                    
        # --- Helper: extract a named section's text from the chunk ---
        def extract_section(text: str, section_name: str) -> str:
            """Return the body text of `section_name` up to the next ALL-CAPS section header."""
            pattern = re.compile(
                r"(?:^|\n)" + re.escape(section_name) + r"\s*:?\s*\n(.*?)(?=\n[A-Z][A-Z ]{2,}\s*:?\s*\n|\Z)",
                re.IGNORECASE | re.DOTALL
            )
            m = pattern.search(text)
            return m.group(1) if m else ""

        exp_section  = extract_section(chunk, "EXPERIENCE")
        edu_section  = extract_section(chunk, "EDUCATION")

        # Parse experience list — only from the EXPERIENCE section
        # Pattern: Company - Job Title (Start to End)
        experience = []
        if exp_section:
            for m in re.finditer(
                r"([^\n\-]+?)\s*-\s*([^\n(]+?)\s*\(([^\n)]+?)\s+to\s+([^\n)]+?)\)",
                exp_section
            ):
                company = m.group(1).strip()
                title   = m.group(2).strip()
                if company.upper() in {"SUMMARY", "EXPERIENCE", "EDUCATION", "SKILLS"}:
                    continue
                experience.append({
                    "company": company,
                    "title":   title,
                    "start":   m.group(3).strip(),
                    "end":     m.group(4).strip(),
                    "summary": "Extracted from resume experience section"
                })

        # Parse education list — only from the EDUCATION section
        # Patterns supported:
        #   Institution - Degree in Field (StartYear to EndYear)
        #   Institution - Degree in Field (EndYear)
        #   Institution - Degree (StartYear to EndYear)   ← e.g. "University of Washington - MBA (2014 to 2016)"
        education = []
        if edu_section:
            for m in re.finditer(
                r"([^\n\-]+?)\s*-\s*([^\n(]+?)\s*\((?:(\d{4})\s+to\s+)?(\d{4})\)",
                edu_section
            ):
                raw_degree = m.group(2).strip()
                # Split "BS in Computer Science" into degree + field
                in_split = re.match(r"^(.+?)\s+in\s+(.+)$", raw_degree, re.IGNORECASE)
                if in_split:
                    degree = in_split.group(1).strip()
                    field  = in_split.group(2).strip()
                else:
                    degree = raw_degree
                    field  = ""
                education.append({
                    "institution": m.group(1).strip(),
                    "degree":      degree,
                    "field":       field,
                    "end_year":    int(m.group(4))
                })
            
        # Extract location/country from the first few lines of the resume
        location = {"city": "", "region": "", "country": ""}
        for line in lines[:5]:
            if "@" in line or "SUMMARY" in line.upper() or "EXPERIENCE" in line.upper():
                continue
            for c_name in COUNTRY_MAP.keys():
                if re.search(r"\b" + re.escape(c_name) + r"\b", line, re.IGNORECASE):
                    location["country"] = c_name
                    # Try to extract city and region from the same line (split by comma/pipe)
                    parts = [p.strip() for p in re.split(r",|\|", line)]
                    for part in parts:
                        if c_name in part.lower():
                            continue
                        if re.search(r"\d", part) or "@" in part:
                            continue
                        if not location["city"]:
                            location["city"] = part
                        elif not location["region"]:
                            location["region"] = part
                    break
            if location["country"]:
                break
                
        raw_record = {
            "full_name": full_name,
            "emails": emails,
            "phones": phones,
            "location": location,
            "links": links,
            "skills": skills,
            "experience": experience,
            "education": education
        }
        
        results.append({
            "source_file": os.path.basename(file_path),
            "source_type": "resume",
            "record_index": idx,
            "raw_data": raw_record
        })
        
    return results

def parse_source_file(file_path: str) -> list:
    """
    Convenience router to parse a file based on its extension and name.
    """
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return []
        
    filename = os.path.basename(file_path).lower()
    
    if filename.endswith(".csv"):
        return parse_csv_export(file_path)
    elif filename.endswith(".json"):
        return parse_ats_json(file_path)
    elif "notes" in filename and filename.endswith(".txt"):
        return parse_recruiter_notes(file_path)
    elif "resume" in filename or filename.endswith(".pdf") or filename.endswith(".txt"):
        return parse_resume(file_path)
    else:
        # Fallback to general resume txt parser
        return parse_resume(file_path)
