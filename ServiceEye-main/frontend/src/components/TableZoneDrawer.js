import React, { useState, useRef, useEffect } from 'react';
import './TableZoneDrawer.css';
import { X, Save, Trash2, Edit2 } from 'lucide-react';
import axios from 'axios';

function TableZoneDrawer({ cameraId, onClose }) {
  const canvasRef = useRef(null);
  const videoRef = useRef(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [startPoint, setStartPoint] = useState(null);
  const [currentRect, setCurrentRect] = useState(null);
  const [tables, setTables] = useState([]);
  const [editingTable, setEditingTable] = useState(null);
  const [videoSize, setVideoSize] = useState({ width: 0, height: 0 });
  const [resizing, setResizing] = useState(null); // { tableIndex, handle: 'nw'|'ne'|'sw'|'se' }
  const containerRef = useRef(null);

  useEffect(() => {
    loadExistingTables();
    loadCameraResolution();
  }, [cameraId]);

  const loadCameraResolution = async () => {
    try {
      const response = await axios.get(`/camera/${cameraId}/resolution`);
      const { width, height } = response.data;
      
      const canvas = canvasRef.current;
      if (canvas) {
        canvas.width = width;
        canvas.height = height;
        setVideoSize({ width, height });
        console.log(`Canvas resolution set to: ${width}x${height}`);
      }
    } catch (error) {
      console.error('Error loading camera resolution:', error);
      // Fallback to default resolution
      const canvas = canvasRef.current;
      if (canvas) {
        canvas.width = 1280;
        canvas.height = 720;
        setVideoSize({ width: 1280, height: 720 });
      }
    }
  };

  useEffect(() => {
    drawCanvas();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tables, currentRect, videoSize]);

  const loadExistingTables = async () => {
    try {
      const response = await axios.get('/tables');
      // Filter tables for this camera if needed
      const loadedTables = response.data
        .filter(t => t.x1 != null && t.y1 != null && t.x2 != null && t.y2 != null)
        .map(t => ({
          id: t.table_number,
          bbox: [t.x1, t.y1, t.x2, t.y2],
          capacity: t.capacity,
          zone: t.zone
        }));
      setTables(loadedTables);
      console.log('Loaded tables:', loadedTables);
    } catch (error) {
      console.error('Error loading tables:', error);
    }
  };

  const drawCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas || canvas.width === 0) return;

    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    console.log('Drawing canvas:', { width: canvas.width, height: canvas.height, tables: tables.length });

    // Draw existing tables
    tables.forEach((table, index) => {
      const [x1, y1, x2, y2] = table.bbox;
      
      ctx.strokeStyle = editingTable === index ? '#fbbf24' : '#10b981';
      ctx.lineWidth = 2;
      ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);

      // Fill with semi-transparent color
      ctx.fillStyle = editingTable === index ? 'rgba(251, 191, 36, 0.1)' : 'rgba(16, 185, 129, 0.1)';
      ctx.fillRect(x1, y1, x2 - x1, y2 - y1);

      // Draw resize handles if editing
      if (editingTable === index) {
        const handleSize = 8;
        ctx.fillStyle = '#fbbf24';
        // Top-left
        ctx.fillRect(x1 - handleSize/2, y1 - handleSize/2, handleSize, handleSize);
        // Top-right
        ctx.fillRect(x2 - handleSize/2, y1 - handleSize/2, handleSize, handleSize);
        // Bottom-left
        ctx.fillRect(x1 - handleSize/2, y2 - handleSize/2, handleSize, handleSize);
        // Bottom-right
        ctx.fillRect(x2 - handleSize/2, y2 - handleSize/2, handleSize, handleSize);
      }

      // Draw label
      ctx.fillStyle = '#fff';
      ctx.font = '14px sans-serif';
      ctx.fillText(`Table ${table.id}`, x1 + 5, y1 + 20);
    });

    // Draw current rectangle being drawn
    if (currentRect) {
      const { x1, y1, x2, y2 } = currentRect;
      ctx.strokeStyle = '#3b82f6';
      ctx.lineWidth = 2;
      ctx.setLineDash([5, 5]);
      ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
      ctx.fillStyle = 'rgba(59, 130, 246, 0.1)';
      ctx.fillRect(x1, y1, x2 - x1, y2 - y1);
      ctx.setLineDash([]);
    }
  };

  const getMousePos = (e) => {
    const canvas = canvasRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return { x: 0, y: 0 };
    
    const rect = canvas.getBoundingClientRect();
    
    // Get actual video dimensions (natural size)
    const videoWidth = video.videoWidth || canvas.width;
    const videoHeight = video.videoHeight || canvas.height;
    
    // Calculate the displayed video size within the container (accounting for letterboxing)
    const containerAspect = rect.width / rect.height;
    const videoAspect = videoWidth / videoHeight;
    
    let displayWidth, displayHeight, offsetX, offsetY;
    
    if (containerAspect > videoAspect) {
      // Video is letterboxed horizontally (black bars on left/right)
      displayHeight = rect.height;
      displayWidth = displayHeight * videoAspect;
      offsetX = (rect.width - displayWidth) / 2;
      offsetY = 0;
    } else {
      // Video is letterboxed vertically (black bars on top/bottom)
      displayWidth = rect.width;
      displayHeight = displayWidth / videoAspect;
      offsetX = 0;
      offsetY = (rect.height - displayHeight) / 2;
    }
    
    // Calculate mouse position relative to the actual video content
    const mouseX = e.clientX - rect.left - offsetX;
    const mouseY = e.clientY - rect.top - offsetY;
    
    // Scale to canvas coordinates
    const scaleX = canvas.width / displayWidth;
    const scaleY = canvas.height / displayHeight;
    
    const x = Math.round(Math.max(0, Math.min(canvas.width, mouseX * scaleX)));
    const y = Math.round(Math.max(0, Math.min(canvas.height, mouseY * scaleY)));
    
    return { x, y };
  };

  const getResizeHandle = (pos, tableIndex) => {
    const table = tables[tableIndex];
    if (!table) return null;
    
    const [x1, y1, x2, y2] = table.bbox;
    const handleSize = 12;
    
    // Check each corner
    if (Math.abs(pos.x - x1) < handleSize && Math.abs(pos.y - y1) < handleSize) return 'nw';
    if (Math.abs(pos.x - x2) < handleSize && Math.abs(pos.y - y1) < handleSize) return 'ne';
    if (Math.abs(pos.x - x1) < handleSize && Math.abs(pos.y - y2) < handleSize) return 'sw';
    if (Math.abs(pos.x - x2) < handleSize && Math.abs(pos.y - y2) < handleSize) return 'se';
    
    return null;
  };

  const handleMouseDown = (e) => {
    const canvas = canvasRef.current;
    const pos = getMousePos(e);
    
    // Check if clicking on a resize handle
    if (editingTable !== null) {
      const handle = getResizeHandle(pos, editingTable);
      if (handle) {
        setResizing({ tableIndex: editingTable, handle });
        return;
      }
    }
    
    console.log('Mouse down at:', pos);
    setIsDrawing(true);
    setStartPoint(pos);
    setCurrentRect({ x1: pos.x, y1: pos.y, x2: pos.x, y2: pos.y });
  };

  const handleMouseMove = (e) => {
    const pos = getMousePos(e);
    
    // Handle resizing
    if (resizing) {
      const newTables = [...tables];
      const table = newTables[resizing.tableIndex];
      let [x1, y1, x2, y2] = table.bbox;
      
      switch (resizing.handle) {
        case 'nw':
          x1 = pos.x;
          y1 = pos.y;
          break;
        case 'ne':
          x2 = pos.x;
          y1 = pos.y;
          break;
        case 'sw':
          x1 = pos.x;
          y2 = pos.y;
          break;
        case 'se':
          x2 = pos.x;
          y2 = pos.y;
          break;
      }
      
      // Ensure x1 < x2 and y1 < y2
      table.bbox = [
        Math.min(x1, x2),
        Math.min(y1, y2),
        Math.max(x1, x2),
        Math.max(y1, y2)
      ];
      
      setTables(newTables);
      return;
    }
    
    // Handle drawing
    if (!isDrawing || !startPoint) return;
    
    setCurrentRect({
      x1: Math.min(startPoint.x, pos.x),
      y1: Math.min(startPoint.y, pos.y),
      x2: Math.max(startPoint.x, pos.x),
      y2: Math.max(startPoint.y, pos.y)
    });

    // Auto-scroll when near edges
    const container = containerRef.current;
    if (container) {
      const rect = container.getBoundingClientRect();
      const scrollMargin = 50;
      const scrollSpeed = 10;

      if (e.clientY - rect.top < scrollMargin) {
        container.scrollTop -= scrollSpeed;
      } else if (rect.bottom - e.clientY < scrollMargin) {
        container.scrollTop += scrollSpeed;
      }

      if (e.clientX - rect.left < scrollMargin) {
        container.scrollLeft -= scrollSpeed;
      } else if (rect.right - e.clientX < scrollMargin) {
        container.scrollLeft += scrollSpeed;
      }
    }
  };

  const handleMouseUp = (e) => {
    // Handle resize end
    if (resizing) {
      setResizing(null);
      return;
    }
    
    if (!isDrawing || !currentRect) return;
    
    const { x1, y1, x2, y2 } = currentRect;
    const width = Math.abs(x2 - x1);
    const height = Math.abs(y2 - y1);
    
    console.log('Mouse up - Rectangle:', { x1, y1, x2, y2, width, height });
    
    // Only add if rectangle is big enough
    if (width > 20 && height > 20) {
      const newTable = {
        id: tables.length + 1,
        bbox: [Math.round(x1), Math.round(y1), Math.round(x2), Math.round(y2)],
        capacity: 4,
        zone: 'main'
      };
      console.log('Adding table:', newTable);
      setTables([...tables, newTable]);
    } else {
      console.log('Rectangle too small, not adding');
    }
    
    setIsDrawing(false);
    setStartPoint(null);
    setCurrentRect(null);
  };

  // Add global mouse event listeners for drawing outside canvas
  useEffect(() => {
    const handleGlobalMouseMove = (e) => {
      if (isDrawing) {
        handleMouseMove(e);
      }
    };

    const handleGlobalMouseUp = (e) => {
      if (isDrawing) {
        handleMouseUp(e);
      }
    };

    if (isDrawing) {
      document.addEventListener('mousemove', handleGlobalMouseMove);
      document.addEventListener('mouseup', handleGlobalMouseUp);
    }

    return () => {
      document.removeEventListener('mousemove', handleGlobalMouseMove);
      document.removeEventListener('mouseup', handleGlobalMouseUp);
    };
  }, [isDrawing, startPoint, currentRect]);

  const handleDeleteTable = async (index) => {
    const table = tables[index];
    
    // Delete from database if it exists
    try {
      const response = await axios.get('/tables');
      const dbTable = response.data.find(t => t.table_number === table.id);
      if (dbTable) {
        await axios.delete(`/tables/${dbTable.id}`);
      }
    } catch (error) {
      console.error('Error deleting table from database:', error);
    }
    
    // Remove from local list
    setTables(tables.filter((_, i) => i !== index));
    setEditingTable(null);
  };

  const handleEditTable = (index) => {
    setEditingTable(editingTable === index ? null : index);
  };

  const handleCapacityChange = (index, capacity) => {
    const newTables = [...tables];
    newTables[index].capacity = parseInt(capacity);
    setTables(newTables);
  };

  const handleSave = async () => {
    try {
      // Save tables to backend
      for (const table of tables) {
        await axios.post('/tables', {
          table_number: table.id,
          zone: table.zone,
          capacity: table.capacity,
          x1: table.bbox[0],
          y1: table.bbox[1],
          x2: table.bbox[2],
          y2: table.bbox[3]
        });
      }
      
      // Also update config file
      await axios.post('/config/update-zones', {
        camera_id: cameraId,
        tables: tables
      });
      
      alert('Table zones saved successfully!');
      onClose();
    } catch (error) {
      console.error('Error saving tables:', error);
      alert('Error saving tables: ' + error.message);
    }
  };

  return (
    <div className="table-zone-drawer-overlay">
      <div className="table-zone-drawer">
        <div className="drawer-header">
          <h2>Draw Table Zones</h2>
          <button className="close-button" onClick={onClose}>
            <X size={24} />
          </button>
        </div>

        <div className="drawer-instructions">
          <p>Click and drag on the video to draw rectangles around each table</p>
        </div>

        <div className="drawer-content">
          <div className="video-canvas-container" ref={containerRef}>
            <img
              ref={videoRef}
              src={`/video/${cameraId}`}
              alt="Camera feed"
              className="background-video"
              crossOrigin="anonymous"
            />
            <canvas
              ref={canvasRef}
              className="drawing-canvas"
              onMouseDown={handleMouseDown}
              onMouseMove={handleMouseMove}
              onMouseUp={handleMouseUp}
              style={{ cursor: resizing ? 'nwse-resize' : 'crosshair' }}
            />
          </div>

          <div className="tables-list">
            <h3>Tables ({tables.length})</h3>
            {tables.length === 0 ? (
              <p className="empty-message">No tables defined yet. Draw on the video to add tables.</p>
            ) : (
              <div className="tables-items">
                {tables.map((table, index) => (
                  <div key={index} className={`table-item ${editingTable === index ? 'editing' : ''}`}>
                    <div className="table-item-header">
                      <div className="table-info">
                        <span className="table-number">Table {table.id}</span>
                        <span className="table-capacity">{table.capacity} chairs</span>
                      </div>
                      <div className="table-actions">
                        <button
                          className="action-btn"
                          onClick={() => handleEditTable(index)}
                          title="Edit"
                        >
                          <Edit2 size={16} />
                        </button>
                        <button
                          className="action-btn delete"
                          onClick={() => handleDeleteTable(index)}
                          title="Delete"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </div>
                    {editingTable === index && (
                      <div className="table-item-details">
                        <label>
                          Number of Chairs:
                          <input
                            type="number"
                            min="1"
                            max="20"
                            value={table.capacity}
                            onChange={(e) => handleCapacityChange(index, e.target.value)}
                            placeholder="e.g., 4"
                          />
                        </label>
                        <div className="bbox-info">
                          Position: [{table.bbox[0]}, {table.bbox[1]}] to [{table.bbox[2]}, {table.bbox[3]}]
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="drawer-footer">
          <button className="cancel-button" onClick={onClose}>
            Cancel
          </button>
          <button className="save-button" onClick={handleSave} disabled={tables.length === 0}>
            <Save size={18} />
            Save {tables.length} Table{tables.length !== 1 ? 's' : ''}
          </button>
        </div>
      </div>
    </div>
  );
}

export default TableZoneDrawer;
