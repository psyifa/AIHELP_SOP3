import React from 'react';
import { X, FileText, Info, Database } from 'lucide-react';
import '../../styles/Sidebar.css';

const Sidebar = ({ isOpen, onClose, documents, stats }) => {
  return (
    <>
      {isOpen && <div className="sidebar-overlay" onClick={onClose} />}
      
      <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
        <div className="sidebar-header">
          <h2>Informasi</h2>
          <button className="close-button" onClick={onClose}>
            <X size={24} />
          </button>
        </div>
        
        <div className="sidebar-content">
          <section className="sidebar-section">
            <h3>
              <Info size={18} />
              Tentang
            </h3>
            <p>
              Chatbot ini membantu Anda mengakses informasi SOP perusahaan 
              dengan cepat dan mudah menggunakan teknologi AI.
            </p>
          </section>
          
          {stats && (
            <section className="sidebar-section">
              <h3>
                <Database size={18} />
                Statistik
              </h3>
              <div className="stats-grid">
                <div className="stat-box">
                  <span className="stat-label">Total Dokumen</span>
                  <span className="stat-value">{stats.total_documents}</span>
                </div>
                <div className="stat-box">
                  <span className="stat-label">Total Chunks</span>
                  <span className="stat-value">{stats.total_chunks}</span>
                </div>
                <div className="stat-box">
                  <span className="stat-label">Total Size</span>
                  <span className="stat-value">{stats.total_size_mb} MB</span>
                </div>
              </div>
            </section>
          )}
          
          <section className="sidebar-section">
            <h3>
              <FileText size={18} />
              Dokumen SOP
            </h3>
            {documents && documents.length > 0 ? (
              <ul className="documents-list">
                {documents.map((doc, index) => (
                  <li key={index} className="document-item">
                    <FileText size={16} />
                    <div className="document-info">
                      <span className="document-name">{doc.source}</span>
                      <span className="document-meta">
                        {doc.num_chunks} chunks
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="no-documents">Tidak ada dokumen</p>
            )}
          </section>
          
          <section className="sidebar-section">
            <h3>Tips Penggunaan</h3>
            <ul className="tips-list">
              <li>Ajukan pertanyaan dengan jelas dan spesifik</li>
              <li>Gunakan pertanyaan lengkap untuk hasil terbaik</li>
              <li>Lihat sumber referensi untuk informasi detail</li>
            </ul>
          </section>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;