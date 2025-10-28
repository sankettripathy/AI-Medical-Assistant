
import os
import logging
from langchain_groq import ChatGroq

logger = logging.getLogger(__name__)

class SummarizationAgent:
    """
    Generates concise summaries of content using Groq LLM
    """

    def __init__(self):
        
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        
        self.llm = ChatGroq(model='llama-3.1-8b-instant', api_key=self.groq_api_key)

    def summarize(self, content: str, max_length: int = 500) -> str:
        """
        Generate a concise summary of the content
        """
        try:
            if not content or len(content.strip()) == 0:
                return "No content available to summarize."

            prompt = f"""
You are a medical professional creating concise, accurate summaries of medical documents.
Please provide a concise medical summary of the following content. 
Focus on key findings, important data, and main conclusions.
Keep the summary under {max_length} words.

Content:
{content[:10000]}  # limit input to avoid token limits

Summary:
"""

            
            response = self.llm.invoke(prompt)
            summary = response.content.strip() if hasattr(response, "content") else str(response).strip()
            return summary


        except Exception as e:
            logger.error(f"Error in summarization: {str(e)}")
            raise
