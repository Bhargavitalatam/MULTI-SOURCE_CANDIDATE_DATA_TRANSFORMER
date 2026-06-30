import os
import datetime
from src.normalizers import normalize_phone, normalize_date, normalize_country, canonicalize_skill

# Source weights
SOURCE_WEIGHTS = {
    "ats_json": 0.9,
    "recruiter_csv": 0.7,
    "resume": 0.5,
    "recruiter_notes": 0.3
}

def clean_company_name(name: str) -> str:
    """
    Cleans company name for comparison (e.g. 'Microsoft Corp' -> 'microsoft').
    """
    if not name:
        return ""
    cleaned = name.lower()
    cleaned = cleaned.replace("corp.", "").replace("corp", "")
    cleaned = cleaned.replace("inc.", "").replace("inc", "")
    cleaned = cleaned.replace("ltd.", "").replace("ltd", "")
    cleaned = cleaned.replace("corporation", "")
    cleaned = cleaned.replace("limited", "")
    return cleaned.strip()

def merge_candidates(raw_records: list) -> list:
    """
    Groups raw records from multiple sources by candidate and merges them.
    Returns a list of canonical profiles.
    """
    # Group records by candidate
    # We use matching normalized emails, phones, or names to link records.
    groups = []
    
    for record in raw_records:
        raw_data = record["raw_data"]
        
        emails = [e.lower().strip() for e in raw_data.get("emails", []) if e]
        raw_loc = raw_data.get("location")
        raw_country = raw_loc.get("country", "") if isinstance(raw_loc, dict) else ""
        phones = [normalize_phone(p, raw_country) for p in raw_data.get("phones", []) if p]
        phones = [p for p in phones if p]
        name = raw_data.get("full_name", "").strip().lower()
        
        matched_group_idx = -1
        # Try to find a matching group
        for idx, group in enumerate(groups):
            # Check emails match
            group_emails = group["emails"]
            if any(e in group_emails for e in emails):
                matched_group_idx = idx
                break
                
            # Check phones match
            group_phones = group["phones"]
            if any(p in group_phones for p in phones):
                matched_group_idx = idx
                break
                
            # Check name match (exact lowercase name match as fallback)
            group_names = group["names"]
            if name and name in group_names:
                matched_group_idx = idx
                break
                
        if matched_group_idx != -1:
            groups[matched_group_idx]["records"].append(record)
            # Update group matching keys
            groups[matched_group_idx]["emails"].update(emails)
            groups[matched_group_idx]["phones"].update(phones)
            if name:
                groups[matched_group_idx]["names"].add(name)
        else:
            # Create a new group
            groups.append({
                "emails": set(emails),
                "phones": set(phones),
                "names": {name} if name else set(),
                "records": [record]
            })
            
    # Process each group to create a canonical profile
    canonical_profiles = []
    for idx, group in enumerate(groups):
        candidate_id = f"c_{idx + 1:03d}"
        profile = merge_group_records(candidate_id, group["records"])
        canonical_profiles.append(profile)
        
    return canonical_profiles

def merge_group_records(candidate_id: str, records: list) -> dict:
    """
    Merges multiple records belonging to the same candidate.
    """
    provenance = []
    
    # Sort records by source confidence (highest first) for conflict resolution
    records_sorted = sorted(records, key=lambda r: SOURCE_WEIGHTS.get(r["source_type"], 0.1), reverse=True)
    
    # --- 1. Merge Single-value fields (name, headline, location, years_experience) ---
    
    # Full Name: Highest confidence source wins
    full_name = ""
    for r in records_sorted:
        val = r["raw_data"].get("full_name", "").strip()
        if val:
            full_name = val
            provenance.append({
                "field": "full_name",
                "source": r["source_file"],
                "method": f"highest_confidence_source ({r['source_type']})"
            })
            break
            
    # Headline (job title): Highest confidence source wins
    headline = None
    for r in records_sorted:
        val = r["raw_data"].get("headline", "")
        if val:
            headline = val
            provenance.append({
                "field": "headline",
                "source": r["source_file"],
                "method": f"highest_confidence_source ({r['source_type']})"
            })
            break
            
    # Years of experience: Highest confidence wins
    years_exp = None
    for r in records_sorted:
        val = r["raw_data"].get("years_experience")
        if val is not None:
            years_exp = int(val)
            provenance.append({
                "field": "years_experience",
                "source": r["source_file"],
                "method": f"highest_confidence_source ({r['source_type']})"
            })
            break
            
    # Location (city, region, country): merge sub-fields
    location = {"city": None, "region": None, "country": None}
    loc_provenance_sources = {}
    for field in ["city", "region", "country"]:
        for r in records_sorted:
            raw_loc = r["raw_data"].get("location")
            if raw_loc and isinstance(raw_loc, dict):
                val = raw_loc.get(field)
                if val:
                    # Normalize country to ISO-3166
                    if field == "country":
                        val = normalize_country(val)
                    location[field] = val
                    loc_provenance_sources[field] = (r["source_file"], r["source_type"])
                    break
                    
    # Register location provenance
    if loc_provenance_sources:
        sources_str = ", ".join(f"{f}: {src}" for f, (src, stype) in loc_provenance_sources.items())
        provenance.append({
            "field": "location",
            "source": sources_str,
            "method": "merged_fields"
        })
        
    # --- 2. Merge Multi-value fields (emails, phones, links) ---
    
    # Emails
    emails_list = []
    email_sources = []
    for r in records:
        for e in r["raw_data"].get("emails", []):
            if e:
                email_normalized = e.strip().lower()
                if email_normalized not in emails_list:
                    emails_list.append(email_normalized)
                    email_sources.append(r["source_file"])
    if emails_list:
        provenance.append({
            "field": "emails",
            "source": ", ".join(set(email_sources)),
            "method": "union_merge"
        })
        
    # Phones
    phones_list = []
    phone_sources = []
    for r in records:
        for p in r["raw_data"].get("phones", []):
            if p:
                phone_normalized = normalize_phone(p, location.get("country", ""))
                if phone_normalized and phone_normalized not in phones_list:
                    phones_list.append(phone_normalized)
                    phone_sources.append(r["source_file"])
    if phones_list:
        provenance.append({
            "field": "phones",
            "source": ", ".join(set(phone_sources)),
            "method": "union_merge"
        })
        
    # Links: merge linkedin, github, portfolio, and other list
    links = {"linkedin": None, "github": None, "portfolio": None, "other": []}
    links_sources = {}
    
    for r in records_sorted:
        raw_links = r["raw_data"].get("links")
        if raw_links and isinstance(raw_links, dict):
            for lkey in ["linkedin", "github", "portfolio"]:
                val = raw_links.get(lkey)
                if val and not links[lkey]:
                    links[lkey] = val
                    links_sources[lkey] = r["source_file"]
            for other_link in raw_links.get("other", []):
                if other_link and other_link not in links["other"]:
                    links["other"].append(other_link)
                    links_sources["other"] = r["source_file"]
                    
    if links_sources:
        provenance.append({
            "field": "links",
            "source": ", ".join(set(links_sources.values())),
            "method": "merged_keys"
        })
        
    # --- 3. Merge Complex lists (skills, experience, education) ---
    
    # Skills: [ { name, confidence, sources[] } ]
    skills_merged = {}
    for r in records:
        source_conf = SOURCE_WEIGHTS.get(r["source_type"], 0.1)
        for s in r["raw_data"].get("skills", []):
            if s:
                canonical_name = canonicalize_skill(s)
                if canonical_name not in skills_merged:
                    skills_merged[canonical_name] = {
                        "name": canonical_name,
                        "confidence": source_conf,
                        "sources": [r["source_file"]]
                    }
                else:
                    # Update confidence and append source if not duplicate
                    skills_merged[canonical_name]["confidence"] = max(skills_merged[canonical_name]["confidence"], source_conf)
                    if r["source_file"] not in skills_merged[canonical_name]["sources"]:
                        skills_merged[canonical_name]["sources"].append(r["source_file"])
                        
    skills_list = list(skills_merged.values())
    if skills_list:
        provenance.append({
            "field": "skills",
            "source": ", ".join(set(src for s in skills_list for src in s["sources"])),
            "method": "canonical_union_merge"
        })
        
    # Experience: [ { company, title, start, end, summary } ]
    # Merge entries if company cleaned names match and dates overlap/adjacent
    experience_list = []
    for r in records:
        for exp in r["raw_data"].get("experience", []):
            company = exp.get("company", "").strip()
            title = exp.get("title", "").strip()
            start = normalize_date(exp.get("start", ""))
            end = normalize_date(exp.get("end", ""))
            summary = exp.get("summary", "").strip()
            
            if not company:
                continue
                
            # See if we can merge with an existing experience item
            match_idx = -1
            clean_comp = clean_company_name(company)
            for idx, existing in enumerate(experience_list):
                existing_clean = clean_company_name(existing["company"])
                # if company names match or start/end overlap
                if clean_comp == existing_clean and existing_clean:
                    # Merge information
                    match_idx = idx
                    break
                    
            if match_idx != -1:
                # Merge existing with new info (favoring higher confidence fields)
                # Keep the longer company name and title
                if len(company) > len(experience_list[match_idx]["company"]):
                    experience_list[match_idx]["company"] = company
                if len(title) > len(experience_list[match_idx]["title"]):
                    experience_list[match_idx]["title"] = title
                # Keep the earlier start date and later end date
                if start and (not experience_list[match_idx]["start"] or start < experience_list[match_idx]["start"]):
                    experience_list[match_idx]["start"] = start
                if end and (not experience_list[match_idx]["end"] or existing["end"] == "Present" or end == "Present" or end > experience_list[match_idx]["end"]):
                    experience_list[match_idx]["end"] = "Present" if "Present" in [end, existing["end"]] else end
                # Append summaries
                if summary and summary not in experience_list[match_idx]["summary"]:
                    experience_list[match_idx]["summary"] += f" | {summary}"
            else:
                experience_list.append({
                    "company": company,
                    "title": title,
                    "start": start,
                    "end": end,
                    "summary": summary
                })
                
    if experience_list:
        provenance.append({
            "field": "experience",
            "source": ", ".join(set(r["source_file"] for r in records if r["raw_data"].get("experience"))),
            "method": "deduplicated_history_merge"
        })
        
    # Education: [ { institution, degree, field, end_year } ]
    education_list = []
    for r in records:
        for edu in r["raw_data"].get("education", []):
            inst = edu.get("institution", "").strip()
            deg = edu.get("degree", "").strip()
            field = edu.get("field", "").strip()
            end_yr = edu.get("end_year")
            
            if not inst:
                continue
                
            # Check duplicates
            duplicate = False
            for existing in education_list:
                if (inst.lower() in existing["institution"].lower() or existing["institution"].lower() in inst.lower()) and end_yr == existing["end_year"]:
                    duplicate = True
                    # Fill missing fields
                    if deg and not existing["degree"]:
                        existing["degree"] = deg
                    if field and not existing["field"]:
                        existing["field"] = field
                    break
            if not duplicate:
                education_list.append({
                    "institution": inst,
                    "degree": deg,
                    "field": field,
                    "end_year": int(end_yr) if end_yr else None
                })
                
    if education_list:
        provenance.append({
            "field": "education",
            "source": ", ".join(set(r["source_file"] for r in records if r["raw_data"].get("education"))),
            "method": "deduplicated_edu_merge"
        })
        
    # --- 4. Calculate Overall Confidence ---
    # Formula: average weight of sources that contributed to the profile
    contributing_sources = set(r["source_type"] for r in records)
    if contributing_sources:
        overall_confidence = sum(SOURCE_WEIGHTS[st] for st in contributing_sources) / len(contributing_sources)
        overall_confidence = round(overall_confidence, 2)
    else:
        overall_confidence = 0.0
        
    return {
        "candidate_id": candidate_id,
        "full_name": full_name,
        "emails": emails_list,
        "phones": phones_list,
        "location": location,
        "links": links,
        "headline": headline,
        "years_experience": years_exp,
        "skills": skills_list,
        "experience": experience_list,
        "education": education_list,
        "provenance": provenance,
        "overall_confidence": overall_confidence
    }
