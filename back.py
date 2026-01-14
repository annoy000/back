import tkinter as tk
import pyautogui
import google.generativeai as genai
from google.api_core import exceptions as google_exceptions
import os
import threading
import time
import ctypes
import pyperclip
from pynput import keyboard
from pynput.keyboard import Key, Listener

API_KEY = "AIzaSyB1-_okxrG06TaCajFo8jJbIlGCHeuplj"
# AIzaSyCQB6VjQW5kPoWox-uAdQCmE6zvTcD9kvQ  M
# AIzaSyDpwNlSZcVx86o0YHtlCViM3I8_u-8t2S4


try:
    genai.configure(api_key=API_KEY)
    # Try free, available Gemini models in order of preference
    model = None
   
    model_names = ['gemini-2.5-flash']
    
    for model_name in model_names:
        try:
            model = genai.GenerativeModel(model_name)
            print(f"Successfully initialized model: {model_name}")
            break
        except Exception as e:
            error_msg = str(e)
            if "404" in error_msg or "not found" in error_msg.lower():
                print(f"Model {model_name} not available, trying next...")
                continue
            else:
                print(f"Error with {model_name}: {e}")
                continue
    
    if model is None:
        print("ERROR: Could not initialize any Gemini model.")
        print("Please check:")
        print("1. Your API key is valid")
        print("2. You have access to Gemini models")
        print("3. Your internet connection is working")
        print("4. Try using gemini-1.5-flash or gemini-pro (free models)")
        exit()
except Exception as e:
    print(f"Fatal error configuring Gemini: {e}")
    exit()

# Global variables for storing answers and controlling the app
stored_answer = None
answer_window = None

# --- STEALTH FUNCTIONS ---
def hide_from_taskbar():
    """Hide the application from taskbar and make it stealth."""
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        ctypes.windll.user32.ShowWindow(hwnd, 0)
        ctypes.windll.user32.SetWindowLongW(hwnd, -8, 0)
    except Exception as e:
        pass

def minimize_to_system_tray():
    """Minimize to system tray (if available)."""
    try:
        root.withdraw()
    except Exception as e:
        pass

def disable_console_window():
    """Hide the console window on Windows."""
    try:
        if os.name == 'nt':
            import ctypes
            ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)
    except Exception as e:
        pass


# --- CORE FUNCTIONS ---

def process_screen_and_get_answer():
    """
    Main logic: Capture screen, send to Gemini with image, and get MCQ answer.
    """
    global stored_answer
    
    try:
        # Update status
        status_label.config(text="📸 Capturing screen...", fg="yellow")
        root.update()
        
        # 1. Capture the entire screen
        screenshot = pyautogui.screenshot()
        
        # Update status
        status_label.config(text="🤖 Analyzing with AI...", fg="yellow")
        root.update()
        
        # 2. Send the screenshot directly to Gemini for analysis
        
        # Create a comprehensive prompt for MCQs
        prompt = """Look at this screenshot carefully. This is a multiple choice question (MCQ).

Your task:
1. Read the question and all answer options carefully
2. check if ant kind of option is given then it is a mcq question and if not then it must be a coding question
3. if it is coding question then return the code in node js format and if it is a mcq question then return the correct option in text format 
4. Identify which option(s) is/are correct
5. Return the COMPLETE TEXT of the correct option(s)

For MCQ questions:
- Read the question thoroughly and understand what is being asked
- Read ALL answer options (A, B, C, D, etc.) completely
- Use logical reasoning to determine the correct answer
- Return the FULL TEXT of the correct option, not just the letter
- If multiple options are correct, return the full text of all correct options

Response format:
- Return the complete text of the correct option(s)
- Do NOT return just the letter (A, B, C, D)
- Return the actual answer text as it appears in the options

Examples:
- If option B says "Machine Learning", return: "Machine Learning"
- If option A says "Neural Networks are used for pattern recognition", return: "Neural Networks are used for pattern recognition"
- If multiple options are correct, return all of them

If you cannot see the question clearly, respond: Cannot determine"""

        # Send both image and text prompt to Gemini
        try:
            response = model.generate_content([prompt, screenshot])
            answer = response.text.strip()
        except google_exceptions.ResourceExhausted:
            answer = "My AI quota has been exceeded. Please check your Google AI Studio billing or wait for the quota to reset."
        except Exception as e:
            error_msg = str(e)
            if "404" in error_msg and "gemini-1.5-pro" in error_msg:
                answer = "Error: Model not available. Please restart the application to try alternative models."
                print(f"Model error: {error_msg}")
            else:
                answer = f"Error: {error_msg}"
                print(f"API error: {error_msg}")
        
        # Clean up the answer - remove any prefixes
        if "Answer:" in answer:
            answer = answer.split("Answer:")[-1].strip()
        if "answer:" in answer:
            answer = answer.split("answer:")[-1].strip()
        
        # Clear any existing answer window before storing new answer
        global answer_window
        if answer_window and answer_window.winfo_exists():
            try:
                answer_window.destroy()
                answer_window = None
            except Exception as e:
                pass
        
        # Store the answer globally and copy to clipboard
        stored_answer = answer
        print(f"Answer stored: {stored_answer}")
        
        # Copy answer to clipboard for easy pasting
        try:
            pyperclip.copy(answer)
            print("Answer copied to clipboard")
        except Exception as e:
            print(f"Clipboard error: {e}")
        
        status_label.config(text="✅ Answer ready! Press . to show answer", fg="green")
        
    except Exception as e:
        stored_answer = f"Error: {e}"
        status_label.config(text=f"❌ Error: {str(e)[:50]}...", fg="red")


def start_processing_thread():
    """Starts the processing in a separate thread to keep the GUI responsive."""
    threading.Thread(target=process_screen_and_get_answer).start()

def show_answer_while_holding():
    """Shows the answer window while the period key is held down."""
    global answer_window
    
    if not stored_answer:
        return
    
    # Copy answer to clipboard when showing
    try:
        pyperclip.copy(stored_answer)
    except Exception as e:
        pass
    
    # If window already exists, just make it visible
    if answer_window and answer_window.winfo_exists():
        answer_window.deiconify()
        answer_window.lift()
        answer_window.focus_force()
        return
    
    # Get screen dimensions for center positioning
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    
    # Determine window size based on answer length
    if len(stored_answer) <= 10:  # Very short answer (just a letter or short text)
        window_width = 300
        window_height = 120
        font_size = 36
        font_family = "Arial"
    elif len(stored_answer) <= 100:  # Medium length (typical MCQ option text)
        window_width = min(600, screen_width - 100)
        window_height = min(200, screen_height - 100)
        font_size = 18
        font_family = "Arial"
    else:  # Long answer (multiple options or detailed text)
        window_width = min(800, screen_width - 100)
        window_height = min(500, screen_height - 100)
        font_size = 14
        font_family = "Arial"
    
    # Create a new window for the answer - positioned at center
    answer_window = tk.Toplevel()
    answer_window.title("")
    answer_window.geometry("{}x{}+{}+{}".format(
        window_width,
        window_height,
        (screen_width - window_width) // 2,  # Center horizontally
        (screen_height - window_height) // 2  # Center vertically
    ))
    answer_window.attributes("-topmost", True)
    answer_window.configure(bg='white')  # White background for stealth
    answer_window.overrideredirect(True)  # Remove title bar
    answer_window.attributes("-alpha", 0.2)  # Highly transparent - stealth mode
    
    # Create label for the answer
    answer_label = tk.Label(
        answer_window,
        text=stored_answer,
        font=(font_family, font_size, "bold"),
        fg="#888888",  # Medium gray text - stealthy and subtle
        bg='white',  # White background
        justify="left" if len(stored_answer) > 5 else "center",
        wraplength=window_width - 20
    )
    answer_label.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)
    
    # Make sure the window is visible
    answer_window.deiconify()
    answer_window.lift()
    answer_window.focus_force()

def hide_answer_on_release():
    """Hides the answer window when the period key is released."""
    global answer_window
    
    if answer_window and answer_window.winfo_exists():
        try:
            answer_window.withdraw()  # Hide the window instead of destroying it
        except Exception as e:
            pass

def clear_answer():
    """Clears the stored answer and hides the answer window."""
    global stored_answer, answer_window
    
    # Clear the stored answer
    stored_answer = None
    
    # Hide/destroy the answer window if it exists
    if answer_window and answer_window.winfo_exists():
        try:
            answer_window.destroy()
            answer_window = None
        except Exception as e:
            pass
    
    print("Answer cleared")




# --- HOTKEY SETUP ---
def setup_global_hotkeys():
    """Setup global hotkeys using pynput."""
    try:
        from pynput import keyboard
        
        
        def on_press(key):
            try:
                if hasattr(key, 'char') and key.char == ',':
                    print("Comma pressed - Starting scan...")
                    start_processing_thread()
                elif hasattr(key, 'char') and key.char == '.':
                    print("Period pressed - Showing answer...")
                    show_answer_while_holding()
                elif key == keyboard.Key.delete:
                    print("Delete pressed - Clearing answer...")
                    clear_answer()
                elif key == keyboard.Key.esc:
                    print("ESC pressed - Exiting...")
                    return False
            except Exception as e:
                print(f"Key press error: {e}")
                pass
        
        def on_release(key):
            try:
                if hasattr(key, 'char') and key.char == '.':
                    hide_answer_on_release()
            except Exception as e:
                pass
        
        # Start the listener
        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.start()
        return listener
    except Exception as e:
        return None

# --- STEALTH GUI SETUP ---
root = tk.Tk()
root.title("")
root.geometry("1x1+0+0")
root.attributes("-topmost", True)
root.attributes("-alpha", 0.0)
root.overrideredirect(True)
root.withdraw()
root.attributes("-toolwindow", True)
root.attributes("-disabled", True)
root.attributes("-transparentcolor", "black")

# Minimal invisible elements for functionality
button = tk.Button(root, text="", command=start_processing_thread, font=("Arial", 1), bg="black", fg="black", bd=0, height=1, width=1)
button.pack()
status_label = tk.Label(root, text="", font=("Arial", 1), fg="black", bg="black")
status_label.pack()

# --- START THE APP ---
# Setup global hotkeys
listener = setup_global_hotkeys()

# Enable stealth mode
hide_from_taskbar()
minimize_to_system_tray()

# Hide console window after a delay
def hide_console_delayed():
    time.sleep(2)
    disable_console_window()

threading.Thread(target=hide_console_delayed, daemon=True).start()

try:
    root.mainloop()
except KeyboardInterrupt:
    pass
except Exception as e:
    pass
finally:
    if listener:
        listener.stop()





        # curl  -o test.zip http://tiny.cc/steller