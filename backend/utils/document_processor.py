import os
import logging
from typing import Dict, List
import PyPDF2
import pdfplumber
# from docx import newdocument as Document
from docx import Document

import pandas as pd
from PIL import Image
import pytesseract

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Handles extraction and processing of multiple document formats
    """
    
    def __init__(self):
        self.supported_formats = {
            'pdf': self._process_pdf,
            'docx': self._process_docx,
            'xlsx': self._process_excel,
            'xls': self._process_excel,
            'png': self._process_image,
            'jpg': self._process_image,
            'jpeg': self._process_image
        }
    
    def process_document(self, filepath: str) -> Dict:
        """
        Main method to process any supported document type
        """
        try:
            file_extension = filepath.rsplit('.', 1)[1].lower()
            
            if file_extension not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_extension}")
            
            logger.info(f"Processing {file_extension} file: {filepath}")
            
            processor = self.supported_formats[file_extension]
            result = processor(filepath)
            
            result['file_type'] = file_extension
            result['filepath'] = filepath
            
            return result
        
        except Exception as e:
            logger.error(f"Error processing document: {str(e)}")
            raise
    
    def _process_pdf(self, filepath: str) -> Dict:
        """
        Extract text, tables, and metadata from PDF files
        """
        text_content = []
        tables = []
        metadata = {}
        
        try:
            # Extract text using PyPDF2
            with open(filepath, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = len(pdf_reader.pages)
                
                # Extract metadata
                if pdf_reader.metadata:
                    metadata = {
                        'title': pdf_reader.metadata.get('/Title', ''),
                        'author': pdf_reader.metadata.get('/Author', ''),
                        'pages': num_pages
                    }
                
                # Extract text from each page
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    text = page.extract_text()
                    if text.strip():
                        text_content.append({
                            'page': page_num,
                            'content': text
                        })
            
            # Extract tables using pdfplumber
            with pdfplumber.open(filepath) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_tables = page.extract_tables()
                    for table_idx, table in enumerate(page_tables):
                        if table:
                            tables.append({
                                'page': page_num,
                                'table_index': table_idx,
                                'data': table
                            })
            
            # Combine all text
            full_text = "\n\n".join([f"Page {item['page']}:\n{item['content']}" 
                                     for item in text_content])
            
            return {
                'text': full_text,
                'pages': num_pages,
                'tables': tables,
                'metadata': metadata
            }
        
        except Exception as e:
            logger.error(f"Error processing PDF: {str(e)}")
            raise
    
    def _process_docx(self, filepath: str) -> Dict:
        """
        Extract text and tables from Word documents
        """
        try:
            doc = Document(filepath)
            
            # Extract paragraphs
            text_content = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text_content.append(para.text)
            
            # Extract tables
            tables = []
            for table_idx, table in enumerate(doc.tables):
                table_data = []
                for row in table.rows:
                    row_data = [cell.text for cell in row.cells]
                    table_data.append(row_data)
                tables.append({
                    'table_index': table_idx,
                    'data': table_data
                })
            
            full_text = "\n\n".join(text_content)
            
            return {
                'text': full_text,
                'pages': 1,  # Word doesn't have strict pages
                'tables': tables,
                'metadata': {
                    'paragraphs': len(text_content),
                    'tables': len(tables)
                }
            }
        
        except Exception as e:
            logger.error(f"Error processing DOCX: {str(e)}")
            raise
    
    def _process_excel(self, filepath: str) -> Dict:
        """
        Extract data from Excel files
        """
        try:
            # Read all sheets
            excel_file = pd.ExcelFile(filepath)
            sheets_data = {}
            all_text = []
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(filepath, sheet_name=sheet_name)
                
                # Convert dataframe to text
                sheet_text = f"Sheet: {sheet_name}\n"
                sheet_text += df.to_string()
                all_text.append(sheet_text)
                
                # Store structured data
                sheets_data[sheet_name] = {
                    'data': df.to_dict('records'),
                    'columns': df.columns.tolist(),
                    'shape': df.shape
                }
            
            full_text = "\n\n".join(all_text)
            
            return {
                'text': full_text,
                'pages': len(excel_file.sheet_names),
                'tables': sheets_data,
                'metadata': {
                    'sheets': len(excel_file.sheet_names),
                    'sheet_names': excel_file.sheet_names
                }
            }
        
        except Exception as e:
            logger.error(f"Error processing Excel: {str(e)}")
            raise
    
    def _process_image(self, filepath: str) -> Dict:
        """
        Extract text from images using OCR
        """
        try:
            image = Image.open(filepath)
            
            # Perform OCR
            text = pytesseract.image_to_string(image)
            
            # Get image metadata
            width, height = image.size
            
            return {
                'text': text,
                'pages': 1,
                'tables': [],
                'metadata': {
                    'width': width,
                    'height': height,
                    'format': image.format,
                    'mode': image.mode
                }
            }
        
        except Exception as e:
            logger.error(f"Error processing image: {str(e)}")
            raise