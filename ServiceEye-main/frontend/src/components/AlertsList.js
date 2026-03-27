import React from 'react';
import './AlertsList.css';
import { AlertTriangle, Info } from 'lucide-react';

function AlertsList({ alerts }) {
  if (alerts.length === 0) {
    return (
      <div className="alerts-empty">
        <Info size={24} />
        <p>No alerts yet</p>
      </div>
    );
  }

  return (
    <div className="alerts-list">
      {alerts.map((alert) => (
        <div key={alert.id} className={`alert-item ${alert.alert_type}`}>
          <div className="alert-icon">
            <AlertTriangle size={20} />
          </div>
          <div className="alert-content">
            <div className="alert-message">{alert.message}</div>
            <div className="alert-time">
              {alert.timestamp.toLocaleTimeString()}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export default AlertsList;
