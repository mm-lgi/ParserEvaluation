from bs4 import BeautifulSoup, Tag
from markdown_it import MarkdownIt
import logging
import re

class Adapter:
    """
    Class that implements Adaption of the predicted Markdown/HTML into structured format. 
    """
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def flattenListItem(self, list:Tag, listEntries:list):
        """
        Function used to flatten nested lists into a single list of entries.
        
        :param self: Description
        :param list: list-Tag to be flattened
        :type list: Tag
        :param listEntries: list to store the flattened entries
        :type listEntries: list

        :return: flattened list of entries
        :rtype: list
        """
        listType = list.name
        if listType == "ul":
            for li in list.find_all("li", recursive=False):
                sublists = li.find_all(["ul", "ol"], recursive=False)
                
                liTextParts = []
                for content in li.contents:
                    if hasattr(content, 'name') and content.name in ["ul", "ol"]:
                        continue
                    elif hasattr(content, 'get_text'):
                        liTextParts.append(content.get_text(strip=True))
                    else:
                        liTextParts.append(str(content).strip())
                
                liText = ' '.join(filter(None, liTextParts))
                if liText:
                    listEntries.append(liText)
                
                if sublists:
                    for sublist in sublists:
                        self.flattenListItem(sublist, listEntries)

        elif listType == "ol":
            listIndex = int(list.get("start", 1)) - 1
            for li in list.find_all("li", recursive=False):
                sublists = li.find_all(["ul", "ol"], recursive=False)
                
                listIndex += 1
                
                liTextParts = []
                for content in li.contents:
                    if hasattr(content, 'name') and content.name in ["ul", "ol"]:
                        continue
                    elif hasattr(content, 'get_text'):
                        liTextParts.append(content.get_text(strip=True))
                    else:
                        liTextParts.append(str(content).strip())
                
                liText = ' '.join(filter(None, liTextParts))
                if liText:
                    listEntry = f"{listIndex}. {liText}"
                    listEntries.append(listEntry)
                
                if sublists:
                    for sublist in sublists:
                        self.flattenListItem(sublist, listEntries)
        
        return listEntries
    def hasLatexContent(self, text: str) -> bool:
        """
            Check if the text contains common LaTeX patterns that indicate it is an equation.
            :param text: Text to check for LaTeX content

            returns: True if LaTeX patterns are found, False otherwise
        """
        patterns = [
            r"\\[a-zA-Z]+",      
            r"\^{",              
            r"_{",                 
            r"\^\w",             
            r"_\w",              
            r"\\\\",             
            r"\\[()[\]{}|]",     
        ]
        return any(re.search(p, text) for p in patterns)
    #Copilot-generated regex-expressions to normalize LaTeX equations for comparison.
    def normalizeEquation(self, equation: str) -> str:     
        """
        Normalize LaTeX equations for comparison. Removes delimiters, tags, 
        and standardizes spacing—preserves mathematical content.
        
        :param equation: Raw LaTeX equation string
        :type equation: str
        :return: Normalized equation string
        :rtype: str
        """
        try:
            from sympy.parsing.latex import parse_latex    
            parsed = parse_latex(equation)
            return str(parsed)
        except Exception:
            self.logger.warning("SymPy parsing failed, falling back to regex normalization.")
            pass
        normalized = equation
        
        normalized = re.sub(r'^\s*\$\$|\$\$\s*$', '', normalized)  
        normalized = re.sub(r'^\s*\\\[|\\\]\s*$', '', normalized)  
        normalized = re.sub(r'^\s*\[|\]\s*$', '', normalized)  
        
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        
        normalized = re.sub(r"\\tag\{[^}]*\}", "", normalized)
        normalized = re.sub(r"\\quad|\\qquad", " ", normalized)  
        normalized = re.sub(r"\\,|\\;|\\:|\\!", "", normalized)
        
        normalized = re.sub(r'\\left\s*\(', '(', normalized)
        normalized = re.sub(r'\\right\s*\)', ')', normalized)
        normalized = re.sub(r'\\left\s*\[', '[', normalized)
        normalized = re.sub(r'\\right\s*\]', ']', normalized)
        normalized = re.sub(r'\\left\s*\{', '{', normalized)
        normalized = re.sub(r'\\right\s*\}', '}', normalized)
 
        normalized = re.sub(r'\s*_\s*\{\s*', '_{', normalized)
        normalized = re.sub(r'\s*\^\s*\{\s*', '^{', normalized)
        normalized = re.sub(r'\s*}\s*', '}', normalized)
        
        normalized = re.sub(r'\\text\s*\{([^}]*)\}', r'\1', normalized)
        normalized = re.sub(r'\\mathrm\s*\{([^}]*)\}', r'\1', normalized)
        normalized = re.sub(r'\\mathcal\s*\{([^}]*)\}', r'\1', normalized)
        normalized = re.sub(r'\\operatorname\s*\{([^}]*)\}', r'\1', normalized)
        normalized = re.sub(r'\\boldsymbol\s*\{([^}]*)\}', r'\1', normalized)            
        
        normalized = re.sub(r'\\frac\s*\{', r'\\frac{', normalized)
        normalized = re.sub(r'\\max\s*\(', r'max(', normalized)
        normalized = re.sub(r'\\max\s*\{', r'max{', normalized)
        
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        
        return normalized
   
    def _mergeConsecutiveLists(self, structure)-> list:
        """
        Post-process structure to merge consecutive list elements that should be unified.

            :param structure: List of elements in the page structure

            returns: New structure with consecutive lists merged
        """
        if not structure:
            return structure
        
        merged = []
        currentList = None
        
        for element in structure:
            if element["elementType"] == "List":
                if currentList is None:
                    currentList = element
                else:
                    currentList["listEntries"].extend(element["listEntries"])
            else:
                if currentList is not None:
                    merged.append(currentList)
                    currentList = None
                merged.append(element)
        
        if currentList is not None:
            merged.append(currentList)
        
        for i, element in enumerate(merged):
            element["id"] = i + 1
        
        return merged

    def markdownToHTML(self, markdown: str) -> str:
        """
        Function to convert Markdown into HTML using MarkdownIt.
        
        :param self: Description
        :param markdown: Description
        :type markdown: str

        :return: HTML string converted from Markdown
        :rtype: str
        """
        md = MarkdownIt(config="gfm-like")
        html = md.render(markdown)
        return html
    
    def adaptHTML(self, html: str):
        """
        Function to adapt HTML into structured evaluation-Format. Uses BS4 and Tagnames to extract elements out of HTML which is taken from Markdown conversion.
        
        :param self: Description
        :param html: Description
        :type html: str

        :return: structured format of the page content
        :rtype: list of dicts with elementType and content/metadata
        """
        soup = BeautifulSoup(html, "lxml")
        pageDiv = soup.find("div", class_="page")
        if pageDiv:
            tags = pageDiv.find_all(recursive=True)
        else:
            tags = soup.body.find_all(recursive=True)
        structure = []
        elementcounter = 0

        for tag in tags:
            paragraph = tag if tag.name in ["p", "caption", "figcaption"] else None
            table = tag if tag.name in ["table"] else None
            header = tag if tag.name in ["h1", "h2", "h3", "h4"] else None
            listtag = tag if tag.name in ["ol","ul"] else None
            code = tag if tag.name in ["pre", "code"] else None
            
            if table:
                elementcounter += 1

                tableElement = {
                    "elementType": "Table",
                    "id": elementcounter,
                    "headers": [],
                    "rows": [],
                    "metadata": {
                        "hasMergedCells": False,
                        "maxColspan": 1,
                        "maxRowspan": 1
                    }
                }
                
                maxColspan = 1
                maxRowspan = 1
                hasMerged = False
                
                rows = tag.find_all("tr")

            
                for rowID, row in enumerate(rows):
                    rowObject = {"rowIndex": rowID, "cells": []}
                    
                    cells = row.find_all(["th", "td"])
                    
                    for cell in cells:
                        colspan = int(cell.get("colspan", 1))
                        rowspan = int(cell.get("rowspan", 1))
                        content = cell.get_text(strip=True)
                        
                        if colspan > 1 or rowspan > 1:
                            hasMerged = True
                            maxColspan = max(maxColspan, colspan)
                            maxRowspan = max(maxRowspan, rowspan)
                        
                        cellObject = {
                            "content": content,
                            "colspan": colspan,
                            "rowspan": rowspan
                        }
                        
                        rowObject["cells"].append(cellObject)
                    
                    isHeaderRow = all(cell.name == "th" for cell in cells)
                    
                    if isHeaderRow:
                        tableElement["headers"].append(rowObject)
                    else:
                        tableElement["rows"].append(rowObject)
                
                tableElement["metadata"]["hasMergedCells"] = hasMerged
                tableElement["metadata"]["maxColspan"] = maxColspan
                tableElement["metadata"]["maxRowspan"] = maxRowspan  
                tableElement["metadata"]["numRows"] = len(tableElement["rows"]) + len(tableElement["headers"])
                tableElement["metadata"]["numCols"] = max(
                    sum(c["colspan"] for c in row["cells"]) for row in tableElement["rows"]
                ) if tableElement["rows"] else 0
                
                structure.append(tableElement)

            if listtag and listtag.parent.name not in ["td", "th", "li", "ol", "ul"]:
                
                listEntries = []

                listEntries = self.flattenListItem(listtag, listEntries)

                if listEntries:
                    elementcounter += 1
                    listElement = {
                        "elementType": "List",
                        "listEntries": listEntries,
                        "id": elementcounter
                    }

                else:
                    continue  

                structure.append(listElement)
            
            if paragraph and  paragraph.parent.name not in ["td", "th", "li"] and paragraph.get_text() not in [".",""]:
                    elementcounter +=1
                    paragraphText = paragraph.get_text()
                    equations = re.findall(r"\$\$(.*?)\$\$", paragraphText, re.DOTALL)
                    equations += re.findall(r"\\\[(.*?)\\\]", paragraphText, re.DOTALL)
                    if not equations:
                        bracketContent = re.findall(r"^\s*\[(.*?)\]\s*$", paragraphText, re.DOTALL)
                        if bracketContent and self.hasLatexContent(bracketContent[0]):
                            equations = bracketContent

                    if equations:
                        textelement = {
                            "elementType": "Equation",
                            "content": self.normalizeEquation(paragraphText),
                            "id": elementcounter
                            }
                        
                    else:
                        textelement = {
                            "elementType": "Text", 
                            "content": paragraphText,
                            "id":elementcounter
                        }
                    
                    structure.append(textelement)

            if header:
                elementcounter+=1
                headerelement = {
                    "elementType": "Header",
                    "headerlevel": int(tag.name[1]),
                    "content": tag.get_text(),
                    "id":elementcounter
                }
                structure.append(headerelement)

            if code and code.parent.name not in ["td", "th", "li", "ol", "ul", "pre", "code", "p"]:
                if code.get("class") in ["language-markdown","language-md"]:
                    elementcounter+=1
                    codecontent = code.get_text()
                    textelement = {
                        "elementType": "Text", 
                        "content": codecontent,
                        "id":elementcounter
                    }
                    structure.append(textelement)
                else:
                    elementcounter+=1

                    codecontent = code.get_text()
                    codeelement = {
                        "elementType":"Code",
                        "content": codecontent,
                        "id": elementcounter
                    }
                    structure.append(codeelement)

        elementcounter+=1
        
        structure = self._mergeConsecutiveLists(structure)
        return structure        