from .Converter import BaseConverter
from .Evaluator import Evaluator
from datetime import datetime
from .Adapter import Adapter
from io import BytesIO
import numpy as np
import logging
import base64
import mlflow
import json
import time

class Runner:
    """
    Runner class to execute parser evaluations on a given subset of the dataset.
    
    Attributes:
        converter (BaseConverter): The parser converter to use for evaluation.
        subsetName (str): The name of the dataset subset to evaluate on.
    """
    def __init__(self, converter:BaseConverter, subsetName:str, experimentName:str = "ElementBenchEvaluationTest"):
        self.converter = converter
        self.subsetName = subsetName
        self.experimentName = experimentName
        self.logger = logging.getLogger(__name__)

    def runSingleParserEval(self) -> None:
        """
        Function to run Evaluation for a single Parser provided through parser on all Pages provided through subsetpath
        """
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        
        adp = Adapter()
        eval = Evaluator()

        mlflow.set_tracking_uri('http://localhost:5000')
        exp = mlflow.get_experiment_by_name(self.experimentName)
        if exp is None:
            experimentID = mlflow.create_experiment(self.experimentName)
        else:
            experimentID = exp.experiment_id

        subsetpath = f"./dataset/subsets/{self.subsetName}.jsonl"
        
        with open(subsetpath, "r", encoding="utf-8") as file:
            for line in file:
                tableExtraction = None
                listExtraction = None
                avgTableAccuracy = None
                avgTableStructureAccuracy = None
                textExtraction = None
                codeExtraction = None
                equationExtraction = None
                hierarchyEvaluation = None

                filename = None
                duration = 0
                isError = False
                errorMessage = None
                errorStage = None

                try: 
                    errorStage = "DATASET-PARSING"
                    record = json.loads(line)
                    b64pdf = record["PDFPage"]
                    filename = record["FileName"]
                    pdf = base64.b64decode(b64pdf)
                    pdfbytes = BytesIO(pdf)
                    gtStructure = record["Ground-Truth Structure"]

                    errorStage = "PARSER-CONVERSION"
                    startTime = time.time()
                    mdText = self.converter.convert(pdfbytes=pdfbytes, filename=filename)
                    endTime = time.time()
                    duration = endTime-startTime

                    errorStage = "ADAPTER-CONVERSION"

                    html = adp.markdownToHTML(mdText)
                    structure = adp.adaptHTML(html=html)
                    
                    errorStage = "TEXT-EXTRACTION"
                    if len([e for e in gtStructure if e["elementType"] in ["Text", "Header"]]) > 0:
                        textExtraction = eval.evaluateTextelementExtraction(structure, gtStructure)

                    
                    errorStage = "CODE-EXTRACTION"
                    if len([e for e in gtStructure if e["elementType"] in ["Code"]]) > 0:
                        codeExtraction = eval.evaluateCodeExtraction(structure, gtStructure)


                    errorStage = "LIST-EXTRACTION"
                    if len([e for e in gtStructure if e["elementType"] in ["List"]]) > 0:
                        listExtraction = eval.evaluateListExtraction(structure, gtStructure, thresh=0.75)


                    errorStage = "EQUATION-EXTRACTION"
                    if len([e for e in gtStructure if e["elementType"] in ["Equation"]]) > 0:
                        equationExtraction = eval.evaluateEquationExtraction(structure, gtStructure)


                    errorStage = "TABLE-EVALUATION"
                    if len([e for e in gtStructure if e["elementType"] in ["Table"]]) > 0:
                        tableAccuracyEvaluations = []
                        tableStructureEvaluations = []
                        tableExtraction = eval.evaluateTableExtraction(structure, gtStructure, thresh=0.75)

                        for match in tableExtraction["TP"]:
                            if tableExtraction["F1-Score"] >0:
                                exID = match["extractedElement"]
                                gtID = match["matchedGTElement"]

                                if exID and gtID:
                                    exTable = next((e for e in structure if e["id"] == exID), None)
                                    gtTable = next((e for e in gtStructure if e["id"] == gtID), None)

                                    tableEvaluation = eval.evaluateTableContentAccuracy(exTable=exTable, gtTable=gtTable)
                                    tableAccuracyEvaluations.append(tableEvaluation)
                                    tableStructureEvaluation = eval.evaluateTableStructureAccuracy(exTable=exTable, gtTable=gtTable)
                                    tableStructureEvaluations.append(tableStructureEvaluation)
                        
                        if tableAccuracyEvaluations:
                            avgRecall = np.mean([t["Recall"] for t in tableAccuracyEvaluations])
                            avgPrec = np.mean([t["Precision"] for t in tableAccuracyEvaluations])
                            avgF1 = np.mean([t["F1-Score"] for t in tableAccuracyEvaluations])
                        else: 
                            avgRecall = avgPrec = avgF1 = 0

                        if tableStructureEvaluations:
                            avgEditDistance = np.mean([t["EditDistance"] for t in tableStructureEvaluations])
                            avgSimilarity = np.mean([t["StructureSimilarity"] for t in tableStructureEvaluations])
                        else:
                            avgEditDistance = avgSimilarity = 0

                        avgTableAccuracy = {
                        "Avg. Recall": round(avgRecall,2),
                        "Avg. Precision": round(avgPrec,2),
                        "Avg. F1-Score": round(avgF1,2)
                        }

                        avgTableStructureAccuracy = {
                        "Avg. Edit Distance": round(avgEditDistance,2), 
                        "Avg. Structure Similarity": round(avgSimilarity,2)
                        }
                    
                    errorStage = "HIERARCHY-EVALUATION"
                    hierarchyEvaluation = eval.hierarchyEvaluation(extractedStructure=structure, groundTruthStructure=gtStructure, thresh=0.75)

                except Exception as e:
                    isError = True
                    errorMessage = str(e)
                    self.logger.error(f"Error processing {filename or 'Unknown'}: {e}")
                
                try:
                        self.logger.debug(f"Text-Extraction Results for {filename}:")
                        self.logger.debug("#"*50)
                        self.logger.debug(textExtraction)
                        self.logger.debug("#"*50)

                        self.logger.debug(f"List-Extraction Results for {filename}:")
                        self.logger.debug("#"*50)
                        self.logger.debug(listExtraction)
                        self.logger.debug("#"*50)
                        
                        self.logger.debug(f"Table-Extraction Results for {filename}:")
                        self.logger.debug("#"*50)
                        self.logger.debug(tableExtraction)
                        self.logger.debug("#"*50)
                        
                        self.logger.debug(f"Code-Extraction Results for {filename}:")
                        self.logger.debug("#"*50)
                        self.logger.debug(codeExtraction)
                        self.logger.debug("#"*50)

                        self.logger.debug(f"Equation-Extraction Results for {filename}:")
                        self.logger.debug("#"*50)
                        self.logger.debug(equationExtraction)
                        self.logger.debug("#"*50)

                        self.logger.debug(f"Hierarchy-Extraction Results for {filename}:")
                        self.logger.debug("#"*50)
                        self.logger.debug(hierarchyEvaluation)
                        self.logger.debug("#"*50)


                except Exception as e:
                    self.logger.error(f"Error during evaluation of {filename}: {str(e)}")
                    
                try: 
                    mlflow.set_experiment(experiment_id=experimentID)
                    with mlflow.start_run(run_name=f"Evaluation{self.converter.parserName}-{timestamp}"):
                        mlflow.log_param("PDF-File", filename or "Unknown")
                        mlflow.log_param("Parser", self.converter.parserName)
                        mlflow.log_param("Error", isError)

                        if not isError:
                            mlflow.log_param("Document-Type", record["Document-Type"])
                            mlflow.log_param("Difficulty-Class", record["Difficulty-Class"])
                        
                        if isError:
                            mlflow.log_param("Error-Message", errorMessage)
                            mlflow.log_param("Error-Stage", errorStage)
                            mlflow.set_tag("Status", "Error")
                        else:
                            mlflow.set_tag("Status", "Success")
                        
                        if not isError:
                            mlflow.log_metric("Parser-Duration in s", round(duration,2))
                            if textExtraction:
                                mlflow.log_metric("Text-Precision", textExtraction["Precision"])
                                mlflow.log_metric("Text-Recall", textExtraction["Recall"])
                                mlflow.log_metric("Text-F1-Score", textExtraction["F1-Score"])
                            if listExtraction:
                                mlflow.log_metric("List-Precision", listExtraction["Precision"])
                                mlflow.log_metric("List-Recall", listExtraction["Recall"])
                                mlflow.log_metric("List-F1-Score", listExtraction["F1-Score"])
                            if equationExtraction:
                                mlflow.log_metric("Equation-Precision", equationExtraction["Precision"])
                                mlflow.log_metric("Equation-Recall", equationExtraction["Recall"])
                                mlflow.log_metric("Equation-F1-Score", equationExtraction["F1-Score"])
                            if codeExtraction:
                                mlflow.log_metric("Code-Precision", codeExtraction["Precision"])
                                mlflow.log_metric("Code-Recall", codeExtraction["Recall"])
                                mlflow.log_metric("Code-F1-Score", codeExtraction["F1-Score"])    
                            if tableExtraction:
                                mlflow.log_metric("Table-Precision", tableExtraction["Precision"])
                                mlflow.log_metric("Table-Recall", tableExtraction["Recall"])
                                mlflow.log_metric("Table-F1-Score", tableExtraction["F1-Score"])
                                if avgTableAccuracy:
                                    mlflow.log_metric("Table-Accuracy-Precision", avgTableAccuracy["Avg. Precision"])
                                    mlflow.log_metric("Table-Accuracy-Recall", avgTableAccuracy["Avg. Recall"])
                                    mlflow.log_metric("Table-Accuracy-F1-Score", avgTableAccuracy["Avg. F1-Score"])
                                if avgTableStructureAccuracy:
                                    mlflow.log_metric("Table-Structure-Edit-Distance", avgTableStructureAccuracy["Avg. Edit Distance"])
                                    mlflow.log_metric("Table-Structure-Similarity", avgTableStructureAccuracy["Avg. Structure Similarity"])
                            if hierarchyEvaluation:
                                mlflow.log_metric("Hierarchy-Precision", hierarchyEvaluation["Precision"])
                                mlflow.log_metric("Hierarchy-Recall", hierarchyEvaluation["Recall"])
                                mlflow.log_metric("Hierarchy-F1-Score", hierarchyEvaluation["F1-Score"])

                except Exception as e:
                    self.logger.error(f"Error logging to MLFlow for {filename}: {str(e)}")