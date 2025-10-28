"""
Healthcare AI Assistant Backend

A Flask-based backend system for processing medical documents,
providing Q&A capabilities through RAG, and generating reports
using multi-agent architecture.
"""

__version__ = '1.0.0'
__author__ = 'Your Name'
__email__ = 'your.email@example.com'

# Import main application
from .app import app

__all__ = ['app']