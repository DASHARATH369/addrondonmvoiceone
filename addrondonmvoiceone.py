import tkinter as tk
from tkinter import filedialog, Label, Button, StringVar, Entry, messagebox
import os
import sys
import shutil
from pydub import AudioSegment
import numpy as np
import threading

# ------------------- SETUP -------------------

# Determine base path (for PyInstaller or running as script)
if getattr(sys, 'frozen', False):
    base_path = sys._MEIPASS  # PyInstaller
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

def get_ffmpeg_path():
    """Return the path to ffmpeg.exe, checking local and system PATH."""
    local_ffmpeg = os.path.join(base_path, "ffmpeg_bin", "ffmpeg.exe")
    if os.path.exists(local_ffmpeg):
        return local_ffmpeg
    ffmpeg_in_path = shutil.which("ffmpeg")
    if ffmpeg_in_path:
        return ffmpeg_in_path
    raise FileNotFoundError("FFmpeg not found. Place ffmpeg.exe in 'ffmpeg_bin/' or add it to system PATH.")

# Set FFmpeg path for pydub
try:
    AudioSegment.converter = get_ffmpeg_path()
except FileNotFoundError as e:
    messagebox.showerror("FFmpeg Error", str(e))
    sys.exit(1)

# ------------------- AUDIO PROCESSING -------------------

def extend_audio(input_audio_path, output_audio_path, start_duration_ms, end_duration_ms, status_var, voice_clip_path=None):
    """Extend audio by adding voice clip at start and/or end."""
    try:
        # Validate input path
        if not os.path.exists(input_audio_path):
            raise FileNotFoundError(f"Input file not found: {input_audio_path}")
        if not output_audio_path:
            raise ValueError("Output file path is required.")

        # Validate durations
        try:
            start_ms = int(start_duration_ms) if start_duration_ms else 0
            end_ms = int(end_duration_ms) if end_duration_ms else 0
            if start_ms < 0 or end_ms < 0:
                raise ValueError("Durations must be non-negative.")
        except ValueError:
            raise ValueError("Duration inputs must be integers (milliseconds).")

        status_var.set("🔄 Loading input audio...")
        original_audio = AudioSegment.from_file(input_audio_path)

        start_clip = None
        end_clip = None

        if voice_clip_path and os.path.exists(voice_clip_path):
            voice_audio = AudioSegment.from_file(voice_clip_path)
            # Trim or loop voice clip to requested durations
            if start_ms > 0:
                start_clip = voice_audio[:start_ms]
                if len(start_clip) < start_ms:
                    # Loop if too short
                    loops = start_ms // len(voice_audio) + 1
                    start_clip = (voice_audio * loops)[:start_ms]
            if end_ms > 0:
                end_clip = voice_audio[:end_ms]
                if len(end_clip) < end_ms:
                    loops = end_ms // len(voice_audio) + 1
                    end_clip = (voice_audio * loops)[:end_ms]

        status_var.set("🔄 Concatenating audio...")
        extended_audio = original_audio
        if start_clip:
            extended_audio = start_clip + extended_audio
        if end_clip:
            extended_audio = extended_audio + end_clip

        # If no voice clip is provided, extended_audio == original_audio

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_audio_path), exist_ok=True)

        status_var.set("🔄 Exporting extended audio...")
        extended_audio.export(output_audio_path, format="mp3")

        original_duration = len(original_audio) / 1000
        extended_duration = len(extended_audio) / 1000
        status_var.set(f"✅ Done: Original {original_duration:.2f}s → Extended {extended_duration:.2f}s")

        messagebox.showinfo("Success", f"Extended audio saved to:\n{output_audio_path}\n\n"
                                       f"Original: {original_duration:.2f}s\n"
                                       f"Extended: {extended_duration:.2f}s")

    except Exception as e:
        status_var.set("❌ Failed")
        messagebox.showerror("Error", f"An error occurred:\n{e}")

# ------------------- GUI HELPERS -------------------

def browse_file(var, filetypes):
    path = filedialog.askopenfilename(filetypes=filetypes)
    if path:
        var.set(path)

def browse_output_file(var):
    path = filedialog.asksaveasfilename(
        defaultextension=".mp3",
        filetypes=[("MP3 Audio", "*.mp3")]
    )
    if path:
        var.set(path)

def start_processing(input_path, output_path, start_duration, end_duration, status_var, voice_clip_path_var):
    if not input_path.get() or not output_path.get():
        messagebox.showwarning("Missing Info", "Please select both input and output files.")
        return

    status_var.set("🔁 Processing...")
    threading.Thread(
        target=extend_audio,
        args=(
            input_path.get(),
            output_path.get(),
            start_duration.get(),
            end_duration.get(),
            status_var,
            voice_clip_path_var.get()
        ),
        daemon=True
    ).start()

# ------------------- GUI -------------------

root = tk.Tk()
root.title("🎵 Audio Extender with Voice Clip")
root.geometry("520x460")
root.resizable(False, False)

# Variables
input_path = StringVar()
output_path = StringVar()
voice_clip_path = StringVar()
start_duration = StringVar(value="2000")
end_duration = StringVar(value="2000")
status_var = StringVar(value="Ready")

# GUI Layout
Label(root, text="🎧 Input Audio File:").pack(anchor="w", padx=10, pady=(10, 0))
Button(root, text="Browse", command=lambda: browse_file(input_path, [("Audio Files", "*.mp3 *.wav *.aac")])).pack(fill="x", padx=10)
Label(root, textvariable=input_path, fg="gray", wraplength=480).pack(anchor="w", padx=10)

Label(root, text="💾 Output Audio File:").pack(anchor="w", padx=10, pady=(10, 0))
Button(root, text="Save As", command=lambda: browse_output_file(output_path)).pack(fill="x", padx=10)
Label(root, textvariable=output_path, fg="gray", wraplength=480).pack(anchor="w", padx=10)

Label(root, text="🎤 Voice Clip Audio File (optional):").pack(anchor="w", padx=10, pady=(10, 0))
Button(root, text="Browse Voice Clip", command=lambda: browse_file(voice_clip_path, [("Audio Files", "*.mp3 *.wav *.aac")])).pack(fill="x", padx=10)
Label(root, textvariable=voice_clip_path, fg="gray", wraplength=480).pack(anchor="w", padx=10)

Label(root, text="⏱️ Start Voice Clip Duration (ms):").pack(anchor="w", padx=10, pady=(10, 0))
Entry(root, textvariable=start_duration).pack(fill="x", padx=10)

Label(root, text="⏱️ End Voice Clip Duration (ms):").pack(anchor="w", padx=10, pady=(10, 0))
Entry(root, textvariable=end_duration).pack(fill="x", padx=10)

Button(
    root,
    text="🚀 Extend Audio",
    command=lambda: start_processing(input_path, output_path, start_duration, end_duration, status_var, voice_clip_path),
    bg="#4CAF50", fg="white", font=('Arial', 12, 'bold')
).pack(pady=15, padx=10, fill="x")

Label(root, textvariable=status_var, fg="blue", wraplength=500).pack(pady=(10, 0))

# Run the GUI
root.mainloop()
