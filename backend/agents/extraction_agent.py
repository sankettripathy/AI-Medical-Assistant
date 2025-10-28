import logging
from typing import Dict, Any, List
import os
from langchain_groq import ChatGroq

logger = logging.getLogger(__name__)

class ExtractionAgent:
    """
    Extracts specific content (text, tables, images) from documents
    Optionally uses Groq LLM to clean or refine extracted text.
    """

    def __init__(self):
       
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.llm = ChatGroq(model='llama-3.1-8b-instant', api_key=self.groq_api_key)

    def extract(
        self,
        session_id: str,
        section_name: str,
        content_type: str,
        vector_store: Any,
        refine_with_llm: bool = True
    ) -> Any:
        """
        Extract specific content from documents
        """
        try:
            # Search for relevant content
            query = f"Extract all {content_type} from section '{section_name}'"
            results = vector_store.search(session_id, query, top_k=10)

            if content_type == 'text':
                # Extract and combine text
                text_parts = [doc['content'] for doc in results]
                combined_text = "\n\n".join(text_parts)

                if refine_with_llm and combined_text.strip():
                    
                    prompt = f"""
You are a medical AI assistant. Clean and organize the following text, keeping key points and removing redundancies:

{combined_text[:10000]}  # limit input to avoid token overflow
"""
                    combined_text = self.llm.invoke(prompt).strip()

                return combined_text

            elif content_type == 'table':
                # Extract table data from metadata
                tables = []
                for doc in results:
                    if 'tables' in doc['metadata']:
                        tables.extend(doc['metadata']['tables'])
                return tables

            elif content_type == 'image':
                # Extract image references from metadata
                images = []
                for doc in results:
                    if 'images' in doc['metadata']:
                        images.extend(doc['metadata']['images'])
                return images

            return None

        except Exception as e:
            logger.error(f"Error in extraction: {str(e)}")
            raise
