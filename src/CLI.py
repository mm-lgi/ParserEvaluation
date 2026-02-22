import argparse
import time
import logging
from .Runner import Runner
from .Converter import MarkerConverter, DoclingConverter, LLamaParseConverter, PyMuPDFConverter, VisionParseConverter
from .dataset import DatasetBuilder
from .loggingConfig import setupLogging

def main():
    parser = argparse.ArgumentParser(description="ElementBench CLI - PDF Parser Evaluation Framework")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    singlePageParse = subparsers.add_parser("ParseSingleParser", help="Evaluate a Parser on a Subset of Pages")
    singlePageParse.add_argument("--Parser", choices=["MARKER", "DOCLING", "LLAMAPARSE", "PYMUPDF", "VISIONPARSE"], default="DOCLING", required=True, help="Parser to evaluate")
    singlePageParse.add_argument("--subset", required=True, help="Subset name (JSONL filename in dataset/subsets/)")
    singlePageParse.add_argument("--verbose", "-o", action="store_true", help="set flag to output detailed logs during parsing")

    buildDataset = subparsers.add_parser("BuildDataset", help="Build JSONL dataset from annotations in gtLabels/")
    buildDataset.add_argument("--output", "-o", default="NewDataset", help="Output JSONL filename (without .jsonl)")
    buildDataset.add_argument("--noValidate", action="store_true", help="Skip validation before building")

    validateDataset = subparsers.add_parser("ValidateDataset", help="Validate that all annotations have matching PDFs")

    splitPdf = subparsers.add_parser("SplitPDF", help="Split multi-page PDFs from RawPDFs/ into single pages")
    splitPdf.add_argument("--filenames",  nargs="+", help="PDF filenames (in /dataset/RawPDFs) (without .pdf extension)")

    CONVERTERS = {
        "MARKER": MarkerConverter, 
        "DOCLING": DoclingConverter,
        "LLAMAPARSE": LLamaParseConverter,
        "PYMUPDF": PyMuPDFConverter,
        "VISIONPARSE": VisionParseConverter
    }

    args = parser.parse_args()
    
    builder = DatasetBuilder()

    if args.command == "ParseSingleParser":
        if args.verbose:
            setupLogging(logLevel=logging.DEBUG)
        else:
            setupLogging(logLevel=logging.INFO)
        
        converterClass = CONVERTERS[args.Parser]
        converter = converterClass()
        
        runner = Runner(converter, args.subset)
        runner.runSingleParserEval()
    
    elif args.command == "BuildDataset":
        if not args.noValidate:
            print("Validating dataset...")
            validation = builder.validateDataset()
            print(f"Total annotations: {validation['totalAnnotations']}")

            if validation['missingPdfs']:
                print(f"\nMissing {len(validation['missingPdfs'])} PDFs:")
                for missing in validation['missingPdfs'][:5]:
                    print(f"   - {missing}")
                if len(validation['missingPdfs']) > 5:
                    print(f"   ... and {len(validation['missingPdfs']) - 5} more")
                
                response = input("\nContinue anyway? (y/N): ")
                if response.lower() != 'y':
                    print("Build cancelled")
                    return
        
        print(f"\nBuilding dataset: {args.output}")
        outputPath = builder.buildDataset(args.output)
        if outputPath:
            print(f"Created: {outputPath}")
    
    elif args.command == "ValidateDataset":
        
        print("Validating dataset...")
        validation = builder.validateDataset()
        
        print(f"\nValidation Results:")
        print(f"   Total annotations: {validation['totalAnnotations']}")
        print(f"   Matched PDFs: {validation['matched']}")
        
        if validation['valid']:
            print(f"\nAll annotations have matching PDFs!")
        else:
            print(f"\nMissing {len(validation['missingPdfs'])} PDFs:")
            for missing in validation['missingPdfs']:
                print(f"   - {missing}")
    
    elif args.command == "SplitPDF":
        print(f"Splitting {len(args.filenames)} document(s)...\n")
        builder.splitPages(args.filenames)
        print(f"\nCompleted splitting {len(args.filenames)} document(s)")
    
    else:
        parser.print_help()

if __name__ == "__main__":
    startTime = time.time()
    main()
    endTime = time.time()
    duration = endTime - startTime
    print(f"\nTotal Execution Time: {duration:.2f} seconds")