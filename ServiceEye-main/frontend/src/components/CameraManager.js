import React, { useState, useEffect } from 'react';
import './CameraManager.css';
import { Plus, Edit2, Trash2, Save, X, Video, Eye } from 'lucide-react';
import axios from 'axios';

function CameraManager({ onClose }) {
  const [cameras, setCameras] = useState([]);
  const [editingId, setEditingId] = useState(null);
  const [showAddForm, setShowAddForm] = useState(false);
  const [formData, setFormData] = useState({
    id: '',
    name: '',
    source: '',
    enabled: true
  });
  const [previewCamera, setPreviewCamera] = useState(null);

  useEffect(() => {
    fetchCameras();
  }, []);

  const fetchCameras = async () => {
    try {
      const response = await axios.get('/cameras');
      setCameras(response.data);
    } catch (error) {
      console.error('Error fetching cameras:', error);
    }
  };

  const handleAdd = () => {
    setShowAddForm(true);
    setFormData({ id: '', name: '', source: '', enabled: true });
  };

  const handleEdit = (camera) => {
    setEditingId(camera.id);
    setFormData(camera);
  };

  const handleDelete = async (cameraId) => {
    if (!window.confirm('Are you sure you want to delete this camera?')) {
      return;
    }

    try {
      await axios.delete(`/cameras/${cameraId}`);
      fetchCameras();
    } catch (error) {
      alert('Error deleting camera: ' + error.message);
    }
  };

  const handleSave = async () => {
    try {
      if (editingId) {
        // Update existing camera
        await axios.put(`/cameras/${editingId}`, formData);
      } else {
        // Add new camera
        await axios.post('/cameras', formData);
      }
      
      setEditingId(null);
      setShowAddForm(false);
      fetchCameras();
    } catch (error) {
      alert('Error saving camera: ' + error.message);
    }
  };

  const handleCancel = () => {
    setEditingId(null);
    setShowAddForm(false);
    setFormData({ id: '', name: '', source: '', enabled: true });
  };

  const handlePreview = (camera) => {
    setPreviewCamera(camera);
  };

  const closePreview = () => {
    setPreviewCamera(null);
  };

  return (
    <div className="camera-manager-overlay">
      <div className="camera-manager">
        <div className="camera-manager-header">
          <h2>Camera Management</h2>
          <button className="close-button" onClick={onClose}>
            <X size={24} />
          </button>
        </div>

        <div className="camera-manager-content">
          <div className="camera-manager-actions">
            <button className="add-camera-button" onClick={handleAdd}>
              <Plus size={20} />
              Add Camera
            </button>
          </div>

          {(showAddForm || editingId) && (
            <div className="camera-form">
              <h3>{editingId ? 'Edit Camera' : 'Add New Camera'}</h3>
              
              <div className="form-group">
                <label>Camera ID</label>
                <input
                  type="text"
                  value={formData.id}
                  onChange={(e) => setFormData({ ...formData, id: e.target.value })}
                  placeholder="e.g., main, patio, bar"
                  disabled={!!editingId}
                />
              </div>

              <div className="form-group">
                <label>Camera Name</label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  placeholder="e.g., Main Dining Area"
                />
              </div>

              <div className="form-group">
                <label>Source (RTSP URL, Webcam ID, or File Path)</label>
                <input
                  type="text"
                  value={formData.source}
                  onChange={(e) => setFormData({ ...formData, source: e.target.value })}
                  placeholder="e.g., rtsp://admin:pass@192.168.1.100:554/stream1 or 0"
                />
                <small className="form-hint">
                  Webcam: 0, 1, 2... | RTSP: rtsp://user:pass@ip:port/path | File: path/to/video.mp4
                </small>
              </div>

              <div className="form-group checkbox-group">
                <label>
                  <input
                    type="checkbox"
                    checked={formData.enabled}
                    onChange={(e) => setFormData({ ...formData, enabled: e.target.checked })}
                  />
                  Enabled
                </label>
              </div>

              <div className="form-actions">
                <button className="save-button" onClick={handleSave}>
                  <Save size={16} />
                  Save
                </button>
                <button className="cancel-button" onClick={handleCancel}>
                  <X size={16} />
                  Cancel
                </button>
              </div>
            </div>
          )}

          <div className="cameras-list">
            {cameras.length === 0 ? (
              <div className="empty-state">
                <Video size={48} />
                <p>No cameras configured</p>
                <button className="add-camera-button" onClick={handleAdd}>
                  <Plus size={20} />
                  Add Your First Camera
                </button>
              </div>
            ) : (
              cameras.map((camera) => (
                <div key={camera.id} className="camera-item">
                  <div className="camera-item-icon">
                    <Video size={24} />
                  </div>
                  <div className="camera-item-info">
                    <div className="camera-item-name">{camera.name}</div>
                    <div className="camera-item-details">
                      <span className="camera-id">ID: {camera.id}</span>
                      <span className="camera-source">{camera.source}</span>
                    </div>
                  </div>
                  <div className="camera-item-actions">
                    <button
                      className="action-button preview-button"
                      onClick={() => handlePreview(camera)}
                      title="Preview"
                    >
                      <Eye size={18} />
                    </button>
                    <button
                      className="action-button edit-button"
                      onClick={() => handleEdit(camera)}
                      title="Edit"
                    >
                      <Edit2 size={18} />
                    </button>
                    <button
                      className="action-button delete-button"
                      onClick={() => handleDelete(camera.id)}
                      title="Delete"
                    >
                      <Trash2 size={18} />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {previewCamera && (
          <div className="preview-modal" onClick={closePreview}>
            <div className="preview-content" onClick={(e) => e.stopPropagation()}>
              <div className="preview-header">
                <h3>{previewCamera.name}</h3>
                <button className="close-button" onClick={closePreview}>
                  <X size={20} />
                </button>
              </div>
              <div className="preview-video">
                <img
                  src={`/video/${previewCamera.id}`}
                  alt={previewCamera.name}
                  className="preview-stream"
                />
              </div>
              <div className="preview-info">
                <p><strong>ID:</strong> {previewCamera.id}</p>
                <p><strong>Source:</strong> {previewCamera.source}</p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default CameraManager;
