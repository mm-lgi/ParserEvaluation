# ElementBench: A Framework for Evaluating PDF Parsers

ElementBench is a framework designed to evaluate PDF parsing tools based on their ability to extract structural elements from PDF documents. The framework assesses how well parsers convert PDFs into machine-readable formats suitable for downstream Large Language Model (LLM) applications, particularly in RAG (Retrieval-Augmented Generation) pipelines.

**NOTE: This is a research prototype, not actively maintained.**

- **Content accuracy**: Is the extracted text correct?
- **Structural preservation**: Are semantic elements (tables, lists, headers) properly identified?
- **Robustness**: How consistently does the parser handle different document types?

The framework is **extensible** - designed to accommodate new parsers without modification to the core evaluation pipeline.

## How Evaluation Works

ElementBench uses a **3-stage evaluation pipeline**:

### 1. Conversion Stage
PDF pages are converted to Markdown by each parser:
```
PDF (BytesIO) → Parser → Markdown Text
```

### 2. Normalization Stage
Markdown is converted to HTML, then adapted to a unified JSON structure (Explained in Dataset-Section):
```
Markdown → HTML (via markdown-it) → JSON Structure
```

### 3. Evaluation Stage
Extracted structures are compared against manually annotated ground truth using:
- **Levenshtein similarity** (0,7 threshold) for Text/Header/Code elements
- **Jaccard similarity** (0,75 threshold) for Lists and Tables

### Performance Metrics computed:
- **Precision**: Correctness of extracted elements
- **Recall**: Completeness of extraction
- **F1-Score**: Harmonic mean of precision and recall
- **TEDS**: Table structure accuracy

### Similarity-Metrics computed:
- **Text/Code/Equation**: Levenshtein-Similarity-based-Matching (0,7 threshold) with Unicode normalization
- **Tables**: Jaccard similarity on normalized table rows (0,75 threshold)
- **Lists**: Jaccard similarity on list entries (0,75 threshold)


## Installation

### Prerequisites
1. **Python 3.11+** is required
2. **PyTorch with CUDA** must be installed first for GPU acceleration. For installation instructions, visit the [PyTorch Get Started page](https://pytorch.org/get-started/locally/) and select your configuration. Example for CUDA 12.8 on Windows:

```bash
# Visit https://pytorch.org/get-started/locally/ and select your configuration
# Example for CUDA 12.8 on Windows:
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
```

### Install ElementBench

Clone the repository and install dependencies:

```bash
git clone https://github.com/mm-lgi/ParserEvaluation.git
cd ParserEvaluation
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e .
```

Optionally, install VisionParse support:
```bash
pip install -e ".[vision-parse]"
```

### Configure API Keys

Some parsers, as configured for the thesis-evaluation, require API keys for LLM services. Copy the example environment file and add your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your keys:

**Note**: Docling and PyMuPDF4LLM do not require API keys as they run entirely locally.

## Dataset:
In order to evaluate the parsers, a structured dataset is needed. The dataset is organized as follows:

```
dataset/
├── subsets/              # JSONL files with base64-encoded PDFs + ground truth
│   ├── FinalDataset.jsonl
│   ├── FinancialDataset.jsonl
│   └── ...
├── pdfdata/              # Source PDF pages (split from multi-page documents)
│   ├── AnnualReportAccenture/
│   │   ├──── AnnualReportAccenture-1.pdf
│   │   └──── ...
├── gtLabels/             # Ground truth JSON structures (manual annotations)
│   ├── AnnualReportAccenture/
│   │   ├──── AnnualReportAccenture-1.json
│   │   └──── ...
└── RawPDFs/              # Original multi-page source documents
```
To use the dataset simply place the dataset-folder in the root of the repository. The evaluation pipeline will automatically load the JSONL files from `dataset/subsets/` and use the base64-encoded PDFs and ground truth structures for evaluation.

Each JSONL record contains:
```json
[
  {
    "id": 1,
    "elementType": "Header",
    "content": "Section Title",
    "headerlevel": 2
  },
  {
    "id": 2,
    "elementType": "Text",
    "content": "Paragraph text..."
  },
  {
    "id": 3,
    "elementType": "Table",
    "headers": [
      {
        "rowindex": 0,
        "cells": [
        {
          "content": "Header 1",
          "colspan": 2,
          "rowspan": 1
        }
        ]
      }
    ],
    "rows": [
      {
        "rowindex": 1,
        "cells": [
        {
          "content": "Cell 1",
          "colspan": 1,
          "rowspan": 1
        },
        {
          "content": "Cell 2",
          "colspan": 1,
          "rowspan": 1
        },
        ]
      }
    ],
    "metadata": {
      "hasMergedCells": true,
      "maxColspan": 2,
      "maxRowspan": 1,
      "numRows": 2,
      "numCols": 2
    }
  },
  {
    "id": 4,
    "elementType": "List",
    "listEntries": ["Item 1", "Item 2", "Item 3"]
  }
]
```
To create your own dataset, split your multi-page PDFs into single pages, annotate the structure of each page according to the guidelines in `dataset/gtLabels/`, and create a JSONL file in `dataset/subsets/` with base64-encoded PDFs and corresponding ground truth structures.

The Framework offers CLI-Tools for dataset creation (not for annotation)
```bash
# Split multi-page PDFs stored in dataset/RawPDFs/ into single pages and save to dataset/pdfdata/
# Provide name of the file as argument
elementBench SplitPDFs --filenames AnnualReportAccenture
```

After annotating the pages you can use the following CLI-Tool to create the JSONL file for evaluation:
```bash
# First validate if all Annotations have a corresponding PDF page.
elementBench ValidateDataset
# Create JSONL file in dataset/subsets/ from annotated pages in dataset/pdfdata/ and dataset/gtLabels/
# Only annotated pages with corresponding PDFs will be included in the JSONL file.
# Provide name of the subset as argument (e.g. "FinancialDataset")
elementBench BuildDataset --output FinancialDataset
```

## Usage

### Command Line Interface

ElementBench provides a CLI for running the thesis-evaluations:

```bash
elementBench ParseSingleParser --Parser <PARSER_NAME> --subset <SUBSET_NAME>
```

**Available Parsers:**
- `DOCLING`
- `MARKER`
- `LLAMAPARSE`
- `PYMUPDF`
- `VISIONPARSE`

**Available Subsets** (located in `dataset/subsets/`):
- `FinalDataset` - Complete evaluation dataset from thesis
- `FinancialDataset` - Annual reports
- `GovernmentLegalDataset` - Court rulings and legal documents
- `ResearchDataset` - arXiv research papers
- `TechnicalDataset` - Technical datasheets

### Example: Reproduce Thesis Evaluation

To reproduce the thesis evaluation on the full dataset:

***Note: Keep in mind that evaluation-results may vary as learning-based approaches produce varying outputs due to their non-determinism.***

```bash
# Start MLflow server for metric tracking
mlflow ui

# In a new terminal, run evaluation
elementBench ParseSingleParser --Parser PYMUPDF --subset FinalDataset
elementBench ParseSingleParser --Parser DOCLING --subset FinalDataset
elementBench ParseSingleParser --Parser LLAMAPARSE --subset FinalDataset
elementBench ParseSingleParser --Parser MARKER --subset FinalDataset
elementBench ParseSingleParser --Parser VISIONPARSE --subset FinalDataset
```

Results are logged to MLflow (viewable at `http://localhost:5000`) and saved to `outputs/`.

### Programmatic Usage

#### Extend with your own parser
To add a new parser, create a new converter class in `src/Converter/` that implements the `convert` method.

```python
from src.Converter import BaseConverter, ConversionError
from src.Adapter import Adapter
from src.Evaluator import Evaluator
from src.Runner import Runner
from io import BytesIO

class MyParserConverter(BaseConverter):
    def __init__(self):
        super().__init__(parserName="MYCONVERTER")
    def convert(self, pdfbytes: BytesIO, filename: str) -> str:
        markdownText = ""
        try:
            outputDir = self._createOutputDir(filename=filename)
            #Create a temporary file for the PDF bytes if Parser does not support direct byte input
            tempPath = self._createTempFile(pdfbytes=pdfbytes)
            # Implement conversion logic to Markdown
            mdFilePath = outputDir / f"{filename.replace('.pdf', '')}.md"

            with open(mdFilePath, "w", encoding="utf-8") as f:
                f.write(markdownText)
            return markdownText
        except Exception as e:
            self.logger.error(f"Error during MyParser conversion: {e}")
            raise ConversionError(self.parserName, e, "DOCLING_CONVERSION")
        finally:
            self._cleanUpTempfile(tempPath=tempPath)

if __name__ == "__main__":
    conv = MyParserConverter()
    adp = Adapter()
    eval = Evaluator()
    runner = Runner(converter = conv, subsetName="FinancialDataset", experimentName="MyConverterResults")
    runner.runSingleParserEval()
```

```python
from src.Converter import DoclingConverter
from src.Adapter import Adapter
from src.Evaluator import Evaluator
from io import BytesIO

# Load PDF
with open("page.pdf", "rb") as f:
    pdf_bytes = BytesIO(f.read())

# Convert
converter = DoclingConverter()
markdown = converter.convert(pdf_bytes, "page.pdf")

# Adapt to structure
adapter = Adapter()
html = adapter.markdownToHTML(markdown)
structure = adapter.adaptHTML(html)

# Evaluate (requires ground truth structure)
evaluator = Evaluator()
results = evaluator.evaluateTextelementExtraction(structure, ground_truth)
print(f"F1-Score: {results['F1-Score']}")
```

## Known Issues
1. **Greedy Element Matching**: The evaluator uses sequential greedy matching with a 95% similarity threshold. While high thresholds minimize mismatches, globally optimal matching (e.g., Hungarian algorithm) would be more accurate but was not implemented due to time constraints.

2. **Header/Footer Handling**: Parser behaviors differ:
   - Docling removes all headers/footers automatically
   - Marker/LlamaParse can be configured to remove them
   - PyMuPDF/VisionParse always include them
   
   The dataset excludes header/footer annotations to normalize evaluation.

3. **Diagram/Chart Handling**: Different strategies:
   - Marker/Docling extract diagrams as images
   - LlamaParse converts diagrams to tables (VLM-analyzed)
   
   Pages with charts/diagrams were excluded from the thesis dataset.

## Annotation Guidelines

Ground truth annotations follow the [DocLayNet Labeling Guide](https://raw.githubusercontent.com/DS4SD/DocLayNet/main/assets/DocLayNet_Labeling_Guide_Public.pdf) from IBM Research.

## Acknowledgments

- Built on top of Docling, Marker, LlamaParse, PyMuPDF, and VisionParse
- Annotation guidelines adapted from IBM's DocLayNet project
- Evaluation metrics inspired by document understanding benchmarks