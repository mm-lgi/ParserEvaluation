from zss import Node, simple_distance
from Levenshtein import ratio 
import unicodedata
import logging
import re
#Copilot generated regex-based string normalization function for fuzzy matching in evaluation metrics.
def normalize(String:str):
        """
        Normalize a string for fuzzy matching by applying Unicode normalization, lowercasing, and removing extra whitespace and special characters.
        :param String: Input string to normalize
        :type String: str
        :return: Normalized string
        :rtype: str
        """
        String = unicodedata.normalize("NFKC", String)
        String = String.lower().strip().replace("…", " ... ")
        replacements = {
            "…": "...",
            "–": "-",
            "—": "-",
            "\n":"",
            "°": "deg",
            "\u00A0": " ",
            "\u2009": " ",
            "\\$": "$",
            "\t":""
        }
        for badchar, newchar in replacements.items():
            String = String.replace(badchar, newchar)

        String = re.sub(r"\s*%\s*", "%", String)
        String = re.sub(r"\s*\$\s*", "$", String)
        String = re.sub(r"\s+", " ", String).strip()
        String = re.sub(r"(\d)[,\.](\d)", r"\1.\2", String)
        return String

def tableToZSSTree(tableDict:dict)-> Node:
    """
    Convert a table represented as a dict into a ZSS tree structure (to compute tree-edit-distance).

    :param tableDict: Dict-Element representing a table
    :type tableDict: dict
    :return: ZSS Node representing the table structure
    :rtype: Node
    """
    root = Node("Table")

    headersNode = Node("Headers")
    for header in tableDict["headers"]:
        headerNode = Node("Header")
        for cell in header["cells"]:
            cellNode = Node(f"rowspan={cell['rowspan']}|colspan={cell['colspan']}")
            headerNode.addkid(cellNode)
        headersNode.addkid(headerNode)
    root.addkid(headersNode)

    rowsNode = Node("Rows")
    for row in tableDict["rows"]:
        rowNode = Node("Row")
        for cell in row["cells"]:
            cellNode = Node(f"rowspan={cell['rowspan']}|colspan={cell['colspan']}")
            rowNode.addkid(cellNode)
        rowsNode.addkid(rowNode)
    root.addkid(rowsNode)

    return root

def flattenTree(node:Node)-> list[str]:
    elements = [node.label]

    for child in node.children:
        elements.extend(flattenTree(child))

    return elements

def strdist(a:str, b:str)-> int:
        return 0 if a == b else 1

def normalizeRow(row:list[str]):
    return[normalize(cell) for cell in row]

def concatRow(row:list[str]):
     return "-".join(normalizeRow(row))

def computeJaccardSimilarity(setA:set[str], setB:set[str])-> float:
    """
    Compute Jaccard Similarity between two sets of strings, using fuzzy matching to determine matches for the intersection.
    
    :param setA: First set of strings
    :type setA: set[str]
    :param setB: Second set of strings
    :type setB: set[str]
    :return: Jaccard similarity score between 0 and 1
    :rtype: float
    """
    intersection = 0 
    matchedB = set()

    for elementA in setA:
        bestSim = 0
        for elementB in setB:
            sim = ratio(normalize(elementA), normalize(elementB))
            
            if sim > bestSim and elementB not in matchedB:
                bestSim = sim
                bestMatch = elementB

        if bestSim > 0.7:
            intersection += 1
            matchedB.add(bestMatch)

    union = len(setA) + len(setB) - intersection

    score = intersection / union if union else 0 
    return score

def computeMetrics(TP, FP, FN):
        """
        Compute Precision, Recall and F1-Score given True Positives, False Positives and False Negatives.
        :param TP: List of True Positives
        :type TP: list
        :param FP: List of False Positives
        :type FP: list
        :param FN: List of False Negatives
        :type FN: list

        :return: Dict with Precision, Recall and F1-Score
        :rtype: dict
        """
        Prec = len(TP)/(len(TP)+len(FP)) if (len(TP)+len(FP)) > 0 else 0
        Recall = len(TP)/(len(TP)+len(FN)) if (len(TP)+len(FN)) > 0 else 0
        F1 = (2 * Prec * Recall / (Prec + Recall)) if (Prec + Recall) > 0 else 0

        result = {
            "TP": TP,
            "FP": FP,
            "FN": FN,
            "Recall": round(Recall,2),
            "Precision": round(Prec,2),
            "F1-Score": round(F1,2)
        }

        return result

class Evaluator:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def evaluateTextelementExtraction(self, extractedStructure:list[dict], groundTruthStructure: list[dict]):
             
            """
            Text-Element-Extraction-Evaluation using Fuzzy-Matching over Text-Contents.

            :param extractedStructure: extracted document structure
            :type extractedStructure: list[dict]
            :param groundTruthStructure: ground truth document structure
            :type groundTruthStructure: list[dict]
            """
            TP = []
            FP = []
            FN = []
            matchedElements = []

            extractedText = [ e for e in extractedStructure if e["elementType"] in ["Header", "Text"]]
            groundTruthText = [ e for e in groundTruthStructure if e["elementType"] in ["Header", "Text"]]  
            try:
                if extractedText:
                    self.logger.info(f"Evaluating {len(extractedText)} extracted text elements against {len(groundTruthText)} ground truth text elements.")
                    for exElement in extractedText:
                        bestSim = 0
                        bestMatch = None
                        for gtElement in groundTruthText:
                            if gtElement["id"] in matchedElements:
                                    continue
                            else:
                                sim = ratio(normalize(exElement["content"]),normalize(gtElement["content"]))

                                if sim > bestSim:
                                    bestSim = sim
                                    bestMatch = gtElement
                        
                        if bestSim > 0.7:
                            TP.append({"elementType":exElement["elementType"],"content":exElement["content"], "extractedElement":exElement["id"], "matchedGTElement": bestMatch["id"], "FuzzScore":bestSim})
                            matchedElements.append(bestMatch["id"])
                        else:
                            FP.append({"elementType":exElement["elementType"],"content":exElement["content"],"extractedElement" : exElement["id"], "bestFuzzScore": bestSim })
                else:
                    self.logger.info("No extracted text elements to evaluate.")
            
                for gtElement in groundTruthText:
                    if gtElement["id"] not in matchedElements:
                        FN.append({"elementType": gtElement["elementType"], "gtElement": gtElement["id"], "content":gtElement["content"]})
            
            except Exception as e:
                self.logger.error(f"Error during text element extraction evaluation: {e}")

            result = computeMetrics(TP, FP, FN)
            
            return result

    def evaluateTableExtraction(self, extractedStructure:list[dict], groundTruthStructure: list[dict], thresh:float)-> dict:
        """
        Table-Extraction-Evaluation using Jaccard-Similarity over Table-Contents.

        :param extractedStructure: extracted document structure
        :type extractedStructure: list[dict]
        :param groundTruthStructure: ground truth document structure
        :type groundTruthStructure: list[dict]
        :param thresh: similarity threshold for fuzzywuzzy.ratio()
        :return: Returns the evaluation metrics in a dict with TP, FP, FN, Precision, Recall and F1-Score.
        :rtype: dict
        """
        matchedTableElements = []
        TP = []
        FP = []
        FN = []

        extractedTables = [e for e in extractedStructure if e["elementType"] == "Table"]
        groundTruthTables = [e for e in groundTruthStructure if e["elementType"] == "Table"]

        if extractedTables and groundTruthTables:
            self.logger.info(f"Evaluating {len(extractedTables)} extracted tables against {len(groundTruthTables)} ground truth tables.")


            for exTable in extractedTables:
                bestSim = 0
                exRows = set()

                for header in exTable["headers"]:
                        exRows.add(concatRow([cell["content"] for cell in header["cells"]]))
                for row in exTable["rows"]:
                        exRows.add(concatRow([cell["content"] for cell in row["cells"]]))

                for gtTable in groundTruthTables:
                    
                    if gtTable["id"] in matchedTableElements:
                        continue
                    
                    gtRows = set()
                    
                    for header in gtTable["headers"]:
                        gtRows.add(concatRow([cell["content"] for cell in header["cells"]]))
                    for row in gtTable["rows"]:
                        gtRows.add(concatRow([cell["content"] for cell in row["cells"]]))
        
                    sim = computeJaccardSimilarity(setA=exRows, setB=gtRows)

                    if sim > bestSim: 
                        bestSim = sim
                        bestMatch = gtTable

                if bestSim > thresh:
                    TP.append({"elementType":exTable["elementType"], "extractedElement":exTable["id"], "matchedGTElement": bestMatch["id"], "JaccardScore":bestSim})
                    matchedTableElements.append(bestMatch["id"])
                else:
                    FP.append({"elementType":exTable["elementType"],"extractedElement" : exTable["id"], "bestJaccardScore": bestSim})
                

            for gtTable in groundTruthTables:
                if gtTable["id"] not in matchedTableElements:
                        FN.append({"elementType": gtTable["elementType"], "gtElement": gtTable["id"]})
        else:
            self.logger.info("No extracted tables or ground truth tables to evaluate.")

        result = computeMetrics(TP, FP, FN)
            
        return result
    
    def evaluateListExtraction(self, extractedStructure:list[dict], groundTruthStructure: list[dict], thresh:float)-> dict:
        """
        List-Extraction-Evaluation using Jaccard-Similarity over List-Entries.

        :param extractedStructure: extracted document structure
        :type extractedStructure: list[dict]
        :param groundTruthStructure: ground truth document structure
        :type groundTruthStructure: list[dict]
        :param thresh: similarity threshold for fuzzywuzzy.ratio()
        :type thresh: float
        :return: Returns the evaluation metrics in a dict with TP, FP, FN, Precision, Recall and F1-Score.
        :rtype: dict
        """
        matchedListElements = set()
        TP = []
        FP = []
        FN = []

        extractedLists = [e for e in extractedStructure if e["elementType"] == "List"]
        groundTruthLists = [e for e in groundTruthStructure if e["elementType"] == "List"]

        if extractedLists and groundTruthLists:
            self.logger.info(f"Evaluating {len(extractedLists)} extracted lists against {len(groundTruthLists)} ground truth lists.")
            for exElement in extractedLists:
                bestSim = 0
                exListEntries = {normalize(li) for li in exElement["listEntries"]}

                for gtElement in groundTruthLists:
                    if gtElement["id"] in matchedListElements:
                        continue

                    gtListEntries = {normalize(li) for li in gtElement["listEntries"]}
                    sim = computeJaccardSimilarity(setA=exListEntries, setB=gtListEntries)

                    if sim > bestSim: 
                        bestSim = sim
                        bestMatch = gtElement

                if bestSim > thresh:
                    TP.append({"elementType":exElement["elementType"], "extractedElement":exElement["id"], "matchedGTElement": bestMatch["id"], "JaccardScore":bestSim})
                    matchedListElements.add(bestMatch["id"])
                else:
                    FP.append({"elementType":exElement["elementType"],"extractedElement" : exElement["id"], "bestJaccardScore": bestSim})
                

            for gtElement in groundTruthLists:
                if gtElement["id"] not in matchedListElements:
                        FN.append({"elementType": gtElement["elementType"], "gtElement": gtElement["id"]})
        else:
            self.logger.info("No extracted lists or ground truth lists to evaluate.")

        result = computeMetrics(TP, FP, FN)
            
        return result

    def evaluateEquationExtraction(self, extractedStructure:list[dict], groundTruthStructure: list[dict])-> dict:
        """
        Equation-Element-Extraction-Evaluation using Fuzzy-Matching over Text-Contents.

        :param extractedStructure: extracted document structure
        :type extractedStructure: list[dict]
        :param groundTruthStructure: ground truth document structure
        :type groundTruthStructure: list[dict]
        """
        TP = []
        FP = []
        FN = []
        matchedElements = set()

        extractedEquations = [ e for e in extractedStructure if e["elementType"] in ["Equation"]]
        groundTruthEquations= [ e for e in groundTruthStructure if e["elementType"]  in ["Equation"]]  

        if extractedEquations and groundTruthEquations:
            self.logger.info(f"Evaluating {len(extractedEquations)} extracted equations against {len(groundTruthEquations)} ground truth equations.")

            for exElement in extractedEquations:
                bestSim = 0
                bestMatch = None
                for gtElement in groundTruthEquations:
                    if gtElement["id"] in matchedElements:
                            continue
                    if gtElement["elementType"] != exElement["elementType"]:
                            continue
                    else:
                        sim = ratio(exElement["content"],gtElement["content"])

                        if sim > bestSim:
                            bestSim = sim
                            bestMatch = gtElement
                
                if bestSim > 0.7:
                    TP.append({"elementType":exElement["elementType"],"content":exElement["content"], "extractedElement":exElement["id"], "matchedGTElement": bestMatch["id"], "FuzzScore":bestSim})
                    matchedElements.add(bestMatch["id"])
                else:
                    FP.append({"elementType":exElement["elementType"],"content":exElement["content"],"extractedElement" : exElement["id"], "bestFuzzScore": bestSim })
                
            for gtElement in groundTruthEquations:
                if gtElement["id"] not in matchedElements:
                    FN.append({"elementType": gtElement["elementType"], "gtElement": gtElement["id"], "content":gtElement["content"]})
        else:
            self.logger.info("No extracted equations or ground truth equations to evaluate.")

        result = computeMetrics(TP, FP, FN)
        
        return result

    def evaluateCodeExtraction(self, extractedStructure:list[dict], groundTruthStructure: list[dict])-> dict:
        """
        Code-Element-Extraction-Evaluation using Fuzzy-Matching over Text-Contents.

        :param extractedStructure: extracted document structure
        :type extractedStructure: list[dict]
        :param groundTruthStructure: ground truth document structure
        :type groundTruthStructure: list[dict]
        """
        TP = []
        FP = []
        FN = []
        matchedElements = set()

        extractedCode = [ e for e in extractedStructure if e["elementType"] in ["Code"]]
        groundTruthCode = [ e for e in groundTruthStructure if e["elementType"]  in ["Code"]]  

        if extractedCode and groundTruthCode:
            self.logger.info(f"Evaluating {len(extractedCode)} extracted code elements against {len(groundTruthCode)} ground truth code elements.")
            for exElement in extractedCode:
                bestSim = 0
                bestMatch = None
                for gtElement in groundTruthCode:
                    if gtElement["id"] in matchedElements:
                            continue
                    if gtElement["elementType"] != exElement["elementType"]:
                            continue
                    else:
                        sim = ratio(normalize(exElement["content"]),normalize(gtElement["content"]))

                        if sim > bestSim:
                            bestSim = sim
                            bestMatch = gtElement
                
                if bestSim > 0.7:
                    TP.append({"elementType":exElement["elementType"],"content":exElement["content"], "extractedElement":exElement["id"], "matchedGTElement": bestMatch["id"], "FuzzScore":bestSim})
                    matchedElements.add(bestMatch["id"])
                else:
                    FP.append({"elementType":exElement["elementType"],"content":exElement["content"],"extractedElement" : exElement["id"], "bestFuzzScore": bestSim })
                
            for gtElement in groundTruthCode:
                if gtElement["id"] not in matchedElements:
                    FN.append({"elementType": gtElement["elementType"], "gtElement": gtElement["id"], "content":gtElement["content"]})

        else:
            self.logger.info("No extracted code elements or ground truth code elements to evaluate.")

        result = computeMetrics(TP, FP, FN)
        
        return result

    def evaluateTableContentAccuracy(self, exTable: dict, gtTable: dict)-> dict:
        
        """
        Table-Content-Evaluation using Fuzzy-Row-Matching.

        :param exTable: matched extracted table
        :type exTable: dict
        :param gtTable: matched ground truth table
        :type gtTable: dict
        """
        
        TP = []
        FP = []
        FN = []
        exRows = []
        gtRows = []

        matchedGTRows = []

        for exRow in exTable["rows"]:
            exRows.append(concatRow([cell["content"] for cell in exRow["cells"]]))
        for exHeader in exTable["headers"]:
            exRows.append(concatRow([cell["content"] for cell in exHeader["cells"]]))    
            
        for gtrow in gtTable["rows"]:
            gtRows.append(concatRow([cell["content"] for cell in gtrow["cells"]]))  
        for gtHeader in gtTable["headers"]:
            gtRows.append(concatRow([cell["content"] for cell in gtHeader["cells"]]))

        for exTableRow in exRows: 
            bestSim = 0
            bestMatch = None
            for gtTableRow in gtRows:
                if gtTableRow in matchedGTRows:
                    continue
                sim = ratio(exTableRow, gtTableRow)

                if sim > bestSim:
                    bestSim = sim
                    bestMatch = gtTableRow

            if bestSim > 0.7:
                TP.append({bestMatch : bestSim})
                matchedGTRows.append(bestMatch)
            else: 
                FP.append({exTableRow:bestSim})
            
        for gtTableRow in gtRows:
            if gtTableRow not in matchedGTRows:
                FN.append(gtTableRow) 
        
        result = computeMetrics(TP, FP, FN)
        
        return result
    
    def evaluateTableStructureAccuracy(self, exTable: dict, gtTable: dict)-> dict:
        """
        Table-Structure-Evaluation using Tree-Edit-Distance-Similarity
        Tree-Edit-Distance is computed using the ZSS-Library.

        :param exTable: matched extracted table
        :type exTable: dict
        :param gtTable: matched ground truth table
        :type gtTable: dict
        """
        exTree = tableToZSSTree(exTable)
        gtTree = tableToZSSTree(gtTable)
        
        exTreeSize = len(flattenTree(exTree))
        gtTreeSize = len(flattenTree(gtTree))
        maxEdits = max(exTreeSize, gtTreeSize)

        editDistance = simple_distance(exTree, gtTree, label_dist=strdist)

        similarity = 1 - (editDistance / maxEdits) if maxEdits > 0 else 0
        
        result = {
            "EditDistance": editDistance,
            "MaxEdits": maxEdits,
            "StructureSimilarity": round(similarity,2)
        }
        return result
        
    def hierarchyEvaluation(self, extractedStructure:list[dict], groundTruthStructure: list[dict], thresh:float)-> dict:
        """
        Document-Hierarchy-Evaluation using Parent-Child relations (Header-Content and Root-Content Relations).
        Hierarchy-Evaluation is based on F1 over Parent-Child pairs.
        Parents are Headers or the Document Root. Children are the Documents following the Headers or the Root.
        Header Hierarchy is flattened and therefore not considered in the evaluation.

        
        param extractedStructure: The extracted document structure.
        type extractedStructure: list[dict]
        param groundTruthStructure: The ground truth document structure.
        type groundTruthStructure: list[dict]
        param thresh: Similarity threshold for Fuzzy-Matching of Parent and Child contents.
        type thresh: int
        """
        
        TP = []
        FP = []
        FN = []
        exPairs = []
        gtPairs = []
        matchedPairs = set()
        
        lastHeader = {"elementType": "Root", "content": ""}
        
        for exElement in extractedStructure:

            if exElement["elementType"] == "Header":
                lastHeader =  {"elementType": "Header", "content": normalize(exElement["content"])}       
            
            else:
                exPair = {
                    "parent": lastHeader.copy(),
                    "child": {"elementType": "", "content": ""},
                } 
                if exElement["elementType"] in ["Text", "Code", "Equation"]:    
                    exPair["child"] = {"elementType": "Text", "content": normalize(exElement["content"])}
                    exPairs.append(exPair)

                elif exElement["elementType"] == "Table":
                    exContent = set()
                    for header in exElement["headers"]:
                            exContent.add(concatRow([cell["content"] for cell in header["cells"]]))
                    for row in exElement["rows"]:
                            exContent.add(concatRow([cell["content"] for cell in row["cells"]]))

                    exPair["child"] = {"elementType": "Table", "content": exContent}
                    exPairs.append(exPair)
                elif exElement["elementType"] == "List":
                    exPair["child"] = {"elementType": "List", "content": [normalize(li) for li in exElement["listEntries"]]}
                    exPairs.append(exPair)
        
        lastHeader = {"elementType": "Root", "content": ""}
        
        for gtElement in groundTruthStructure:

            if gtElement["elementType"] == "Header":
                    lastHeader = {"elementType": "Header", "content": normalize(gtElement["content"])}
            else:
                gtPair = {
                "parent": lastHeader.copy(),
                "child": {"elementType": "", "content": ""},
            } 
                if gtElement["elementType"] in ["Text", "Code", "Equation"]:
                    gtPair["child"] = {"elementType": "Text", "content": normalize(gtElement["content"])}
                    gtPairs.append(gtPair)
                elif gtElement["elementType"] == "Table":
                    
                    gtContent = set()
                    for header in gtElement["headers"]:
                            gtContent.add(concatRow([cell["content"] for cell in header["cells"]]))
                    for row in gtElement["rows"]:
                            gtContent.add(concatRow([cell["content"] for cell in row["cells"]]))

                    gtPair["child"] = {"elementType": "Table", "content":  gtContent}
                    gtPairs.append(gtPair)
                elif gtElement["elementType"] == "List":
                    gtPair["child"] = {"elementType": "List", "content": [normalize(li) for li in gtElement["listEntries"]]}
                    gtPairs.append(gtPair)


        for exPair in exPairs:
            bestSim = 0
            bestMatch = None
            for gtPair in gtPairs:
                
                if str(gtPair) in matchedPairs:
                    continue
                if exPair["parent"]["elementType"] != gtPair["parent"]["elementType"]:
                    continue
                if exPair["child"]["elementType"] != gtPair["child"]["elementType"]:
                    continue

                if exPair["parent"]["elementType"] == "Header":
                
                    parentSim = ratio(exPair["parent"]["content"], gtPair["parent"]["content"])
                    if parentSim < 0.7: 
                        continue

                if exPair["child"]["elementType"] in ["Text"]:

                    sim = ratio(exPair["child"]["content"], gtPair["child"]["content"])

                    if sim > bestSim:
                        bestSim = sim
                        bestMatch = gtPair

                if exPair["child"]["elementType"] in ["Table", "List"]:
                    exContents = set(exPair["child"]["content"])
                    gtContents = set(gtPair["child"]["content"])

                    sim = computeJaccardSimilarity(setA=exContents, setB=gtContents)

                    if sim > bestSim:
                        bestSim = sim
                        bestMatch = gtPair
                    
            if exPair["child"]["elementType"] in ["Text"] and bestSim > 0.7 and bestMatch is not None:
                TP.append({"parent": exPair["parent"], "child": exPair["child"], "pairSimilarity": bestSim})
                matchedPairs.add(str(bestMatch))
            
            elif exPair["child"]["elementType"] in ["Table", "List"] and bestSim > thresh and bestMatch is not None:
                TP.append({"parent": exPair["parent"], "child": exPair["child"], "pairSimilarity": bestSim})
                matchedPairs.add(str(bestMatch))
            
            else:
                FP.append(exPair)

        for gtPair in gtPairs:
            if str(gtPair) not in matchedPairs:
                FN.append(gtPair)


        result = computeMetrics(TP, FP, FN)
        return result