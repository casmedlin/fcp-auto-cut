import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import os
import sys
import auto_cut_fcp # Import our core logic

class AutoCutApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🎬 FCP Auto-Cut")
        self.root.geometry("600x450")
        self.root.resizable(False, False)
        
        # Style
        self.style = ttk.Style()
        self.style.configure("TButton", padding=5)
        self.style.configure("TLabel", padding=5)
        
        # Main Container
        main_frame = ttk.Frame(root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header
        ttk.Label(main_frame, text="FCP Auto-Cut Tool", font=("Helvetica", 18, "bold")).pack(pady=10)
        
        # 1. Input Media File
        input_frame = ttk.Frame(main_frame)
        input_frame.pack(fill=tk.X, pady=5)
        ttk.Label(input_frame, text="Media File:").pack(side=tk.LEFT)
        self.input_path = tk.StringVar()
        ttk.Entry(input_frame, textvariable=self.input_path, width=40).pack(side=tk.LEFT, padx=5)
        ttk.Button(input_frame, text="Browse", command=self.browse_input).pack(side=tk.LEFT)
        
        # 2. Input Script File
        script_frame = ttk.Frame(main_frame)
        script_frame.pack(fill=tk.X, pady=5)
        ttk.Label(script_frame, text="Script File:").pack(side=tk.LEFT)
        self.script_path = tk.StringVar()
        ttk.Entry(script_frame, textvariable=self.script_path, width=40).pack(side=tk.LEFT, padx=5)
        ttk.Button(script_frame, text="Browse", command=self.browse_script).pack(side=tk.LEFT)
        
        # 3. Mode Selection
        mode_frame = ttk.Frame(main_frame)
        mode_frame.pack(fill=tk.X, pady=10)
        ttk.Label(mode_frame, text="Transcription:").pack(side=tk.LEFT)
        self.mode = tk.StringVar(value="local")
        ttk.Radiobutton(mode_frame, text="Local (Free/Private)", variable=self.mode, value="local").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="OpenAI API (Fast)", variable=self.mode, value="api").pack(side=tk.LEFT, padx=5)
        
        # 4. Model Size (for Local)
        model_frame = ttk.Frame(main_frame)
        model_frame.pack(fill=tk.X, pady=5)
        ttk.Label(model_frame, text="Model Size (Local only):").pack(side=tk.LEFT)
        self.model_size = tk.StringVar(value="base")
        ttk.Combobox(model_frame, textvariable=self.model_size, values=["tiny", "base", "small", "medium", "large"], width=10).pack(side=tk.LEFT, padx=5)
        
        # 5. Progress & Run
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=20)
        
        self.run_btn = ttk.Button(main_frame, text="🚀 START AUTO-CUT", command=self.start_thread)
        self.run_btn.pack(pady=10)
        
        self.status_lbl = ttk.Label(main_frame, text="Ready", foreground="gray")
        self.status_lbl.pack()

    def browse_input(self):
        filename = filedialog.askopenfilename(title="Select Video or Audio", filetypes=[("Media", "*.mp4 *.mov *.wav *.mp3 *.m4a *.mkv")])
        if filename: self.input_path.set(filename)
        
    def browse_script(self):
        filename = filedialog.askopenfilename(title="Select Script File", filetypes=[("Text", "*.txt *.md")])
        if filename: self.script_path.set(filename)

    def start_thread(self):
        if not self.input_path.get() or not self.script_path.get():
            messagebox.showwarning("Warning", "Please select both a media file and a script file.")
            return
        
        self.run_btn.config(state=tk.DISABLED)
        self.progress.start()
        self.status_lbl.config(text="Processing... (Check terminal for details)", foreground="blue")
        
        # Run the actual work in a separate thread so the GUI doesn't freeze
        t = threading.Thread(target=self.run_process)
        t.start()

    def run_process(self):
        try:
            # Prepare arguments for the core script
            input_file = self.input_path.get()
            script_file = self.script_path.get()
            output_file = "cut_timeline.fcpxml"
            
            # Transcription
            if self.mode.get() == "local":
                words = auto_cut_fcp.transcribe_locally(input_file, self.model_size.get())
            else:
                words = auto_cut_fcp.transcribe_with_api(input_file)
            
            # Matching
            with open(script_file, "r") as f:
                target_script = f.read()
            
            segments = auto_cut_fcp.find_matches(words, target_script)
            
            if not segments:
                self.error_finish("No matches found. Check your script/audio.")
                return
            
            # Export
            auto_cut_fcp.generate_fcpxml(segments, input_file, output_file)
            
            self.success_finish(f"Done! Created: {output_file}
Import this into Final Cut Pro via File > Import > XML.")
            
        except Exception as e:
            self.error_finish(str(e))

    def success_finish(self, msg):
        self.root.after(0, lambda: self._ui_finish(msg, "green", "Success!"))

    def error_finish(self, msg):
        self.root.after(0, lambda: self._ui_finish(msg, "red", "Error"))

    def _ui_finish(self, msg, color, title):
        self.progress.stop()
        self.run_btn.config(state=tk.NORMAL)
        self.status_lbl.config(text=title, foreground=color)
        messagebox.showinfo(title, msg) if title == "Success!" else messagebox.showerror(title, msg)

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoCutApp(root)
    root.mainloop()
