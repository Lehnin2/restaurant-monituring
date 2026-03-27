import React from 'react';
import './Page.css';
import MetricsGrid from '../components/MetricsGrid';
import TablesGrid from '../components/TablesGrid';
import AnalyticsChart from '../components/AnalyticsChart';

function DashboardPage({ analytics, tables, historicalData }) {
  return (
    <div className="page">
      <div className="page-header">
        <h1>Dashboard</h1>
        <p>Real-time restaurant monitoring overview</p>
      </div>

      <div className="page-content">
        <MetricsGrid analytics={analytics} />

        <div className="dashboard-grid">
          <div className="dashboard-section">
            <h2 className="section-title">Tables Overview</h2>
            <TablesGrid tables={tables} />
          </div>

          <div className="dashboard-section">
            <h2 className="section-title">Real-Time Analytics</h2>
            <AnalyticsChart data={historicalData} />
          </div>
        </div>
      </div>
    </div>
  );
}

export default DashboardPage;
