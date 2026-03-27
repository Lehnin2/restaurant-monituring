import React from 'react';
import './Page.css';
import { Settings, Database, Bell, Video } from 'lucide-react';

function SettingsPage() {
  return (
    <div className="page">
      <div className="page-header">
        <h1>Settings</h1>
        <p>Configure system preferences and options</p>
      </div>

      <div className="page-content">
        <div className="settings-grid">
          <div className="settings-card">
            <div className="settings-card-header">
              <Video size={24} />
              <h3>Detection Settings</h3>
            </div>
            <div className="settings-card-content">
              <div className="setting-item">
                <label>Confidence Threshold</label>
                <input type="range" min="0" max="100" defaultValue="50" />
                <span>50%</span>
              </div>
              <div className="setting-item">
                <label>Enable Pose Detection</label>
                <input type="checkbox" defaultChecked />
              </div>
              <div className="setting-item">
                <label>Enable Staff Detection</label>
                <input type="checkbox" defaultChecked />
              </div>
            </div>
          </div>

          <div className="settings-card">
            <div className="settings-card-header">
              <Bell size={24} />
              <h3>Alert Settings</h3>
            </div>
            <div className="settings-card-content">
              <div className="setting-item">
                <label>Wait Time Threshold (seconds)</label>
                <input type="number" defaultValue="300" />
              </div>
              <div className="setting-item">
                <label>Enable Email Alerts</label>
                <input type="checkbox" />
              </div>
              <div className="setting-item">
                <label>Enable Sound Notifications</label>
                <input type="checkbox" defaultChecked />
              </div>
            </div>
          </div>

          <div className="settings-card">
            <div className="settings-card-header">
              <Database size={24} />
              <h3>Database Settings</h3>
            </div>
            <div className="settings-card-content">
              <div className="setting-item">
                <label>Database Host</label>
                <input type="text" defaultValue="localhost" />
              </div>
              <div className="setting-item">
                <label>Database Port</label>
                <input type="number" defaultValue="5432" />
              </div>
              <div className="setting-item">
                <label>Auto-backup</label>
                <input type="checkbox" defaultChecked />
              </div>
            </div>
          </div>

          <div className="settings-card">
            <div className="settings-card-header">
              <Settings size={24} />
              <h3>General Settings</h3>
            </div>
            <div className="settings-card-content">
              <div className="setting-item">
                <label>Language</label>
                <select defaultValue="en">
                  <option value="en">English</option>
                  <option value="fr">Français</option>
                  <option value="es">Español</option>
                </select>
              </div>
              <div className="setting-item">
                <label>Theme</label>
                <select defaultValue="dark">
                  <option value="dark">Dark</option>
                  <option value="light">Light</option>
                </select>
              </div>
              <div className="setting-item">
                <label>Auto-refresh Interval (seconds)</label>
                <input type="number" defaultValue="5" />
              </div>
            </div>
          </div>
        </div>

        <div className="settings-actions">
          <button className="save-settings-button">Save Changes</button>
          <button className="reset-settings-button">Reset to Defaults</button>
        </div>
      </div>
    </div>
  );
}

export default SettingsPage;
