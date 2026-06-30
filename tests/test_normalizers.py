import unittest
from src.normalizers import normalize_phone, normalize_date, normalize_country, canonicalize_skill

class TestNormalizers(unittest.TestCase):
    
    def test_normalize_phone(self):
        self.assertEqual(normalize_phone("555-123-4567"), "5551234567")
        self.assertEqual(normalize_phone("+1 (555) 123-4567"), "+15551234567")
        self.assertEqual(normalize_phone("555.123.4567"), "5551234567")
        self.assertEqual(normalize_phone("+91 98765 43210"), "+919876543210")
        self.assertEqual(normalize_phone("555-123-4567", "US"), "+15551234567")
        self.assertEqual(normalize_phone("9876543210", "India"), "+919876543210")
        self.assertEqual(normalize_phone("9876543210", "IN"), "+919876543210")
        self.assertEqual(normalize_phone("abcd123"), "")
        self.assertEqual(normalize_phone("123"), "")
        self.assertEqual(normalize_phone("phone123"), "")
        self.assertEqual(normalize_phone(""), "")
        self.assertEqual(normalize_phone(None), "")
        
    def test_normalize_date(self):
        self.assertEqual(normalize_date("June 2021"), "2021-06")
        self.assertEqual(normalize_date("Jun '21"), "2021-06")
        self.assertEqual(normalize_date("2021-06-15"), "2021-06")
        self.assertEqual(normalize_date("06/2021"), "2021-06")
        self.assertEqual(normalize_date("6/21"), "2021-06")
        self.assertEqual(normalize_date("Present"), "Present")
        self.assertEqual(normalize_date("Current"), "Present")
        self.assertEqual(normalize_date("2018"), "2018-01") # Default month
        self.assertEqual(normalize_date(""), "")
        self.assertEqual(normalize_date(None), "")
        
    def test_normalize_country(self):
        self.assertEqual(normalize_country("United States"), "US")
        self.assertEqual(normalize_country("USA"), "US")
        self.assertEqual(normalize_country("us"), "US")
        self.assertEqual(normalize_country("Canada"), "CA")
        self.assertEqual(normalize_country("India"), "IN")
        self.assertEqual(normalize_country("IN"), "IN")
        self.assertEqual(normalize_country("UnknownCountry"), "Unknowncountry")
        
    def test_canonicalize_skill(self):
        self.assertEqual(canonicalize_skill("js"), "JavaScript")
        self.assertEqual(canonicalize_skill("javascript"), "JavaScript")
        self.assertEqual(canonicalize_skill("py"), "Python")
        self.assertEqual(canonicalize_skill("python"), "Python")
        self.assertEqual(canonicalize_skill("reactjs"), "React")
        self.assertEqual(canonicalize_skill("aws"), "AWS")
        self.assertEqual(canonicalize_skill("Docker"), "Docker")
        self.assertEqual(canonicalize_skill("CustomSkill"), "CustomSkill")
        self.assertEqual(canonicalize_skill(""), "")

if __name__ == "__main__":
    unittest.main()
