import React, { useState, useEffect } from 'react';
import './App.css';
import Sidebar from './components/Sidebar';
import DashboardPage from './pages/DashboardPage';
import CamerasPage from './pages/CamerasPage';
import TablesPage from './pages/TablesPage';
import AnalyticsPage from './pages/AnalyticsPage';
import AlertsPage from './pages/AlertsPage';
import SettingsPage from './pages/SettingsPage';
import TableHistoryPage from './pages/TableHistoryPage';
import { Eye } from 'lucide-react';
import axios from 'axios';

function App() {
  const [connected, setConnected] = useState(false);
  const [ws, setWs] = useState(null);
  const [currentPage, setCurrentPage] = useState('dashboard');

  // Data states
  const [analytics, setAnalytics] = useState({
    occupied_tables: 0,
    total_tables: 0,
    total_customers: 0,
    tables_waiting: 0,
    avg_wait_time: 0,
    avg_table_time: 0
  });
  const [tables, setTables] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [historicalData, setHistoricalData] = useState([]);

  useEffect(() => {
    // Connect to WebSocket
    const connectWebSocket = () => {
      const websocket = new WebSocket('ws://localhost:8086/ws');

      websocket.onopen = () => {
        console.log('WebSocket connected');
        setConnected(true);
      };

      websocket.onmessage = (event) => {
        const message = JSON.parse(event.data);

        if (message.type === 'analytics_update' || message.type === 'initial_data') {
          setAnalytics(message.data);

          // Add to historical data
          setHistoricalData(prev => {
            const newData = [...prev, {
              time: new Date().toLocaleTimeString(),
              occupancy: message.data.occupancy_rate * 100,
              customers: message.data.total_customers
            }];
            return newData.slice(-20);
          });
        } else if (message.type === 'alert') {
          addAlert(message);
        }
      };

      websocket.onclose = () => {
        console.log('WebSocket disconnected');
        setConnected(false);
        setTimeout(connectWebSocket, 3000);
      };

      websocket.onerror = (error) => {
        console.error('WebSocket error:', error);
      };

      setWs(websocket);
    };

    connectWebSocket();

    return () => {
      if (ws) {
        ws.close();
      }
    };
  }, []);

  // Fetch tables
  useEffect(() => {
    fetchTables();
    const interval = setInterval(fetchTables, 10000);
    return () => clearInterval(interval);
  }, []);

  // Fetch analytics as fallback
  useEffect(() => {
    if (!connected) {
      const interval = setInterval(fetchAnalytics, 5000);
      return () => clearInterval(interval);
    }
  }, [connected]);

  const fetchTables = async () => {
    try {
      const response = await axios.get('/tables');
      const tablesData = response.data;

      const tablesWithSessions = await Promise.all(
        tablesData.map(async (table) => {
          try {
            const sessionResponse = await axios.get(`/tables/${table.id}/current-session`);
            return { ...table, session: sessionResponse.data };
          } catch {
            return { ...table, session: null };
          }
        })
      );

      setTables(tablesWithSessions);
    } catch (error) {
      console.error('Error fetching tables:', error);
    }
  };

  const fetchAnalytics = async () => {
    try {
      const response = await axios.get('/analytics/current');
      setAnalytics(response.data);
    } catch (error) {
      console.error('Error fetching analytics:', error);
    }
  };

  const addAlert = (alert) => {
    const newAlert = {
      ...alert,
      id: Date.now(),
      timestamp: new Date()
    };
    setAlerts(prev => [newAlert, ...prev].slice(0, 10));
  };

  const renderPage = () => {
    switch (currentPage) {
      case 'dashboard':
        return <DashboardPage analytics={analytics} tables={tables} historicalData={historicalData} />;
      case 'cameras':
        return <CamerasPage />;
      case 'tables':
        return <TablesPage tables={tables} />;
      case 'history':
        return <TableHistoryPage />;
      case 'analytics':
        return <AnalyticsPage analytics={analytics} historicalData={historicalData} />;
      case 'alerts':
        return <AlertsPage alerts={alerts} />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <DashboardPage analytics={analytics} tables={tables} historicalData={historicalData} />;
    }
  };

  return (
    <div className="App">
      <header className="app-header">
        <div className="header-content">
          <div className="logo">
            <div className="logo-icon">
              <Eye size={24} strokeWidth={2.5} />
            </div>
            <div className="logo-text">
              <h1>ServiceEye</h1>
              <span className="logo-tagline">Restaurant Intelligence</span>
            </div>
          </div>
          <div className="connection-status">
            <div className={`status-indicator ${connected ? 'connected' : 'disconnected'}`}></div>
            <span>{connected ? 'Live' : 'Offline'}</span>
          </div>
        </div>
      </header>

      <div className="app-layout">
        <Sidebar currentPage={currentPage} onPageChange={setCurrentPage} />
        <main className="app-main">
          {renderPage()}
        </main>
      </div>
    </div>
  );
}

export default App;
