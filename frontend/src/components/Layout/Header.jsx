import React from 'react';
import { Menu, FileText, Database } from 'lucide-react';
import '../../styles/Header.css';

const Header = ({ onMenuClick, stats }) => {
  return (
    <header className="app-header">
      <div className="header-left">
        <button className="menu-button" onClick={onMenuClick}>
          <Menu size={24} />
        </button>
        
        <div className="header-title">
          <FileText size={28} />
          <div>
            <h1>SOP Chatbot</h1>
            <p>PT Semen Indonesia (Persero) Tbk</p>
          </div>
        </div>
      </div>
      
      {stats && (
        <div className="header-stats">
          <div className="stat-item">
            <Database size={16} />
            <span>{stats.total_documents} Dokumen</span>
          </div>
          <div className="stat-item">
            <FileText size={16} />
            <span>{stats.total_chunks} Chunks</span>
          </div>
        </div>
      )}
    </header>
  );
};

export default Header;