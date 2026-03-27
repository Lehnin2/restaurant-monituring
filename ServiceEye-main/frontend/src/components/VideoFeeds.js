import React, { useState, useEffect } from 'react';
import './VideoFeeds.css';
import { Video, VideoOff, Settings, Grid } from 'lucide-react';
import axios from 'axios';
import CameraManager from './CameraManager';
import TableZoneDrawer from './TableZoneDrawer';

function VideoFeeds() {
  const [cameras, setCameras] = useState([]);
  const [selectedCamera, setSelectedCamera] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showManager, setShowManager] = useState(false);
  const [showZoneDrawer, setShowZoneDrawer] = useState(false);

  useEffect(() => {
    fetchCameras();
  }, []);

  const fetchCameras = async () => {
    try {
      const response = await axios.get('/cameras');
      setCameras(response.data);
      if (response.data.length > 0) {
        setSelectedCamera(response.data[0].id);
      }
      setLoading(false);
    } catch (error) {
      console.error('Error fetching cameras:', error);
      setLoading(false);
    }
  };

  const handleManagerClose = () => {
    setShowManager(false);
    fetchCameras(); // Refresh cameras after closing manager
  };

  if (loading) {
    return (
      <div className="video-feeds-loading">
        <Video size={48} />
        <p>Loading cameras...</p>
      </div>
    );
  }

  if (cameras.length === 0) {
    return (
      <>
        <div className="video-feeds-empty">
          <VideoOff size={48} />
          <p>No cameras configured</p>
          <button className="manage-cameras-button" onClick={() => setShowManager(true)}>
            <Settings size={20} />
            Manage Cameras
          </button>
        </div>
        {showManager && <CameraManager onClose={handleManagerClose} />}
      </>
    );
  }

  return (
    <>
      <div className="video-feeds">
        <div className="camera-selector-header">
          <div className="camera-selector">
            {cameras.map((camera) => (
              <button
                key={camera.id}
                className={`camera-button ${selectedCamera === camera.id ? 'active' : ''}`}
                onClick={() => setSelectedCamera(camera.id)}
              >
                <Video size={16} />
                {camera.name}
              </button>
            ))}
          </div>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button 
              className="manage-cameras-button-small" 
              onClick={() => setShowZoneDrawer(true)}
              title="Draw Table Zones"
            >
              <Grid size={18} />
            </button>
            <button className="manage-cameras-button-small" onClick={() => setShowManager(true)}>
              <Settings size={18} />
            </button>
          </div>
        </div>

      <div className="video-container">
        {selectedCamera && (
          <div className="video-wrapper">
            <img
              src={`/video/${selectedCamera}/detection`}
              alt={`Camera ${selectedCamera}`}
              className="video-stream"
            />
            <div className="video-overlay">
              <div className="camera-info">
                {cameras.find(c => c.id === selectedCamera)?.name}
              </div>
              <div className="live-indicator">
                <span className="live-dot"></span>
                LIVE + DETECTION
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="camera-grid">
        {cameras.map((camera) => (
          <div
            key={camera.id}
            className={`camera-thumbnail ${selectedCamera === camera.id ? 'active' : ''}`}
            onClick={() => setSelectedCamera(camera.id)}
          >
            <img
              src={`/video/${camera.id}/detection`}
              alt={camera.name}
              className="thumbnail-stream"
            />
            <div className="thumbnail-label">{camera.name}</div>
          </div>
        ))}
      </div>
    </div>
    {showManager && <CameraManager onClose={handleManagerClose} />}
    {showZoneDrawer && selectedCamera && (
      <TableZoneDrawer 
        cameraId={selectedCamera} 
        onClose={() => setShowZoneDrawer(false)} 
      />
    )}
  </>
  );
}

export default VideoFeeds;
