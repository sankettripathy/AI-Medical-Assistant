import React, { useState } from 'react';
import axios from 'axios';
import './ReportGenerator.css';

function ReportGenerator({ sessionId, uploadedDocs, apiBaseUrl }) {
  const [selectedSections, setSelectedSections] = useState([]);
  const [customSection, setCustomSection] = useState('');
  const [generating, setGenerating] = useState(false);
  const [generatedReport, setGeneratedReport] = useState(null);

  const availableSections = [
    { id: 'introduction', label: 'Introduction', icon: '📋' },
    { id: 'clinical_findings', label: 'Clinical Findings', icon: '🔬' },
    { id: 'patient_information', label: 'Patient Information', icon: '👤' },
    { id: 'test_results', label: 'Test Results', icon: '🧪' },
    { id: 'medications', label: 'Medications', icon: '💊' },
    { id: 'diagnosis', label: 'Diagnosis', icon: '🩺' },
    { id: 'patient_tables', label: 'Patient Tables', icon: '📊' },
    { id: 'graphs', label: 'Graphs and Charts', icon: '📈' },
    { id: 'summary', label: 'Summary', icon: '📝' }
  ];

  const toggleSection = (sectionId) => {
    setSelectedSections(prev => {
      if (prev.includes(sectionId)) {
        return prev.filter(id => id !== sectionId);
      } else {
        return [...prev, sectionId];
      }
    });
  };

  const addCustomSection = () => {
    if (customSection.trim() && !selectedSections.includes(customSection.trim())) {
      setSelectedSections(prev => [...prev, customSection.trim()]);
      setCustomSection('');
    }
  };

  const removeSection = (sectionId) => {
    setSelectedSections(prev => prev.filter(id => id !== sectionId));
  };

  const handleGenerateReport = async () => {
    if (selectedSections.length === 0) {
      alert('Please select at least one section for the report');
      return;
    }

    setGenerating(true);
    setGeneratedReport(null);

    try {
      const response = await axios.post(`${apiBaseUrl}/report/generate`, {
        session_id: sessionId,
        sections: selectedSections
      });

      setGeneratedReport({
        report_id: response.data.report_id,
        download_url: response.data.download_url
      });

      alert('Report generated successfully!');
    } catch (error) {
      console.error('Error generating report:', error);
      alert('Failed to generate report. Please try again.');
    } finally {
      setGenerating(false);
    }
  };

  const handleDownloadReport = () => {
    if (generatedReport) {
      window.open(`${apiBaseUrl}${generatedReport.download_url}`, '_blank');
    }
  };

  const getSectionLabel = (sectionId) => {
    const section = availableSections.find(s => s.id === sectionId);
    return section ? section.label : sectionId;
  };

  const getSectionIcon = (sectionId) => {
    const section = availableSections.find(s => s.id === sectionId);
    return section ? section.icon : '📄';
  };

  return (
    <div className="report-generator">
      <div className="report-header">
        <h2>📄 Generate Medical Report</h2>
        <p>Select sections to include in your PDF report</p>
      </div>

      <div className="report-content">
        <div className="section-selection">
          <h3>Available Sections</h3>
          <div className="sections-grid">
            {availableSections.map(section => (
              <div
                key={section.id}
                className={`section-card ${selectedSections.includes(section.id) ? 'selected' : ''}`}
                onClick={() => toggleSection(section.id)}
              >
                <div className="section-icon">{section.icon}</div>
                <div className="section-label">{section.label}</div>
                {selectedSections.includes(section.id) && (
                  <div className="check-mark">✓</div>
                )}
              </div>
            ))}
          </div>

          <div className="custom-section">
            <h3>Add Custom Section</h3>
            <div className="custom-section-input">
              <input
                type="text"
                value={customSection}
                onChange={(e) => setCustomSection(e.target.value)}
                placeholder="Enter custom section name..."
                onKeyPress={(e) => e.key === 'Enter' && addCustomSection()}
              />
              <button onClick={addCustomSection} className="add-button">
                Add
              </button>
            </div>
          </div>
        </div>

        <div className="selected-sections-panel">
          <h3>Selected Sections ({selectedSections.length})</h3>
          
          {selectedSections.length === 0 ? (
            <div className="empty-state">
              <p>No sections selected yet</p>
              <p className="empty-hint">Click on sections above to add them</p>
            </div>
          ) : (
            <div className="selected-sections-list">
              {selectedSections.map((sectionId, index) => (
                <div key={sectionId} className="selected-section-item">
                  <span className="section-number">{index + 1}</span>
                  <span className="section-icon">{getSectionIcon(sectionId)}</span>
                  <span className="section-name">{getSectionLabel(sectionId)}</span>
                  <button
                    className="remove-section-button"
                    onClick={() => removeSection(sectionId)}
                  >
                    ✕
                  </button>
                </div>
              ))}
            </div>
          )}

          <div className="document-info">
            <h4>Documents to Include</h4>
            <div className="doc-list">
              {uploadedDocs.map((doc, index) => (
                <div key={index} className="doc-item-mini">
                  <span>📄</span>
                  <span>{doc.filename}</span>
                </div>
              ))}
            </div>
          </div>

          <button
            className="generate-button"
            onClick={handleGenerateReport}
            disabled={generating || selectedSections.length === 0}
          >
            {generating ? (
              <>
                <span className="spinner-small"></span>
                Generating Report...
              </>
            ) : (
              <>
                ✨ Generate PDF Report
              </>
            )}
          </button>

          {generatedReport && (
            <div className="report-ready">
              <div className="success-message">
                <span className="success-icon">✅</span>
                <div>
                  <p className="success-title">Report Generated Successfully!</p>
                  <p className="success-subtitle">Your medical report is ready to download</p>
                </div>
              </div>
              <button className="download-button" onClick={handleDownloadReport}>
                📥 Download PDF Report
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="report-info-box">
        <h4>ℹ️ Report Generation Notes</h4>
        <ul>
          <li>Select the sections you want to include in your report</li>
          <li>Content will be extracted exactly as it appears in documents</li>
          <li>If you select "Summary", the AI will generate a concise summary</li>
          <li>Tables and graphs will be preserved in their original format</li>
          <li>The final report will be exported as a downloadable PDF</li>
        </ul>
      </div>
    </div>
  );
}

export default ReportGenerator;