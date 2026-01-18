import React, { useState, useEffect } from 'react';
import ChatInterface from './components/Chat/ChatInterface';
import Header from './components/Layout/Header';
import Sidebar from './components/Layout/Sidebar';
import { apiService } from './services/api';
import './styles/App.css';

function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [documents, setDocuments] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    try {
      setLoading(true);
      const [docsData, statsData] = await Promise.all([
        apiService.getDocuments(),
        apiService.getStats()
      ]);
      
      setDocuments(docsData.documents || []);
      setStats(statsData);
    } catch (error) {
      console.error('Error loading initial data:', error);
    } finally {
      setLoading(false);
    }
  };

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  return (
    <div className="app">
      <Header 
        onMenuClick={toggleSidebar}
        stats={stats}
      />
      
      <div className="app-container">
        <Sidebar 
          isOpen={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
          documents={documents}
          stats={stats}
        />
        
        <main className="main-content">
          <ChatInterface />
        </main>
      </div>
    </div>
  );
}

export default App;