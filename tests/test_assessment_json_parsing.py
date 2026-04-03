"""Test the JSON parsing fix for assessment agent."""

from __future__ import annotations

import pytest

from scorm_agents.assessment.agent import _parse_json_response


class TestParseJsonResponse:
    """Test the _parse_json_response helper function."""

    def test_parses_clean_json(self):
        """Should parse clean JSON without issues."""
        content = '{"mcq": [], "true_false": [], "matching": []}'
        result = _parse_json_response(content)
        assert result == {"mcq": [], "true_false": [], "matching": []}

    def test_extracts_from_markdown_fence(self):
        """Should extract JSON from markdown code block."""
        content = """Some text before
```json
{"mcq": [{"question": "Test?", "options": [{"text": "A", "is_correct": true}]}], "true_false": [], "matching": []}
```
Some text after"""
        result = _parse_json_response(content)
        assert result["mcq"][0]["question"] == "Test?"

    def test_removes_trailing_comma_in_object(self):
        """Should remove trailing comma before closing brace."""
        content = '{"mcq": [], "true_false": [], "matching": [],}'
        result = _parse_json_response(content)
        assert result == {"mcq": [], "true_false": [], "matching": []}

    def test_removes_trailing_comma_in_array(self):
        """Should remove trailing comma before closing bracket."""
        content = '{"mcq": [{"question": "Test?", "options": [{"text": "A", "is_correct": true},],},], "true_false": [], "matching": []}'
        result = _parse_json_response(content)
        assert len(result["mcq"]) == 1
        assert len(result["mcq"][0]["options"]) == 1

    def test_finds_raw_json_in_text(self):
        """Should find JSON object when no markdown fence exists."""
        content = 'Here is your assessment: {"mcq": [], "true_false": [], "matching": []} Thank you!'
        result = _parse_json_response(content)
        assert result == {"mcq": [], "true_false": [], "matching": []}

    def test_raises_on_invalid_json(self):
        """Should raise JSONDecodeError for invalid JSON."""
        content = "This is not JSON at all"
        with pytest.raises(Exception):  # JSONDecodeError
            _parse_json_response(content)

    def test_handles_complex_nested_structure(self):
        """Should handle complex assessment JSON with all question types."""
        content = """```json
{
  "mcq": [
    {
      "question": "What is 2+2?",
      "options": [
        {"text": "3", "is_correct": false},
        {"text": "4", "is_correct": true},
        {"text": "5", "is_correct": false},
        {"text": "6", "is_correct": false}
      ],
      "explanation": "Basic math"
    }
  ],
  "true_false": [
    {"statement": "Sky is blue", "is_true": true, "explanation": ""}
  ],
  "matching": [
    {
      "instruction": "Match terms",
      "pairs": [
        {"left": "A", "right": "1"},
        {"left": "B", "right": "2"}
      ]
    }
  ]
}
```"""
        result = _parse_json_response(content)
        assert len(result["mcq"]) == 1
        assert len(result["true_false"]) == 1
        assert len(result["matching"]) == 1

    def test_removes_comments_from_json(self):
        """Should remove both // and /* */ style comments."""
        content = """{
            // This is a comment
            "mcq": [],
            /* Multi-line
               comment */ "true_false": [],
            "matching": []
        }"""
        result = _parse_json_response(content)
        assert result == {"mcq": [], "true_false": [], "matching": []}

    def test_converts_single_quotes_to_double(self):
        """Should convert single quotes to double quotes for JSON compliance."""
        content = "{ 'mcq': [], 'true_false': [], 'matching': [] }"
        result = _parse_json_response(content)
        assert result == {"mcq": [], "true_false": [], "matching": []}

    def test_handles_deeply_nested_trailing_commas(self):
        """Should remove trailing commas from deeply nested structures."""
        content = """{
            "mcq": [
                {
                    "question": "Test?",
                    "options": [
                        {"text": "A", "is_correct": true,},
                        {"text": "B", "is_correct": false,},
                    ],
                },
            ],
            "true_false": [],
            "matching": [],
        }"""
        result = _parse_json_response(content)
        assert len(result["mcq"]) == 1
        assert len(result["mcq"][0]["options"]) == 2

    def test_handles_nan_and_infinity(self):
        """Should replace NaN and Infinity values with null."""
        content = (
            '{"value1": NaN, "value2": Infinity, "value3": -Infinity, "normal": 42}'
        )
        result = _parse_json_response(content)
        assert result["value1"] is None
        assert result["value2"] is None
        assert result["value3"] is None
        assert result["normal"] == 42

    def test_sanitizes_control_characters(self):
        """Should remove invalid control characters while preserving whitespace."""
        # JSON with null byte (invalid) and normal newlines (valid)
        content = '{"text": "Hello\x00World", "normal": "Line1\\nLine2"}'
        result = _parse_json_response(content)
        assert "\x00" not in result["text"]
        assert result["text"] == "HelloWorld"

    def test_handles_complex_real_world_case(self):
        """Should handle complex real-world LLM output with multiple issues."""
        content = """```json
{
  // Assessment questions
  'mcq': [
    {
      'question': 'What is the capital?',
      'options': [
        {'text': 'Paris', 'is_correct': true,},
        {'text': 'London', 'is_correct': false,},
      ],
    },
  ],
  'true_false': [],
  'matching': [],
}
```"""
        result = _parse_json_response(content)
        assert len(result["mcq"]) == 1
        assert result["mcq"][0]["question"] == "What is the capital?"
        assert len(result["mcq"][0]["options"]) == 2

    def test_handles_large_json_with_error_at_line_64(self):
        """Simulate the reported issue: error at line 64 in large JSON."""
        # Build a large JSON that would have content around line 64
        lines = ["{"]
        lines.append('  "mcq": [')
        # Add many questions to reach line ~64
        for i in range(15):
            lines.append("    {")
            lines.append(f'      "question": "Question {i}?",')
            lines.append('      "options": [')
            lines.append('        {"text": "A", "is_correct": true},')
            lines.append('        {"text": "B", "is_correct": false}')
            lines.append("      ],")  # Trailing comma issue
            lines.append("    },")  # Trailing comma issue
        lines.append("  ],")  # Trailing comma issue
        lines.append('  "true_false": [],')
        lines.append('  "matching": [],')  # Trailing comma issue
        lines.append("}")

        content = "\n".join(lines)
        # This should parse despite multiple trailing comma issues
        result = _parse_json_response(content)
        assert len(result["mcq"]) == 15
        assert result["true_false"] == []
        assert result["matching"] == []
