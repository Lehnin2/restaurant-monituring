import React from 'react';
import './Page.css';
import AlertsList from '../components/AlertsList';

function AlertsPage({ alerts }) {
  return (
    <div className="page">
      <div className="page-header">
        <h1>Alerts & Notifications</h1>
        <p>Recent system alerts and important events</p>
      </div>

      <div className="page-content">
        <div className="alerts-page-content">
          <AlertsList alerts={alerts} />
        </div>
      </div>
    </div>
  );
}

export default AlertsPage;
