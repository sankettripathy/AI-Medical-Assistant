import logging
from typing import Dict
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from datetime import datetime
import os

logger = logging.getLogger(__name__)




class PDFGenerator:
    """
    Generates PDF reports from structured data
    """
    
    def __init__(self):
        self.styles = None
        try:
            self.styles = getSampleStyleSheet()
            self._setup_custom_styles()
        except Exception as e:
            logger.error(f"Error initializing PDFGenerator: {e}")
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        try:
            # Title style
            self.styles.add(ParagraphStyle(
                name='CustomTitle',
                parent=self.styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#1a237e'),
                spaceAfter=30,
                alignment=TA_CENTER,
                fontName='Helvetica-Bold'
            ))

            # Section heading style
            self.styles.add(ParagraphStyle(
                name='SectionHeading',
                parent=self.styles['Heading2'],
                fontSize=16,
                textColor=colors.HexColor('#283593'),
                spaceAfter=12,
                spaceBefore=12,
                fontName='Helvetica-Bold'
            ))

            # Body text style
            self.styles.add(ParagraphStyle(
                name='CustomBody',
                parent=self.styles['BodyText'],
                fontSize=11,
                alignment=TA_JUSTIFY,
                spaceAfter=12,
                leading=14
            ))

        except KeyError as e:
            logger.warning(f"Style already exists: {e}")
        except Exception as e:
            logger.error(f"Error in setting up styles: {e}")

    
    def create_report(self, report_data: Dict, output_path: str) -> str:
        """
        Create a PDF report from structured report data
        
        Args:
            report_data: Dictionary containing report structure and content
            output_path: Path where PDF should be saved (can be relative or absolute)
        
        Returns:
            str: Absolute path to the generated PDF file
        """
        try:
            # Convert to absolute path
            abs_output_path = os.path.abspath(output_path)
            
            # Ensure directory exists
            output_dir = os.path.dirname(abs_output_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)
            
            # Create PDF document
            doc = SimpleDocTemplate(
                abs_output_path,
                pagesize=letter,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # Container for the 'Flowable' objects
            elements = []
            
            # Add title
            title = report_data.get('title', 'Medical Report')
            elements.append(Paragraph(title, self.styles['CustomTitle']))
            elements.append(Spacer(1, 0.2 * inch))
            
            # Add generation date
            date_str = datetime.utcnow().strftime('%B %d, %Y')
            date_para = Paragraph(
                f"<i>Generated on: {date_str}</i>",
                self.styles['Normal']
            )
            elements.append(date_para)
            elements.append(Spacer(1, 0.3 * inch))
            
            # Add table of contents if available
            if 'toc' in report_data and report_data['toc']:
                elements.append(Paragraph("Table of Contents", self.styles['SectionHeading']))
                for item in report_data['toc']:
                    toc_item = Paragraph(
                        f"• {item['title']}",
                        self.styles['Normal']
                    )
                    elements.append(toc_item)
                elements.append(PageBreak())
            
            # Add sections
            for section in report_data.get('sections', []):
                self._add_section(elements, section)
            
            # Build PDF
            doc.build(elements)
            logger.info(f"PDF report created: {abs_output_path}")
            
            # Return absolute path
            return abs_output_path
        
        except Exception as e:
            logger.error(f"Error creating PDF: {str(e)}")
            raise
    
    def _add_section(self, elements: list, section: Dict):
        """
        Add a section to the PDF
        """
        # Add section title
        title = section.get('title', 'Untitled Section')
        elements.append(Paragraph(title, self.styles['SectionHeading']))
        elements.append(Spacer(1, 0.1 * inch))
        
        # Add section content based on type
        content_type = section.get('type', 'text')
        content = section.get('content', '')
        
        if content_type == 'text':
            self._add_text_content(elements, content)
        
        elif content_type == 'table':
            self._add_table_content(elements, content)
        
        elif content_type == 'image':
            self._add_image_content(elements, content)
        
        elements.append(Spacer(1, 0.3 * inch))
    
    def _add_text_content(self, elements: list, content: str):
        """
        Add text content to PDF
        """
        if isinstance(content, str):
            # Split into paragraphs
            paragraphs = content.split('\n\n')
            for para_text in paragraphs:
                if para_text.strip():
                    para = Paragraph(para_text.strip(), self.styles['CustomBody'])
                    elements.append(para)
                    elements.append(Spacer(1, 0.1 * inch))
    
    def _add_table_content(self, elements: list, content):
        """
        Add table content to PDF
        """
        if isinstance(content, list) and len(content) > 0:
            for table_data in content:
                if isinstance(table_data, dict) and 'data' in table_data:
                    table_rows = table_data['data']
                    
                    # Create table
                    if table_rows:
                        table = Table(table_rows)
                        table.setStyle(TableStyle([
                            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3f51b5')),
                            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                            ('FONTSIZE', (0, 0), (-1, 0), 12),
                            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                            ('GRID', (0, 0), (-1, -1), 1, colors.black)
                        ]))
                        elements.append(table)
                        elements.append(Spacer(1, 0.2 * inch))
    
    def _add_image_content(self, elements: list, content):
        """
        Add image content to PDF
        """
        if isinstance(content, list):
            for image_data in content:
                if isinstance(image_data, dict) and 'path' in image_data:
                    image_path = image_data['path']
                    if os.path.exists(image_path):
                        try:
                            img = Image(image_path, width=4*inch, height=3*inch)
                            elements.append(img)
                            elements.append(Spacer(1, 0.2 * inch))
                        except Exception as e:
                            logger.error(f"Error adding image: {str(e)}")
                            elements.append(Paragraph(
                                f"[Image could not be loaded: {image_path}]",
                                self.styles['Normal']
                            ))