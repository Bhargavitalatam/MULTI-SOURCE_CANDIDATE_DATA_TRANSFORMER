import unittest
from src.merger import merge_candidates, SOURCE_WEIGHTS

class TestMerger(unittest.TestCase):
    
    def setUp(self):
        self.raw_records = [
            {
                "source_file": "recruiter.csv",
                "source_type": "recruiter_csv",
                "record_index": 0,
                "raw_data": {
                    "full_name": "John Doe",
                    "emails": ["john.doe@example.com"],
                    "phones": ["555-123-4567"],
                    "current_company": "Google",
                    "headline": "Software Engineer"
                }
            },
            {
                "source_file": "ats.json",
                "source_type": "ats_json",
                "record_index": 0,
                "raw_data": {
                    "full_name": "John A. Doe",
                    "emails": ["john.doe@example.com"],
                    "phones": ["+1 (555) 123-4567"],
                    "current_company": "Alphabet",
                    "headline": "Senior Software Engineer",
                    "location": {
                        "city": "San Francisco",
                        "region": "CA",
                        "country": "USA"
                    },
                    "skills": ["Python", "JS"]
                }
            }
        ]

    def test_merge_candidates_grouping(self):
        merged = merge_candidates(self.raw_records)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["full_name"], "John A. Doe") # ATS has higher confidence (0.9 vs 0.7)
        self.assertEqual(merged[0]["headline"], "Senior Software Engineer") # ATS wins
        
    def test_merge_candidates_provenance(self):
        merged = merge_candidates(self.raw_records)
        provenance = merged[0]["provenance"]
        
        # Check that we have provenance records for full_name, headline, etc.
        fields_with_prov = [p["field"] for p in provenance]
        self.assertIn("full_name", fields_with_prov)
        self.assertIn("headline", fields_with_prov)
        
        # Verify the source of full_name is the ATS json
        full_name_prov = next(p for p in provenance if p["field"] == "full_name")
        self.assertEqual(full_name_prov["source"], "ats.json")
        
    def test_merge_candidates_skills(self):
        merged = merge_candidates(self.raw_records)
        skills = merged[0]["skills"]
        skill_names = [s["name"] for s in skills]
        
        self.assertIn("Python", skill_names)
        self.assertIn("JavaScript", skill_names) # JS canonicalized to JavaScript
        
        # Verify skill confidence
        js_skill = next(s for s in skills if s["name"] == "JavaScript")
        self.assertEqual(js_skill["confidence"], 0.9) # ATS weight
        
    def test_overall_confidence(self):
        merged = merge_candidates(self.raw_records)
        # Contributing sources are 'recruiter_csv' (0.7) and 'ats_json' (0.9)
        # Average is 0.8
        self.assertEqual(merged[0]["overall_confidence"], 0.8)

if __name__ == "__main__":
    unittest.main()
