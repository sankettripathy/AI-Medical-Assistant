from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime
from agents.orchestrator import Orchestrator
from utils.document_processor import DocumentProcessor
from utils.vector_store import VectorStore
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
REPORTS_FOLDER = 'reports'
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'xlsx', 'xls', 'png', 'jpg', 'jpeg'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORTS_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['REPORTS_FOLDER'] = REPORTS_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size

# Initialize components
orchestrator = Orchestrator()
document_processor = DocumentProcessor()
vector_store = VectorStore()

# Store session data (in production, use Redis or database)
sessions = {}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat()
    })


@app.route('/api/session/create', methods=['POST'])
def create_session():
    """Create a new session for document processing"""
    session_id = str(uuid.uuid4())
    sessions[session_id] = {
        'documents': [],
        'conversation_history': [],
        'created_at': datetime.utcnow().isoformat()
    }
    logger.info(f"Created new session: {session_id}")
    return jsonify({'session_id': session_id})


@app.route('/api/upload', methods=['POST'])
def upload_documents():
    """Upload multiple documents"""
    try:
        session_id = request.form.get('session_id')
        if not session_id or session_id not in sessions:
            return jsonify({'error': 'Invalid session_id'}), 400

        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400

        files = request.files.getlist('files')
        uploaded_files = []

        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_filename = f"{session_id}_{uuid.uuid4()}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                file.save(filepath)

                # Process document
                logger.info(f"Processing document: {filename}")
                processed_data = document_processor.process_document(filepath)
                
                # Store in vector database
                doc_id = vector_store.add_document(
                    session_id=session_id,
                    filename=filename,
                    content=processed_data['text'],
                    metadata=processed_data['metadata']
                )

                uploaded_files.append({
                    'filename': filename,
                    'doc_id': doc_id,
                    'file_type': processed_data['file_type'],
                    'pages': processed_data.get('pages', 0)
                })

                sessions[session_id]['documents'].append({
                    'filename': filename,
                    'filepath': filepath,
                    'doc_id': doc_id,
                    'metadata': processed_data['metadata']
                })

        logger.info(f"Uploaded {len(uploaded_files)} documents for session {session_id}")
        return jsonify({
            'message': f'Successfully uploaded {len(uploaded_files)} documents',
            'files': uploaded_files
        })

    except Exception as e:
        logger.error(f"Error uploading documents: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat interactions with RAG"""
    try:
        data = request.json
        session_id = data.get('session_id')
        message = data.get('message')

        if not session_id or session_id not in sessions:
            return jsonify({'error': 'Invalid session_id'}), 400

        if not message:
            return jsonify({'error': 'Message is required'}), 400

        # Get conversation history
        conversation_history = sessions[session_id].get('conversation_history', [])

        # Process through orchestrator
        logger.info(f"Processing chat message for session {session_id}")
        response = orchestrator.process_query(
            session_id=session_id,
            query=message,
            conversation_history=conversation_history,
            vector_store=vector_store
        )

        # Update conversation history
        conversation_history.append({
            'role': 'user',
            'content': message,
            'timestamp': datetime.utcnow().isoformat()
        })
        conversation_history.append({
            'role': 'assistant',
            'content': response['answer'],
            'timestamp': datetime.utcnow().isoformat()
        })
        sessions[session_id]['conversation_history'] = conversation_history

        return jsonify({
            'answer': response['answer'],
            'sources': response.get('sources', []),
            'agent_used': response.get('agent_used', 'qa_agent')
        })

    except Exception as e:
        logger.error(f"Error in chat: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/report/generate', methods=['POST'])
def generate_report():
    """Generate a structured medical report"""
    try:
        data = request.json
        session_id = data.get('session_id')
        sections = data.get('sections', [])  

        if not session_id or session_id not in sessions:
            return jsonify({'error': 'Invalid session_id'}), 400

        if not sections:
            return jsonify({'error': 'Sections are required'}), 400

        logger.info(f"Generating report for session {session_id} with sections: {sections}")

        # Generate report through orchestrator
        report_data = orchestrator.generate_report(
            session_id=session_id,
            sections=sections,
            documents=sessions[session_id]['documents'],
            vector_store=vector_store
        )

        # Generate PDF
        report_filename = f"report_{session_id}_{uuid.uuid4()}.pdf"
        report_path = os.path.join(app.config['REPORTS_FOLDER'], report_filename)
        
        from utils.pdf_generator import PDFGenerator
        pdf_generator = PDFGenerator()
        pdf_generator.create_report(report_data, report_path)

        return jsonify({
            'message': 'Report generated successfully',
            'report_id': report_filename,
            'download_url': f'/api/report/download/{report_filename}'
        })

    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/report/download/<report_id>', methods=['GET'])
def download_report(report_id):
    """Download generated report"""
    try:
        report_path = os.path.join(app.config['REPORTS_FOLDER'], secure_filename(report_id))
        if not os.path.exists(report_path):
            return jsonify({'error': 'Report not found'}), 404

        return send_file(
            report_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=report_id
        )

    except Exception as e:
        logger.error(f"Error downloading report: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/session/<session_id>/documents', methods=['GET'])
def get_documents(session_id):
    """Get list of uploaded documents for a session"""
    if session_id not in sessions:
        return jsonify({'error': 'Invalid session_id'}), 400

    documents = sessions[session_id].get('documents', [])
    return jsonify({
        'documents': [{
            'filename': doc['filename'],
            'doc_id': doc['doc_id'],
            'metadata': doc['metadata']
        } for doc in documents]
    })


@app.route('/api/session/<session_id>/history', methods=['GET'])
def get_conversation_history(session_id):
    """Get conversation history for a session"""
    if session_id not in sessions:
        return jsonify({'error': 'Invalid session_id'}), 400

    history = sessions[session_id].get('conversation_history', [])
    return jsonify({'history': history})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)