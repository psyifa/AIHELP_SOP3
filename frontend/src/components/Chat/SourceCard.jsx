import React from 'react';
import { FileText, TrendingUp } from 'lucide-react';
import '../../styles/SourceCard.css';

const SourceCard = ({ source }) => {
  const getRelevanceColor = (similarity) => {
    if (similarity >= 0.8) return 'high';
    if (similarity >= 0.6) return 'medium';
    return 'low';
  };

  const getRelevanceText = (similarity) => {
    if (similarity >= 0.8) return 'Sangat Relevan';
    if (similarity >= 0.6) return 'Relevan';
    return 'Cukup Relevan';
  };

  return (
    <div className="source-card">
      <div className="source-header">
        <div className="source-title">
          <FileText size={16} />
          <span>{source.metadata?.source || 'Unknown'}</span>
        </div>
        
        {source.similarity && (
          <div className={`relevance-badge ${getRelevanceColor(source.similarity)}`}>
            <TrendingUp size={12} />
            <span>{getRelevanceText(source.similarity)}</span>
          </div>
        )}
      </div>
      
      <div className="source-content">
        <p>{source.content}</p>
      </div>
      
      {source.similarity && (
        <div className="source-footer">
          <span className="similarity-score">
            Skor: {(source.similarity * 100).toFixed(1)}%
          </span>
        </div>
      )}
    </div>
  );
};

export default SourceCard;