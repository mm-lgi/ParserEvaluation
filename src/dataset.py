from typing import Optional
from pathlib import Path
import logging
import base64
import json
import fitz
import os

class DatasetBuilder:
    """
    Copilot-generated Class to build and validate datasets from annotated pages.
    """    
    def __init__(self, gtDir: Path = Path("./dataset/gtLabels"), pdfDir: Path = Path("./dataset/pdfdata")):
        self.gtDir = gtDir
        self.pdfDir = pdfDir
        self.logger = logging.getLogger(__name__)
        
    def discoverAnnotatedPages(self) -> list[dict]:
        """
        Find all .json files in gtLabels and match them with corresponding PDFs.
        
        Supports both flat structure and nested subdirectories.
        
        Returns:
            List of {jsonPath, pdfPath, pageName} dicts
        """
        pages = []
        
        for jsonPath in sorted(self.gtDir.rglob("*.json")):
            relPath = jsonPath.relative_to(self.gtDir)
            
            pdfPath = self.pdfDir / relPath.with_suffix(".pdf")
            
            if pdfPath.exists():
                pages.append({
                    "jsonPath": jsonPath,
                    "pdfPath": pdfPath,
                    "pageName": pdfPath.stem
                })
            else:
                self.logger.warning(f"Missing PDF for: {jsonPath.name} (expected: {pdfPath})")
        
        return pages


    def buildDataset(self, outputName: str,         
                    tags: Optional[dict[str, list[str]]] = None) -> Path:
        """
        Build JSONL dataset from all annotations in gtLabels.
        
        Args:
            outputName: Output filename (without .jsonl extension)
            tags: Optional dict mapping pageName -> list of tags
                If not provided, tags are inferred from subdirectory name
        
        Returns:
            Path to created JSONL file
        """
        pages = self.discoverAnnotatedPages()
        
        if not pages:
            self.logger.warning("No annotated pages found!")
            return None
        
        dataset = []
        
        for idx, page in enumerate(pages, start=1):
            with open(page["jsonPath"], "r", encoding="utf-8") as f:
                gtStructure = json.load(f)
            

            with open(page["pdfPath"], "rb") as f:
                pdfBytes = base64.b64encode(f.read()).decode("utf-8")
            

            if tags and page["pageName"] in tags:
                pageTags = tags[page["pageName"]]
            else:

                parentDir = page["jsonPath"].parent.name
                if parentDir == "gtLabels":  
                    pageTags = ["Untagged"]
                else:
                    pageTags = [parentDir]
            
            record = {
                "PageID": idx,
                "FileName": page["pdfPath"].name,
                "Document-Type": pageTags,
                "Difficulty-Class": ["Medium"],  
                "Ground-Truth Structure": gtStructure,
                "PDFPage": pdfBytes
            }
            
            dataset.append(record)
        
        outputDir = Path("./dataset/subsets")
        outputDir.mkdir(exist_ok=True)
        outputPath = outputDir / f"{outputName}.jsonl"
        
        with open(outputPath, "w", encoding="utf-8") as f:
            for record in dataset:
                f.write(json.dumps(record) + "\n")
        
        self.logger.info(f"Created {outputPath} with {len(dataset)} pages")
        return outputPath


    def validateDataset(self) -> dict:
        """
        Validate that all annotations have corresponding PDFs.
        
        Returns:
            Dict with validation statistics
        """
        allJson = list(self.gtDir.rglob("*.json"))
        matched = 0
        missing = []
        
        for jsonPath in allJson:
            relPath = jsonPath.relative_to(self.gtDir)
            pdfPath = self.pdfDir / relPath.with_suffix(".pdf")
            
            if pdfPath.exists():
                matched += 1
            else:
                missing.append(str(relPath))
        
        return {
            "totalAnnotations": len(allJson),
            "matched": matched,
            "missingPdfs": missing,
            "valid": len(missing) == 0
        }


    def splitPages(self, filenames: list[str]): 
        """Split multi-page PDFs into single pages."""
        for filename in filenames:
            inputPath = Path(f"./dataset/RawPDFs/{filename}.pdf")
            outputDir = Path(f"./dataset/pdfdata/{filename}")
            
            if not inputPath.exists():
                self.logger.warning(f"Not found: {inputPath}")
                continue
            
            os.makedirs(outputDir, exist_ok=True)
            doc = fitz.open(inputPath)
            
            for pageNum in range(len(doc)):
                singlePageName = f"{filename}-{pageNum+1}.pdf"
                singlePage = fitz.open()             
                singlePage.insert_pdf(doc, from_page=pageNum, to_page=pageNum)
                outputPath = outputDir / singlePageName
                singlePage.save(str(outputPath))
            
            
            self.logger.info(f"Split {filename}: {len(doc)} pages\n")
            doc.close()