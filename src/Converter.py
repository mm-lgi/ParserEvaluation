from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from io import BytesIO
import tempfile
import logging
import time
import os 

class ConversionError(Exception):
    """Custom exception for conversion failures"""
    def __init__(self, parserName: str, originalError: Exception, stage: str = None):
        self.parserName = parserName
        self.originalError = originalError
        self.stage = stage
        message = f"{parserName} conversion failed"
        if stage:
            message += f" at stage: {stage}"
        message += f". Original error: {str(originalError)}"
        super().__init__(message)

class BaseConverter(ABC):
    def __init__(self, parserName:str):
        self._timestamp = None
        self.parserName = parserName
        self.logger = logging.getLogger(__name__)   
    
    @property
    def timestamp(self):
        if self._timestamp is None:
            self._timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        return self._timestamp
    
    @abstractmethod
    def convert(self, pdfbytes:BytesIO, filename:str) -> str:
        raise NotImplementedError
    
    def _createTempFile(self, pdfbytes: BytesIO) -> str:
        """Create temporary PDF file and return path"""
        try:
            temp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
            temp.write(pdfbytes.getvalue())
            temp.close()
            return temp.name
        except Exception as e:
            raise ConversionError(self.parserName, e, "Tempfile Creation")
    
    def _cleanUpTempfile(self, tempPath: str):
        """Safely remove temporary file"""
        try:
            if tempPath and os.path.exists(tempPath):
                os.remove(tempPath)
        except Exception as e:
            self.logger.warning(f"Failed to cleanup temp file {tempPath}: {e}")
    
    def _createOutputDir(self, filename: str) -> Path:
        """Create output directory for converter results"""
        cleanFilename = filename.replace(".pdf", "")
        outputDir = Path(f"./outputs/{self.parserName}Outputs/{cleanFilename}/{self.timestamp}")
        outputDir.mkdir(parents=True, exist_ok=True)
        return outputDir
    
    def _validateOutputMarkdown(self, mdText: str) -> str:
        """Validate that markdown output is not empty"""
        if not mdText or not mdText.strip():
            raise ConversionError(self.parserName, ValueError("Empty markdown output"), "VALIDATION")
        return mdText

class DoclingConverter(BaseConverter):
    def __init__(self):
        super().__init__(parserName="DOCLING")
    
    def convert(self, pdfbytes:BytesIO, filename:str) -> str:
        from ._patchedConverters import CustomMarkdownTableSerializer

        from docling_core.transforms.serializer.markdown import MarkdownDocSerializer
        from docling.document_converter import DocumentConverter, PdfFormatOption
        from docling_core.types.doc import PictureItem
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.datamodel.base_models import InputFormat        

        outputDir = self._createOutputDir(filename)

        tempPath = None
        mdText = None

        try: 
            tempPath = self._createTempFile(pdfbytes)

            pipelineOptions = PdfPipelineOptions()
            IMAGE_RESOLUTION_SCALE = 2.0
            pipelineOptions.images_scale = IMAGE_RESOLUTION_SCALE
            pipelineOptions.generate_picture_images = True
            pipelineOptions.do_formula_enrichment = True
            
            conv = DocumentConverter(
                format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipelineOptions)}
            )

            self.logger.info("Parsing Document...")
            
            startTime = time.time()
            result = conv.convert(source=tempPath)
            endTime = time.time()
            parsingDuration =endTime-startTime

            self.logger.info(f"DoclingConversion Completed in {parsingDuration:.2f}s")
            
            pictureCounter = 0
            for element, _ in result.document.iterate_items():
                if isinstance(element, PictureItem): 
                    pictureCounter += 1
                    imageFilePath = outputDir / f"{filename}-picture-{pictureCounter}.png"
                    with open(imageFilePath, "wb") as f:
                        element.get_image(result.document).save(f, "PNG")

            mdFilePath = outputDir / f"{filename.replace('.pdf', '')}.md"
            serializer = MarkdownDocSerializer(doc = result.document, table_serializer=CustomMarkdownTableSerializer())
            mdText = serializer.serialize().text

            with open(mdFilePath, "w", encoding="utf-8") as f:
                f.write(mdText)
            
            return self._validateOutputMarkdown(mdText)
        
        except Exception as e:
            self.logger.error(f"Error during Docling conversion: {e}")
            raise ConversionError(self.parserName, e, "DOCLING_CONVERSION")
        finally: 
            self._cleanUpTempfile(tempPath)
       
class LLamaParseConverter(BaseConverter):
    def __init__(self):
        super().__init__(parserName="LLAMAPARSE")

    def convert(self, pdfbytes:BytesIO, filename:str) -> str:
        from llama_parse import LlamaParse
        from dotenv import load_dotenv

        load_dotenv()
        outputDir = self._createOutputDir(filename)
        tempPath = None
        
        try:
            LLAMACLOUD_API_KEYs = os.getenv("LLAMACLOUD_API_KEY")
            LLAMAPARSE_AZURE_OPENAI_ENDPOINT = os.getenv("LLAMAPARSE_AZURE_OPENAI_ENDPOINT")
            LLAMAPARSE_OPENAI_API_KEY = os.getenv("LLAMAPARSE_OPENAI_API_KEY")
            LLAMAPARSE_OPENAI_DEPLOYMENT_NAME = os.getenv("LLAMAPARSE_OPENAI_DEPLOYMENT_NAME")
            LLAMAPARSE_OPENAI_API_VERSION = os.getenv("LLAMAPARSE_OPENAI_API_VERSION", "2024-12-01-preview")

            if not all([LLAMACLOUD_API_KEYs, LLAMAPARSE_AZURE_OPENAI_ENDPOINT, LLAMAPARSE_OPENAI_API_KEY, LLAMAPARSE_OPENAI_DEPLOYMENT_NAME, LLAMAPARSE_OPENAI_API_VERSION]):
                raise ConversionError(self.parserName, ValueError("Missing required environment variables"), "CONFIG")

            tempPath = self._createTempFile(pdfbytes)

            parser = LlamaParse(
                api_key=LLAMACLOUD_API_KEYs,
                parse_mode="parse_page_with_lvm",
                vendor_multimodal_model_name="custom-azure-model",
                azure_openai_deployment_name=LLAMAPARSE_OPENAI_DEPLOYMENT_NAME,
                azure_openai_endpoint=LLAMAPARSE_AZURE_OPENAI_ENDPOINT,
                azure_openai_api_version=LLAMAPARSE_OPENAI_API_VERSION,
                azure_openai_key=LLAMAPARSE_OPENAI_API_KEY,
                result_type="markdown",
                output_tables_as_HTML=True,
                extract_layout=True,
                hide_footers=True,
                hide_headers=True,
                page_separator="",
                verbose=True,
            )

            self.logger.info("Converting Document...")
    
            startTime = time.time()
            result = parser.parse(file_path=tempPath)
            endTime = time.time()
            parsingDuration =endTime-startTime
            self.logger.info(f"finished converting document in {parsingDuration:.2f}s")
            
            mdText= result.get_markdown()
            
            mdPath = outputDir / f"{filename.replace('.pdf', '')}.md"
            with open(mdPath, "w", encoding="utf-8") as f:
                f.write(mdText)
            
            return self._validateOutputMarkdown(mdText)
        
        except Exception as e:
            self.logger.error(f"Error during LlamaParse conversion: {e}")
            raise ConversionError(self.parserName, e, "LLAMAPARSE_CONVERSION")
        finally: 
            self._cleanUpTempfile(tempPath)

class MarkerConverter(BaseConverter):
    def __init__(self):
        super().__init__(parserName="MARKER")

    def convert(self, pdfbytes:BytesIO, filename:str) -> str:
        from marker.converters.pdf import PdfConverter
        from marker.config.parser import ConfigParser
        from marker.output import text_from_rendered
        from marker.models import create_model_dict
        from dotenv import load_dotenv
        
        load_dotenv()
        outputDir = self._createOutputDir(filename)
        try: 
            MARKER_AZURE_OPENAI_ENDPOINT = os.getenv("MARKER_AZURE_OPENAI_ENDPOINT")
            MARKER_OPENAI_API_KEY = os.getenv("MARKER_OPENAI_API_KEY")
            MARKER_OPENAI_DEPLOYMENT_NAME = os.getenv("MARKER_OPENAI_DEPLOYMENT_NAME")
            MARKER_OPENAI_API_VERSION = os.getenv("MARKER_OPENAI_API_VERSION")

            if not all([MARKER_AZURE_OPENAI_ENDPOINT, MARKER_OPENAI_API_KEY, MARKER_OPENAI_DEPLOYMENT_NAME, MARKER_OPENAI_API_VERSION]):
                raise ConversionError(self.parserName, ValueError("Missing required environment variables"), "CONFIG")

            config ={
                "use_llm": True,    
                "output_format": "markdown",
                "azure_endpoint": MARKER_AZURE_OPENAI_ENDPOINT,
                "azure_api_key": MARKER_OPENAI_API_KEY,
                "deployment_name": MARKER_OPENAI_DEPLOYMENT_NAME,
                "azure_api_version": MARKER_OPENAI_API_VERSION,
                "llm_service": "marker.services.azure_openai.AzureOpenAIService",
                "keep_pageheader_in_output": False,
                "torch_device": "cuda",
            }
            configParser = ConfigParser(cli_options=config)
            converter = PdfConverter(
                config=configParser.generate_config_dict(),
                artifact_dict=create_model_dict(),
                processor_list=configParser.get_processors(),
                renderer="src._patchedConverters.PatchedMarkdownRenderer",
                llm_service=config["llm_service"]
            )

            rendered = converter(pdfbytes)
            self.logger.info("Converting Document...")

            startTime = time.time()
            text, outputDataType, images = text_from_rendered(rendered=rendered)
            endTime = time.time()
            parsingDuration = endTime-startTime
            self.logger.info(f"finished converting document in {parsingDuration:.2f}s")
            
            mdPath = outputDir / f"{filename.replace('.pdf', '')}.md"

            with open(mdPath, "w", encoding="utf-8") as f: 
                f.write(text)
            
            for imageFilename, image in images.items():
                savePath = outputDir / imageFilename    
                image.save(savePath)
            
            return self._validateOutputMarkdown(text)
            
        except Exception as e:
            self.logger.error(f"Error during Marker conversion: {e}")
            raise ConversionError(self.parserName, e, "MARKER_CONVERSION")

class PyMuPDFConverter(BaseConverter):
    def __init__(self):
        super().__init__(parserName="PYMUPDF")

    def convert(self, pdfbytes:BytesIO, filename:str) -> str:
        import pymupdf.layout
        import pymupdf4llm


        outputDir = self._createOutputDir(filename)
        try:
            self.logger.info("Starting PyMuPDF conversion...")
            startTime = time.time()
            doc = pymupdf.open(stream=pdfbytes, filetype="pdf")
            mdText = pymupdf4llm.to_markdown(doc, show_progress=True)
            endTime = time.time()   
            parsingDuration = endTime - startTime
            
            self.logger.info(f"finished converting document in {parsingDuration:.2f}s")
            
            mdPath = outputDir / f"{filename.replace('.pdf', '')}.md"
            with open(mdPath, "w", encoding="utf-8") as f:
                f.write(mdText)
        
            return self._validateOutputMarkdown(mdText)   

        except Exception as e:
            self.logger.error(f"Error during PyMuPDF conversion: {e}")
            raise ConversionError(self.parserName, e, "PYMUPDF_CONVERSION")

class VisionParseConverter(BaseConverter):
    def __init__(self):
        super().__init__(parserName="VISIONPARSE")

    def convert(self, pdfbytes:BytesIO, filename:str) -> str:
        from vision_parse import VisionParser
        from vision_parse.llm import LLMError
        from dotenv import load_dotenv

        load_dotenv()
        
        outputDir = self._createOutputDir(filename)
        tempPath = None
            
        try:

            VISIONPARSE_AZURE_OPENAI_ENDPOINT = os.getenv("VISIONPARSE_AZURE_OPENAI_ENDPOINT")
            VISIONPARSE_OPENAI_API_KEY = os.getenv("VISIONPARSE_OPENAI_API_KEY")
            VISIONPARSE_OPENAI_DEPLOYMENT_NAME = os.getenv("VISIONPARSE_OPENAI_DEPLOYMENT_NAME")
            VISIONPARSE_OPENAI_API_VERSION = os.getenv("VISIONPARSE_OPENAI_API_VERSION")

            if not all([VISIONPARSE_AZURE_OPENAI_ENDPOINT, VISIONPARSE_OPENAI_API_KEY, VISIONPARSE_OPENAI_DEPLOYMENT_NAME, VISIONPARSE_OPENAI_API_VERSION]):
                raise ConversionError(self.parserName, ValueError("Missing required environment variables"), "CONFIG")

            tempPath = self._createTempFile(pdfbytes)

            parser = VisionParser(
            model_name="gpt-4o-mini",
            image_mode="url",
            detailed_extraction=True,
            openai_config={
                "AZURE_ENDPOINT_URL": VISIONPARSE_AZURE_OPENAI_ENDPOINT,
                "AZURE_OPENAI_API_KEY": VISIONPARSE_OPENAI_API_KEY,
                "AZURE_OPENAI_DEPLOYMENT_NAME": VISIONPARSE_OPENAI_DEPLOYMENT_NAME,
                "AZURE_OPENAI_API_VERSION": VISIONPARSE_OPENAI_API_VERSION,
            })
            
            self.logger.info ("Converting Document...")
            startTime = time.time()
            try:
                markdownPages = parser.convert_pdf(pdf_path=tempPath)
            except LLMError as e:
                self.logger.error(f"Error during VisionParse LLM conversion: {e}")
                raise ConversionError(self.parserName, e, "VISIONPARSE_LLM_CONVERSION")
            endTime = time.time()
            parsingDuration = endTime - startTime
            self.logger.info(f"finished converting document in {parsingDuration:.2f}s")

            mdText = "\n\n".join(markdownPages)
            
            mdPath = outputDir / f"{filename.replace('.pdf', '')}.md"
            with open(mdPath, "w", encoding="utf-8") as f:
                f.write(mdText)

            return self._validateOutputMarkdown(mdText)
        
        except Exception as e:
            self.logger.error(f"Error during VisionParse conversion: {e}")
            raise ConversionError(self.parserName, e, "VISIONPARSE_CONVERSION")
        finally: 
            self._cleanUpTempfile(tempPath)