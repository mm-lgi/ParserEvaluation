# ElementBench: A Framework for Evaluating PDF Parsers

ElementBench is a framework designed to evaluate PDF parsing tools based on their ability to extract structural elements from PDF documents. The framework assesses how well parsers convert PDFs into machine-readable formats suitable for downstream Large Language Model (LLM) applications, particularly in RAG (Retrieval-Augmented Generation) pipelines.

**NOTE: This is a research prototype, not actively maintained.**

## What is ElementBench?
ElementBench provides a unified methodology to evaluate how well different PDF parsers extract structural elements (text paragraphs, headers, lists, tables, code blocks, equations) from PDF pages. Unlike traditional approaches that focus on bounding box segmentation, this framework evaluates:

- **Content accuracy**: Is the extracted text correct?
- **Structural preservation**: Are semantic elements (tables, lists, headers) properly identified?
- **Robustness**: How consistently does the parser handle different document types?

The framework is **extensible** - designed to accommodate new parsers without modification to the core evaluation pipeline.

## Evaluated Parsers

ElementBench currently evaluates five PDF parsing tools:

| Parser | Type | Approach | License | Notes |
|--------|------|----------|---------|-------|
| **Docling** | Pipeline-based | Rule-based + Layout Models | MIT | IBM Research, open-source |
| **Marker** | Pipeline-based | Surya Layout Model + Optional LLM | GPL-3.0 | datalab.to, requires GPU |
| **LlamaParse** | Pipeline-based | Vision Language Models | Proprietary | LlamaCloud service, API-based |
| **PyMuPDF4LLM** | Rule-based | Text glyph analysis | AGPL | Lightweight, no AI models |
| **VisionParse** | VLM-based | Vision Language Models | MIT | Pure VLM approach (GPT-4o, Gemini, etc.) |

## How Evaluation Works

ElementBench uses a **3-stage evaluation pipeline**:

### 1. Conversion Stage
PDF pages are converted to Markdown by each parser:
```
PDF (BytesIO) → Parser → Markdown Text
```

### 2. Normalization Stage
Markdown is converted to HTML, then adapted to a unified JSON structure:
```
Markdown → HTML (via markdown-it) → JSON Structure
```

The JSON structure represents extracted elements:
```json
{
  "id": 1,
  "elementType": "Text|Header|Table|List|Code|Equation",
  "content": "...",
  "rows": [[...]], // For tables
  "listEntries": [...], // For lists
  "headerlevel": 2 // For headers
}
```

### 3. Evaluation Stage
Extracted structures are compared against manually annotated ground truth using:
- **Levenshtein similarity** (0,7 threshold) for Text/Header/Code elements
- **Jaccard similarity** (0,75 threshold) for Lists and Tables

Metrics computed:
- **Precision**: Correctness of extracted elements
- **Recall**: Completeness of extraction
- **F1-Score**: Harmonic mean of precision and recall
- **TEDS**: Table structure accuracy

## Installation

### Prerequisites
1. **Python 3.11+** is required
2. **PyTorch with CUDA** must be installed first for GPU acceleration:

```bash
# Visit https://pytorch.org/get-started/locally/ and select your configuration
# Example for CUDA 12.8 on Windows:
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
```

### Install ElementBench

Clone the repository and install dependencies:

```bash
git clone https://github.com/mm-lgi/ParserEvalv2.git
cd ParserEvalv2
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
```ini
# LlamaCloud API Key (for LlamaParse)
LLAMACLOUD_API_KEY="your_llamacloud_key"

# Azure OpenAI Endpoints (for Marker, LlamaParse, VisionParse)
MARKER_AZURE_OPENAI_ENDPOINT="https://your-endpoint.openai.azure.com/"
LLAMAPARSE_AZURE_OPENAI_ENDPOINT="https://your-endpoint.openai.azure.com/"
VISIONPARSE_AZURE_OPENAI_ENDPOINT="https://your-endpoint.openai.azure.com/"

# Azure API Keys
MARKER_API_KEY="your_marker_key"
LLAMAPARSE_API_KEY="your_llamaparse_key"
VISIONPARSE_API_KEY="your_visionparse_key"

# Compute Device
TORCH_DEVICE="cuda"  # Options: "cpu", "cuda", "mps"
```

**Note**: Docling and PyMuPDF4LLM do not require API keys as they run entirely locally.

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

To reproduce the thesis evaluation for Docling on the full dataset:

```bash
# Start MLflow server for metric tracking
mlflow ui

# In a new terminal, run evaluation
elementBench ParseSingleParser --Parser DOCLING --subset FinalDataset
```

Results are logged to MLflow (viewable at `http://localhost:5000`) and saved to `outputs/`.

### Programmatic Usage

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

## Dataset Structure

```
dataset/
├── subsets/              # JSONL files with base64-encoded PDFs + ground truth
│   ├── FinalDataset.jsonl
│   ├── FinancialDataset.jsonl
│   └── ...
├── pdfdata/              # Source PDF pages (split from multi-page documents)
│   ├── AnnualReportAccenture/
│   └── ...
├── gtLabels/             # Ground truth JSON structures (manual annotations)
│   ├── AnnualReportAccenture/
│   └── ...
└── RawPDFs/              # Original multi-page source documents
```

Each JSONL record contains:
```json
{
  "FileName": "document/page_001.pdf",
  "PDFPage": "base64_encoded_pdf_bytes",
  "Ground-Truth Structure": [...]
}
```

## Evaluation Metrics

### Element Extraction
- **Text/Headers/Code/Equation**: Levenshtein-Similarity-based-Matching (0,7 threshold) with Unicode normalization
- **Tables**: Jaccard similarity on normalized table rows (0,75 threshold)
- **Lists**: Jaccard similarity on list entries (0,75 threshold)


### Table-Specific Metrics
- **Table Content Accuracy**: Row-by-row fuzzy matching (Precision/Recall/F1)
- **Table Structure Accuracy**: Tree-edit distance (TEDS) on table hierarchy

### Global Metrics
For each element type and parser:
- Precision, Recall, F1-Score
- Parsing duration (seconds)
- Error rates by document type

## Limitations

### Known Issues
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

4. **Markdown Table Limitations**: Parsers using pure Markdown tables (not HTML tables) struggle with complex table structures (merged cells, multi-row spans). The framework configures parsers to use HTML tables when available.


### Performance Considerations

- Evaluations were run on an NVIDIA Quadro T1000 (4GB VRAM). More powerful GPUs will yield faster parsing times.
- LLM-based parsers (Marker, LlamaParse, VisionParse) incur API costs and latency.
- PyMuPDF is the fastest but least accurate for complex layouts.

## Annotation Guidelines

Ground truth annotations follow the [DocLayNet Labeling Guide](https://raw.githubusercontent.com/DS4SD/DocLayNet/main/assets/DocLayNet_Labeling_Guide_Public.pdf) from IBM Research.

Element types:
- **Text**: Body paragraphs
- **Header**: Section titles (levels 1-4)
- **List**: Ordered/unordered lists
- **Table**: Tabular data with row/column structure
- **Code**: Code blocks
- **Equation**: Mathematical formulas in LaTeX

## Document Types

The dataset covers 6 document domains:
- **Financial**: Annual reports (Accenture, BMW, Microsoft, Tesla, etc.)
- **Legal**: Court rulings, legal statutes
- **Visual**: Brochures, magazines, slides
- **Research**: arXiv papers (CS, ML, NLP topics)
- **Technical**: Product datasheets
- **Government**: EU regulatory documents

## Acknowledgments

- Built on top of Docling, Marker, LlamaParse, PyMuPDF, and VisionParse
- Annotation guidelines adapted from IBM's DocLayNet project
- Evaluation metrics inspired by document understanding benchmarks

---

**For questions or issues, please open a GitHub issue or contact the maintainers.** 