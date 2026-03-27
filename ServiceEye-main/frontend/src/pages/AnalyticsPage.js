import React from 'react';
import './Page.css';
import AnalyticsChart from '../components/AnalyticsChart';
import MetricsGrid from '../components/MetricsGrid';

function AnalyticsPage({ analytics, historicalData }) {
  return (
    <div className="page">
      <div className="page-header">
        <h1>Analytics</h1>
        <p>Detailed insights and performance metrics</p>
      </div>

      <div className="page-content">
        <MetricsGrid analytics={analytics} />

        <div className="analytics-charts">
          <div className="chart-section">
            <h2 className="section-title">Service Trends</h2>
            <AnalyticsChart data={historicalData} />
          </div>

          <div className="stats-grid">
            <div className="stat-card">
              <h3>Today's Summary</h3>
              <div className="stat-item">
                <span className="stat-label">Tables Waiting</span>
                <span className="stat-value">{analytics.tables_waiting || 0}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">Total Customers</span>
                <span className="stat-value">{analytics.total_customers}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">Avg Wait Time</span>
                <span className="stat-value">{Math.round(analytics.avg_wait_time)}s</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default AnalyticsPage;
