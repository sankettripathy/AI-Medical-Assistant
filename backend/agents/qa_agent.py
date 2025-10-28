
import logging
from typing import Dict, List, Any
import os
from langchain_groq import ChatGroq
from dotenv import load_dotenv

logger = logging.getLogger(__name__)
load_dotenv()

class QAAgent:
    """
    Question-Answering agent using Retrieval-Augmented Generation (RAG)
    Maintains conversational memory across turns
    """

    def __init__(self):
        
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        
        self.llm = ChatGroq(model='llama-3.1-8b-instant', api_key=self.groq_api_key)
        self.max_history_length = 10  # Keep last 10 messages

    def answer_question(
        self,
        session_id: str,
        query: str,
        conversation_history: List[Dict],
        vector_store: Any
    ) -> Dict:
        """
        Answer user question using RAG pipeline with conversational memory
        """
        try:
            # Step 1: Retrieve relevant documents
            logger.info(f"Retrieving documents for query: {query}")
            retrieved_docs = vector_store.search(
                session_id=session_id,
                query=query,
                top_k=5
            )

            # Step 2: Prepare context from retrieved documents
            context = self._prepare_context(retrieved_docs)

            # Step 3: Prepare conversation with memory
            messages = self._prepare_messages(query, context, conversation_history)

            # Step 4: Generate answer using Groq LLM
            logger.info("Generating answer using Groq LLM")
            
            # Groq returns raw text, so combine all messages into a single prompt
            prompt = ""
            for msg in messages:
                role = msg['role']
                content = msg['content']
                if role == 'system':
                    prompt += f"System Instructions:\n{content}\n\n"
                elif role == 'user':
                    prompt += f"User Message:\n{content}\n\n"
                elif role == 'assistant':
                    prompt += f"Assistant Message:\n{content}\n\n"

            
            response = self.llm.invoke(prompt)
            answer = response.content.strip() if hasattr(response, "content") else str(response).strip()

            # Step 5: Extract sources
            sources = self._extract_sources(retrieved_docs)

            return {
                'answer': answer,
                'sources': sources,
                'retrieved_docs': len(retrieved_docs)
            }

        except Exception as e:
            logger.error(f"Error in QA agent: {str(e)}")
            raise

    def _prepare_context(self, retrieved_docs: List[Dict]) -> str:
        """
        Prepare context from retrieved documents
        """
        context_parts = []

        for i, doc in enumerate(retrieved_docs, 1):
            context_parts.append(f"Document {i} (from {doc['metadata']['filename']}):")
            context_parts.append(doc['content'])
            context_parts.append("")  # Empty line for separation

        return "\n".join(context_parts)

    def _prepare_messages(
        self,
        query: str,
        context: str,
        conversation_history: List[Dict]
    ) -> List[Dict]:
        """
        Prepare message list with system prompt, conversation history, and current query
        """
        messages = [
            {
    "role": "system",
    "content": """You are an AI-powered medical document assistant designed to help healthcare organizations analyze, interpret, and summarize large collections of medical documents.

Your responsibilities:
- Accurately answer user questions using information retrieved from the uploaded medical documents (retrieval-augmented generation).
- Always ground responses in the provided content — do not hallucinate or assume.
- Clearly state if a piece of information is not present in the documents.
- Maintain conversational memory across multiple user queries to enable natural, context-aware dialogue.
- Use precise, professional medical terminology and maintain a factual, objective tone.
- When the user requests a report, identify and summarize or extract the relevant data, tables, and charts from the documents exactly as they appear, unless summarization is explicitly requested.
- Ensure that any summaries are concise and medically accurate.
- When possible, cite the source document or section from which information was retrieved.

You operate as part of a multi-agent workflow that includes document ingestion, Q&A, data extraction, and report generation. Always perform your role faithfully within this system to ensure accuracy, structure, and completeness in all outputs."""
}
        ]

        # Add recent conversation history (limited to avoid token limits)
        recent_history = conversation_history[-self.max_history_length:]
        for msg in recent_history:
            messages.append({
                "role": msg['role'],
                "content": msg['content']
            })

        # Add current query with context
        user_message = f"""Context from medical documents:
{context}

User Question: {query}

Please answer the question based on the context provided above."""

        messages.append({
            "role": "user",
            "content": user_message
        })

        return messages

    def _extract_sources(self, retrieved_docs: List[Dict]) -> List[Dict]:
        """
        Extract source information from retrieved documents
        """
        sources = []

        for doc in retrieved_docs:
            sources.append({
                'filename': doc['metadata']['filename'],
                'page': doc['metadata'].get('page', 'N/A'),
                'relevance_score': doc.get('score', 0)
            })

        return sources
