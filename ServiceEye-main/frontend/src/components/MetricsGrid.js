import React from 'react';
import './MetricsGrid.css';
import { Users, Clock, TrendingUp, UserCheck } from 'lucide-react';

function MetricsGrid({ analytics }) {
  const metrics = [
    {
      label: 'Occupied Tables',
      value: `${analytics.occupied_tables}/${analytics.total_tables}`,
      icon: <Users />,
      color: '#6366f1'
    },
    {
      label: 'Waiting for Service',
      value: analytics.tables_waiting || 0,
      icon: <Clock />,
      color: '#f59e0b'
    },
    {
      label: 'Total Customers',
      value: analytics.total_customers,
      icon: <UserCheck />,
      color: '#10b981'
    },
    {
      label: 'Avg Wait Time',
      value: `${Math.round(analytics.avg_wait_time)}s`,
      icon: <TrendingUp />,
      color: '#8b5cf6'
    }
  ];

  return (
    <div className="metrics-grid">
      {metrics.map((metric, index) => (
        <div key={index} className="metric-card" style={{ '--accent-color': metric.color }}>
          <div className="metric-icon">
            {metric.icon}
          </div>
          <div className="metric-content">
            <div className="metric-label">{metric.label}</div>
            <div className="metric-value">{metric.value}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

export default MetricsGrid;
