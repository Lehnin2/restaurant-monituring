import React, { useState, useEffect } from 'react';
import './Dashboard.css';
import MetricsGrid from './MetricsGrid';
import TablesGrid from './TablesGrid';
import AnalyticsChart from './AnalyticsChart';
import VideoFeeds from './VideoFeeds';
import axios from 'axios';

function Dashboard({ ws }) {
  const [analytics, setAnalytics] = useState({
    occupied_tables: 0,
    total_tables: 0,
    total_customers: 0,
    tables_waiting: 0,
    avg_wait_time: 0,
    avg_table_time: 0
  });
  
  const [tables, setTables] = useState([]);
  const [historicalData, setHistoricalData] = useState([]);

  // WebSocket messages
  useEffect(() => {
    if (!ws) return;
    
    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      
      if (message.type === 'analytics_update' || message.type === 'initial_data') {
        setAnalytics(message.data);
        
        // Add to historical data
        setHistoricalData(prev => {
          const newData = [...prev, {
            time: new Date().toLocaleTimeString(),
            waiting: message.data.tables_waiting || 0,
            customers: message.data.total_customers
          }];
          return newData.slice(-20); // Keep last 20 points
        });
      }
    };
  }, [ws]);

  // Fetch tables
  useEffect(() => {
    fetchTables();
    const interval = setInterval(fetchTables, 5000); // Poll every 5 seconds
    return () => clearInterval(interval);
  }, []);

  // Fetch analytics (always, as fallback and initial data)
  useEffect(() => {
    fetchAnalytics(); // Initial fetch
    const interval = setInterval(fetchAnalytics, 3000); // Poll every 3 seconds
    return () => clearInterval(interval);
  }, []);

  const fetchTables = async () => {
    try {
      const response = await axios.get('/tables/with-sessions');
      console.log('📊 Tables data:', response.data);
      setTables(response.data);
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

  return (
    <div className="dashboard">
      <MetricsGrid analytics={analytics} />
      
      <div className="dashboard-section">
        <h2 className="section-title">Live Camera Feeds</h2>
        <VideoFeeds />
      </div>
      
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
  );
}

export default Dashboard;
