import React, { useState, useEffect } from 'react';
import './TableHistoryPage.css';
import axios from 'axios';
import { Clock, Users, Calendar, Filter } from 'lucide-react';

function TableHistoryPage() {
  const [tables, setTables] = useState([]);
  const [selectedTable, setSelectedTable] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({
    startDate: '',
    endDate: '',
    limit: 50
  });

  useEffect(() => {
    fetchTables();
  }, []);

  useEffect(() => {
    if (selectedTable) {
      fetchHistory();
    }
  }, [selectedTable, filters]);

  const fetchTables = async () => {
    try {
      const response = await axios.get('/tables');
      setTables(response.data);
      if (response.data.length > 0) {
        setSelectedTable(response.data[0].table_number);
      }
    } catch (error) {
      console.error('Error fetching tables:', error);
    }
  };

  const fetchHistory = async () => {
    if (!selectedTable) return;
    
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (filters.startDate) params.append('start_date', filters.startDate);
      if (filters.endDate) params.append('end_date', filters.endDate);
      params.append('limit', filters.limit);
      
      const response = await axios.get(`/tables/${selectedTable}/history?${params}`);
      setHistory(response.data.sessions);
    } catch (error) {
      console.error('Error fetching history:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatDuration = (seconds) => {
    if (!seconds) return 'N/A';
    const hours = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    if (hours > 0) return `${hours}h ${mins}m`;
    return `${mins}m`;
  };

  const formatTime = (isoString) => {
    if (!isoString) return 'N/A';
    const date = new Date(isoString);
    return date.toLocaleString();
  };

  const formatWaitTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="table-history-page">
      <div className="page-header">
        <h1>Table History & Analytics</h1>
        <p>View detailed session history and serving events for each table</p>
      </div>

      <div className="history-container">
        <div className="filter-sidebar">
          <div className="filter-sidebar-section">
            <h3>Select Table</h3>
            <div className="table-list">
              {tables.map((table) => (
                <button
                  key={table.id}
                  className={`table-button ${selectedTable === table.table_number ? 'active' : ''}`}
                  onClick={() => setSelectedTable(table.table_number)}
                >
                  <span className="table-name">Table {table.table_number}</span>
                  <span className="table-info">{table.zone} • {table.capacity} seats</span>
                </button>
              ))}
            </div>
          </div>

          <div className="filter-sidebar-section">
            <h3><Filter size={18} /> Filters</h3>
            <div className="filter-group">
              <label>
                <Calendar size={16} />
                Start Date
                <input
                  type="date"
                  value={filters.startDate}
                  onChange={(e) => setFilters({ ...filters, startDate: e.target.value })}
                />
              </label>
              <label>
                <Calendar size={16} />
                End Date
                <input
                  type="date"
                  value={filters.endDate}
                  onChange={(e) => setFilters({ ...filters, endDate: e.target.value })}
                />
              </label>
              <label>
                Limit
                <select
                  value={filters.limit}
                  onChange={(e) => setFilters({ ...filters, limit: parseInt(e.target.value) })}
                >
                  <option value="10">10 sessions</option>
                  <option value="25">25 sessions</option>
                  <option value="50">50 sessions</option>
                  <option value="100">100 sessions</option>
                </select>
              </label>
            </div>
          </div>
        </div>

        <div className="history-content">
          {loading ? (
            <div className="loading">Loading history...</div>
          ) : history.length === 0 ? (
            <div className="empty-state">
              <p>No session history found for Table {selectedTable}</p>
              <p className="hint">Sessions will appear here once customers use this table</p>
            </div>
          ) : (
            <div className="sessions-list">
              <h2>Table {selectedTable} - {history.length} Sessions</h2>
              {history.map((session) => (
                <div key={session.id} className="session-card">
                  <div className="session-header">
                    <div className="session-time">
                      <Clock size={16} />
                      <span>{formatTime(session.start_time)}</span>
                      {session.end_time && (
                        <span className="duration">({formatDuration(session.duration_seconds)})</span>
                      )}
                    </div>
                    <div className="session-status">
                      {session.service_started ? (
                        <span className="badge served">✓ Served</span>
                      ) : (
                        <span className="badge waiting">⏳ Waiting</span>
                      )}
                      {!session.end_time && (
                        <span className="badge active">● Active</span>
                      )}
                    </div>
                  </div>

                  <div className="session-details">
                    <div className="detail-item">
                      <Users size={16} />
                      <span>{session.num_customers} customers</span>
                    </div>
                    <div className="detail-item">
                      <Clock size={16} />
                      <span>Wait time: {formatWaitTime(session.wait_time_seconds)}</span>
                    </div>
                  </div>

                  {session.events && session.events.length > 0 && (
                    <div className="session-events">
                      <h4>Events ({session.events.length})</h4>
                      <div className="events-timeline">
                        {session.events.map((event, idx) => (
                          <div key={idx} className={`event-item ${event.type}`}>
                            <div className="event-icon">
                              {event.type === 'served' ? '🍽️' : 
                               event.type === 'seated' ? '👥' : 
                               event.type === 'left' ? '👋' : '📋'}
                            </div>
                            <div className="event-details">
                              <span className="event-type">{event.type}</span>
                              <span className="event-time">{formatTime(event.timestamp)}</span>
                              {event.num_people > 0 && (
                                <span className="event-people">{event.num_people} people</span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default TableHistoryPage;
