import React from 'react';
import './Page.css';
import VideoFeeds from '../components/VideoFeeds';

function CamerasPage() {
  return (
    <div className="page">
      <div className="page-header">
        <h1>Camera Feeds</h1>
        <p>Live video monitoring from all cameras</p>
      </div>

      <div className="page-content">
        <VideoFeeds />
      </div>
    </div>
  );
}

export default CamerasPage;
