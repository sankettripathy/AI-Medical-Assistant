"""
Agents module for Healthcare AI Assistant

This module contains all the specialized agents that work together
to process documents, answer questions, and generate reports.
"""

from .orchestrator import Orchestrator
from .document_loader import DocumentLoaderAgent
from .qa_agent import QAAgent
from .extraction_agent import ExtractionAgent
from .report_assembly_agent import ReportAssemblyAgent
from .summarization_agent import SummarizationAgent

__all__ = [
    'Orchestrator',
    'DocumentLoaderAgent',
    'QAAgent',
    'ExtractionAgent',
    'ReportAssemblyAgent',
    'SummarizationAgent'
]

__version__ = '1.0.0'