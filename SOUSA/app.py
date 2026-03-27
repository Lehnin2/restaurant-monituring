import cv2
import numpy as np
from ultralytics import YOLO
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import threading
import time
from collections import defaultdict
from datetime import timedelta

class TableAssignmentApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Restaurant Table Assignment Analyzer")
        self.root.geometry("1600x900")
        
        # Variables
        self.video_path = None
        self.frame = None
        self.original_frame = None
        self.tables = {}
        self.table_chairs = {}
        self.drawing = False
        self.rect_start = None
        self.current_table_name = "table_1"
        self.table_counter = 1
        self.model = None
        self.photo = None
        self.scale_factor = 1.0
        self.processing = False
        self.stop_processing = False
        self.paused = False
        
        self.total_restaurant_chairs = 20
        
        # Tracking data
        self.customer_tracks = {}
        self.next_customer_id = 0
        self.frame_assignments = []
        
        # Table status tracking
        self.table_status_history = {}
        self.current_table_status = {}
        
        # Service tracking
        self.table_service_status = {}
        self.service_items_classes = [39, 40, 41, 42, 43, 44, 45, 46]
        
        # Belongings detection
        self.belongings_classes = [24, 26, 28]
        self.table_belongings = {}
        self.belongings_timeout_frames = 360
        
        # Customer presence tracking
        self.customer_presence = {}
        self.presence_threshold_frames = 150
        
        # Empty timeout
        self.table_empty_timeout = {}
        self.empty_timeout_frames = 150
        
        # Time-based table positions
        self.table_timeline = {}
        self.current_video_frame = 0
        
        # NEW: Display filters
        self.show_occupancy = tk.BooleanVar(value=True)
        self.show_chair_per_table = tk.BooleanVar(value=True)
        self.show_chair_total = tk.BooleanVar(value=True)
        self.show_service_time = tk.BooleanVar(value=True)
        
        self.setup_ui()
        
    def setup_ui(self):
        # Top frame for controls
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(side=tk.TOP, fill=tk.X)
        
        ttk.Button(control_frame, text="Load Video", command=self.load_video).pack(side=tk.LEFT, padx=5)
        
        self.video_label = ttk.Label(control_frame, text="No video loaded")
        self.video_label.pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(control_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        ttk.Label(control_frame, text="Table Name:").pack(side=tk.LEFT, padx=5)
        self.table_name_entry = ttk.Entry(control_frame, width=15)
        self.table_name_entry.insert(0, self.current_table_name)
        self.table_name_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(control_frame, text="Chairs:").pack(side=tk.LEFT, padx=2)
        self.chairs_entry = ttk.Entry(control_frame, width=5)
        self.chairs_entry.insert(0, "4")
        self.chairs_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="🔍 Auto-Detect Tables", command=self.auto_detect_tables).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Draw Table Zone", command=self.enable_drawing).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Edit Selected", command=self.edit_table).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Clear All", command=self.clear_tables).pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(control_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        self.process_button = ttk.Button(control_frame, text="▶ Process Video", command=self.process_video)
        self.process_button.pack(side=tk.LEFT, padx=5)
        
        self.pause_button = ttk.Button(control_frame, text="⏸ Pause", command=self.toggle_pause, state=tk.DISABLED)
        self.pause_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(control_frame, text="⏹ Stop", command=self.stop_processing_video, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(control_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        ttk.Button(control_frame, text="📍 Save Positions", command=self.save_position_at_current_frame).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="💾 Save Config", command=self.save_tables).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="📂 Load Config", command=self.load_tables).pack(side=tk.LEFT, padx=5)
        
        # Second control frame
        param_frame = ttk.Frame(self.root, padding="5")
        param_frame.pack(side=tk.TOP, fill=tk.X)
        
        ttk.Label(param_frame, text="Model:").pack(side=tk.LEFT, padx=5)
        self.model_var = tk.StringVar(value="yolov8n.pt")
        model_combo = ttk.Combobox(param_frame, textvariable=self.model_var, 
                                   values=["yolov8n.pt", "yolov8s.pt", "yolov8m.pt", "yolov8l.pt", "yolov8x.pt"], 
                                   width=15, state="readonly")
        model_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(param_frame, text="Total Restaurant Chairs:").pack(side=tk.LEFT, padx=10)
        self.total_chairs_var = tk.StringVar(value="20")
        total_chairs_spinbox = ttk.Spinbox(param_frame, from_=1, to=200, increment=1, 
                                          textvariable=self.total_chairs_var, width=10,
                                          command=self.update_total_chairs)
        total_chairs_spinbox.pack(side=tk.LEFT, padx=5)
        total_chairs_spinbox.bind('<Return>', lambda e: self.update_total_chairs())
        
        ttk.Separator(param_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        ttk.Label(param_frame, text="Process Every:").pack(side=tk.LEFT, padx=5)
        self.skip_frames_var = tk.StringVar(value="3")
        skip_combo = ttk.Combobox(param_frame, textvariable=self.skip_frames_var, 
                                  values=["1", "2", "3", "5", "10", "15", "20", "24", "30", "40", "50", "60"], 
                                  width=5, state="readonly")
        skip_combo.pack(side=tk.LEFT, padx=2)
        ttk.Label(param_frame, text="frame(s)").pack(side=tk.LEFT, padx=5)
        
        self.frame_label = ttk.Label(param_frame, text="Frame: 0 (00:00:00)", font=("Arial", 9, "bold"), foreground="blue")
        self.frame_label.pack(side=tk.LEFT, padx=10)
        
        # Status frame
        status_frame = ttk.Frame(self.root, padding="5")
        status_frame.pack(side=tk.TOP, fill=tk.X)
        
        self.status_label = ttk.Label(status_frame, text="Ready. Load a video to start.", foreground="blue")
        self.status_label.pack(side=tk.LEFT)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(status_frame, variable=self.progress_var, maximum=100, length=300)
        self.progress_bar.pack(side=tk.LEFT, padx=10)
        
        self.occupancy_label = ttk.Label(status_frame, text="Occupancy: 0/20 chairs (0.0%)", 
                                        font=("Arial", 11, "bold"), foreground="green")
        self.occupancy_label.pack(side=tk.LEFT, padx=20)
        
        self.speed_label = ttk.Label(status_frame, text="Speed: 1.0x", font=("Arial", 10), foreground="blue")
        self.speed_label.pack(side=tk.LEFT, padx=10)
        
        # Main container
        main_container = ttk.Frame(self.root)
        main_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(main_container, bg="gray", cursor="crosshair")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        
        # Side panel
        side_panel = ttk.Frame(self.root, padding="10", width=400)
        side_panel.pack(side=tk.RIGHT, fill=tk.Y)
        side_panel.pack_propagate(False)
        
        ttk.Label(side_panel, text="Tables (Detection Zones):", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        
        self.table_listbox = tk.Listbox(side_panel, width=45, height=8)
        self.table_listbox.pack(fill=tk.BOTH, expand=False, pady=5)
        
        ttk.Button(side_panel, text="Delete Selected Table", command=self.delete_selected_table).pack(fill=tk.X, pady=5)
        
        ttk.Separator(side_panel, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        # NEW: Display filters frame
        filter_frame = ttk.LabelFrame(side_panel, text="📊 Display Options", padding="5")
        filter_frame.pack(fill=tk.X, pady=5)
        
        ttk.Checkbutton(filter_frame, text="Occupancy Status", variable=self.show_occupancy, 
                       command=self.refresh_stats).pack(anchor=tk.W)
        ttk.Checkbutton(filter_frame, text="Chairs per Table", variable=self.show_chair_per_table,
                       command=self.refresh_stats).pack(anchor=tk.W)
        ttk.Checkbutton(filter_frame, text="Total Chair Usage", variable=self.show_chair_total,
                       command=self.refresh_stats).pack(anchor=tk.W)
        ttk.Checkbutton(filter_frame, text="Service Time", variable=self.show_service_time,
                       command=self.refresh_stats).pack(anchor=tk.W)
        
        # Quick preset buttons
        preset_frame = ttk.Frame(filter_frame)
        preset_frame.pack(fill=tk.X, pady=5)
        ttk.Button(preset_frame, text="All", command=self.show_all_stats, width=8).pack(side=tk.LEFT, padx=2)
        ttk.Button(preset_frame, text="Clear", command=self.hide_all_stats, width=8).pack(side=tk.LEFT, padx=2)
        ttk.Button(preset_frame, text="Minimal", command=self.show_minimal_stats, width=8).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(side_panel, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        ttk.Label(side_panel, text="Real-Time Statistics:", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        
        self.stats_text = tk.Text(side_panel, width=45, height=20, wrap=tk.WORD, font=("Courier", 9))
        scrollbar = ttk.Scrollbar(side_panel, command=self.stats_text.yview)
        self.stats_text.config(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.stats_text.pack(fill=tk.BOTH, expand=True, pady=5)
    
    def show_all_stats(self):
        """Show all statistics"""
        self.show_occupancy.set(True)
        self.show_chair_per_table.set(True)
        self.show_chair_total.set(True)
        self.show_service_time.set(True)
        self.refresh_stats()
    
    def hide_all_stats(self):
        """Hide all statistics"""
        self.show_occupancy.set(False)
        self.show_chair_per_table.set(False)
        self.show_chair_total.set(False)
        self.show_service_time.set(False)
        self.refresh_stats()
    
    def show_minimal_stats(self):
        """Show only occupancy and total chair usage"""
        self.show_occupancy.set(True)
        self.show_chair_per_table.set(False)
        self.show_chair_total.set(True)
        self.show_service_time.set(False)
        self.refresh_stats()
    
    def refresh_stats(self):
        """Refresh the statistics display"""
        if hasattr(self, 'current_video_frame') and self.current_video_frame > 0:
            self.update_realtime_stats(self.current_video_frame)
    
    def update_total_chairs(self):
        try:
            self.total_restaurant_chairs = int(self.total_chairs_var.get())
            self.update_occupancy_display()
        except:
            pass
    
    def save_position_at_current_frame(self):
        if not self.tables:
            messagebox.showwarning("Warning", "No tables to save")
            return
        
        if self.current_video_frame == 0:
            messagebox.showwarning("Warning", "Please start/pause video processing first")
            return
        
        if messagebox.askyesno("Confirm", f"Save ALL table positions at frame {self.current_video_frame}?\n\nThis will record the current position of all {len(self.tables)} tables."):
            for table_name, position in self.tables.items():
                self.set_table_position_at_frame(table_name, self.current_video_frame, position)
            
            messagebox.showinfo("Success", f"All table positions saved at frame {self.current_video_frame}\nTimeline now has positions for {len(self.tables)} tables.")
            self.update_table_list()
    
    def get_table_position_at_frame(self, table_name, frame_number):
        if table_name not in self.table_timeline or not self.table_timeline[table_name]:
            return self.tables.get(table_name)
        
        timeline = sorted(self.table_timeline[table_name], key=lambda x: x[0])
        current_position = None
        for frame, position in timeline:
            if frame <= frame_number:
                current_position = position
            else:
                break
        
        return current_position if current_position else self.tables.get(table_name)
    
    def set_table_position_at_frame(self, table_name, frame_number, position):
        if table_name not in self.table_timeline:
            self.table_timeline[table_name] = []
        
        for i, (frame, _) in enumerate(self.table_timeline[table_name]):
            if frame == frame_number:
                self.table_timeline[table_name][i] = (frame_number, position)
                return
        
        self.table_timeline[table_name].append((frame_number, position))
        self.table_timeline[table_name].sort(key=lambda x: x[0])
    
    def load_video(self):
        filepath = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[("Video files", "*.mp4 *.avi *.mov"), ("All files", "*.*")]
        )
        
        if filepath:
            self.video_path = filepath
            cap = cv2.VideoCapture(filepath)
            ret, frame = cap.read()
            
            if ret:
                self.original_frame = frame.copy()
                self.frame = frame.copy()
                self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                self.fps = cap.get(cv2.CAP_PROP_FPS)
                
                self.presence_threshold_frames = int(self.fps * 3)
                self.empty_timeout_frames = int(self.fps * 3)
                self.belongings_timeout_frames = int(self.fps * 10)
                
                cap.release()
                
                self.display_frame()
                filename = filepath.split('/')[-1]
                self.video_label.config(text=f"{filename} ({self.total_frames}f, {self.fps:.1f}fps)")
                self.status_label.config(text="Video loaded. Draw rectangular zones around tables.")
            else:
                cap.release()
                messagebox.showerror("Error", "Could not read video file")
    
    def auto_detect_tables(self):
        if self.frame is None:
            messagebox.showwarning("Warning", "Please load a video first")
            return
        
        if self.tables and not messagebox.askyesno("Confirm", "Clear existing tables and auto-detect new ones?"):
            return
        
        self.status_label.config(text="Auto-detecting tables...")
        self.root.update()
        
        # Convert to grayscale
        frame_gray = cv2.cvtColor(self.original_frame, cv2.COLOR_BGR2GRAY)
        
        # Method 1: Edge detection with adaptive thresholding
        blurred = cv2.GaussianBlur(frame_gray, (7, 7), 0)
        
        # Adaptive thresholding to handle varying lighting
        adaptive_thresh = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                                cv2.THRESH_BINARY_INV, 11, 2)
        
        # Edge detection
        edges = cv2.Canny(blurred, 30, 100)
        
        # Combine adaptive threshold and edges
        combined = cv2.bitwise_or(adaptive_thresh, edges)
        
        # Morphological operations to connect edges and fill gaps
        kernel_rect = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
        kernel_ellipse = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        
        # Close gaps
        closed = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel_rect, iterations=3)
        
        # Dilate to merge nearby regions
        dilated = cv2.dilate(closed, kernel_ellipse, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filter and process contours with improved criteria
        detected_tables = []
        frame_height, frame_width = self.original_frame.shape[:2]
        
        # More adaptive area thresholds
        min_area = (frame_width * frame_height) * 0.002  # Reduced from 0.005 for smaller tables
        max_area = (frame_width * frame_height) * 0.25   # Reduced from 0.3 to avoid large false positives
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            if min_area < area < max_area:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter by aspect ratio (tables shouldn't be too elongated)
                aspect_ratio = max(w, h) / min(w, h) if min(w, h) > 0 else 0
                
                # Filter by extent (how much of the bounding box the contour fills)
                extent = area / (w * h) if (w * h) > 0 else 0
                
                # More lenient criteria for better detection
                if aspect_ratio < 6 and extent > 0.2:  # Increased aspect ratio tolerance
                    # Calculate solidity (helps filter out complex shapes)
                    hull = cv2.convexHull(contour)
                    hull_area = cv2.contourArea(hull)
                    solidity = area / hull_area if hull_area > 0 else 0
                    
                    # Add padding to bounding box for better coverage
                    padding = 10
                    x1 = max(0, x - padding)
                    y1 = max(0, y - padding)
                    x2 = min(frame_width, x + w + padding)
                    y2 = min(frame_height, y + h + padding)
                    
                    # Score based on multiple factors
                    score = area * (1 + extent) * (1 + solidity)
                    
                    detected_tables.append((x1, y1, x2, y2, score))
        
        # Remove overlapping detections (keep the one with better score)
        def boxes_overlap(box1, box2, threshold=0.3):
            x1_1, y1_1, x2_1, y2_1, _ = box1
            x1_2, y1_2, x2_2, y2_2, _ = box2
            
            # Calculate intersection
            x_left = max(x1_1, x1_2)
            y_top = max(y1_1, y1_2)
            x_right = min(x2_1, x2_2)
            y_bottom = min(y2_1, y2_2)
            
            if x_right < x_left or y_bottom < y_top:
                return False
            
            intersection_area = (x_right - x_left) * (y_bottom - y_top)
            box1_area = (x2_1 - x1_1) * (y2_1 - y1_1)
            box2_area = (x2_2 - x1_2) * (y2_2 - y1_2)
            
            # IoU (Intersection over Union)
            union_area = box1_area + box2_area - intersection_area
            iou = intersection_area / union_area if union_area > 0 else 0
            
            return iou > threshold
        
        # Non-maximum suppression
        filtered_tables = []
        detected_tables.sort(key=lambda t: t[4], reverse=True)  # Sort by score
        
        for table in detected_tables:
            should_add = True
            for existing in filtered_tables:
                if boxes_overlap(table, existing, threshold=0.3):
                    should_add = False
                    break
            if should_add:
                filtered_tables.append(table)
        
        detected_tables = filtered_tables
        max_tables = min(len(detected_tables), 20)  # Increased from 15
        
        if not detected_tables:
            messagebox.showinfo("No Tables Found", 
                              "Could not auto-detect tables.\n\n"
                              "Tips:\n"
                              "- Ensure tables are clearly visible\n"
                              "- Try pausing at a frame with good lighting\n"
                              "- Draw tables manually for best accuracy")
            self.status_label.config(text="Auto-detection failed")
            return
        
        # Ask user how many tables to keep
        num_tables = self.ask_number_of_tables(max_tables, len(detected_tables))
        if num_tables is None:
            self.status_label.config(text="Auto-detection cancelled")
            return
        
        # Clear existing tables
        self.tables = {}
        self.table_chairs = {}
        self.table_timeline = {}
        self.table_counter = 1
        
        # Add detected tables
        default_chairs = 4
        try:
            default_chairs = int(self.chairs_entry.get())
        except:
            pass
        
        for i in range(num_tables):
            x1, y1, x2, y2, score = detected_tables[i]
            table_name = f"table_{self.table_counter}"
            self.tables[table_name] = (x1, y1, x2, y2)
            self.table_chairs[table_name] = default_chairs
            self.table_counter += 1
        
        # Redraw
        self.frame = self.original_frame.copy()
        self.redraw_all_tables()
        self.update_table_list()
        
        messagebox.showinfo("Success", 
                          f"Detected {num_tables} tables!\n\n"
                          "Review the detected areas:\n"
                          "✓ Edit table names/chairs\n"
                          "✓ Redraw zones using 'Edit Selected'\n"
                          "✓ Delete unwanted detections\n"
                          "✓ Add missed tables manually")
        self.status_label.config(text=f"Auto-detected {num_tables} tables - review and adjust as needed")

    def ask_number_of_tables(self, max_suggested, total_found):
        dialog = tk.Toplevel(self.root)
        dialog.title("Auto-Detection Results")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        result = [None]
        
        ttk.Label(dialog, text=f"Found {total_found} potential table areas", 
                font=("Arial", 11, "bold")).pack(pady=10)
        ttk.Label(dialog, text=f"How many tables do you want to use?").pack(pady=5)
        
        frame = ttk.Frame(dialog)
        frame.pack(pady=10)
        
        ttk.Label(frame, text="Number of tables:").pack(side=tk.LEFT, padx=5)
        spinbox = ttk.Spinbox(frame, from_=1, to=max_suggested, width=10)
        spinbox.set(min(max_suggested, 8))
        spinbox.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(dialog, text=f"(Showing largest {max_suggested} candidates)", 
                foreground="gray").pack(pady=5)
        
        def on_ok():
            try:
                num = int(spinbox.get())
                if 1 <= num <= max_suggested:
                    result[0] = num
                    dialog.destroy()
                else:
                    messagebox.showwarning("Invalid", f"Please enter a number between 1 and {max_suggested}")
            except:
                messagebox.showwarning("Invalid", "Please enter a valid number")
        
        def on_cancel():
            result[0] = None
            dialog.destroy()
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="OK", command=on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=on_cancel).pack(side=tk.LEFT, padx=5)
        
        dialog.wait_window()
        return result[0]
    
    def display_frame(self):
        if self.frame is None:
            return
        
        frame_rgb = cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB)
        
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width > 1 and canvas_height > 1:
            h, w = frame_rgb.shape[:2]
            self.scale_factor = min(canvas_width/w, canvas_height/h) * 0.95
            new_w = int(w * self.scale_factor)
            new_h = int(h * self.scale_factor)
            frame_rgb = cv2.resize(frame_rgb, (new_w, new_h))
        
        img = Image.fromarray(frame_rgb)
        self.photo = ImageTk.PhotoImage(image=img)
        
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)
        self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))
    
    def enable_drawing(self):
        if self.frame is None:
            messagebox.showwarning("Warning", "Please load a video first")
            return
        
        self.current_table_name = self.table_name_entry.get().strip()
        if not self.current_table_name:
            messagebox.showwarning("Warning", "Please enter a table name")
            return
        
        try:
            chairs = int(self.chairs_entry.get())
            if chairs <= 0:
                raise ValueError
        except:
            messagebox.showwarning("Warning", "Please enter a valid number of chairs")
            return
        
        if self.current_table_name in self.tables:
            if not messagebox.askyesno("Confirm", f"Table '{self.current_table_name}' exists. Overwrite?"):
                return
        
        self.drawing = True
        self.rect_start = None
        self.status_label.config(text=f"Drag to draw zone for '{self.current_table_name}'")
    
    def on_mouse_down(self, event):
        if not self.drawing or self.frame is None:
            return
        
        x = int(event.x / self.scale_factor)
        y = int(event.y / self.scale_factor)
        self.rect_start = (x, y)
    
    def on_mouse_drag(self, event):
        if not self.drawing or self.rect_start is None:
            return
        
        x = int(event.x / self.scale_factor)
        y = int(event.y / self.scale_factor)
        
        self.frame = self.original_frame.copy()
        self.redraw_all_tables()
        
        cv2.rectangle(self.frame, self.rect_start, (x, y), (255, 0, 0), 2)
        self.display_frame()
    
    def on_mouse_up(self, event):
        if not self.drawing or self.rect_start is None:
            return
        
        x = int(event.x / self.scale_factor)
        y = int(event.y / self.scale_factor)
        
        x1, y1 = self.rect_start
        x2, y2 = x, y
        
        if x1 > x2:
            x1, x2 = x2, x1
        if y1 > y2:
            y1, y2 = y2, y1
        
        if abs(x2 - x1) < 20 or abs(y2 - y1) < 20:
            messagebox.showwarning("Warning", "Rectangle too small. Please draw a larger area.")
            self.rect_start = None
            return
        
        chairs = int(self.chairs_entry.get())
        self.tables[self.current_table_name] = (x1, y1, x2, y2)
        self.table_chairs[self.current_table_name] = chairs
        
        if self.processing or self.current_video_frame > 0:
            self.set_table_position_at_frame(self.current_table_name, self.current_video_frame, (x1, y1, x2, y2))
            messagebox.showinfo("Position Saved", f"Table '{self.current_table_name}' position saved at frame {self.current_video_frame}")
        
        self.frame = self.original_frame.copy()
        self.redraw_all_tables()
        
        self.update_table_list()
        
        self.table_counter += 1
        self.current_table_name = f"table_{self.table_counter}"
        self.table_name_entry.delete(0, tk.END)
        self.table_name_entry.insert(0, self.current_table_name)
        
        self.drawing = False
        self.rect_start = None
        
        self.status_label.config(text=f"Table zone saved. Total: {len(self.tables)} tables")
    
    def edit_table(self):
        selection = self.table_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Select a table to edit")
            return
        
        idx = selection[0]
        table_name = list(self.tables.keys())[idx]
        
        self.current_table_name = table_name
        self.table_name_entry.delete(0, tk.END)
        self.table_name_entry.insert(0, table_name)
        
        self.chairs_entry.delete(0, tk.END)
        self.chairs_entry.insert(0, str(self.table_chairs.get(table_name, 4)))
        
        del self.tables[table_name]
        if table_name in self.table_chairs:
            del self.table_chairs[table_name]
        
        self.frame = self.original_frame.copy()
        self.redraw_all_tables()
        self.update_table_list()
        
        self.drawing = True
        self.rect_start = None
        self.status_label.config(text=f"Redraw zone for '{table_name}'")
    
    def redraw_all_tables(self):
        for table_name, (x1, y1, x2, y2) in self.tables.items():
            cv2.rectangle(self.frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
            
            chairs = self.table_chairs.get(table_name, 0)
            label = f"{table_name} ({chairs})"
            
            label_y = y1 - 10 if y1 > 30 else y1 + 20
            cv2.putText(self.frame, label, (x1, label_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        self.display_frame()
    
    def clear_tables(self):
        if messagebox.askyesno("Confirm", "Clear all tables?"):
            self.tables = {}
            self.table_chairs = {}
            self.table_timeline = {}
            self.frame = self.original_frame.copy()
            self.display_frame()
            self.update_table_list()
            self.table_counter = 1
    
    def update_table_list(self):
        self.table_listbox.delete(0, tk.END)
        for table_name, (x1, y1, x2, y2) in self.tables.items():
            chairs = self.table_chairs.get(table_name, 0)
            width = x2 - x1
            height = y2 - y1
            
            timeline_info = ""
            if table_name in self.table_timeline and self.table_timeline[table_name]:
                timeline_info = f" [{len(self.table_timeline[table_name])} positions]"
            
            self.table_listbox.insert(tk.END, f"{table_name} - {chairs} chairs ({width}x{height}px){timeline_info}")
    
    def delete_selected_table(self):
        selection = self.table_listbox.curselection()
        if not selection:
            return
        
        idx = selection[0]
        table_name = list(self.tables.keys())[idx]
        
        if messagebox.askyesno("Confirm", f"Delete '{table_name}'?"):
            del self.tables[table_name]
            if table_name in self.table_chairs:
                del self.table_chairs[table_name]
            if table_name in self.table_timeline:
                del self.table_timeline[table_name]
            self.frame = self.original_frame.copy()
            self.redraw_all_tables()
            self.update_table_list()
    
    def process_video(self):
        if self.video_path is None:
            messagebox.showwarning("Warning", "Please load a video first")
            return
        
        if not self.tables:
            messagebox.showwarning("Warning", "Please draw at least one table zone")
            return
        
        self.total_restaurant_chairs = int(self.total_chairs_var.get())
        self.stop_processing = False
        self.paused = False
        self.processing = True
        self.process_button.config(state=tk.DISABLED)
        self.pause_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.NORMAL)
        
        # Reset tracking
        self.customer_tracks = {}
        self.next_customer_id = 0
        self.frame_assignments = []
        self.table_status_history = {table: [] for table in self.tables.keys()}
        self.current_table_status = {table: {'status': 'empty', 'start_frame': 0} for table in self.tables.keys()}
        self.customer_presence = {}
        self.table_empty_timeout = {}
        self.table_service_status = {table: {'served': False, 'served_frame': None, 'occupation_frame': None} for table in self.tables.keys()}
        self.table_belongings = {table: {'has_belongings': False, 'last_seen_frame': 0} for table in self.tables.keys()}
        
        thread = threading.Thread(target=self._process_video_thread)
        thread.daemon = True
        thread.start()
    
    def toggle_pause(self):
        self.paused = not self.paused
        if self.paused:
            self.pause_button.config(text="▶ Resume")
            self.status_label.config(text=f"PAUSED at frame {self.current_video_frame} - You can now draw/edit tables!")
        else:
            self.pause_button.config(text="⏸ Pause")
    
    def stop_processing_video(self):
        self.stop_processing = True
        self.status_label.config(text="Stopping...")
    
    def _process_video_thread(self):
        try:
            model_name = self.model_var.get()
            if self.model is None or not hasattr(self, 'current_model_name') or self.current_model_name != model_name:
                self.status_label.config(text=f"Loading {model_name}...")
                self.root.update()
                self.model = YOLO(model_name)
                self.current_model_name = model_name
            
            cap = cv2.VideoCapture(self.video_path)
            
            frame_count = 0
            skip_frames = int(self.skip_frames_var.get())
            last_display_time = time.time()
            frame_times = []
            
            video_start_time = time.time()
            last_detection_data = []
            
            while cap.isOpened() and not self.stop_processing:
                while self.paused and not self.stop_processing:
                    time.sleep(0.1)
                    video_start_time = time.time() - (frame_count / self.fps)
                    self.root.update()
                
                if self.stop_processing:
                    break
                
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                self.current_video_frame = frame_count
                
                time_str = str(timedelta(seconds=int(frame_count / self.fps)))
                self.frame_label.config(text=f"Frame: {frame_count} ({time_str})")
                
                current_tables = {}
                for table_name in self.tables.keys():
                    position = self.get_table_position_at_frame(table_name, frame_count)
                    if position:
                        current_tables[table_name] = position
                
                if frame_count % skip_frames == 1 or skip_frames == 1:
                    results = self.model(frame, verbose=False, conf=0.3)
                    
                    people_boxes = []
                    service_items = []
                    belongings_items = []
                    
                    for box in results[0].boxes:
                        cls_id = int(box.cls[0])
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        conf = float(box.conf[0])
                        
                        if cls_id == 0:
                            people_boxes.append((x1, y1, x2, y2, conf))
                        elif cls_id in self.service_items_classes:
                            service_items.append({
                                'class_id': cls_id,
                                'box': (x1, y1, x2, y2),
                                'confidence': conf,
                                'center': ((x1 + x2) / 2, (y1 + y2) / 2)
                            })
                        elif cls_id in self.belongings_classes:
                            belongings_items.append({
                                'class_id': cls_id,
                                'box': (x1, y1, x2, y2),
                                'confidence': conf,
                                'center': ((x1 + x2) / 2, (y1 + y2) / 2)
                            })
                    
                    current_frame_data = self.match_customers_to_zones_with_positions(
                        people_boxes, frame_count, skip_frames, current_tables)
                    self.frame_assignments.append((frame_count, current_frame_data))
                    
                    self.detect_service_items(service_items, current_tables, frame_count)
                    self.detect_belongings(belongings_items, current_tables, frame_count)
                    
                    self.update_table_status(current_frame_data, frame_count)
                    
                    last_detection_data = current_frame_data
                    last_service_items = service_items
                    last_belongings_items = belongings_items
                else:
                    current_frame_data = last_detection_data
                    service_items = last_service_items if 'last_service_items' in locals() else []
                    belongings_items = last_belongings_items if 'last_belongings_items' in locals() else []
                
                # Only visualize every 5 frames for speed
                    if frame_count % 5 == 0:
                        display_frame = self.visualize_frame_with_positions(
                            frame, current_frame_data, frame_count, current_tables, service_items, belongings_items)
                        
                        self.frame = display_frame
                        self.display_frame()
                
                current_time = time.time()
                if current_time - last_display_time > 0.5:
                    self.update_realtime_stats(frame_count)
                    last_display_time = current_time
                
                progress = (frame_count / self.total_frames) * 100
                self.progress_var.set(progress)
                self.status_label.config(text=f"Frame {frame_count}/{self.total_frames}")
                
                frame_times.append(time.time())
                if len(frame_times) > 30:
                    frame_times.pop(0)
                if len(frame_times) > 1:
                    actual_fps = len(frame_times) / (frame_times[-1] - frame_times[0])
                    speed_multiplier = actual_fps / self.fps
                    self.speed_label.config(text=f"Speed: {speed_multiplier:.1f}x ({actual_fps:.0f} fps)")
                
                self.root.update()
                
                elapsed_time = time.time() - video_start_time
                target_time = frame_count / self.fps
                time_diff = target_time - elapsed_time
                
                if time_diff > 0:
                    time.sleep(time_diff)
            
            cap.release()
            
            for table_name in self.tables.keys():
                self.finalize_table_status(table_name, frame_count)
            
            if not self.stop_processing:
                self.show_final_statistics(frame_count)
                self.status_label.config(text=f"Complete! Processed {frame_count} frames.")
            else:
                self.status_label.config(text=f"Stopped at frame {frame_count}")
            
        except Exception as e:
            import traceback
            messagebox.showerror("Error", f"Processing failed: {str(e)}\n{traceback.format_exc()}")
            self.status_label.config(text="Processing failed")
        
        finally:
            self.processing = False
            self.process_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
            self.progress_var.set(0)
    
    def match_customers_to_zones_with_positions(self, people_boxes, frame_count, skip_frames, table_positions):
        customers = []
        current_presence_keys = set()
        
        for box in people_boxes:
            x1, y1, x2, y2, conf = box
            px = (x1 + x2) / 2
            py = y2
            
            matched_table = None
            for table_name, (tx1, ty1, tx2, ty2) in table_positions.items():
                if tx1 <= px <= tx2 and ty1 <= py <= ty2:
                    matched_table = table_name
                    break
            
            if matched_table:
                customer_id = self.get_or_create_customer_id(px, py, matched_table, frame_count)
                presence_key = (customer_id, matched_table)
                current_presence_keys.add(presence_key)
                
                if presence_key not in self.customer_presence:
                    self.customer_presence[presence_key] = frame_count
                
                first_seen_frame = self.customer_presence[presence_key]
                frames_elapsed = frame_count - first_seen_frame
                seconds_present = frames_elapsed / self.fps if hasattr(self, 'fps') else 0
                is_customer = seconds_present >= 3.0
                
                customers.append({
                    'id': customer_id,
                    'box': (x1, y1, x2, y2),
                    'table': matched_table,
                    'position': (px, py),
                    'confidence': conf,
                    'is_customer': is_customer,
                    'seconds_present': seconds_present
                })
        
        skip_frames_val = int(self.skip_frames_var.get())
        frame_gap = skip_frames_val * 20
        keys_to_remove = []
        
        for presence_key in self.customer_presence:
            if presence_key not in current_presence_keys:
                customer_id, table = presence_key
                if customer_id in self.customer_tracks:
                    last_seen = self.customer_tracks[customer_id]['last_frame']
                    if frame_count - last_seen > frame_gap:
                        keys_to_remove.append(presence_key)
        
        for key in keys_to_remove:
            del self.customer_presence[key]
        
        return customers
    
    def detect_service_items(self, service_items, table_positions, frame_count):
        for table_name, (tx1, ty1, tx2, ty2) in table_positions.items():
            if self.table_service_status[table_name]['served']:
                continue
            
            if self.current_table_status[table_name]['status'] != 'occupied':
                continue
            
            items_in_zone = []
            for item in service_items:
                cx, cy = item['center']
                if tx1 <= cx <= tx2 and ty1 <= cy <= ty2:
                    items_in_zone.append(item)
            
            if len(items_in_zone) > 0:
                occupation_frame = self.current_table_status[table_name]['start_frame']
                self.table_service_status[table_name]['served'] = True
                self.table_service_status[table_name]['served_frame'] = frame_count
                self.table_service_status[table_name]['occupation_frame'] = occupation_frame
                
                service_time_frames = frame_count - occupation_frame
                service_time_seconds = service_time_frames / self.fps if hasattr(self, 'fps') else 0
                self.table_service_status[table_name]['service_time'] = service_time_seconds
    
    def detect_belongings(self, belongings_items, table_positions, frame_count):
        for table_name, (tx1, ty1, tx2, ty2) in table_positions.items():
            items_in_zone = []
            for item in belongings_items:
                cx, cy = item['center']
                if tx1 <= cx <= tx2 and ty1 <= cy <= ty2:
                    items_in_zone.append(item)
            
            if len(items_in_zone) > 0:
                self.table_belongings[table_name]['has_belongings'] = True
                self.table_belongings[table_name]['last_seen_frame'] = frame_count
            # REMOVED: No timeout - once bag detected, table stays occupied until customer returns

    def get_or_create_customer_id(self, px, py, table, frame_count, distance_threshold=100):
        skip_frames = int(self.skip_frames_var.get())
        frame_gap_tolerance = max(20, skip_frames * 10)
        
        for cust_id, track in self.customer_tracks.items():
            if track['table'] == table and track['last_frame'] >= frame_count - frame_gap_tolerance:
                last_pos = track['last_position']
                dist = np.linalg.norm(np.array([px, py]) - np.array(last_pos))
                if dist < distance_threshold:
                    track['last_frame'] = frame_count
                    track['last_position'] = (px, py)
                    return cust_id
        
        new_id = self.next_customer_id
        self.next_customer_id += 1
        self.customer_tracks[new_id] = {
            'table': table,
            'first_frame': frame_count,
            'last_frame': frame_count,
            'last_position': (px, py)
        }
        return new_id
    
    def update_table_status(self, customers, frame_count):
        table_customer_counts = {table: [] for table in self.tables.keys()}
        for customer in customers:
            if customer['is_customer']:
                table_customer_counts[customer['table']].append(customer['id'])
        
        for table_name in self.tables.keys():
            current_status = self.current_table_status[table_name]
            current_customers = table_customer_counts[table_name]
            has_belongings = self.table_belongings[table_name]['has_belongings']
            
            if len(current_customers) > 0 or has_belongings:
                if current_status['status'] == 'empty':
                    current_status['status'] = 'occupied'
                    current_status['start_frame'] = frame_count
                    
                    self.table_service_status[table_name]['served'] = False
                    self.table_service_status[table_name]['served_frame'] = None
                    self.table_service_status[table_name]['occupation_frame'] = frame_count
                    self.table_service_status[table_name]['service_time'] = None
                
                if table_name in self.table_empty_timeout:
                    del self.table_empty_timeout[table_name]
                    
            else:
                if current_status['status'] == 'occupied':
                    if table_name not in self.table_empty_timeout:
                        self.table_empty_timeout[table_name] = frame_count
                    else:
                        frames_empty = frame_count - self.table_empty_timeout[table_name]
                        if frames_empty >= self.empty_timeout_frames:
                            duration = self.table_empty_timeout[table_name] - current_status['start_frame']
                            
                            session_data = {
                                'start_frame': current_status['start_frame'],
                                'end_frame': self.table_empty_timeout[table_name],
                                'status': 'occupied',
                                'duration_frames': duration,
                                'duration_seconds': duration / self.fps if hasattr(self, 'fps') else 0,
                                'was_served': self.table_service_status[table_name]['served'],
                                'service_time': self.table_service_status[table_name].get('service_time')
                            }
                            
                            self.table_status_history[table_name].append(session_data)
                            
                            current_status['status'] = 'empty'
                            current_status['start_frame'] = frame_count
                            del self.table_empty_timeout[table_name]
    
    def finalize_table_status(self, table_name, final_frame):
        current_status = self.current_table_status[table_name]
        if current_status['status'] == 'occupied':
            end_frame = self.table_empty_timeout.get(table_name, final_frame)
            duration = end_frame - current_status['start_frame']
            
            session_data = {
                'start_frame': current_status['start_frame'],
                'end_frame': end_frame,
                'status': 'occupied',
                'duration_frames': duration,
                'duration_seconds': duration / self.fps if hasattr(self, 'fps') else 0,
                'was_served': self.table_service_status[table_name]['served'],
                'service_time': self.table_service_status[table_name].get('service_time')
            }
            
            self.table_status_history[table_name].append(session_data)
    
    def visualize_frame_with_positions(self, frame, customers, frame_count, table_positions, service_items=[], belongings_items=[]):
        display_frame = frame.copy()
        
        table_customer_counts = {table: 0 for table in table_positions.keys()}
        table_pending_counts = {table: 0 for table in table_positions.keys()}
        
        for customer in customers:
            if customer['is_customer']:
                table_customer_counts[customer['table']] += 1
            else:
                table_pending_counts[customer['table']] += 1
        
        overlay = display_frame.copy()
        for table_name, (x1, y1, x2, y2) in table_positions.items():
            is_occupied = table_customer_counts[table_name] > 0
            has_belongings = self.table_belongings[table_name]['has_belongings']
            in_timeout = table_name in self.table_empty_timeout
            
            if is_occupied or in_timeout or has_belongings:
                color = (0, 255, 0)
                fill_color = (0, 255, 0)
            else:
                color = (128, 128, 128)
                fill_color = (128, 128, 128)
            
            cv2.rectangle(overlay, (x1, y1), (x2, y2), fill_color, -1)
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 3)
        
        cv2.addWeighted(overlay, 0.2, display_frame, 0.8, 0, display_frame)
        
        for item in service_items:
            x1, y1, x2, y2 = map(int, item['box'])
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (255, 165, 0), 2)
            cv2.circle(display_frame, (int(item['center'][0]), int(item['center'][1])), 3, (255, 165, 0), -1)
        
        for item in belongings_items:
            x1, y1, x2, y2 = map(int, item['box'])
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (255, 0, 255), 2)
            cv2.circle(display_frame, (int(item['center'][0]), int(item['center'][1])), 5, (255, 0, 255), -1)
            cv2.putText(display_frame, "BAG", (int(x1), int(y1)-5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 255), 2)
        
        for table_name, (x1, y1, x2, y2) in table_positions.items():
            chairs = self.table_chairs.get(table_name, 0)
            count = table_customer_counts[table_name]
            pending = table_pending_counts[table_name]
            has_belongings = self.table_belongings[table_name]['has_belongings']
            
            in_timeout = table_name in self.table_empty_timeout
            
            if count > 0 or in_timeout or has_belongings:
                status = "OCCUPIED"
                if has_belongings and count == 0:
                    status = "OCCUPIED (Belongings)"
                status_color = (0, 255, 0)
            else:
                status = "EMPTY"
                status_color = (128, 128, 128)
            
            service_indicator = ""
            if self.show_service_time.get():
                if self.table_service_status[table_name]['served']:
                    service_indicator = " SERVED"
                    service_time = self.table_service_status[table_name].get('service_time', 0)
                    service_indicator += f" ({self.format_duration(service_time)})"
                elif count > 0 or has_belongings:
                    occupation_frame = self.current_table_status[table_name]['start_frame']
                    waiting_time = (frame_count - occupation_frame) / self.fps if hasattr(self, 'fps') else 0
                    service_indicator = f" Waiting ({self.format_duration(waiting_time)})"
            
            duration_text = ""
            if self.show_occupancy.get():
                if (count > 0 or has_belongings) and table_name in self.current_table_status:
                    current_status = self.current_table_status[table_name]
                    if current_status['status'] == 'occupied':
                        duration_frames = frame_count - current_status['start_frame']
                        duration_sec = duration_frames / self.fps if hasattr(self, 'fps') else 0
                        duration_text = f" - {self.format_duration(duration_sec)}"
                elif in_timeout:
                    frames_since_empty = frame_count - self.table_empty_timeout[table_name]
                    seconds_remaining = (self.empty_timeout_frames - frames_since_empty) / self.fps
                    duration_text = f" (Timeout: {seconds_remaining:.1f}s)"
            
            label = f"{table_name}: {status}{duration_text}"
            
            detail_parts = []
            if self.show_chair_per_table.get():
                detail_parts.append(f"{count}/{chairs} customers")
            if self.show_service_time.get():
                detail_parts.append(service_indicator)
            if pending > 0:
                detail_parts.append(f"(+{pending} pending)")
            if has_belongings and count == 0:
                detail_parts.append("BAG")
            
            detail = " ".join(detail_parts)

            # Increased font sizes for better readability
            label_font_scale = 0.7  # Increased from 0.45
            detail_font_scale = 0.6  # Increased from 0.4
            label_thickness = 2  # Increased from 1
            detail_thickness = 2  # Increased from 1

            (text_width, text_height), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, label_font_scale, label_thickness)
            (detail_width, detail_height), _ = cv2.getTextSize(detail, cv2.FONT_HERSHEY_SIMPLEX, detail_font_scale, detail_thickness)

            max_width = max(text_width, detail_width)
            total_height = text_height + detail_height + 12  # Increased spacing

            label_y = y1 - total_height - 5
            if label_y < 0:
                label_y = y2 + 5

            # Semi-transparent background for better readability
            overlay_bg = display_frame.copy()
            cv2.rectangle(overlay_bg, (x1, label_y),
                        (x1 + max_width + 10, label_y + total_height), (0, 0, 0), -1)
            cv2.addWeighted(overlay_bg, 0.7, display_frame, 0.3, 0, display_frame)

            cv2.putText(display_frame, label, (x1 + 5, label_y + text_height + 3),
                    cv2.FONT_HERSHEY_SIMPLEX, label_font_scale, status_color, label_thickness)
            if detail:
                cv2.putText(display_frame, detail, (x1 + 5, label_y + text_height + detail_height + 9),
                        cv2.FONT_HERSHEY_SIMPLEX, detail_font_scale, (255, 255, 255), detail_thickness)
        
        for customer in customers:
            x1, y1, x2, y2 = map(int, customer['box'])
            
            if customer['is_customer']:
                box_color = (0, 255, 0)
                label_color = (0, 255, 0)
            else:
                box_color = (0, 165, 255)
                label_color = (0, 165, 255)

            cv2.rectangle(display_frame, (x1, y1), (x2, y2), box_color, 2)
            
            px, py = map(int, customer['position'])
            cv2.circle(display_frame, (px, py), 5, (255, 0, 255), -1)
            
            if customer['is_customer']:
                label = f"#{customer['id']}"
            else:
                label = f"#{customer['id']} ({customer['seconds_present']:.1f}s)"
            
            cv2.putText(display_frame, label, (x1, y1 - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, label_color, 2)
        
        cv2.rectangle(display_frame, (5, 5), (380, 85), (0, 0, 0), -1)
        cv2.putText(display_frame, f"Frame: {frame_count}/{self.total_frames}", 
                (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        total_confirmed = sum(table_customer_counts.values())
        total_pending = sum(table_pending_counts.values())
        cv2.putText(display_frame, f"Confirmed Customers: {total_confirmed}", 
                (10, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

        if total_pending > 0:
            cv2.putText(display_frame, f"Pending (< 3s): {total_pending}", 
                    (10, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 1)

        if self.show_chair_total.get():
            restaurant_occupancy = (total_confirmed / self.total_restaurant_chairs * 100) if self.total_restaurant_chairs > 0 else 0
            cv2.putText(display_frame, f"Occupancy: {total_confirmed}/{self.total_restaurant_chairs} ({restaurant_occupancy:.1f}%)", 
                    (10, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        return display_frame
    
    def update_occupancy_display(self, occupied=0):
        occupancy_pct = (occupied / self.total_restaurant_chairs * 100) if self.total_restaurant_chairs > 0 else 0
        self.occupancy_label.config(text=f"Occupancy: {occupied}/{self.total_restaurant_chairs} chairs ({occupancy_pct:.1f}%)")
        
        if occupancy_pct >= 80:
            self.occupancy_label.config(foreground="red")
        elif occupancy_pct >= 50:
            self.occupancy_label.config(foreground="orange")
        else:
            self.occupancy_label.config(foreground="green")
    
    def format_duration(self, seconds):
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            mins = seconds / 60
            return f"{mins:.1f}m"
        else:
            hours = seconds / 3600
            return f"{hours:.1f}h"
    
    def update_realtime_stats(self, current_frame):
        if not self.frame_assignments:
            return
        
        _, current_data = self.frame_assignments[-1]
        
        table_counts = {table: 0 for table in self.tables.keys()}
        for customer in current_data:
            if customer['is_customer']:
                table_counts[customer['table']] += 1
        
        total_occupied = sum(table_counts.values())
        self.update_occupancy_display(total_occupied)
        
        stats = f"REAL-TIME STATS (Frame {current_frame})\n"
        stats += "=" * 40 + "\n\n"
        
        # Show overall occupancy if enabled
        if self.show_chair_total.get():
            restaurant_occupancy = (total_occupied / self.total_restaurant_chairs * 100) if self.total_restaurant_chairs > 0 else 0
            stats += f"Restaurant Occupancy: {total_occupied}/{self.total_restaurant_chairs}\n"
            stats += f"Occupancy Rate: {restaurant_occupancy:.1f}%\n\n"
        
        stats += "TABLE STATUS:\n"
        stats += "-" * 40 + "\n"
        
        for table_name in sorted(self.tables.keys()):
            chairs = self.table_chairs.get(table_name, 0)
            current_customers = table_counts[table_name]
            has_belongings = self.table_belongings[table_name]['has_belongings']
            
            in_timeout = table_name in self.table_empty_timeout
            
            # Occupancy status
            if self.show_occupancy.get():
                if current_customers > 0 or in_timeout or has_belongings:
                    status = "🟢 OCCUPIED"
                    if has_belongings and current_customers == 0:
                        status += " (🎒 Belongings)"
                else:
                    status = "⚪ EMPTY"
                
                stats += f"\n{table_name}: {status}\n"
            else:
                stats += f"\n{table_name}:\n"
            
            # Chair usage per table
            if self.show_chair_per_table.get():
                table_occ = (current_customers / chairs * 100) if chairs > 0 else 0
                stats += f"  Chairs: {chairs}\n"
                stats += f"  Current: {current_customers} customers ({table_occ:.0f}%)\n"
            
            # Service time information
            if self.show_service_time.get():
                if self.table_service_status[table_name]['served']:
                    service_time = self.table_service_status[table_name].get('service_time', 0)
                    stats += f"  🍽️  SERVED (in {self.format_duration(service_time)})\n"
                elif current_customers > 0 or has_belongings:
                    occupation_frame = self.current_table_status[table_name]['start_frame']
                    waiting_time = (current_frame - occupation_frame) / self.fps if hasattr(self, 'fps') else 0
                    stats += f"  ⏳ Waiting for service ({self.format_duration(waiting_time)})\n"
            
            # Timeout information
            if self.show_occupancy.get() and in_timeout:
                frames_since = current_frame - self.table_empty_timeout[table_name]
                seconds_remaining = (self.empty_timeout_frames - frames_since) / self.fps
                stats += f"  ⏱️  Empty timeout: {seconds_remaining:.1f}s remaining\n"
            
            # Session duration
            if self.show_occupancy.get():
                if (current_customers > 0 or has_belongings) and table_name in self.current_table_status:
                    current_status = self.current_table_status[table_name]
                    if current_status['status'] == 'occupied':
                        duration_frames = current_frame - current_status['start_frame']
                        duration_sec = duration_frames / self.fps if hasattr(self, 'fps') else 0
                        stats += f"  Session Duration: {self.format_duration(duration_sec)}\n"
            
            # Completed sessions
            if self.show_occupancy.get():
                if table_name in self.table_status_history:
                    completed_sessions = len(self.table_status_history[table_name])
                    if completed_sessions > 0:
                        stats += f"  Completed Sessions: {completed_sessions}\n"
        
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(1.0, stats)
    
    def show_final_statistics(self, total_frames):
        stats = "FINAL ANALYSIS REPORT\n"
        stats += "=" * 40 + "\n\n"
        
        video_duration_sec = total_frames / self.fps
        stats += f"Video Duration: {self.format_duration(video_duration_sec)} ({total_frames} frames)\n"
        stats += f"FPS: {self.fps:.1f}\n"
        stats += f"3-Second Rule Applied\n"
        stats += f"Belongings Detection: Enabled (bags hold table 10s)\n\n"
        
        if self.show_occupancy.get() or self.show_chair_per_table.get():
            stats += "TABLE OCCUPANCY & SESSION ANALYSIS:\n"
            stats += "=" * 40 + "\n"
            
            for table_name in sorted(self.tables.keys()):
                chairs = self.table_chairs.get(table_name, 0)
                
                stats += f"\n{table_name}"
                if self.show_chair_per_table.get():
                    stats += f" ({chairs} chairs)"
                stats += ":\n"
                stats += "-" * 40 + "\n"
                
                sessions = self.table_status_history.get(table_name, [])
                if sessions and self.show_occupancy.get():
                    stats += f"  Total Sessions: {len(sessions)}\n"
                    
                    durations = [s['duration_seconds'] for s in sessions]
                    avg_duration = np.mean(durations)
                    total_occupied_time = sum(durations)
                    
                    stats += f"  Avg Session Duration: {self.format_duration(avg_duration)}\n"
                    stats += f"  Min Session: {self.format_duration(min(durations))}\n"
                    stats += f"  Max Session: {self.format_duration(max(durations))}\n"
                    stats += f"  Total Occupied Time: {self.format_duration(total_occupied_time)}\n"
                    
                    occupancy_rate = (total_occupied_time / video_duration_sec * 100)
                    stats += f"  Time Occupancy Rate: {occupancy_rate:.1f}%\n"
                    
                    if self.show_service_time.get():
                        stats += f"\n  Session Details:\n"
                        for i, session in enumerate(sessions, 1):
                            start_time = session['start_frame'] / self.fps
                            end_time = session['end_frame'] / self.fps
                            duration = session['duration_seconds']
                            stats += f"    Session {i}: {self.format_duration(start_time)} - {self.format_duration(end_time)} "
                            stats += f"(Duration: {self.format_duration(duration)})\n"
                            if session['was_served'] and session.get('service_time'):
                                stats += f"      Service Time: {self.format_duration(session['service_time'])}\n"
                elif not sessions and self.show_occupancy.get():
                    stats += f"  No occupancy sessions recorded\n"
        
        if self.show_chair_total.get():
            stats += "\n\nRESTAURANT OVERALL STATISTICS:\n"
            stats += "=" * 40 + "\n"
            
            total_customers_per_frame = []
            for frame_num, frame_data in self.frame_assignments:
                confirmed = sum(1 for c in frame_data if c['is_customer'])
                total_customers_per_frame.append(confirmed)
            
            if total_customers_per_frame:
                avg_total = np.mean(total_customers_per_frame)
                max_total = max(total_customers_per_frame)
                avg_restaurant_occupancy = (avg_total / self.total_restaurant_chairs * 100) if self.total_restaurant_chairs > 0 else 0
                
                stats += f"Total Chairs: {self.total_restaurant_chairs}\n"
                stats += f"Average Customers: {avg_total:.2f}\n"
                stats += f"Peak Customers: {max_total}\n"
                stats += f"Average Occupancy Rate: {avg_restaurant_occupancy:.1f}%\n\n"
            
            if self.show_occupancy.get():
                total_sessions = sum(len(sessions) for sessions in self.table_status_history.values())
                stats += f"Total Table Sessions: {total_sessions}\n"
                stats += f"Unique Customers Tracked: {len(self.customer_tracks)}\n"
        
        if self.show_chair_total.get() or self.show_chair_per_table.get():
            stats += "\n\nCHAIR UTILIZATION:\n"
            stats += "=" * 40 + "\n"
            
            if self.show_chair_total.get():
                total_chair_seconds_available = self.total_restaurant_chairs * video_duration_sec
                
                total_chair_seconds_used = 0
                for frame_num, frame_data in self.frame_assignments:
                    confirmed = sum(1 for c in frame_data if c['is_customer'])
                    total_chair_seconds_used += confirmed / self.fps
                
                overall_taux = (total_chair_seconds_used / total_chair_seconds_available * 100) if total_chair_seconds_available > 0 else 0
                
                stats += f"Restaurant Overall: {overall_taux:.1f}%\n"
                stats += f"  Available Chair-Time: {self.format_duration(total_chair_seconds_available)}\n"
                stats += f"  Used Chair-Time: {self.format_duration(total_chair_seconds_used)}\n\n"
            
            if self.show_chair_per_table.get():
                for table_name in sorted(self.tables.keys()):
                    chairs = self.table_chairs.get(table_name, 0)
                    
                    chair_seconds_available = chairs * video_duration_sec
                    chair_seconds_used = 0
                    
                    for frame_num, frame_data in self.frame_assignments:
                        count = sum(1 for c in frame_data if c['table'] == table_name and c['is_customer'])
                        chair_seconds_used += count / self.fps
                    
                    taux = (chair_seconds_used / chair_seconds_available * 100) if chair_seconds_available > 0 else 0
                    
                    stats += f"{table_name}: {taux:.1f}%\n"
        
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(1.0, stats)
    
    def save_tables(self):
        if not self.tables:
            messagebox.showwarning("Warning", "No tables to save")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filepath:
            data = {
                'tables': self.tables,
                'chairs': self.table_chairs,
                'total_chairs': self.total_restaurant_chairs,
                'timeline': self.table_timeline
            }
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            messagebox.showinfo("Success", f"Tables saved with timeline data")
    
    def load_tables(self):
        filepath = filedialog.askopenfilename(
            title="Load Tables",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filepath:
            try:
                with open(filepath, 'r') as f:
                    data = json.load(f)
                
                if isinstance(data, dict) and 'tables' in data:
                    self.tables = data['tables']
                    self.table_chairs = data.get('chairs', {})
                    self.total_restaurant_chairs = data.get('total_chairs', 20)
                    self.table_timeline = data.get('timeline', {})
                else:
                    self.tables = data
                    self.table_chairs = {}
                    self.table_timeline = {}
                
                self.total_chairs_var.set(str(self.total_restaurant_chairs))
                
                if self.frame is not None:
                    self.frame = self.original_frame.copy()
                    self.redraw_all_tables()
                
                self.update_table_list()
                
                timeline_info = ""
                if self.table_timeline:
                    total_positions = sum(len(v) for v in self.table_timeline.values())
                    timeline_info = f" with {total_positions} timeline positions"
                
                messagebox.showinfo("Success", f"Loaded {len(self.tables)} tables{timeline_info}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load tables: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = TableAssignmentApp(root)
    root.mainloop()