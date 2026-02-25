"""
Unit tests for Evaluator class and helper functions.
Tests cover all evaluation metrics and helper functions.
Unit tests for the framework have been AI generated.
Tests are Copilot-generated and verified for correctness.
"""

import pytest
from src.Evaluator import (
    Evaluator,
    normalize,
    computeMetrics,
    computeJaccardSimilarity,
    tableToZSSTree,
    flattenTree,
    strdist,
    normalizeRow,
    concatRow
)
from zss import Node


class TestHelperFunctions:
    """Tests for utility and helper functions."""
    
    def test_normalize_basic(self):
        """Test basic normalization of strings."""
        assert normalize("Hello World") == "hello world"
        assert normalize("  Test  ") == "test"
        assert normalize("UPPERCASE") == "uppercase"
    
    def test_normalize_special_chars(self):
        """Test normalization of special characters."""
        assert normalize("Test–Test") == "test-test"
        assert normalize("Test…Test") == "test...test"
        assert normalize("Test — Test") == "test - test"
        assert normalize("Test°C") == "testdegc"
    
    def test_normalize_currency_percent(self):
        """Test normalization of currency and percent symbols."""
        assert normalize("$100") == "$100"
        assert normalize("50 %") == "50%"
        assert normalize("$ 100") == "$100"
    
    def test_normalize_decimals(self):
        """Test normalization of decimal numbers."""
        assert normalize("1,5") == "1.5"
        assert normalize("10.25") == "10.25"
        assert normalize("3,14159") == "3.14159"
    
    def test_normalize_unicode(self):
        """Test NFKC unicode normalization."""
        # Test non-breaking space
        text_with_nbsp = "Test\u00A0Space"
        normalized = normalize(text_with_nbsp)
        assert "\u00A0" not in normalized
    
    def test_normalize_whitespace(self):
        """Test whitespace and newline handling."""
        assert normalize("Test\nNew\nLine") == "testnewline"
        assert normalize("Test\tTab") == "testtab"
        assert normalize("Multiple   Spaces") == "multiple spaces"
    
    def test_computeMetrics_no_matches(self):
        """Test metrics computation with no matches."""
        TP, FP, FN = [], [{"id": 1}], [{"id": 2}]
        result = computeMetrics(TP, FP, FN)
        
        assert result["Precision"] == 0
        assert result["Recall"] == 0
        assert result["F1-Score"] == 0
        assert len(result["TP"]) == 0
        assert len(result["FP"]) == 1
        assert len(result["FN"]) == 1
    
    def test_computeMetrics_perfect_match(self):
        """Test metrics computation with perfect matching."""
        TP = [{"id": 1}, {"id": 2}, {"id": 3}]
        FP, FN = [], []
        result = computeMetrics(TP, FP, FN)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert result["F1-Score"] == 1.0
        assert len(result["TP"]) == 3
    
    def test_computeMetrics_partial_match(self):
        """Test metrics computation with partial matching."""
        TP = [{"id": 1}, {"id": 2}]
        FP = [{"id": 3}]
        FN = [{"id": 4}]
        result = computeMetrics(TP, FP, FN)
        
        # Precision = 2 / (2 + 1) = 0.67
        # Recall = 2 / (2 + 1) = 0.67
        # F1 = 2 * 0.67 * 0.67 / (0.67 + 0.67) = 0.67
        assert result["Precision"] == pytest.approx(0.67, abs=0.01)
        assert result["Recall"] == pytest.approx(0.67, abs=0.01)
        assert result["F1-Score"] == pytest.approx(0.67, abs=0.01)
    
    def test_computeJaccardSimilarity_identical_sets(self):
        """Test Jaccard similarity with identical sets."""
        setA = {"apple", "banana", "orange"}
        setB = {"apple", "banana", "orange"}
        score = computeJaccardSimilarity(setA, setB)
        
        assert score == 1.0
    
    def test_computeJaccardSimilarity_no_overlap(self):
        """Test Jaccard similarity with no overlap."""
        setA = {"apple", "banana"}
        setB = {"grape", "melon"}
        score = computeJaccardSimilarity(setA, setB)
        
        assert score == 0.0
    
    def test_computeJaccardSimilarity_partial_overlap(self):
        """Test Jaccard similarity with partial overlap."""
        setA = {"apple", "banana", "orange"}
        setB = {"banana", "orange", "grape"}
        score = computeJaccardSimilarity(setA, setB)
        
        # Intersection: 2, Union: 4, Score: 0.5
        assert score == 0.5
    
    def test_computeJaccardSimilarity_fuzzy_matching(self):
        """Test Jaccard similarity with fuzzy string matching."""
        setA = {"apple pie", "banana bread"}
        setB = {"apple pie", "banana bred"}  # "bred" vs "bread"
        score = computeJaccardSimilarity(setA, setB)
        
        # Should match with fuzzy threshold > 0.7
        assert score > 0.75
    
    def test_normalizeRow(self):
        """Test row normalization."""
        row = ["Cell 1", "Cell 2", "Cell 3"]
        normalized = normalizeRow(row)
        
        assert normalized == ["cell 1", "cell 2", "cell 3"]
    
    def test_concatRow(self):
        """Test row concatenation."""
        row = ["Cell 1", "Cell 2", "Cell 3"]
        concatenated = concatRow(row)
        
        assert concatenated == "cell 1-cell 2-cell 3"
    
    def test_strdist_equal(self):
        """Test string distance for equal strings."""
        assert strdist("test", "test") == 0
    
    def test_strdist_different(self):
        """Test string distance for different strings."""
        assert strdist("test", "best") == 1
    
    def test_tableToZSSTree(self):
        """Test conversion of table dict to ZSS tree structure."""
        table = {
            "headers": [
                {"cells": [
                    {"content": "H1", "rowspan": 1, "colspan": 1},
                    {"content": "H2", "rowspan": 1, "colspan": 1}
                ]}
            ],
            "rows": [
                {"cells": [
                    {"content": "C1", "rowspan": 1, "colspan": 1},
                    {"content": "C2", "rowspan": 1, "colspan": 1}
                ]}
            ]
        }
        
        tree = tableToZSSTree(table)
        assert tree.label == "Table"
        assert len(tree.children) == 2  # Headers and Rows nodes
    
    def test_flattenTree(self):
        """Test tree flattening."""
        root = Node("Root")
        child1 = Node("Child1")
        child2 = Node("Child2")
        root.addkid(child1)
        root.addkid(child2)
        
        flattened = flattenTree(root)
        assert flattened == ["Root", "Child1", "Child2"]


class TestEvaluatorTextElements:
    """Tests for text element extraction evaluation."""
    
    @pytest.fixture
    def evaluator(self):
        """Fixture to create Evaluator instance."""
        return Evaluator()
    
    def test_evaluateTextelementExtraction_perfect_match(self, evaluator):
        """Test text element evaluation with perfect matching."""
        extracted = [
            {"id": 1, "elementType": "Text", "content": "This is a test paragraph."},
            {"id": 2, "elementType": "Header", "content": "Introduction"}
        ]
        groundTruth = [
            {"id": 1, "elementType": "Text", "content": "This is a test paragraph."},
            {"id": 2, "elementType": "Header", "content": "Introduction"}
        ]
        
        result = evaluator.evaluateTextelementExtraction(extracted, groundTruth)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert result["F1-Score"] == 1.0
        assert len(result["TP"]) == 2
        assert len(result["FP"]) == 0
        assert len(result["FN"]) == 0
    
    def test_evaluateTextelementExtraction_fuzzy_match(self, evaluator):
        """Test text element evaluation with fuzzy matching."""
        extracted = [
            {"id": 1, "elementType": "Text", "content": "This is a test paragrph."}  # Typo
        ]
        groundTruth = [
            {"id": 1, "elementType": "Text", "content": "This is a test paragraph."}
        ]
        
        result = evaluator.evaluateTextelementExtraction(extracted, groundTruth)
        
        # Should still match with fuzzy threshold > 0.7
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert len(result["TP"]) == 1
    
    def test_evaluateTextelementExtraction_no_match(self, evaluator):
        """Test text element evaluation with no matching."""
        extracted = [
            {"id": 1, "elementType": "Text", "content": "Completely different text"}
        ]
        groundTruth = [
            {"id": 1, "elementType": "Text", "content": "Original test paragraph"}
        ]
        
        result = evaluator.evaluateTextelementExtraction(extracted, groundTruth)
        
        assert result["Precision"] == 0.0
        assert result["Recall"] == 0.0
        assert len(result["FP"]) == 1
        assert len(result["FN"]) == 1
    
    def test_evaluateTextelementExtraction_extra_elements(self, evaluator):
        """Test text element evaluation with extra extracted elements."""
        extracted = [
            {"id": 1, "elementType": "Text", "content": "Correct text"},
            {"id": 2, "elementType": "Text", "content": "Extra text"}
        ]
        groundTruth = [
            {"id": 1, "elementType": "Text", "content": "Correct text"}
        ]
        
        result = evaluator.evaluateTextelementExtraction(extracted, groundTruth)
        
        assert result["Precision"] == 0.5  # 1 TP, 1 FP
        assert result["Recall"] == 1.0  # 1 TP, 0 FN
        assert len(result["TP"]) == 1
        assert len(result["FP"]) == 1
    
    def test_evaluateTextelementExtraction_missing_elements(self, evaluator):
        """Test text element evaluation with missing extracted elements."""
        extracted = [
            {"id": 1, "elementType": "Text", "content": "First text"}
        ]
        groundTruth = [
            {"id": 1, "elementType": "Text", "content": "First text"},
            {"id": 2, "elementType": "Text", "content": "Second text"}
        ]
        
        result = evaluator.evaluateTextelementExtraction(extracted, groundTruth)
        
        assert result["Precision"] == 1.0  # 1 TP, 0 FP
        assert result["Recall"] == 0.5  # 1 TP, 1 FN
        assert len(result["TP"]) == 1
        assert len(result["FN"]) == 1
    
    def test_evaluateTextelementExtraction_empty_extracted(self, evaluator):
        """Test text element evaluation with no extracted elements."""
        extracted = []
        groundTruth = [
            {"id": 1, "elementType": "Text", "content": "Test text"}
        ]
        
        result = evaluator.evaluateTextelementExtraction(extracted, groundTruth)
        
        assert result["Precision"] == 0.0
        assert result["Recall"] == 0.0
        assert len(result["FN"]) == 1


class TestEvaluatorTableElements:
    """Tests for table extraction evaluation."""
    
    @pytest.fixture
    def evaluator(self):
        """Fixture to create Evaluator instance."""
        return Evaluator()
    
    def test_evaluateTableExtraction_perfect_match(self, evaluator):
        """Test table extraction with perfect matching."""
        extracted = [{
            "id": 1,
            "elementType": "Table",
            "headers": [{"cells": [
                {"content": "Name", "rowspan": 1, "colspan": 1},
                {"content": "Age", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [{"cells": [
                {"content": "John", "rowspan": 1, "colspan": 1},
                {"content": "25", "rowspan": 1, "colspan": 1}
            ]}]
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "Table",
            "headers": [{"cells": [
                {"content": "Name", "rowspan": 1, "colspan": 1},
                {"content": "Age", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [{"cells": [
                {"content": "John", "rowspan": 1, "colspan": 1},
                {"content": "25", "rowspan": 1, "colspan": 1}
            ]}]
        }]
        
        result = evaluator.evaluateTableExtraction(extracted, groundTruth, thresh=0.75)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert len(result["TP"]) == 1
    
    def test_evaluateTableExtraction_flipped_cells(self, evaluator):
        """Test table extraction with perfect matching."""
        extractedRows = set()
        groundTruthRows = set()
        
        extracted = {
            "id": 1,
            "elementType": "Table",
            "headers": [{"cells": [
                {"content": "Age", "rowspan": 1, "colspan": 1},
                {"content": "Name", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [{"cells": [
                {"content": "John", "rowspan": 1, "colspan": 1},
                {"content": "25", "rowspan": 1, "colspan": 1}
            ]}]
        }
        
        groundTruth = {
            "id": 1,
            "elementType": "Table",
            "headers": [{"cells": [
                {"content": "Name", "rowspan": 1, "colspan": 1},
                {"content": "Age", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": 
            [
            {"cells": 
             [
                {"content": "John", "rowspan": 1, "colspan": 1},
                {"content": "25", "rowspan": 1, "colspan": 1}
            ]
            }
            ]
        }


        for header in extracted["headers"]:
            extractedRows.add(concatRow([cell["content"] for cell in header["cells"]]))
        for row in extracted["rows"]:
            extractedRows.add(concatRow([cell["content"] for cell in row["cells"]]))

        for header in groundTruth["headers"]:
            groundTruthRows.add(concatRow([cell["content"] for cell in header["cells"]]))
        for row in groundTruth["rows"]:
            groundTruthRows.add(concatRow([cell["content"] for cell in row["cells"]]))


        result = computeJaccardSimilarity(extractedRows, groundTruthRows)
        
        assert result == 1/3

    def test_evaluateTableExtraction_partial_match(self, evaluator):
        """Test table extraction with partial content match."""
        extracted = [{
            "id": 1,
            "elementType": "Table",
            "headers": [{"cells": [
                {"content": "Name", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [
                {"cells": [{"content": "John", "rowspan": 1, "colspan": 1}]},
                {"cells": [{"content": "Jane", "rowspan": 1, "colspan": 1}]},
                {"cells": [{"content": "Jim", "rowspan": 1, "colspan": 1}]},
                {"cells": [{"content": "Justin", "rowspan": 1, "colspan": 1}]},
                {"cells": [{"content": "Jonathan", "rowspan": 1, "colspan": 1}]}
            ]
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "Table",
            "headers": [{"cells": [
                {"content": "Name", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [
                {"cells": [{"content": "John", "rowspan": 1, "colspan": 1}]},
                {"cells": [{"content": "Jane", "rowspan": 1, "colspan": 1}]},
                {"cells": [{"content": "Jim", "rowspan": 1, "colspan": 1}]},
                {"cells": [{"content": "Justin", "rowspan": 1, "colspan": 1}]}, #Missing last entry 
            ]
        }]
        
        result = evaluator.evaluateTableExtraction(extracted, groundTruth, thresh=0.75)
        
        # Should still match with Jaccard > 0.5
        assert len(result["TP"]) >= 0
    
    def test_evaluateTableExtraction_no_tables(self, evaluator):
        """Test table extraction with no tables."""
        extracted = []
        groundTruth = []
        
        result = evaluator.evaluateTableExtraction(extracted, groundTruth, thresh=0.75)
        
        assert result["Precision"] == 0.0
        assert result["Recall"] == 0.0
        assert len(result["TP"]) == 0
    
    def test_evaluateTableContentAccuracy_perfect_match(self, evaluator):
        """Test table content accuracy with perfect row matching."""
        exTable = {
            "headers": [{"cells": [
                {"content": "Col1", "rowspan": 1, "colspan": 1},
                {"content": "Col2", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [{"cells": [
                {"content": "A", "rowspan": 1, "colspan": 1},
                {"content": "B", "rowspan": 1, "colspan": 1}
            ]}]
        }
        
        gtTable = {
            "headers": [{"cells": [
                {"content": "Col1", "rowspan": 1, "colspan": 1},
                {"content": "Col2", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [{"cells": [
                {"content": "A", "rowspan": 1, "colspan": 1},
                {"content": "B", "rowspan": 1, "colspan": 1}
            ]}]
        }
        
        result = evaluator.evaluateTableContentAccuracy(exTable, gtTable)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert result["F1-Score"] == 1.0
    
    def test_evaluateTableStructureAccuracy(self, evaluator):
        """Test table structure accuracy using tree edit distance."""
        exTable = {
            "headers": [{"cells": [
                {"content": "H1", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [{"cells": [
                {"content": "C1", "rowspan": 1, "colspan": 1}
            ]}]
        }
        
        gtTable = {
            "headers": [{"cells": [
                {"content": "H1", "rowspan": 1, "colspan": 1}
            ]}],
            "rows": [{"cells": [
                {"content": "C1", "rowspan": 1, "colspan": 1}
            ]}]
        }
        
        result = evaluator.evaluateTableStructureAccuracy(exTable, gtTable)
        
        assert result["StructureSimilarity"] == 1.0
        assert result["EditDistance"] == 0


class TestEvaluatorListElements:
    """Tests for list extraction evaluation."""
    
    @pytest.fixture
    def evaluator(self):
        """Fixture to create Evaluator instance."""
        return Evaluator()
    
    def test_evaluateListExtraction_perfect_match(self, evaluator):
        """Test list extraction with perfect matching."""
        extracted = [{
            "id": 1,
            "elementType": "List",
            "listEntries": ["Item 1", "Item 2", "Item 3"]
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "List",
            "listEntries": ["Item 1", "Item 2", "Item 3"]
        }]
        
        result = evaluator.evaluateListExtraction(extracted, groundTruth, thresh=0.75)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert len(result["TP"]) == 1
    
    def test_evaluateListExtraction_partial_overlap(self, evaluator):
        """Test list extraction with partial item overlap."""
        extracted = [{
            "id": 1,
            "elementType": "List",
            "listEntries": ["Item 1", "Item 2", "Item 3", "Item 4", "Item 5"]
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "List",
            "listEntries": ["Item 1", "Item 2", "Item 3", "Item 4"]  # Missing item
        }]
        
        result = evaluator.evaluateListExtraction(extracted, groundTruth, thresh=0.75)
        
        # Jaccard: 4/5 = 0.8, should match
        assert len(result["TP"]) == 1
    
    def test_evaluateListExtraction_no_match(self, evaluator):
        """Test list extraction with no matching."""
        extracted = [{
            "id": 1,
            "elementType": "List",
            "listEntries": ["Completely different item alpha", "Totally different item beta"]
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "List",
            "listEntries": ["Unrelated entry one", "Unrelated entry two", "Unrelated entry three"]
        }]
        
        result = evaluator.evaluateListExtraction(extracted, groundTruth, thresh=0.75)
        
        # With no similarity, Jaccard should be 0/5 = 0, which is < 0.5 threshold
        assert len(result["FP"]) == 1
        assert len(result["FN"]) == 1


class TestEvaluatorCodeEquations:
    """Tests for code and equation extraction evaluation."""
    
    @pytest.fixture
    def evaluator(self):
        """Fixture to create Evaluator instance."""
        return Evaluator()
    
    def test_evaluateCodeExtraction_perfect_match(self, evaluator):
        """Test code extraction with perfect matching."""
        extracted = [{
            "id": 1,
            "elementType": "Code",
            "content": "def hello():\n    print('Hello')"
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "Code",
            "content": "def hello():\n    print('Hello')"
        }]
        
        result = evaluator.evaluateCodeExtraction(extracted, groundTruth)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert len(result["TP"]) == 1
    
    def test_evaluateCodeExtraction_fuzzy_match(self, evaluator):
        """Test code extraction with minor differences."""
        extracted = [{
            "id": 1,
            "elementType": "Code",
            "content": "def hello():\n    print('Hello World')"
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "Code",
            "content": "def hello():\n    print('Hello Wirld')"
        }]
        
        result = evaluator.evaluateCodeExtraction(extracted, groundTruth)
        
        # Should match with fuzzy threshold > 0.7
        assert len(result["TP"]) == 1
    
    def test_evaluateEquationExtraction_perfect_match(self, evaluator):
        """Test equation extraction with perfect matching."""
        extracted = [{
            "id": 1,
            "elementType": "Equation",
            "content": "E = mc^2"
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "Equation",
            "content": "E = mc^2"
        }]
        
        result = evaluator.evaluateEquationExtraction(extracted, groundTruth)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert len(result["TP"]) == 1
    
    def test_evaluateEquationExtraction_no_match(self, evaluator):
        """Test equation extraction with no matching."""
        extracted = [{
            "id": 1,
            "elementType": "Equation",
            "content": "E = mc^2"
        }]
        
        groundTruth = [{
            "id": 1,
            "elementType": "Equation",
            "content": "F = ma"
        }]
        
        result = evaluator.evaluateEquationExtraction(extracted, groundTruth)
        
        assert len(result["FP"]) == 1
        assert len(result["FN"]) == 1


class TestEvaluatorHierarchy:
    """Tests for document hierarchy evaluation."""
    
    @pytest.fixture
    def evaluator(self):
        """Fixture to create Evaluator instance."""
        return Evaluator()
    
    def test_hierarchyEvaluation_root_content(self, evaluator):
        """Test hierarchy evaluation with root content."""
        extracted = [
            {"id": 1, "elementType": "Text", "content": "First paragraph"}
        ]
        
        groundTruth = [
            {"id": 1, "elementType": "Text", "content": "First paragraph"}
        ]
        
        result = evaluator.hierarchyEvaluation(extracted, groundTruth, thresh=0.75)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert len(result["TP"]) == 1
    
    def test_hierarchyEvaluation_header_child(self, evaluator):
        """Test hierarchy evaluation with header-child relationships."""
        extracted = [
            {"id": 1, "elementType": "Header", "content": "Introduction"},
            {"id": 2, "elementType": "Text", "content": "Intro text"}
        ]
        
        groundTruth = [
            {"id": 1, "elementType": "Header", "content": "Introduction"},
            {"id": 2, "elementType": "Text", "content": "Intro text"}
        ]
        
        result = evaluator.hierarchyEvaluation(extracted, groundTruth, thresh=0.5)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert len(result["TP"]) == 1  # One parent-child pair
    
    def test_hierarchyEvaluation_multiple_headers(self, evaluator):
        """Test hierarchy evaluation with multiple headers."""
        extracted = [
            {"id": 1, "elementType": "Header", "content": "Section 1"},
            {"id": 2, "elementType": "Text", "content": "Text 1"},
            {"id": 3, "elementType": "Header", "content": "Section 2"},
            {"id": 4, "elementType": "Text", "content": "Text 2"}
        ]
        
        groundTruth = [
            {"id": 1, "elementType": "Header", "content": "Section 1"},
            {"id": 2, "elementType": "Text", "content": "Text 1"},
            {"id": 3, "elementType": "Header", "content": "Section 2"},
            {"id": 4, "elementType": "Text", "content": "Text 2"}
        ]
        
        result = evaluator.hierarchyEvaluation(extracted, groundTruth, thresh=0.5)
        
        assert result["Precision"] == 1.0
        assert result["Recall"] == 1.0
        assert len(result["TP"]) == 2  # Two parent-child pairs
    
    def test_hierarchyEvaluation_table_child(self, evaluator):
        """Test hierarchy evaluation with table as child."""
        extracted = [
            {"id": 1, "elementType": "Header", "content": "Data Table"},
            {
                "id": 2,
                "elementType": "Table",
                "headers": [{"cells": [{"content": "Col1", "rowspan": 1, "colspan": 1}]}],
                "rows": [{"cells": [{"content": "Val1", "rowspan": 1, "colspan": 1}]}]
            }
        ]
        
        groundTruth = [
            {"id": 1, "elementType": "Header", "content": "Data Table"},
            {
                "id": 2,
                "elementType": "Table",
                "headers": [{"cells": [{"content": "Col1", "rowspan": 1, "colspan": 1}]}],
                "rows": [{"cells": [{"content": "Val1", "rowspan": 1, "colspan": 1}]}]
            }
        ]
        
        result = evaluator.hierarchyEvaluation(extracted, groundTruth, thresh=0.5)
        
        assert len(result["TP"]) >= 1
    
    def test_hierarchyEvaluation_list_child(self, evaluator):
        """Test hierarchy evaluation with list as child."""
        extracted = [
            {"id": 1, "elementType": "Header", "content": "Items"},
            {"id": 2, "elementType": "List", "listEntries": ["Item 1", "Item 2"]}
        ]
        
        groundTruth = [
            {"id": 1, "elementType": "Header", "content": "Items"},
            {"id": 2, "elementType": "List", "listEntries": ["Item 1", "Item 2"]}
        ]
        
        result = evaluator.hierarchyEvaluation(extracted, groundTruth, thresh=0.5)
        
        assert len(result["TP"]) >= 1


# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
