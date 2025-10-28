from typing import Dict
class ReportAssemblyAgent:
    """
    Assembles structured reports from extracted content
    """
    
    def __init__(self):
        pass
    
    def assemble(self, report_data: Dict) -> Dict:
        """
        Assemble final report structure
        """
        try:
            from datetime import datetime
            
            # Add timestamp
            report_data['generated_at'] = datetime.utcnow().isoformat()
            
            # Ensure all sections are properly formatted
            formatted_sections = []
            for section in report_data.get('sections', []):
                formatted_section = {
                    'title': section.get('title', 'Untitled Section'),
                    'content': section.get('content', ''),
                    'type': section.get('type', 'text')
                }
                formatted_sections.append(formatted_section)
            
            report_data['sections'] = formatted_sections
            
            # Add table of contents
            report_data['toc'] = [
                {'title': section['title'], 'page': i+1}
                for i, section in enumerate(formatted_sections)
            ]
            
            return report_data
        
        except Exception as e:
            logger.error(f"Error in report assembly: {str(e)}")
            raise