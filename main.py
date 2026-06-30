import os
import sys
import json
import argparse
from src.parsers import parse_source_file
from src.merger import merge_candidates
from src.projector import apply_projection

def main():
    parser = argparse.ArgumentParser(
        description="Multi-Source Candidate Data Transformer - Consolidates candidate records and shapes the output.",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--inputs",
        nargs="+",
        required=True,
        help="List of input file paths to ingest (CSV, JSON, TXT, PDF)."
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to custom runtime projection configuration JSON file."
    )
    
    parser.add_argument(
        "--output",
        type=str,
        help="Path to write the resulting JSON output. If omitted, results are printed to stdout."
    )
    
    parser.add_argument(
        "--default-config",
        action="store_true",
        help="Generate and output the default config template."
    )
    
    args = parser.parse_args()
    
    if args.default_config:
        default_config = {
            "fields": [
                { "path": "candidate_id", "type": "string", "required": True },
                { "path": "full_name", "type": "string", "required": True },
                { "path": "primary_email", "from": "emails[0]", "type": "string", "required": False },
                { "path": "phone", "from": "phones[0]", "type": "string", "normalize": "E164", "required": False },
                { "path": "skills", "from": "skills[].name", "type": "string[]", "normalize": "canonical" }
            ],
            "include_confidence": True,
            "include_provenance": True,
            "on_missing": "null"
        }
        print(json.dumps(default_config, indent=2))
        return
        
    print(f"[*] Starting ingestion of {len(args.inputs)} files...", file=sys.stderr)
    
    raw_records = []
    for path in args.inputs:
        if not os.path.exists(path):
            print(f"[!] Warning: File not found, skipping: {path}", file=sys.stderr)
            continue
            
        print(f"[*] Parsing file: {path}", file=sys.stderr)
        try:
            records = parse_source_file(path)
            raw_records.extend(records)
            print(f"[+] Found {len(records)} candidate record(s) in {os.path.basename(path)}.", file=sys.stderr)
        except Exception as e:
            print(f"[!] Error parsing {path}: {e}. Skipping this file.", file=sys.stderr)
            
    if not raw_records:
        print("[!] Error: No raw records were successfully extracted. Exiting.", file=sys.stderr)
        sys.exit(1)
        
    print(f"[*] Running Merge Engine on {len(raw_records)} raw records...", file=sys.stderr)
    canonical_profiles = merge_candidates(raw_records)
    print(f"[+] Successfully merged into {len(canonical_profiles)} canonical candidate profile(s).", file=sys.stderr)
    
    # Apply custom projection if config is provided
    output_profiles = canonical_profiles
    if args.config:
        print(f"[*] Loading runtime configuration: {args.config}", file=sys.stderr)
        if not os.path.exists(args.config):
            print(f"[!] Error: Configuration file not found: {args.config}", file=sys.stderr)
            sys.exit(1)
            
        try:
            with open(args.config, "r", encoding="utf-8") as f:
                config = json.load(f)
                
            projected_profiles = []
            for profile in canonical_profiles:
                projected = apply_projection(profile, config)
                projected_profiles.append(projected)
            output_profiles = projected_profiles
            print("[+] Runtime configuration applied successfully.", file=sys.stderr)
        except Exception as e:
            print(f"[!] Error applying projection configuration: {e}", file=sys.stderr)
            sys.exit(1)
            
    # Output the result
    output_json = json.dumps(output_profiles, indent=2)
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output_json)
            print(f"[+] Output successfully written to: {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"[!] Error writing to output file {args.output}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output_json)

if __name__ == "__main__":
    main()
