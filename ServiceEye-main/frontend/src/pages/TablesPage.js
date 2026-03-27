import React from 'react';
import './Page.css';
import TablesGrid from '../components/TablesGrid';

function TablesPage({ tables }) {
  return (
    <div className="page">
      <div className="page-header">
        <h1>Tables Management</h1>
        <p>Monitor and manage all restaurant tables</p>
      </div>

      <div className="page-content">
        <div className="tables-page-grid">
          <TablesGrid tables={tables} />
        </div>
      </div>
    </div>
  );
}

export default TablesPage;
