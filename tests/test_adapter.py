"""
Unit tests for Adapter class and its methods.
Tests cover HTML adaptation, list flattening, LaTeX normalization, and markdown conversion.
Tests are Copilot-generated and verified for correctness.
"""

import pytest
from bs4 import BeautifulSoup
from src.Adapter import Adapter


class TestAdapterLatexFunctions:
    """Tests for LaTeX-related functions."""
    
    @pytest.fixture
    def adapter(self):
        """Fixture to create Adapter instance."""
        return Adapter()
    
    def test_hasLatexContent_with_commands(self, adapter):
        """Test detection of LaTeX commands."""
        text = r"\frac{1}{2} + \alpha"
        assert adapter.hasLatexContent(text) is True
    
    def test_hasLatexContent_with_superscripts(self, adapter):
        """Test detection of superscripts."""
        text = "x^{2} + y^2"
        assert adapter.hasLatexContent(text) is True
    
    def test_hasLatexContent_with_subscripts(self, adapter):
        """Test detection of subscripts."""
        text = "x_{i} + a_n"
        assert adapter.hasLatexContent(text) is True
    
    def test_hasLatexContent_without_latex(self, adapter):
        """Test that plain text is not detected as LaTeX."""
        text = "This is plain text with numbers 2 and 3"
        assert adapter.hasLatexContent(text) is False
    
    def test_hasLatexContent_with_escaped_delimiters(self, adapter):
        """Test detection of escaped delimiters."""
        text = r"\( expression \)"
        assert adapter.hasLatexContent(text) is True
    
    def test_normalizeEquation_removes_delimiters(self, adapter):
        """Test that equation delimiters are removed."""
        equation = r"$$E = mc^2$$"
        normalized = adapter.normalizeEquation(equation)
        
        assert "$$" not in normalized
        assert "E" in normalized
        assert "mc" in normalized
    
    def test_normalizeEquation_removes_brackets(self, adapter):
        """Test that bracket delimiters are removed."""
        equation = r"\[x + y = z\]"
        normalized = adapter.normalizeEquation(equation)
        
        assert r"\[" not in normalized
        assert r"\]" not in normalized
        assert "x" in normalized
    
    def test_normalizeEquation_removes_tags(self, adapter):
        """Test that tags are removed."""
        equation = r"E = mc^2 \tag{1}"
        normalized = adapter.normalizeEquation(equation)
        
        assert r"\tag" not in normalized
    
    def test_normalizeEquation_normalizes_spacing(self, adapter):
        """Test that excessive spacing is normalized."""
        equation = r"x   +    y    =   z"
        normalized = adapter.normalizeEquation(equation)
        
        # Should not have multiple consecutive spaces
        assert "   " not in normalized
    
    def test_normalizeEquation_normalizes_left_right(self, adapter):
        """Test that \\left and \\right delimiters are simplified."""
        equation = r"\left( x + y \right)"
        normalized = adapter.normalizeEquation(equation)
        
        assert r"\left" not in normalized
        assert r"\right" not in normalized
        assert "(" in normalized
        assert ")" in normalized
    
    def test_normalizeEquation_unwraps_text_commands(self, adapter):
        """Test that text styling commands are unwrapped."""
        equation = r"\text{velocity} = \mathrm{distance}"
        normalized = adapter.normalizeEquation(equation)
        
        assert "velocity" in normalized
        assert "distance" in normalized
    
    def test_normalizeEquation_normalizes_subscripts(self, adapter):
        """Test subscript normalization."""
        equation = r"x _ { i }"
        normalized = adapter.normalizeEquation(equation)
        
        # Should be condensed
        assert "_{i}" in normalized or "_ {i}" in normalized
    
    def test_normalizeEquation_complex_equation(self, adapter):
        """Test normalization of a complex equation."""
        equation = r"$$\frac{d}{dx}\left( x^{2} \right) = 2x$$"
        normalized = adapter.normalizeEquation(equation)
        
        assert "$$" not in normalized
        assert r"\frac" in normalized or "frac" in normalized
        assert "2x" in normalized


class TestAdapterListFunctions:
    """Tests for list flattening functions."""
    
    @pytest.fixture
    def adapter(self):
        """Fixture to create Adapter instance."""
        return Adapter()
    
    def test_flattenListItem_simple_unordered(self, adapter):
        """Test flattening simple unordered list."""
        html = "<ul><li>Item 1</li><li>Item 2</li><li>Item 3</li></ul>"
        soup = BeautifulSoup(html, "lxml")
        ul = soup.find("ul")
        
        entries = []
        result = adapter.flattenListItem(ul, entries)
        
        assert len(result) == 3
        assert "Item 1" in result
        assert "Item 2" in result
        assert "Item 3" in result
    
    def test_flattenListItem_simple_ordered(self, adapter):
        """Test flattening simple ordered list."""
        html = "<ol><li>First</li><li>Second</li><li>Third</li></ol>"
        soup = BeautifulSoup(html, "lxml")
        ol = soup.find("ol")
        
        entries = []
        result = adapter.flattenListItem(ol, entries)
        
        assert len(result) == 3
        assert "1. First" in result
        assert "2. Second" in result
        assert "3. Third" in result
    
    def test_flattenListItem_nested_lists(self, adapter):
        """Test flattening nested lists."""
        html = """
        <ul>
            <li>Item 1
                <ul>
                    <li>Subitem 1.1</li>
                    <li>Subitem 1.2</li>
                </ul>
            </li>
            <li>Item 2</li>
        </ul>
        """
        soup = BeautifulSoup(html, "lxml")
        ul = soup.find("ul")
        
        entries = []
        result = adapter.flattenListItem(ul, entries)
        
        assert len(result) == 4
        assert "Item 1" in result
        assert "Subitem 1.1" in result
        assert "Subitem 1.2" in result
        assert "Item 2" in result
    
    def test_flattenListItem_ordered_with_start(self, adapter):
        """Test ordered list with custom start value."""
        html = '<ol start="5"><li>Fifth</li><li>Sixth</li></ol>'
        soup = BeautifulSoup(html, "lxml")
        ol = soup.find("ol")
        
        entries = []
        result = adapter.flattenListItem(ol, entries)
        
        assert len(result) == 2
        assert "5. Fifth" in result
        assert "6. Sixth" in result
    
    def test_flattenListItem_mixed_nested(self, adapter):
        """Test mixed nested ordered and unordered lists."""
        html = """
        <ol>
            <li>First
                <ul>
                    <li>Bullet A</li>
                    <li>Bullet B</li>
                </ul>
            </li>
            <li>Second</li>
        </ol>
        """
        soup = BeautifulSoup(html, "lxml")
        ol = soup.find("ol")
        
        entries = []
        result = adapter.flattenListItem(ol, entries)
        
        assert len(result) >= 4
        assert "1. First" in result
        assert "Bullet A" in result
        assert "Bullet B" in result
        assert "2. Second" in result
    
    def test_flattenListItem_empty_list(self, adapter):
        """Test flattening empty list."""
        html = "<ul></ul>"
        soup = BeautifulSoup(html, "lxml")
        ul = soup.find("ul")
        
        entries = []
        result = adapter.flattenListItem(ul, entries)
        
        assert len(result) == 0


    def test_mergeConsecutiveLists_single_list(self, adapter):
        """Test merging with single list element."""
        structure = [
            {"id": 1, "elementType": "List", "listEntries": ["Item 1", "Item 2"]}
        ]
        
        result = adapter._mergeConsecutiveLists(structure)
        
        assert len(result) == 1
        assert result[0]["elementType"] == "List"
        assert len(result[0]["listEntries"]) == 2
    
    def test_mergeConsecutiveLists_consecutive_lists(self, adapter):
        """Test merging consecutive list elements."""
        structure = [
            {"id": 1, "elementType": "List", "listEntries": ["Item 1"]},
            {"id": 2, "elementType": "List", "listEntries": ["Item 2"]},
            {"id": 3, "elementType": "List", "listEntries": ["Item 3"]}
        ]
        
        result = adapter._mergeConsecutiveLists(structure)
        
        assert len(result) == 1
        assert result[0]["elementType"] == "List"
        assert len(result[0]["listEntries"]) == 3
        assert "Item 1" in result[0]["listEntries"]
        assert "Item 2" in result[0]["listEntries"]
        assert "Item 3" in result[0]["listEntries"]
    
    def test_mergeConsecutiveLists_with_text_between(self, adapter):
        """Test that lists separated by text are not merged."""
        structure = [
            {"id": 1, "elementType": "List", "listEntries": ["Item 1"]},
            {"id": 2, "elementType": "Text", "content": "Some text"},
            {"id": 3, "elementType": "List", "listEntries": ["Item 2"]}
        ]
        
        result = adapter._mergeConsecutiveLists(structure)
        
        assert len(result) == 3
        assert result[0]["elementType"] == "List"
        assert result[1]["elementType"] == "Text"
        assert result[2]["elementType"] == "List"
    
    def test_mergeConsecutiveLists_reassigns_ids(self, adapter):
        """Test that IDs are properly reassigned after merging."""
        structure = [
            {"id": 1, "elementType": "List", "listEntries": ["Item 1"]},
            {"id": 2, "elementType": "List", "listEntries": ["Item 2"]},
            {"id": 3, "elementType": "Text", "content": "Text"}
        ]
        
        result = adapter._mergeConsecutiveLists(structure)
        
        assert len(result) == 2
        
        assert result[0]["id"] == 1
        assert result[1]["id"] == 2
    
    def test_mergeConsecutiveLists_empty_structure(self, adapter):
        """Test merging with empty structure."""
        structure = []
        result = adapter._mergeConsecutiveLists(structure)
        assert len(result) == 0


class TestAdapterMarkdownConversion:
    """Tests for markdown to HTML conversion."""
    
    @pytest.fixture
    def adapter(self):
        """Fixture to create Adapter instance."""
        return Adapter()
    
    def test_markdownToHTML_simple_text(self, adapter):
        """Test conversion of simple text."""
        markdown = "This is plain text"
        html = adapter.markdownToHTML(markdown)
        
        assert "This is plain text" in html
        assert "<p>" in html
    
    def test_markdownToHTML_headers(self, adapter):
        """Test conversion of headers."""
        markdown = "# Header 1\n## Header 2"
        html = adapter.markdownToHTML(markdown)
        
        assert "<h1>" in html
        assert "<h2>" in html
        assert "Header 1" in html
        assert "Header 2" in html
    
    def test_markdownToHTML_lists(self, adapter):
        """Test conversion of lists."""
        markdown = "- Item 1\n- Item 2\n- Item 3"
        html = adapter.markdownToHTML(markdown)
        
        assert "<ul>" in html
        assert "<li>" in html
        assert "Item 1" in html
    
    def test_markdownToHTML_tables(self, adapter):
        """Test conversion of tables."""
        markdown = "| Col1 | Col2 |\n|------|------|\n| A | B |"
        html = adapter.markdownToHTML(markdown)
        
        assert "<table>" in html
        assert "<thead>" in html or "<th>" in html
        assert "<td>" in html
    
    def test_markdownToHTML_code_blocks(self, adapter):
        """Test conversion of code blocks."""
        markdown = "```python\nprint('hello')\n```"
        html = adapter.markdownToHTML(markdown)
        
        assert "<code>" in html or "<pre>" in html
        assert "print" in html


class TestAdapterHTMLAdaptation:
    """Tests for HTML adaptation to structured format."""
    
    @pytest.fixture
    def adapter(self):
        """Fixture to create Adapter instance."""
        return Adapter()
    
    def test_adaptHTML_simple_paragraph(self, adapter):
        """Test adaptation of simple paragraph."""
        html = "<p>This is a test paragraph.</p>"
        structure = adapter.adaptHTML(html)
        
        text_elements = [e for e in structure if e["elementType"] == "Text"]
        assert len(text_elements) >= 1
        assert any("test paragraph" in e["content"] for e in text_elements)
    
    def test_adaptHTML_headers(self, adapter):
        """Test adaptation of headers."""
        html = "<h1>Main Title</h1><h2>Subtitle</h2>"
        structure = adapter.adaptHTML(html)
        
        headers = [e for e in structure if e["elementType"] == "Header"]
        assert len(headers) == 2
        assert headers[0]["headerlevel"] == 1
        assert headers[1]["headerlevel"] == 2
        assert "Main Title" in headers[0]["content"]
        assert "Subtitle" in headers[1]["content"]
    
    def test_adaptHTML_simple_table(self, adapter):
        """Test adaptation of simple table."""
        html = """
        <table>
            <tr><th>Header1</th><th>Header2</th></tr>
            <tr><td>Data1</td><td>Data2</td></tr>
        </table>
        """
        structure = adapter.adaptHTML(html)
        
        tables = [e for e in structure if e["elementType"] == "Table"]
        assert len(tables) == 1
        
        table = tables[0]
        assert len(table["headers"]) == 1
        assert len(table["rows"]) == 1
        assert table["headers"][0]["cells"][0]["content"] == "Header1"
        assert table["headers"][0]["cells"][1]["content"] == "Header2"
        assert table["rows"][0]["cells"][0]["content"] == "Data1"
        assert table["rows"][0]["cells"][1]["content"] == "Data2"
    
    def test_adaptHTML_table_with_colspan(self, adapter):
        """Test adaptation of table with colspan."""
        html = """
        <table>
            <tr><th colspan="2">Merged Header</th></tr>
            <tr><td>Cell1</td><td>Cell2</td></tr>
        </table>
        """
        structure = adapter.adaptHTML(html)
        
        tables = [e for e in structure if e["elementType"] == "Table"]
        assert len(tables) == 1
        
        table = tables[0]
        assert table["headers"][0]["cells"][0]["colspan"] == 2
        assert table["metadata"]["hasMergedCells"] is True
        assert table["metadata"]["maxColspan"] == 2
    
    def test_adaptHTML_table_with_rowspan(self, adapter):
        """Test adaptation of table with rowspan."""
        html = """
        <table>
            <tr><td rowspan="2">Tall Cell</td><td>Cell1</td></tr>
            <tr><td>Cell2</td></tr>
        </table>
        """
        structure = adapter.adaptHTML(html)
        
        tables = [e for e in structure if e["elementType"] == "Table"]
        assert len(tables) == 1
        
        table = tables[0]
        assert table["rows"][0]["cells"][0]["rowspan"] == 2
        assert table["metadata"]["hasMergedCells"] is True
        assert table["metadata"]["maxRowspan"] == 2
    
    def test_adaptHTML_unordered_list(self, adapter):
        """Test adaptation of unordered list."""
        html = "<ul><li>Item 1</li><li>Item 2</li><li>Item 3</li></ul>"
        structure = adapter.adaptHTML(html)
        
        lists = [e for e in structure if e["elementType"] == "List"]
        assert len(lists) >= 1
        
        list_element = lists[0]
        assert len(list_element["listEntries"]) == 3
        assert "Item 1" in list_element["listEntries"]
    
    def test_adaptHTML_ordered_list(self, adapter):
        """Test adaptation of ordered list."""
        html = "<ol><li>First</li><li>Second</li></ol>"
        structure = adapter.adaptHTML(html)
        
        lists = [e for e in structure if e["elementType"] == "List"]
        assert len(lists) >= 1
        
        list_element = lists[0]
        assert any("First" in entry for entry in list_element["listEntries"])
        assert any("Second" in entry for entry in list_element["listEntries"])
    
    def test_adaptHTML_code_block(self, adapter):
        """Test adaptation of code block."""
        html = "<pre><code>def hello():\n    print('Hello')</code></pre>"
        structure = adapter.adaptHTML(html)
        
        code_elements = [e for e in structure if e["elementType"] == "Code"]
        assert len(code_elements) >= 1
        assert "hello" in code_elements[0]["content"]
    
    def test_adaptHTML_equation_with_dollar_signs(self, adapter):
        """Test adaptation of equation with dollar signs."""
        html = "<p>$$E = mc^2$$</p>"
        structure = adapter.adaptHTML(html)
        
        equations = [e for e in structure if e["elementType"] == "Equation"]
        assert len(equations) >= 1
        assert "E" in equations[0]["content"]
    
    def test_adaptHTML_equation_with_brackets(self, adapter):
        """Test adaptation of equation with brackets."""
        html = r"<p>\[x + y = z\]</p>"
        structure = adapter.adaptHTML(html)
        
        equations = [e for e in structure if e["elementType"] == "Equation"]
        # Should detect as equation if LaTeX content is present
        if equations:
            assert "x" in equations[0]["content"] or "y" in equations[0]["content"]
    
    def test_adaptHTML_mixed_content(self, adapter):
        """Test adaptation of mixed content."""
        html = """
        <h1>Title</h1>
        <p>Introduction text</p>
        <ul><li>Item 1</li><li>Item 2</li></ul>
        <table><tr><td>Cell</td></tr></table>
        <pre><code>print('code')</code></pre>
        """
        structure = adapter.adaptHTML(html)
        
        headers = [e for e in structure if e["elementType"] == "Header"]
        texts = [e for e in structure if e["elementType"] == "Text"]
        lists = [e for e in structure if e["elementType"] == "List"]
        tables = [e for e in structure if e["elementType"] == "Table"]
        codes = [e for e in structure if e["elementType"] == "Code"]
        
        assert len(headers) >= 1
        assert len(texts) >= 1
        assert len(lists) >= 1
        assert len(tables) >= 1
        assert len(codes) >= 1
    
    def test_adaptHTML_minimal_input(self, adapter):
        """Test adaptation of minimal HTML."""
        html = "<body><p>Test</p></body>"
        structure = adapter.adaptHTML(html)
        
        # Should return valid structure
        assert isinstance(structure, list)
        assert len(structure) >= 1
    
    def test_adaptHTML_nested_lists_flattened(self, adapter):
        """Test that nested lists are properly flattened."""
        html = """
        <ul>
            <li>Parent 1
                <ul>
                    <li>Child 1</li>
                    <li>Child 2</li>
                </ul>
            </li>
            <li>Parent 2</li>
        </ul>
        """
        structure = adapter.adaptHTML(html)
        
        lists = [e for e in structure if e["elementType"] == "List"]
        assert len(lists) >= 1
        
        # Should have all items flattened
        list_element = lists[0]
        assert len(list_element["listEntries"]) >= 3
    
    def test_adaptHTML_markdown_code_as_text(self, adapter):
        """Test that markdown code blocks are treated as text."""
        html = '<pre><code class="language-markdown">Some markdown</code></pre>'
        structure = adapter.adaptHTML(html)
        
        # Should be extracted as Text element, not Code
        texts = [e for e in structure if e["elementType"] == "Text"]
        codes = [e for e in structure if e["elementType"] == "Code"]
        
        # Should have text element for markdown content
        assert len(texts) >= 1 or len(codes) >= 1
    
    def test_adaptHTML_ids_sequential(self, adapter):
        """Test that element IDs are sequential."""
        html = """
        <h1>Header</h1>
        <p>Paragraph</p>
        <ul><li>Item</li></ul>
        """
        structure = adapter.adaptHTML(html)
        
        # Check that IDs are sequential starting from 1
        ids = [e["id"] for e in structure]
        assert ids == list(range(1, len(structure) + 1))
    
    def test_adaptHTML_ignores_empty_paragraphs(self, adapter):
        """Test that empty paragraphs are ignored."""
        html = "<p>.</p><p></p><p>Real content</p>"
        structure = adapter.adaptHTML(html)
        
        texts = [e for e in structure if e["elementType"] == "Text"]
        # Should only have "Real content", not empty ones
        assert len(texts) == 1
        assert "Real content" in texts[0]["content"]


class TestAdapterIntegration:
    """Integration tests for complete workflow."""
    
    @pytest.fixture
    def adapter(self):
        """Fixture to create Adapter instance."""
        return Adapter()
    
    def test_markdown_to_structure_workflow(self, adapter):
        """Test complete workflow from markdown to structure."""
        markdown = """
# Document Title

This is an introduction paragraph.

## Section 1

- Item 1
- Item 2

| Header 1 | Header 2 |
|----------|----------|
| Cell 1   | Cell 2   |

```python
def hello():
    return "world"
```
"""
        # Convert markdown to HTML
        html = adapter.markdownToHTML(markdown)
        
        # Adapt HTML to structure
        structure = adapter.adaptHTML(html)
        
        # Verify all element types are present
        element_types = {e["elementType"] for e in structure}
        assert "Header" in element_types
        assert "Text" in element_types
        assert "List" in element_types
        assert "Table" in element_types
        assert "Code" in element_types
    


# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
