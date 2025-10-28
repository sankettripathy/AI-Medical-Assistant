import logging
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings
import os
import uuid
from langchain_groq import ChatGroq
from langchain_community.embeddings import HuggingFaceEmbeddings 


logger = logging.getLogger(__name__)


class VectorStore:
    """
    Manages document embeddings and vector similarity search using ChromaDB
    """
    
    def __init__(self, persist_directory: str = "./chroma_db"):
        self.client = chromadb.Client(Settings(
            persist_directory=persist_directory,
            anonymized_telemetry=False
        ))
        
        
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.llm = ChatGroq(model='llama-3.1-8b-instant', api_key=self.groq_api_key)
        self.embedding_model = HuggingFaceEmbeddings(model_name='sentence-transformers/all-MiniLM-L6-v2')
        
        # Store collections per session
        self.collections = {}
    
    def _get_collection(self, session_id: str):
        """
        Get or create a collection for a session
        """
        if session_id not in self.collections:
            try:
                self.collections[session_id] = self.client.get_or_create_collection(
                    name=f"session_{session_id}",
                    metadata={"hnsw:space": "cosine"}
                )
            except Exception as e:
                logger.error(f"Error creating collection: {str(e)}")
                raise
        
        return self.collections[session_id]
    
    def _create_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Create embeddings using OpenAI's embedding model
        """
        try:
            
            embeddings = self.embedding_model.embed_documents(texts)
            return embeddings
        
        except Exception as e:
            logger.error(f"Error creating embeddings: {str(e)}")
            raise
    

    def add_document(
    self,
    session_id: str,
    filename: str,
    content: str,
    metadata: Dict
    ) -> str:
        """
        Add a document to the vector store with proper validation, metadata cleanup,
        and logging for debugging.
        """
        try:
            # Check content validity
            if not content or not content.strip():
                raise ValueError(f"❌ Empty or blank content for file: {filename}")

            # Get or create the session collection
            collection = self._get_collection(session_id)

            # Chunk the document
            chunks = self._chunk_text(content, chunk_size=1000, overlap=200)
            if not chunks:
                raise ValueError(f"❌ No text chunks generated for {filename}")

            # Create unique IDs for each chunk
            doc_ids = [f"{session_id}_{filename}_{i}" for i in range(len(chunks))]

            # Create embeddings for each chunk
            logger.info(f"🔹 Creating embeddings for {len(chunks)} chunks from {filename}...")
            embeddings = self._create_embeddings(chunks)
            embeddings = [e.tolist() if hasattr(e, "tolist") else e for e in embeddings]

            # Validate consistency
            if len(chunks) != len(embeddings) or len(chunks) != len(doc_ids):
                raise ValueError(
                    f"❌ Mismatch between chunks ({len(chunks)}), embeddings ({len(embeddings)}), and IDs ({len(doc_ids)})"
                )

            # Prepare metadata for each chunk
            metadatas = []
            for i in range(len(chunks)):
                chunk_metadata = metadata.copy()
                chunk_metadata["filename"] = filename
                chunk_metadata["chunk_index"] = i
                chunk_metadata["session_id"] = session_id

                # Convert list/dict metadata values into strings
                for key, value in list(chunk_metadata.items()):
                    if isinstance(value, (list, dict)):
                        chunk_metadata[key] = str(value)

                metadatas.append(chunk_metadata)

            # Log cleaned metadata (for verification)
            logger.debug(f"🧾 Sample metadata after cleaning: {metadatas[0]}")

            # Add to collection
            logger.info(f"✅ Adding {len(chunks)} chunks to Chroma collection for session: {session_id}")
            collection.add(
                ids=doc_ids,
                embeddings=embeddings,
                documents=chunks,
                metadatas=metadatas,
            )

            logger.info(f"✅ Successfully added {len(chunks)} chunks from {filename}")
            return f"{session_id}_{filename}"

        except Exception as e:
            import traceback
            logger.error(f"❌ Error adding document ({filename}): {str(e)}")
            traceback.print_exc()
            raise




    def search(
        self,
        session_id: str,
        query: str,
        top_k: int = 5
    ) -> List[Dict]:
        """
        Search for relevant documents using semantic similarity
        """
        try:
            collection = self._get_collection(session_id)
            
            # Create query embedding
            query_embedding = self._create_embeddings([query])[0]
            
            # Search in collection
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )
            
            # Format results
            documents = []
            if results['documents'] and len(results['documents']) > 0:
                for i in range(len(results['documents'][0])):
                    documents.append({
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'score': 1 - results['distances'][0][i]  # Convert distance to similarity
                    })
            
            return documents
        
        except Exception as e:
            logger.error(f"Error searching documents: {str(e)}")
            return []
    
    def get_all_content(self, session_id: str) -> str:
        """
        Get all document content for a session (for summarization)
        """
        try:
            collection = self._get_collection(session_id)
            
            # Get all documents
            results = collection.get()
            
            if results['documents']:
                return "\n\n".join(results['documents'])
            
            return ""
        
        except Exception as e:
            logger.error(f"Error getting all content: {str(e)}")
            return ""
    
    
    def _chunk_text(
        self,
        text: str,
        chunk_size: int = 1000,
        overlap: int = 200
    ) -> List[str]:
        """
        Safely split text into overlapping chunks without causing MemoryError.
        """
        try:
            text = text.strip()
            if not text:
                return []

            text_length = len(text)
            logger.info(f"🔹 Text length before chunking: {text_length}")

            # Prevent chunking massive files directly into RAM
            if text_length > 5_000_000:  # ~5 MB text
                logger.warning(
                    f"⚠️ Very large text detected ({text_length:,} chars). Truncating to first 5M characters for processing."
                )
                text = text[:5_000_000]  # cap the text to a manageable size

            chunks = []
            start = 0
            while start < len(text):
                end = min(start + chunk_size, len(text))
                chunk = text[start:end].strip()

                if chunk:
                    chunks.append(chunk)

                if end >= len(text):
                    break
                start = end - overlap  # overlap for context

                # Safety limit to prevent runaway memory use
                if len(chunks) > 5000:
                    logger.warning("⚠️ Chunk limit (5000) reached — stopping further chunking.")
                    break

            logger.info(f"✅ Created {len(chunks)} chunks.")
            return chunks

        except MemoryError:
            logger.error("❌ MemoryError while chunking text. Try smaller chunk size or shorter document.")
            raise
        except Exception as e:
            logger.error(f"❌ Error in _chunk_text: {str(e)}")
            raise