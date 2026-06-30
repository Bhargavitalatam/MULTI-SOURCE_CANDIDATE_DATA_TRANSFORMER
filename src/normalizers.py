import re
import datetime

# Month mapping for date parser
MONTH_MAP = {
    "jan": "01", "january": "01",
    "feb": "02", "february": "02",
    "mar": "03", "march": "03",
    "apr": "04", "april": "04",
    "may": "05",
    "jun": "06", "june": "06",
    "jul": "07", "july": "07",
    "aug": "08", "august": "08",
    "sep": "09", "september": "09", "sept": "09",
    "oct": "10", "october": "10",
    "nov": "11", "november": "11",
    "dec": "12", "december": "12"
}

# Country mapping to ISO-3166-1 alpha-2
COUNTRY_MAP = {
    "united states": "US", "united states of america": "US", "usa": "US", "us": "US",
    "united kingdom": "GB", "great britain": "GB", "uk": "GB", "u.k.": "GB",
    "canada": "CA", "ca": "CA",
    "india": "IN", "ind": "IN", "in": "IN",
    "germany": "DE", "deutschland": "DE", "de": "DE",
    "france": "FR", "fr": "FR",
    "australia": "AU", "aus": "AU", "au": "AU",
    "singapore": "SG", "sgp": "SG", "sg": "SG",
}

# Skills canonicalization mapping
SKILL_MAP = {
    "js": "JavaScript", "javascript": "JavaScript", "es6": "JavaScript", "ecmascript": "JavaScript",
    "py": "Python", "python": "Python", "python3": "Python",
    "react": "React", "reactjs": "React", "react.js": "React",
    "aws": "AWS", "amazon web services": "AWS",
    "product management": "Product Management", "pm": "Product Management", "prod mgmt": "Product Management",
    "csm": "Scrum", "scrum master": "Scrum", "scrum": "Scrum", "agile": "Agile",
    "sql": "SQL", "mysql": "SQL", "postgresql": "SQL", "postgres": "SQL",
    "docker": "Docker", "containerization": "Docker",
    "go": "Go", "golang": "Go",
    "jira": "Jira", "atlassian": "Jira",
    "tableau": "Tableau",
}

DIAL_CODES = {
    "US": "1", "CA": "1", "IN": "91", "GB": "44", "DE": "49", 
    "FR": "33", "AU": "61", "SG": "65"
}

def normalize_phone(phone_str: str, country: str = "") -> str:
    """
    Normalizes phone numbers to E.164 format.
    E.164 starts with '+' followed by country code and digits (7 to 15 digits).
    If country context is not found, returns exactly 10 digits without a '+' symbol (if length is 10).
    """
    if not phone_str:
        return ""
    
    # 1. Validate characters: must only contain digits, spaces, hyphens, parens, dots, and a single leading '+'
    val_str = phone_str.strip()
    if not re.match(r"^\+?[\d\s\-\(\)\.]+$", val_str):
        return ""
        
    # 2. Extract digits to count them (E.164 allows 7 to 15 digits total)
    digits = re.sub(r"\D", "", val_str)
    if not (7 <= len(digits) <= 15):
        return ""
        
    # Resolve country context
    iso_country = normalize_country(country) if country else ""
    dial_prefix = DIAL_CODES.get(iso_country)
    
    # 3. Clean and format
    cleaned = re.sub(r"[^\d+]", "", val_str)
    
    if cleaned.startswith("+"):
        return cleaned
        
    # If it is exactly 10 digits
    if len(cleaned) == 10:
        if dial_prefix:
            return f"+{dial_prefix}{cleaned}"
        else:
            return cleaned # 10 digits without any + symbol
            
    # If length is greater than 10 and starts with the country's dial prefix
    if dial_prefix and cleaned.startswith(dial_prefix) and len(cleaned) == 10 + len(dial_prefix):
        return f"+{cleaned}"
        
    # If no country dial prefix matches but has country, prepend plus + dial code
    if dial_prefix and not cleaned.startswith("+"):
        if not cleaned.startswith(dial_prefix):
            return f"+{dial_prefix}{cleaned}"
        return f"+{cleaned}"
        
    # Otherwise just prepend '+'
    return f"+{cleaned}"

def normalize_date(date_str: str) -> str:
    """
    Normalizes dates to YYYY-MM format.
    Handles values like "June 2021", "2021-06-15", "06/2021", "Present", "Current".
    """
    if not date_str:
        return ""
        
    cleaned = date_str.strip().lower()
    if cleaned in ["present", "current", "now", "ongoing", "to present"]:
        return "Present"
        
    # Extract year (4 digits)
    year_match = re.search(r"\b(19|20)\d{2}\b", date_str)
    # Extract 2-digit year like '21 if 4-digit is missing
    short_year_match = None
    if not year_match:
        short_year_match = re.search(r"'\s*(\d{2})\b", date_str)
        if not short_year_match:
            short_year_match = re.search(r"\b\d{2}\b", date_str) # last resort for yy
            
    year = ""
    if year_match:
        year = year_match.group(0)
    elif short_year_match:
        # Resolve '21 or 21 to 2021
        yy = int(short_year_match.group(1) if len(short_year_match.groups()) > 0 else short_year_match.group(0))
        year = f"20{yy:02d}" if yy < 50 else f"19{yy:02d}"
    else:
        return "" # No year found, can't normalize
        
    # Extract month
    month = "01" # Default to January if not found
    
    # Check for text month names
    for m_name, m_num in MONTH_MAP.items():
        if m_name in cleaned:
            month = m_num
            break
    else:
        # Check for numeric month formats like MM/YYYY, YYYY-MM
        # Look for a 1 or 2 digit number that is NOT the year
        numbers = re.findall(r"\b\d{1,2}\b", date_str)
        for num in numbers:
            val = int(num)
            if 1 <= val <= 12 and num != year[-2:]:
                month = f"{val:02d}"
                break
                
    return f"{year}-{month}"

def normalize_country(country_str: str) -> str:
    """
    Normalizes country names to ISO-3166-1 alpha-2 format.
    """
    if not country_str:
        return ""
    cleaned = country_str.strip().lower()
    
    # Check direct map
    if cleaned in COUNTRY_MAP:
        return COUNTRY_MAP[cleaned]
        
    # If 2 characters and uppercase, check if it looks valid
    if len(country_str) == 2 and country_str.isalpha():
        return country_str.upper()
        
    return country_str.title() # fallback

def canonicalize_skill(skill_str: str) -> str:
    """
    Standardizes a skill name based on mapping or title-cases it.
    """
    if not skill_str:
        return ""
    cleaned = skill_str.strip().lower()
    if cleaned in SKILL_MAP:
        return SKILL_MAP[cleaned]
    return skill_str.strip()
