import os
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk
import threading
import subprocess
import sys

def select_input_folder():
    """Select the input folder containing images"""
    input_folder = filedialog.askdirectory(title="Select Folder with Images")
    if input_folder:
        input_var.set(input_folder)
        # Save to config file
        with open(config_file, 'w') as f:
            f.write(f"input={input_folder}\n")
            f.write(f"output={output_var.get()}\n")
        populate_image_list(input_folder)

def select_output_folder():
    """Select the output folder for converted files"""
    output_folder = filedialog.askdirectory(title="Select Output Folder")
    if output_folder:
        output_var.set(output_folder)
        # Save to config file
        with open(config_file, 'w') as f:
            f.write(f"input={input_var.get()}\n")
            f.write(f"output={output_folder}\n")

def load_config():
    """Load saved folder paths from config file"""
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                lines = f.readlines()
                saved_input = None
                saved_output = None
                
                for line in lines:
                    if line.startswith("input="):
                        saved_input = line.strip().split("=", 1)[1]
                    elif line.startswith("output="):
                        saved_output = line.strip().split("=", 1)[1]
                
                # Set values if they exist and are valid
                if saved_input and os.path.exists(saved_input):
                    input_var.set(saved_input)
                    # Automatically load images from the saved input folder in a separate thread
                    threading.Thread(target=lambda: populate_image_list(saved_input), daemon=True).start()
                
                if saved_output and os.path.exists(saved_output):
                    output_var.set(saved_output)
        except Exception as e:
            print(f"Error reading config: {e}")

def create_thumbnail(image_path, size=(128, 128)):
    """Create a thumbnail of the image"""
    try:
        img = Image.open(image_path)
        img.thumbnail(size, Image.LANCZOS)
        return ImageTk.PhotoImage(img)
    except Exception as e:
        print(f"Error creating thumbnail for {image_path}: {e}")
        return None

def toggle_checkbox(frame, var):
    """Toggle the checkbox when the frame is clicked"""
    var.set(not var.get())

def populate_image_list(input_dir):
    """Populate the listbox with images from the input directory"""
    # Clear previous items
    for widget in image_frame.winfo_children():
        widget.destroy()
    
    # Supported image formats (case-insensitive)
    extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
    
    # Store references to prevent garbage collection
    global image_refs
    image_refs = []
    
    # Get all image files
    all_files = os.listdir(input_dir)
    images = []
    for f in all_files:
        ext = os.path.splitext(f)[1].lower()
        if ext in extensions:
            images.append(f)
    
    # Show status while loading
    root.after(0, lambda: status_var.set(f"Loading {len(images)} images..."))
    
    # Add images to the list with thumbnails
    for i, img in enumerate(sorted(images)):
        img_path = os.path.join(input_dir, img)
        thumb = create_thumbnail(img_path, (128, 128))
        if thumb:
            image_refs.append(thumb)  # Keep reference
            
            # Create a frame for each image
            var = tk.BooleanVar()
            img_frame = tk.Frame(image_frame, relief="ridge", bd=1, bg="lightgray", cursor="hand2")
            img_frame.grid(row=i//3, column=i%3, padx=5, pady=5, sticky="w")
            
            # Add checkbox
            checkbox = tk.Checkbutton(img_frame, variable=var, bg="lightgray", relief="flat", bd=0)
            checkbox.pack(pady=2)
            
            # Add thumbnail
            thumb_label = tk.Label(img_frame, image=thumb, bg="white")
            thumb_label.pack()
            
            # Add filename
            name_label = tk.Label(img_frame, text=img, wraplength=120, bg="lightgray")
            name_label.pack(pady=2)
            
            # Store reference to checkbox variable
            checkboxes.append((img, var))
            
            # Bind click event to the entire frame
            img_frame.bind("<Button-1>", lambda e, frame=img_frame, v=var: toggle_checkbox(frame, v))
            checkbox.bind("<Button-1>", lambda e, frame=img_frame, v=var: toggle_checkbox(frame, v))
            thumb_label.bind("<Button-1>", lambda e, frame=img_frame, v=var: toggle_checkbox(frame, v))
            name_label.bind("<Button-1>", lambda e, frame=img_frame, v=var: toggle_checkbox(frame, v))
        
        # Update progress every 10 images
        if i % 10 == 0:
            root.after(0, lambda i=i, total=len(images): status_var.set(f"Loading... {i+1}/{total} images"))
    
    # Update final status
    png_count = sum(1 for img in images if img.lower().endswith('.png'))
    other_count = len(images) - png_count
    root.after(0, lambda: status_var.set(f"Loaded {png_count} PNG and {other_count} other images"))

def create_converted_files():
    """Create converted files from selected images"""
    input_dir = input_var.get()
    output_dir = output_var.get()
    output_format = format_var.get()
    
    if not input_dir or not output_dir:
        status_var.set("Please select both input and output folders")
        return

    # Get selected images
    selected_images = [name for name, var in checkboxes if var.get()]
    if not selected_images:
        status_var.set("Please select at least one image")
        return

    # Process selected images
    success_count = 0
    total = len(selected_images)
    for i, img_name in enumerate(selected_images):
        try:
            img_path = os.path.join(input_dir, img_name)
            img = Image.open(img_path)
            
            # Convert to RGB if necessary (for formats like PNG with transparency)
            if img.mode in ('RGBA', 'LA', 'P') and output_format in ['JPEG', 'JPG']:
                img = img.convert('RGB')
            
            # Create output filename with selected format
            base_name = os.path.splitext(img_name)[0]
            output_name = f"{base_name}.{output_format.lower()}"
            output_path = os.path.join(output_dir, output_name)
            
            # Save in selected format
            if output_format in ['JPEG', 'JPG']:
                img.save(output_path, 'JPEG', quality=95)
            elif output_format == 'PNG':
                img.save(output_path, 'PNG')
            elif output_format == 'BMP':
                img.save(output_path, 'BMP')
            elif output_format == 'TIFF':
                img.save(output_path, 'TIFF')
            elif output_format == 'WEBP':
                img.save(output_path, 'WEBP', quality=95)
            else:  # Default to GIF
                img.save(output_path, 'GIF', save_all=True, duration=500, loop=0)
            
            success_count += 1
            
            # Update progress
            root.after(0, lambda i=i, total=total: status_var.set(f"Converting... {i+1}/{total} files"))
            
        except Exception as e:
            root.after(0, lambda e=e, img_name=img_name: status_var.set(f"Error processing {img_name}: {str(e)}"))
            return

    # Update final status and open output folder
    final_message = f"Created {success_count} {output_format} files from {len(selected_images)} selected images"
    root.after(0, lambda: status_var.set(final_message))
    
    # Open output folder after a short delay
    root.after(200, lambda: open_output_folder(output_dir))

def open_output_folder(output_dir):
    """Open the output folder in file explorer"""
    try:
        if os.name == 'nt':  # Windows
            os.startfile(output_dir)  # Use os.startfile for Windows
        elif os.name == 'posix':  # macOS and Linux
            subprocess.run(['open' if sys.platform == 'darwin' else 'xdg-open', output_dir], check=True)
    except Exception as e:
        print(f"Could not open output folder: {e}")

def _on_mousewheel(event):
    """Handle mouse wheel scrolling"""
    canvas.yview_scroll(int(-1*(event.delta/120)), "units")

def _bind_to_mousewheel(event):
    """Bind mouse wheel to canvas"""
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
    canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

def _unbind_from_mousewheel(event):
    """Unbind mouse wheel from canvas"""
    canvas.unbind_all("<MouseWheel>")
    canvas.unbind_all("<Button-4>")
    canvas.unbind_all("<Button-5>")

# Configuration file
config_file = "image_converter_config.txt"

# Create main window
root = tk.Tk()
root.title("Image Converter with Thumbnails")
root.geometry("900x750")

# Variables to store folder paths
input_var = tk.StringVar()
output_var = tk.StringVar()
format_var = tk.StringVar(value="GIF")  # Default format
status_var = tk.StringVar(value="Select input folder to see images")

# Store image references and checkboxes to prevent garbage collection
image_refs = []
checkboxes = []

# Input folder selection
tk.Label(root, text="Input Folder:").pack(anchor="w", padx=10, pady=5)
input_frame = tk.Frame(root)
input_frame.pack(fill="x", padx=10)
tk.Entry(input_frame, textvariable=input_var, state="readonly").pack(side="left", fill="x", expand=True)
tk.Button(input_frame, text="Browse", command=select_input_folder).pack(side="right")

# Output folder selection
tk.Label(root, text="Output Folder:").pack(anchor="w", padx=10, pady=5)
output_frame = tk.Frame(root)
output_frame.pack(fill="x", padx=10)
tk.Entry(output_frame, textvariable=output_var, state="readonly").pack(side="left", fill="x", expand=True)
tk.Button(output_frame, text="Browse", command=select_output_folder).pack(side="right")

# Format selection
tk.Label(root, text="Output Format:").pack(anchor="w", padx=10, pady=5)
format_frame = tk.Frame(root)
format_frame.pack(fill="x", padx=10)
formats = ["GIF", "JPEG", "PNG", "BMP", "TIFF", "WEBP"]
for fmt in formats:
    tk.Radiobutton(format_frame, text=fmt, variable=format_var, value=fmt).pack(side="left", padx=5)

# Image list
tk.Label(root, text="Select Images to Convert:").pack(anchor="w", padx=10, pady=(10,0))

# Create a canvas with scrollbar for images
canvas_frame = tk.Frame(root)
canvas_frame.pack(fill="both", expand=True, padx=10, pady=5)

canvas = tk.Canvas(canvas_frame)
scrollbar = tk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
scrollbar.pack(side="right", fill="y")
canvas.pack(side="left", fill="both", expand=True)

# Frame to hold images
image_frame = tk.Frame(canvas)
canvas.create_window((0, 0), window=image_frame, anchor="nw")

def update_scroll_region(event):
    canvas.configure(scrollregion=canvas.bbox("all"))

image_frame.bind("<Configure>", update_scroll_region)
canvas.configure(yscrollcommand=scrollbar.set)

# Bind mousewheel scrolling
canvas.bind("<Enter>", _bind_to_mousewheel)
canvas.bind("<Leave>", _unbind_from_mousewheel)

# Convert button
tk.Button(root, text="Convert Files", command=create_converted_files, bg="#4CAF50", fg="white").pack(pady=10)

# Status label
tk.Label(root, textvariable=status_var, fg="blue").pack()

# Load saved configuration (this will automatically load images if input folder exists)
load_config()

root.mainloop()