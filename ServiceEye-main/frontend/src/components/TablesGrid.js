import React from 'react';
import './TablesGrid.css';
import { Users, Clock, CheckCircle, AlertCircle } from 'lucide-react';

function TablesGrid({ tables }) {
  const getTableStatus = (table) => {
    if (!table.session || table.session.end_time) {
      return 'free';
    }
    return 'occupied';
  };

  const getTableDuration = (session) => {
    if (!session || session.end_time) return null;
    const start = new Date(session.start_time);
    const now = new Date();
    const minutes = Math.floor((now - start) / 1000 / 60);
    return minutes;
  };

  const formatWaitTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  if (!tables || tables.length === 0) {
    return (
      <div className="tables-grid-empty">
        <p>No tables configured yet</p>
        <small>Go to Cameras page to draw table zones</small>
      </div>
    );
  }

  return (
    <div className="tables-grid">
      {tables.map((table) => {
        const status = getTableStatus(table);
        const duration = getTableDuration(table.session);
        const isOccupied = status === 'occupied';

        return (
          <div key={table.id} className={`table-card ${status}`}>
            <div className="table-header">
              <div className="table-number">Table {table.table_number}</div>
              <div className={`table-status-badge ${status}`}>
                {isOccupied ? <AlertCircle size={16} /> : <CheckCircle size={16} />}
                {isOccupied ? 'Occupied' : 'Free'}
              </div>
            </div>
            
            {isOccupied && table.session ? (
              <div className="table-details">
                <div className="table-detail">
                  <Users size={16} />
                  <span>{table.session.num_customers}/{table.capacity} guests</span>
                </div>
                <div className="table-detail">
                  <Clock size={16} />
                  <span>{duration} min</span>
                </div>
                {!table.session.service_started ? (
                  <div className="table-detail waiting">
                    <span className="waiting-badge">⏳ Waiting: {formatWaitTime(table.session.wait_time_seconds)}</span>
                  </div>
                ) : (
                  <div className="table-detail served">
                    <span className="served-badge">✓ Served (Wait: {formatWaitTime(table.session.wait_time_seconds)})</span>
                  </div>
                )}
              </div>
            ) : (
              <div className="table-details">
                <div className="table-detail">
                  <span className="text-muted">Capacity: {table.capacity} seats</span>
                </div>
                <div className="table-detail">
                  <span className="text-muted">Zone: {table.zone}</span>
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

export default TablesGrid;
