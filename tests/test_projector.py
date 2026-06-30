import unittest
from src.projector import get_by_path, apply_projection

class TestProjector(unittest.TestCase):
    
    def setUp(self):
        self.profile = {
            "candidate_id": "c_001",
            "full_name": "John Doe",
            "emails": ["john.doe@example.com", "j.doe@work.com"],
            "phones": ["+15551234567"],
            "location": {
                "city": "San Francisco",
                "region": "CA",
                "country": "US"
            },
            "skills": [
                {"name": "Python", "confidence": 0.9, "sources": ["ats.json"]},
                {"name": "JavaScript", "confidence": 0.7, "sources": ["recruiter.csv"]}
            ],
            "overall_confidence": 0.8
        }
        
    def test_get_by_path_simple(self):
        self.assertEqual(get_by_path(self.profile, "full_name"), "John Doe")
        self.assertEqual(get_by_path(self.profile, "location.city"), "San Francisco")
        
    def test_get_by_path_list_index(self):
        self.assertEqual(get_by_path(self.profile, "emails[0]"), "john.doe@example.com")
        self.assertEqual(get_by_path(self.profile, "emails[1]"), "j.doe@work.com")
        self.assertIsNone(get_by_path(self.profile, "emails[2]"))
        
    def test_get_by_path_list_wildcard(self):
        self.assertEqual(get_by_path(self.profile, "skills[].name"), ["Python", "JavaScript"])
        
    def test_apply_projection_success(self):
        config = {
            "fields": [
                { "path": "name", "from": "full_name", "type": "string", "required": True },
                { "path": "email", "from": "emails[0]", "type": "string", "required": True },
                { "path": "phone_num", "from": "phones[0]", "type": "string" },
                { "path": "skills_list", "from": "skills[].name", "type": "string[]" }
            ],
            "include_confidence": True,
            "on_missing": "null"
        }
        
        projected = apply_projection(self.profile, config)
        self.assertEqual(projected["name"], "John Doe")
        self.assertEqual(projected["email"], "john.doe@example.com")
        self.assertEqual(projected["phone_num"], "+15551234567")
        self.assertEqual(projected["skills_list"], ["Python", "JavaScript"])
        self.assertEqual(projected["overall_confidence"], 0.8)
        
    def test_apply_projection_required_missing(self):
        config = {
            "fields": [
                { "path": "nonexistent", "type": "string", "required": True }
            ],
            "on_missing": "null"
        }
        
        with self.assertRaises(ValueError):
            apply_projection(self.profile, config)
            
    def test_apply_projection_missing_phone(self):
        profile_no_phone = self.profile.copy()
        profile_no_phone["phones"] = []
        config = {
            "fields": [
                { "path": "phone_num", "from": "phones[0]", "type": "string" }
            ],
            "on_missing": "null"
        }
        projected = apply_projection(profile_no_phone, config)
        self.assertIsNone(projected["phone_num"])
            
    def test_apply_projection_on_missing_omit(self):
        config = {
            "fields": [
                { "path": "full_name", "type": "string" },
                { "path": "nonexistent", "type": "string" }
            ],
            "on_missing": "omit"
        }
        
        projected = apply_projection(self.profile, config)
        self.assertIn("full_name", projected)
        self.assertNotIn("nonexistent", projected)

if __name__ == "__main__":
    unittest.main()
