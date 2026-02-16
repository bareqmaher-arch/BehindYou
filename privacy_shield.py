import cv2
try:
    from pygrabber.dshow_graph import FilterGraph
    PYGRABBER_AVAILABLE = True
except ImportError:
    PYGRABBER_AVAILABLE = False
import tkinter as tk
from tkinter import ttk, colorchooser, messagebox
import threading
import pyautogui
import time
import sys
import os
import traceback
import keyboard  # Added for global hotkeys
from collections import deque # For smoothing buffer

# Setup logging
def log_message(msg):
    with open("privacy_shield_log.txt", "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {msg}\n")
    print(msg)

# Translations
TRANSLATIONS = {
    'AR': {
        'title': "BehindYou - إعدادات الحماية",
        'header': "إعدادات نظام مكافحة التطفل",
        'select_camera': "اختر الكاميرا:",
        'enable_feature': "تفعيل الميزة عند التشغيل",
        'opacity_level': "مستوى الضبابية/التعتيم:",
        'screen_color': "لون الشاشة عند التعتيم:",
        'pick_color': "اضغط لاختيار اللون ⬛",
        'start_btn': "تشغيل البرنامج",
        'color_selected': ":تم الاختيار",
        'overlay_text': "تم تفعيل وضع الخصوصية\n(شخص خلفك!)",
        'unlock_btn': "فك الحجب مؤقتاً (15 ثانية)",
        'status_title': "BehindYou - المراقب",
        'monitoring': "جاري المراقبة...\nاضغط Ctrl+Shift+P للتحكم السريع",
        'simulate_btn': "محاكاة متطفل",
        'stop_simulate_btn': "إيقاف المحاكاة",
        'quit_btn': "خروج نهائي",
        'cam_index': "رقم الكاميرا",
        'lang_label': "اللغة / Language",
        'sensitivity_label': "حساسية الكشف (Sensitivity):",
        'mode_office': "وضع المكتب (دقيق - للمسافات القريبة)",
        'mode_cafe': "وضع ذكي (للمقاهي - يكشف النظر للشاشة)",
        'intrusions': "عدد محاولات التطفل اليوم:",
        'faces_detected': "تم اكتشاف وجوه:",
        'confidence': "مؤشر الثقة:",
        'active': "نشط",
        'paused': "متوقف مؤقتاً"
    },
    'EN': {
        'title': "BehindYou - Settings",
        'header': "Anti-Intrusion System Settings",
        'select_camera': "Select Camera:",
        'enable_feature': "Enable Feature on Startup",
        'opacity_level': "Opacity Level:",
        'screen_color': "Screen Tint Color:",
        'pick_color': "Click to Pick Color ⬛",
        'start_btn': "Start Program",
        'color_selected': "Selected:",
        'overlay_text': "Privacy Mode Active\n(Someone behind you!)",
        'unlock_btn': "Unlock Temporarily (15s)",
        'status_title': "BehindYou - Monitor",
        'monitoring': "Monitoring...\nPress Ctrl+Shift+P for Quick Toggle",
        'simulate_btn': "Simulate Intruder",
        'stop_simulate_btn': "Stop Simulation",
        'quit_btn': "Quit Application",
        'cam_index': "Camera Index",
        'lang_label': "Language / اللغة",
        'sensitivity_label': "Detection Sensitivity:",
        'mode_office': "Office Mode (Strict - Close Range)",
        'mode_cafe': "Smart Mode (Cafe - Detects Gaze)",
        'intrusions': "Intrusions Today:",
        'faces_detected': "Faces Detected:",
        'confidence': "Confidence:",
        'active': "Active",
        'paused': "Paused"
    }
}

def get_available_cameras():
    """Get available cameras with names."""
    log_message("Scanning for cameras...")
    
    # Method 1: PyGrabber (Best for names)
    if PYGRABBER_AVAILABLE:
        try:
            graph = FilterGraph()
            devices = graph.get_input_devices()
            log_message(f"PyGrabber found devices: {devices}")
            # Format: ["0: Integrated Camera", "1: USB Camera"]
            formatted_devices = [f"{i}: {name}" for i, name in enumerate(devices)]
            if formatted_devices:
                return formatted_devices
        except Exception as e:
            log_message(f"PyGrabber error: {e}")

    # Method 2: Fallback (Indices only)
    available = []
    for i in range(3):
        try:
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW) 
            if cap is not None and cap.isOpened():
                available.append(f"{i}: Camera {i}")
                cap.release()
        except:
            pass
            
    log_message(f"Fallback found cameras: {available}")
    return available if available else ["0: Default Camera"]

class FaceDetector:
    def __init__(self, sensitivity='office'):
        # Initialize OpenCV Face Detection (Haar Cascade)
        log_message("Initializing OpenCV Face Detection...")
        
        # Load the cascade
        cascade_path = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
        eye_cascade_path = os.path.join(cv2.data.haarcascades, 'haarcascade_eye.xml')
        
        if not os.path.exists(cascade_path):
             # Fallback if cv2.data is not correct
             cascade_path = 'haarcascade_frontalface_default.xml'
             eye_cascade_path = 'haarcascade_eye.xml'
             if not os.path.exists(cascade_path):
                 log_message("Warning: Haar Cascade file not found! Attempting to download or use default path.")
        
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        self.eye_cascade = cv2.CascadeClassifier(eye_cascade_path)
        
        if self.face_cascade.empty():
            log_message("Error: Failed to load Haar Cascade classifier!")
            raise Exception("Could not load face detection model.")
        
        if self.eye_cascade.empty():
            log_message("Warning: Eye cascade not found. Eye detection will be disabled.")
            
        self.set_sensitivity(sensitivity)
        log_message("OpenCV Face Detector Initialized.")

    def set_sensitivity(self, mode):
        """Configure detection parameters based on mode."""
        self.mode = mode
        if mode == 'cafe': # Sensitive (Far detection but requires direct gaze)
            self.scale_factor = 1.1 # Standard scaling
            self.min_neighbors = 5 # Standard neighbors to avoid noise
            self.min_size = (30, 30) # Ignore tiny blobs
            self.require_gaze = True # New Feature: Check for eyes
            log_message("Face Detector: CAFE Mode (Smart Gaze Detection)")
        else: # Office (Strict/Close)
            self.scale_factor = 1.2
            self.min_neighbors = 6
            self.min_size = (40, 40)
            self.require_gaze = False
            log_message("Face Detector: OFFICE Mode (Strict)")

    def detect_faces(self, frame):
        """
        Detects faces in the given frame using Haar Cascade.
        Returns the number of faces detected.
        """
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=self.scale_factor,
                minNeighbors=self.min_neighbors,
                minSize=self.min_size,
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            
            verified_faces = 0
            
            for (x, y, w, h) in faces:
                if self.require_gaze and not self.eye_cascade.empty():
                    # Extract face ROI
                    roi_gray = gray[y:y+h, x:x+w]
                    
                    # Detect eyes within the face
                    # Eyes are usually in the top half of the face, optimization
                    roi_gray_top = roi_gray[0:int(h*0.6), :]
                    
                    eyes = self.eye_cascade.detectMultiScale(
                        roi_gray_top, 
                        scaleFactor=1.1, 
                        minNeighbors=3, # Slightly relaxed for eyes as they are small
                        minSize=(10, 10)
                    )
                    
                    if len(eyes) >= 1:
                        # Eyes detected -> Likely looking at screen
                        verified_faces += 1
                    else:
                        # No eyes -> Profile or looking away -> Ignore in Cafe Mode
                        pass
                else:
                    verified_faces += 1
            
            return verified_faces
        except Exception as e:
            log_message(f"Error in detection: {e}")
            return 0

    def close(self):
        pass # No specific cleanup needed for CascadeClassifier

class PrivacyOverlay:
    def __init__(self, root, unlock_callback, color='black', opacity=0.95):
        self.root = root
        self.unlock_callback = unlock_callback
        self.root.title("Privacy Shield Overlay")
        
        # Remove window decorations (title bar, resize handles)
        self.root.overrideredirect(True)
        
        # Keep window always on top of other windows
        self.root.attributes('-topmost', True)
        
        # Set transparency (0.0 fully transparent, 1.0 fully opaque)
        self.root.attributes('-alpha', opacity)
        
        # Set background color
        self.root.configure(bg=color)
        
        # Get screen dimensions
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Set geometry to cover the full screen
        self.root.geometry(f"{screen_width}x{screen_height}+0+0")
        
        # Add a label in the center
        self.label = tk.Label(self.root, text="", 
                         font=("Almarai", 24, "bold"), fg="white", bg=color)
        # Adjust text color for contrast if background is light
        if self.is_light_color(color):
            self.label.configure(fg="black")
        self.label.place(relx=0.5, rely=0.4, anchor="center")

        # Unlock Button
        btn_style = {"font": ("Almarai", 14, "bold"), "bg": "white", "fg": "black", "activebackground": "#dddddd"}
        if self.is_light_color(color):
            btn_style["bg"] = "#333333"
            btn_style["fg"] = "white"
            
        self.btn_unlock = tk.Button(self.root, text="", 
                                    command=self.on_unlock_click,
                                    **btn_style)
        self.btn_unlock.place(relx=0.5, rely=0.6, anchor="center")

        # Start hidden
        self.root.withdraw()
        self.is_visible = False

    def update_text(self, label_text, btn_text):
        self.label.configure(text=label_text)
        self.btn_unlock.configure(text=btn_text)

    def on_unlock_click(self):
        if self.unlock_callback:
            self.unlock_callback()

    def is_light_color(self, hex_color):
        """Check if color is light to adjust text color."""
        if not hex_color.startswith('#'):
            return False # Assume dark for named colors like 'black'
        h = hex_color.lstrip('#')
        try:
            rgb = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
            brightness = (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 1000
            return brightness > 128
        except:
            return False

    def show(self):
        if not self.is_visible:
            self.root.deiconify()
            self.root.attributes('-topmost', True) # Re-assert topmost
            self.is_visible = True

    def hide(self):
        if self.is_visible:
            self.root.withdraw()
            self.is_visible = False

class SettingsDialog:
    def __init__(self):
        self.result = None
        self.lang = 'AR' # Default
        self.root = tk.Tk()
        self.root.title("إعدادات حماية الخصوصية")
        
        # Handle window close (X button)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Center the window
        window_width = 450
        window_height = 650 # Increased from 550 to show Start button
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (window_width // 2)
        y = (screen_height // 2) - (window_height // 2)
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        # Styling with Almarai Font
        style = ttk.Style()
        # Fallback fonts if Almarai is not installed
        self.font_family = 'Almarai'
        
        style.configure('TLabel', font=(self.font_family, 11))
        style.configure('TButton', font=(self.font_family, 10, 'bold'))
        style.configure('TCheckbutton', font=(self.font_family, 11))
        style.configure('TRadiobutton', font=(self.font_family, 10))

        # Main Container
        frame = ttk.Frame(self.root, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Language Selector
        lang_frame = ttk.Frame(frame)
        lang_frame.pack(fill=tk.X, pady=(0, 15))
        ttk.Label(lang_frame, text="Language / اللغة:").pack(side=tk.LEFT)
        self.lang_var = tk.StringVar(value='AR')
        
        rb_ar = ttk.Radiobutton(lang_frame, text="العربية", variable=self.lang_var, value='AR', command=self.update_ui_text)
        rb_ar.pack(side=tk.RIGHT, padx=5)
        rb_en = ttk.Radiobutton(lang_frame, text="English", variable=self.lang_var, value='EN', command=self.update_ui_text)
        rb_en.pack(side=tk.RIGHT, padx=5)

        # Header
        self.header_lbl = ttk.Label(frame, text="", font=(self.font_family, 14, 'bold'))
        self.header_lbl.pack(pady=(0, 20))

        # 0. Camera Selection
        self.cam_lbl = ttk.Label(frame, text="")
        self.cam_lbl.pack(pady=(5, 5), anchor='w')
        
        self.cameras = get_available_cameras()
        # Extract indices for default selection
        default_idx = 0
        if self.cameras:
            try:
                default_idx = int(self.cameras[0].split(':')[0])
            except:
                pass
        
        self.camera_var = tk.StringVar(value=self.cameras[0] if self.cameras else "0: Default")
        self.camera_combo = ttk.Combobox(frame, values=self.cameras, textvariable=self.camera_var, state="readonly", font=(self.font_family, 10))
        self.camera_combo.pack(fill=tk.X, pady=5)
        if self.cameras:
            self.camera_combo.current(0)

        # 0.5. Sensitivity Mode
        self.sense_lbl = ttk.Label(frame, text="")
        self.sense_lbl.pack(pady=(10, 5), anchor='w')
        
        self.sense_var = tk.StringVar(value='office')
        self.rb_office = ttk.Radiobutton(frame, text="", variable=self.sense_var, value='office')
        self.rb_office.pack(anchor='w', padx=10)
        self.rb_cafe = ttk.Radiobutton(frame, text="", variable=self.sense_var, value='cafe')
        self.rb_cafe.pack(anchor='w', padx=10)

        # 1. Enable Checkbox
        self.enabled_var = tk.BooleanVar(value=True)
        self.cb_enable = ttk.Checkbutton(frame, text="", variable=self.enabled_var)
        self.cb_enable.pack(pady=10, anchor='w')
        
        # 2. Opacity Slider
        self.opacity_lbl = ttk.Label(frame, text="")
        self.opacity_lbl.pack(pady=(10, 5), anchor='w')
        self.opacity_var = tk.DoubleVar(value=0.95)
        self.opacity_scale = ttk.Scale(frame, from_=0.5, to=1.0, variable=self.opacity_var, orient='horizontal')
        self.opacity_scale.pack(fill=tk.X, pady=5)
        
        # 3. Color Picker
        self.color_lbl = ttk.Label(frame, text="")
        self.color_lbl.pack(pady=(10, 5), anchor='w')
        self.color_var = tk.StringVar(value='#000000') # Default Black
        self.color_btn = tk.Button(frame, text="", 
                                   bg='black', fg='white', font=(self.font_family, 10),
                                   command=self.choose_color, height=2)
        self.color_btn.pack(pady=5, fill=tk.X)
        
        # 4. Start Button
        self.start_btn = ttk.Button(frame, text="", command=self.on_submit)
        self.start_btn.pack(pady=20, fill=tk.X, ipady=5)
        
        # Initial Text Update
        self.update_ui_text()

        self.root.mainloop()

    def update_ui_text(self):
        self.lang = self.lang_var.get()
        txt = TRANSLATIONS[self.lang]
        
        self.root.title(txt['title'])
        self.header_lbl.configure(text=txt['header'])
        self.cam_lbl.configure(text=txt['select_camera'])
        self.sense_lbl.configure(text=txt['sensitivity_label'])
        self.rb_office.configure(text=txt['mode_office'])
        self.rb_cafe.configure(text=txt['mode_cafe'])
        self.cb_enable.configure(text=txt['enable_feature'])
        self.opacity_lbl.configure(text=txt['opacity_level'])
        self.color_lbl.configure(text=txt['screen_color'])
        
        # Only update button text if color not picked (or always append color)
        # For simplicity, just reset to "Pick Color" format unless we want to keep state complex
        # But color button shows hex code after picking. Let's just update the label part if possible?
        # Simpler: just reset it to default text if it matches the 'Selected' pattern or 'Pick' pattern
        # Or just update it based on current color_var
        self.update_color_btn_text()
        
        self.start_btn.configure(text=txt['start_btn'])

    def update_color_btn_text(self):
        txt = TRANSLATIONS[self.lang]
        code = self.color_var.get()
        if code == '#000000' and self.color_btn['bg'] == 'black': # Initial state approx
             self.color_btn.configure(text=txt['pick_color'])
        else:
             if self.lang == 'AR':
                 self.color_btn.configure(text=f"{code} {txt['color_selected']}")
             else:
                 self.color_btn.configure(text=f"{txt['color_selected']} {code}")

    def choose_color(self):
        color_code = colorchooser.askcolor(title="Choose Overlay Color", color=self.color_var.get())[1]
        if color_code:
            self.color_var.set(color_code)
            self.color_btn.configure(bg=color_code)
            self.update_color_btn_text()
            
            # Contrast check
            if self.is_dark(color_code):
                self.color_btn.configure(fg='white')
            else:
                self.color_btn.configure(fg='black')

    def is_dark(self, hex_color):
        h = hex_color.lstrip('#')
        try:
            rgb = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
            brightness = (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 1000
            return brightness < 128
        except:
            return True

    def on_submit(self):
        # Extract camera index from string "0: Camera Name"
        cam_str = self.camera_var.get()
        try:
            cam_idx = int(cam_str.split(':')[0])
        except:
            cam_idx = 0

        # Store results in a dictionary before destroying widgets
        self.result = {
            'enabled': self.enabled_var.get(),
            'opacity': self.opacity_var.get(),
            'color': self.color_var.get(),
            'camera_index': cam_idx,
            'lang': self.lang,
            'sensitivity': self.sense_var.get()
        }
        self.root.destroy()

    def on_close(self):
        self.result = None # User cancelled
        self.root.destroy()

class PrivacyApp:
    def __init__(self):
        try:
            log_message("Starting application...")
            # Step 1: Show Settings Dialog
            # This blocks until the user clicks Start or closes the window
            settings_dialog = SettingsDialog()
            
            self.config = settings_dialog.result
            if not self.config or not self.config['enabled']:
                log_message("Program disabled or cancelled by user.")
                return

            log_message(f"Starting with config: {self.config}")
            self.lang = self.config.get('lang', 'AR')
            self.txt = TRANSLATIONS[self.lang]
            self.font_family = 'Almarai'

            # Step 2: Initialize Main Application
            self.root = tk.Tk()
            
            # Step 2.1: Initialize Overlay (Hidden by default)
            self.overlay = PrivacyOverlay(self.root, self.temp_unlock, 
                                          color=self.config['color'], 
                                          opacity=self.config['opacity'])
            self.update_overlay_text()
            
            # Handle graceful shutdown
            self.root.protocol("WM_DELETE_WINDOW", self.on_app_close)
            
            # Step 2.2: Create Status Window
            log_message("Creating status window...")
            self.status_window = tk.Toplevel(self.root)
            self.status_window.title(self.txt['status_title'])
            self.status_window.geometry("400x350") # Increased size
            self.status_window.protocol("WM_DELETE_WINDOW", self.on_app_close)
            
            # Status Labels
            self.lbl_status = tk.Label(self.status_window, text=self.txt['monitoring'], pady=10, font=(self.font_family, 12, 'bold'))
            self.lbl_status.pack()

            self.lbl_faces = tk.Label(self.status_window, text=f"{self.txt['faces_detected']} 0 | {self.txt['confidence']} 0%", font=(self.font_family, 10))
            self.lbl_faces.pack(pady=5)

            self.lbl_intrusions = tk.Label(self.status_window, text=f"{self.txt['intrusions']} 0", font=(self.font_family, 10), fg="red")
            self.lbl_intrusions.pack(pady=5)
            
            # Simulation Button
            self.simulated_intruder = False
            self.btn_simulate = tk.Button(self.status_window, text=self.txt['simulate_btn'], 
                                          command=self.toggle_simulation, bg="#f0f0f0", font=(self.font_family, 10))
            self.btn_simulate.pack(pady=5, fill=tk.X, padx=20)

            btn_quit = tk.Button(self.status_window, text=self.txt['quit_btn'], command=self.on_app_close, bg="red", fg="white", font=(self.font_family, 10, 'bold'))
            btn_quit.pack(pady=10)

            # Ensure status window is visible
            self.status_window.deiconify()
            self.status_window.lift()
            self.status_window.focus_force()

            # Step 3: Initialize Face Detector
            log_message("Initializing Face Detector...")
            self.detector = FaceDetector(sensitivity=self.config.get('sensitivity', 'office'))
            
            cam_idx = self.config.get('camera_index', 0)
            log_message(f"Opening Camera {cam_idx}...")
            self.cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
            
            if not self.cap.isOpened():
                log_message(f"Cannot access webcam {cam_idx}!")
                messagebox.showerror("Error", f"Cannot access webcam {cam_idx}! Please check connections.")
                self.on_app_close()
                return

            # State tracking
            self.intruder_detected = False
            self.last_switch_time = 0
            self.paused_until = 0
            self.running = True
            self.intrusion_count = 0
            self.face_history = deque(maxlen=10) # Store last 10 frames of face counts

            # Global Hotkey
            try:
                keyboard.add_hotkey('ctrl+shift+p', self.toggle_privacy_manual)
                log_message("Global hotkey Ctrl+Shift+P registered.")
            except Exception as e:
                log_message(f"Failed to register hotkey: {e}")
            
            # Start Video Thread
            log_message("Starting Video Thread...")
            self.thread = threading.Thread(target=self.video_loop, daemon=True)
            self.thread.start()
            
            # Start GUI Loop
            log_message("Starting Main Loop...")
            self.root.mainloop()
            
        except Exception as e:
            err_msg = traceback.format_exc()
            log_message(f"CRITICAL ERROR: {err_msg}")
            try:
                messagebox.showerror("Critical Error", f"An error occurred:\n{e}")
            except:
                print("Could not show error message box.")

    def update_overlay_text(self):
        self.overlay.update_text(self.txt['overlay_text'], self.txt['unlock_btn'])

    def toggle_simulation(self):
        self.simulated_intruder = not self.simulated_intruder
        log_message(f"Simulation toggled: {self.simulated_intruder}")
        if self.simulated_intruder:
            self.btn_simulate.configure(text=self.txt['stop_simulate_btn'], bg="orange")
        else:
            self.btn_simulate.configure(text=self.txt['simulate_btn'], bg="#f0f0f0")

    def temp_unlock(self):
        """Unlock/Pause monitoring for 15 seconds."""
        log_message("Temporary unlock requested.")
        self.paused_until = time.time() + 15
        # Force safe state update
        self.deactivate_privacy_mode()
        # Reset intruder flag so it can re-trigger after timeout
        self.intruder_detected = False 

    def toggle_privacy_manual(self):
        """Toggle monitoring on/off."""
        if self.paused_until > time.time():
            # Already paused, resume
            self.paused_until = 0
            log_message("Monitoring Resumed via Hotkey")
        else:
            # Pause
            self.paused_until = time.time() + 999999 # Indefinite pause until toggled again
            self.root.after(0, self.deactivate_privacy_mode)
            self.intruder_detected = False
            log_message("Monitoring Paused via Hotkey")
        
    def video_loop(self):
        log_message("Video loop started.")
        last_status = None
        
        while self.running:
            try:
                # Check for pause
                is_paused = time.time() < self.paused_until
                
                # Update status label only if state changed
                if is_paused != last_status:
                    if is_paused:
                         self.root.after(0, lambda: self.lbl_status.configure(text=f"{self.txt['monitoring']}\n({self.txt['paused']})", fg="orange"))
                    else:
                         self.root.after(0, lambda: self.lbl_status.configure(text=f"{self.txt['monitoring']}\n({self.txt['active']})", fg="green"))
                    last_status = is_paused

                if is_paused:
                    time.sleep(1)
                    continue

                ret, frame = self.cap.read()
                if not ret:
                    time.sleep(1)
                    continue
                
                # Detect faces
                face_count = self.detector.detect_faces(frame)
                
                # Add to history buffer
                self.face_history.append(face_count)
                
                # Calculate smoothed result
                # We want robust detection.
                # If > 50% of frames in history have > 1 face => Intruder
                intruder_frames = sum(1 for c in self.face_history if c > 1)
                total_frames = len(self.face_history)
                confidence = (intruder_frames / total_frames) * 100 if total_frames > 0 else 0
                
                is_intruder = (confidence >= 60) # Require 60% confidence (e.g. 6 out of 10 frames)
                
                # Update Debug UI (Throttle to every 5th frame)
                if len(self.face_history) % 5 == 0:
                     self.root.after(0, lambda f=face_count, c=confidence: self.lbl_faces.configure(
                        text=f"{self.txt['faces_detected']} {f} | {self.txt['confidence']} {int(c)}%"
                     ))

                current_time = time.time()
                
                if self.simulated_intruder or is_intruder:
                    if not self.intruder_detected:
                        # Debounce check
                        if current_time - self.last_switch_time > 0.5:
                            log_message(f"Intruder Detected! Confidence: {confidence}%")
                            self.intrusion_count += 1
                            self.root.after(0, lambda c=self.intrusion_count: self.lbl_intrusions.configure(text=f"{self.txt['intrusions']} {c}"))
                            
                            # Schedule UI update on main thread
                            self.root.after(0, self.activate_privacy_mode)
                            self.intruder_detected = True
                            self.last_switch_time = current_time
                else:
                    if self.intruder_detected:
                        # Debounce check (longer to prevent flickering)
                        if current_time - self.last_switch_time > 1.0:
                            log_message(f"Safe. Confidence: {confidence}%")
                            # Schedule UI update on main thread
                            self.root.after(0, self.deactivate_privacy_mode)
                            self.intruder_detected = False
                            self.last_switch_time = current_time
                
                # Reduce CPU usage
                time.sleep(0.05) # ~20 FPS check is sufficient
            except Exception as e:
                log_message(f"Error in video loop: {e}")
                time.sleep(1)

    def activate_privacy_mode(self):
        """Called when intruder is detected."""
        if not self.running: return
        self.overlay.show()
        # Simulate Media Pause
        pyautogui.press('playpause')

    def deactivate_privacy_mode(self):
        """Called when safe."""
        if not self.running: return
        self.overlay.hide()
        # Simulate Media Play (Resume)
        pyautogui.press('playpause')

    def on_app_close(self):
        """Cleanup resources and exit."""
        log_message("Closing application...")
        self.running = False
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()
        if hasattr(self, 'detector'):
            self.detector.close()
        try:
            self.root.destroy()
        except:
            pass
        sys.exit(0)

if __name__ == "__main__":
    app = PrivacyApp()
