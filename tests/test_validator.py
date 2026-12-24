"""Tests for s4validator core validation logic."""

import os
import sys
import tempfile
import unittest

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from s4validator.validator import validate_sie4, ValidationResult


class TestValidateSIE4(unittest.TestCase):
    """Test SIE4 XML validation."""

    def test_valid_sie4_file(self):
        """Test validation of a valid SIE4 XML file."""
        valid_xml = """<?xml version="1.0" encoding="UTF-8"?>
<SIE version="3.0" xmlns="http://www.e-conomic.com/sie4">
  <MessageSet>
    <Message>
      <DocumentNumber>1</DocumentNumber>
      <Date>2024-01-01</Date>
      <Account>1910</Account>
      <Amount>1000.00</Amount>
    </Message>
  </MessageSet>
</SIE>"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xml', delete=False) as f:
            f.write(valid_xml)
            f.flush()
            temp_path = f.name

        try:
            result = validate_sie4(temp_path)
            self.assertTrue(result.valid, "Valid SIE4 file should pass validation")
            self.assertEqual(result.sie4_version, "3.0")
            self.assertEqual(len(result.errors), 0)
        finally:
            os.unlink(temp_path)

    def test_invalid_xml(self):
        """Test that malformed XML is caught."""
        invalid_xml = """<?xml version="1.0"?>
<invalid>
  <unclosed>
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xml', delete=False) as f:
            f.write(invalid_xml)
            f.flush()
            temp_path = f.name

        try:
            result = validate_sie4(temp_path)
            self.assertFalse(result.valid, "Malformed XML should fail validation")
            self.assertGreater(len(result.errors), 0, "Should have parse errors")
        finally:
            os.unlink(temp_path)

    def test_file_not_found(self):
        """Test that missing files are handled gracefully."""
        result = validate_sie4("/nonexistent/path/file.xml")
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("not found", result.errors[0].message.lower())

    def test_sie4_version_detection(self):
        """Test SIE4 version detection from namespace."""
        xml_with_ns = """<?xml version="1.0"?>
<SIE version="2.1" xmlns="http://www.sie4.se/sie4/2.1">
  <MessageSet>
    <Message>
      <DocumentNumber>1</DocumentNumber>
    </Message>
  </MessageSet>
</SIE>"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xml', delete=False) as f:
            f.write(xml_with_ns)
            f.flush()
            temp_path = f.name

        try:
            result = validate_sie4(temp_path)
            self.assertEqual(result.sie4_version, "2.1")
        finally:
            os.unlink(temp_path)

    def test_empty_sie4_file(self):
        """Test empty SIE4 file produces warnings."""
        empty_xml = """<?xml version="1.0"?>
<SIE version="3.0" xmlns="http://www.e-cononic.com/sie4"></SIE>"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xml', delete=False) as f:
            f.write(empty_xml)
            f.flush()
            temp_path = f.name

        try:
            result = validate_sie4(temp_path)
            self.assertTrue(result.valid)
            self.assertGreater(len(result.warnings), 0, "Empty file should produce warnings")
        finally:
            os.unlink(temp_path)


class TestValidationResult(unittest.TestCase):
    """Test ValidationResult dataclass."""

    def test_str_format(self):
        """Test ValidationError string representation."""
        from s4validator.validator import ValidationError
        err = ValidationError(line=10, col=5, message="Test error")
        self.assertIn("line 10", str(err))
        self.assertIn("col 5", str(err))
        self.assertIn("Test error", str(err))

    def test_str_format_no_location(self):
        """Test ValidationError with no location info."""
        from s4validator.validator import ValidationError
        err = ValidationError(None, None, "Unknown error")
        self.assertIn("unknown location", str(err))


if __name__ == "__main__":
    unittest.main()
