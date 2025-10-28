import React, { useState, useRef } from 'react';
import axios from 'axios';
import './DocumentUpload.css';

function DocumentUpload({ sessionId, onDocumentsUploaded, apiBaseUrl }) {
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const fileInputRef = useRef(null);

  const allowedExtensions = ['pdf', 'docx', 'xlsx', 'xls', 'png', 'jpg', 'jpeg'];

  const handleFileSelect = (event) => {
    const selectedFiles = Array.from(event.target.files);
    const validFiles = selectedFiles.filter(file => {
      const extension = file.name.split('.').pop().toLowerCase();
      return allowedExtensions.includes(extension);
    });

    if (validFiles.length !== selectedFiles.length) {
      alert('Some files were rejected. Only PDF, DOCX, XLSX, and image files are allowed.');
    }

    setFiles(prevFiles => [...prevFiles, ...validFiles]);
  };

  const handleDragOver = (event) => {
    event.preventDefault();
    event.stopPropagation();
  };

  const handleDrop = (event) => {
    event.preventDefault();
    event.stopPropagation();
    
    const droppedFiles = Array.from(event.dataTransfer.files);
    const validFiles = droppedFiles.filter(file => {
      const extension = file.name.split('.').pop().toLowerCase();
      return allowedExtensions.includes(extension);
    });

    if (validFiles.length !== droppedFiles.length) {
      alert('Some files were rejected. Only PDF, DOCX, XLSX, and image files are allowed.');
    }

    setFiles(prevFiles => [...prevFiles, ...validFiles]);
  };

  const removeFile = (index) => {
    setFiles(prevFiles => prevFiles.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (files.length === 0) {
      alert('Please select files to upload');
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    const formData = new FormData();
    formData.append('session_id', sessionId);
    
    files.forEach(file => {
      formData.append('files', file);
    });

    try {
      const response = await axios.post(
        `${apiBaseUrl}/upload`,
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
          onUploadProgress: (progressEvent) => {
            const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            setUploadProgress(progress);
          },
        }
      );

      setUploadedFiles(prevFiles => [...prevFiles, ...response.data.files]);
      onDocumentsUploaded(response.data.files);
      setFiles([]);
      alert(`Successfully uploaded ${response.data.files.length} documents!`);
    } catch (error) {
      console.error('Error uploading files:', error);
      alert('Failed to upload files. Please try again.');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };

  const getFileIcon = (filename) => {
    const ext = filename.split('.').pop().toLowerCase();
    const icons = {
      pdf: '📕',
      docx: '📘',
      xlsx: '📗',
      xls: '📗',
      png: '🖼️',
      jpg: '🖼️',
      jpeg: '🖼️'
    };
    return icons[ext] || '📄';
  };

  return (
    <div className="document-upload-container">
      <div className="upload-section">
        <h2>Upload Medical Documents</h2>
        <p className="upload-description">
          Upload PDF, Word (DOCX), Excel (XLSX/XLS), or Image files containing medical information
        </p>

        <div
          className="drop-zone"
          onDragOver={handleDragOver}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current.click()}
        >
          <div className="drop-zone-content">
            <div className="upload-icon">📤</div>
            <h3>Drag & Drop Files Here</h3>
            <p>or click to browse</p>
            <p className="file-types">Supported: PDF, DOCX, XLSX, XLS, PNG, JPG, JPEG</p>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.docx,.xlsx,.xls,.png,.jpg,.jpeg"
            onChange={handleFileSelect}
            style={{ display: 'none' }}
          />
        </div>

        {files.length > 0 && (
          <div className="selected-files">
            <h3>Selected Files ({files.length})</h3>
            <div className="file-list">
              {files.map((file, index) => (
                <div key={index} className="file-item">
                  <span className="file-icon">{getFileIcon(file.name)}</span>
                  <div className="file-info">
                    <div className="file-name">{file.name}</div>
                    <div className="file-size">{formatFileSize(file.size)}</div>
                  </div>
                  <button
                    className="remove-button"
                    onClick={(e) => {
                      e.stopPropagation();
                      removeFile(index);
                    }}
                    disabled={uploading}
                  >
                    ✕
                  </button>
                </div>
              ))}
            </div>

            <button
              className="upload-button"
              onClick={handleUpload}
              disabled={uploading}
            >
              {uploading ? `Uploading... ${uploadProgress}%` : 'Upload Files'}
            </button>

            {uploading && (
              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{ width: `${uploadProgress}%` }}
                ></div>
              </div>
            )}
          </div>
        )}

        {uploadedFiles.length > 0 && (
          <div className="uploaded-files-section">
            <h3>✅ Uploaded Documents ({uploadedFiles.length})</h3>
            <div className="uploaded-list">
              {uploadedFiles.map((file, index) => (
                <div key={index} className="uploaded-item">
                  <span className="file-icon">{getFileIcon(file.filename)}</span>
                  <div className="file-details">
                    <div className="file-name">{file.filename}</div>
                    <div className="file-meta">
                      {file.file_type.toUpperCase()} • {file.pages} page(s)
                    </div>
                  </div>
                  <span className="status-badge">Processed</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default DocumentUpload;