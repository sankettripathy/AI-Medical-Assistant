import logging
from typing import Dict, List
from utils.document_processor import DocumentProcessor

logger = logging.getLogger(__name__)


class DocumentLoaderAgent:
    """
    Handles ingestion and processing of multi-format medical documents
    """
    
    def __init__(self):
        self.processor = DocumentProcessor()
        self.supported_formats = ['pdf', 'docx', 'xlsx', 'xls', 'png', 'jpg', 'jpeg']
    
    def load_document(self, filepath: str) -> Dict:
        """
        Load and process a document
        
        Args:
            filepath: Path to the document file
            
        Returns:
            Dictionary containing processed document data
        """
        try:
            logger.info(f"Loading document: {filepath}")
            
            # Check if format is supported
            file_extension = filepath.rsplit('.', 1)[1].lower()
            if file_extension not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_extension}")
            
            # Process the document
            result = self.processor.process_document(filepath)
            
            logger.info(f"Successfully loaded document: {filepath}")
            return {
                'success': True,
                'data': result,
                'message': f'Document loaded successfully'
            }
        
        except Exception as e:
            logger.error(f"Error loading document {filepath}: {str(e)}")
            return {
                'success': False,
                'data': None,
                'message': f'Error loading document: {str(e)}'
            }
    
    def load_multiple_documents(self, filepaths: List[str]) -> List[Dict]:
        """
        Load multiple documents
        
        Args:
            filepaths: List of document file paths
            
        Returns:
            List of results for each document
        """
        results = []
        
        for filepath in filepaths:
            result = self.load_document(filepath)
            results.append(result)
        
        successful = sum(1 for r in results if r['success'])
        logger.info(f"Loaded {successful}/{len(filepaths)} documents successfully")
        
        return results
    
    def validate_document(self, filepath: str) -> bool:
        """
        Validate if document can be processed
        
        Args:
            filepath: Path to the document file
            
        Returns:
            Boolean indicating if document is valid
        """
        try:
            import os
            
            # Check if file exists
            if not os.path.exists(filepath):
                logger.warning(f"File does not exist: {filepath}")
                return False
            
            # Check file extension
            file_extension = filepath.rsplit('.', 1)[1].lower()
            if file_extension not in self.supported_formats:
                logger.warning(f"Unsupported format: {file_extension}")
                return False
            
            # Check file size (max 50MB)
            file_size = os.path.getsize(filepath)
            max_size = 50 * 1024 * 1024  # 50MB
            if file_size > max_size:
                logger.warning(f"File too large: {file_size} bytes")
                return False
            
            return True
        
        except Exception as e:
            logger.error(f"Error validating document: {str(e)}")
            return False
    
    def get_document_metadata(self, filepath: str) -> Dict:
        """
        Extract basic metadata without full processing
        
        Args:
            filepath: Path to the document file
            
        Returns:
            Dictionary containing metadata
        """
        try:
            import os
            from datetime import datetime
            
            file_extension = filepath.rsplit('.', 1)[1].lower()
            file_size = os.path.getsize(filepath)
            file_name = os.path.basename(filepath)
            
            return {
                'filename': file_name,
                'extension': file_extension,
                'size_bytes': file_size,
                'size_mb': round(file_size / (1024 * 1024), 2),
                'path': filepath,
                'timestamp': datetime.utcnow().isoformat()
            }
        
        except Exception as e:
            logger.error(f"Error getting metadata: {str(e)}")
            return {}