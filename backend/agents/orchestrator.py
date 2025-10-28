
import json
import logging
from typing import Dict, List, Any
import os
from agents.qa_agent import QAAgent
from agents.extraction_agent import ExtractionAgent
from agents.report_assembly_agent import ReportAssemblyAgent
from agents.summarization_agent import SummarizationAgent
from langchain_groq import ChatGroq

logger = logging.getLogger(__name__)

class Orchestrator:
    """
    Central controller that routes requests to appropriate agents
    and manages the workflow
    """

    def __init__(self):
        # Initialize agents
        self.qa_agent = QAAgent()
        self.extraction_agent = ExtractionAgent()
        self.report_assembly_agent = ReportAssemblyAgent()
        self.summarization_agent = SummarizationAgent()

        
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.llm = ChatGroq(model='llama-3.1-8b-instant', api_key=self.groq_api_key)

    def process_query(
        self,
        session_id: str,
        query: str,
        conversation_history: List[Dict],
        vector_store: Any
    ) -> Dict:
        """
        Process user query and route to appropriate agent
        """
        try:
            # Determine intent using Groq LLM
            intent = self._determine_intent(query, conversation_history)
            logger.info(f"Determined intent: {intent}")

            # Route to appropriate agent
            if intent.get('function') == 'answer_question':
                response = self.qa_agent.answer_question(
                    session_id=session_id,
                    query=query,
                    conversation_history=conversation_history,
                    vector_store=vector_store
                )
                return {
                    'answer': response['answer'],
                    'sources': response.get('sources', []),
                    'agent_used': 'qa_agent'
                }

            elif intent.get('function') == 'extract_data':
                params = intent.get('parameters', {})
                extracted_data = self.extraction_agent.extract(
                    session_id=session_id,
                    section_name=params.get('section_name'),
                    content_type=params.get('content_type'),
                    vector_store=vector_store
                )
                return {
                    'answer': f"Extracted {params.get('content_type')} from {params.get('section_name')}",
                    'data': extracted_data,
                    'agent_used': 'extraction_agent'
                }

            elif intent.get('function') == 'generate_summary':
                params = intent.get('parameters', {})
                summary = self.summarization_agent.summarize(
                    content=params.get('content')
                )
                return {
                    'answer': summary,
                    'agent_used': 'summarization_agent'
                }

            else:
                # Default to QA agent
                response = self.qa_agent.answer_question(
                    session_id=session_id,
                    query=query,
                    conversation_history=conversation_history,
                    vector_store=vector_store
                )
                return {
                    'answer': response['answer'],
                    'sources': response.get('sources', []),
                    'agent_used': 'qa_agent'
                }

        except Exception as e:
            logger.error(f"Error in orchestrator: {str(e)}")
            return {
                'answer': f"I apologize, but I encountered an error: {str(e)}",
                'agent_used': 'error'
            }

    def _determine_intent(self, query: str, conversation_history: List[Dict]) -> Dict:
        """
        Use Groq LLM to determine user intent via prompt engineering
        """
        try:
            # Combine conversation history for context
            context = "\n".join([f"{msg['role']}: {msg['content']}" for msg in conversation_history[-4:]])

            prompt = f"""
You are an AI assistant that decides which function to call based on the user's query.
Available functions:
1. answer_question - Answer questions based on uploaded medical documents
2. extract_data - Extract text, tables, or images from document sections
3. generate_summary - Generate a concise summary of provided content

Conversation context:
{context}

User query:
{query}

Instructions:
Return only a JSON object with two keys:
- function: one of ["answer_question", "extract_data", "generate_summary"]
- parameters: a dictionary containing required parameters for that function
For answer_question, include: {{ "query": "<user question>" }}
For extract_data, include: {{ "section_name": "<section>", "content_type": "<text|table|image>" }}
For generate_summary, include: {{ "content": "<text to summarize>" }}
"""

            
            response = self.llm.invoke(prompt)
            response_text = response.content.strip() if hasattr(response, "content") else str(response).strip()


            # Try to parse JSON
            try:
                intent_json = json.loads(response_text)
            except Exception:
                # Fallback to default
                intent_json = {'function': 'answer_question', 'parameters': {'query': query}}

            return intent_json

        except Exception as e:
            logger.error(f"Error determining intent: {str(e)}")
            return {'function': 'answer_question', 'parameters': {'query': query}}

    def generate_report(
        self,
        session_id: str,
        sections: List[str],
        documents: List[Dict],
        vector_store: Any
    ) -> Dict:
        """
        Coordinate report generation across multiple agents
        """
        try:
            report_data = {
                'title': 'Medical Report',
                'generated_at': '',
                'sections': []
            }

            for section in sections:
                logger.info(f"Processing section: {section}")

                if section.lower() == 'summary':
                    # Get all document content and summarize
                    all_content = vector_store.get_all_content(session_id)
                    summary = self.summarization_agent.summarize(all_content)
                    report_data['sections'].append({
                        'title': 'Summary',
                        'content': summary,
                        'type': 'text'
                    })

                elif 'table' in section.lower():
                    tables = self.extraction_agent.extract(
                        session_id=session_id,
                        section_name=section,
                        content_type='table',
                        vector_store=vector_store
                    )
                    report_data['sections'].append({
                        'title': section,
                        'content': tables,
                        'type': 'table'
                    })

                elif 'graph' in section.lower() or 'chart' in section.lower():
                    images = self.extraction_agent.extract(
                        session_id=session_id,
                        section_name=section,
                        content_type='image',
                        vector_store=vector_store
                    )
                    report_data['sections'].append({
                        'title': section,
                        'content': images,
                        'type': 'image'
                    })

                else:
                    text = self.extraction_agent.extract(
                        session_id=session_id,
                        section_name=section,
                        content_type='text',
                        vector_store=vector_store
                    )
                    report_data['sections'].append({
                        'title': section,
                        'content': text,
                        'type': 'text'
                    })

            # Assemble final report
            final_report = self.report_assembly_agent.assemble(report_data)

            return final_report

        except Exception as e:
            logger.error(f"Error generating report: {str(e)}")
            raise
