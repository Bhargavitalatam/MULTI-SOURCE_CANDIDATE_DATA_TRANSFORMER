import re
from src.normalizers import normalize_phone, canonicalize_skill

def get_by_path(obj: dict, path: str):
    """
    Evaluates a path expression on a dictionary.
    Supports:
      - simple keys: 'full_name'
      - object nesting: 'location.city'
      - list indexing: 'emails[0]'
      - list map wildcard: 'skills[].name'
    """
    if not path:
        return None
        
    parts = re.split(r'\.(?![^\[]*\])', path) # Split by dot except inside brackets
    
    current = obj
    for part in parts:
        if current is None:
            return None
            
        # Check for wildcard array mapping like 'skills[].name'
        if '[]' in part:
            key = part.split('[]')[0]
            if not isinstance(current, dict) or key not in current:
                return None
            list_val = current[key]
            if not isinstance(list_val, list):
                return None
                
            # If there are subsequent parts, recursively extract from each item
            sub_path = '.'.join(parts[parts.index(part)+1:])
            if sub_path:
                return [get_by_path(item, sub_path) for item in list_val]
            else:
                return list_val
                
        # Check for list indexing like 'emails[0]'
        index_match = re.match(r'^(\w+)\[(\d+)\]$', part)
        if index_match:
            key = index_match.group(1)
            idx = int(index_match.group(2))
            if not isinstance(current, dict) or key not in current:
                return None
            list_val = current[key]
            if not isinstance(list_val, list) or idx >= len(list_val):
                return None
            current = list_val[idx]
        else:
            # Simple dictionary lookup
            if not isinstance(current, dict) or part not in current:
                return None
            current = current[part]
            
    return current

def apply_projection(profile: dict, config: dict) -> dict:
    """
    Applies the custom projection configuration to a canonical profile.
    
    Example config:
    {
      "fields": [
        { "path": "full_name", "type": "string", "required": true },
        { "path": "primary_email", "from": "emails[0]", "type": "string", "required": true },
        { "path": "phone", "from": "phones[0]", "type": "string", "normalize": "E164" },
        { "path": "skills", "from": "skills[].name", "type": "string[]", "normalize": "canonical" }
      ],
      "include_confidence": true,
      "include_provenance": true,
      "on_missing": "null"
    }
    """
    projected = {}
    on_missing = config.get("on_missing", "null") # "null", "omit", "error"
    fields_config = config.get("fields", [])
    
    # Process each field in config
    for f_conf in fields_config:
        dest_path = f_conf.get("path")
        source_path = f_conf.get("from", dest_path) # defaults to path if 'from' is omitted
        required = f_conf.get("required", False)
        normalize_type = f_conf.get("normalize")
        field_type = f_conf.get("type", "string")
        
        # Extract value
        val = get_by_path(profile, source_path)
        
        # Apply normalization if specified
        if val is not None:
            if normalize_type == "E164":
                country = profile.get("location", {}).get("country", "") if isinstance(profile.get("location"), dict) else ""
                if isinstance(val, list):
                    val = [normalize_phone(p, country) for p in val]
                    val = [p for p in val if p]
                else:
                    val = normalize_phone(val, country)
            elif normalize_type == "canonical":
                if isinstance(val, list):
                    val = [canonicalize_skill(s) for s in val]
                else:
                    val = canonicalize_skill(val)
                    
        # Validate required fields
        is_missing = (val is None or val == "" or (isinstance(val, list) and not val))
        if required and is_missing:
            raise ValueError(f"Required field '{dest_path}' (from '{source_path}') is missing or empty.")
            
        if is_missing:
            if on_missing == "error":
                raise ValueError(f"Field '{dest_path}' is missing and on_missing is set to 'error'.")
            elif on_missing == "omit":
                continue # Skip setting this field
            else: # "null"
                projected[dest_path] = None
        else:
            projected[dest_path] = val
            
    # Include metadata like confidence and provenance if configured
    if config.get("include_confidence", True) and "overall_confidence" in profile:
        projected["overall_confidence"] = profile["overall_confidence"]
        
    if config.get("include_provenance", True) and "provenance" in profile:
        projected["provenance"] = profile["provenance"]
        
    return projected
