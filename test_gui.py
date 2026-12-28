import sys
import traceback
sys.path.insert(0, 'SOURCE')
import tkinter as tk
from gui import MainWindow

root = tk.Tk()
root.withdraw()
root.update_idletasks()

try:
    app = MainWindow()
    print('MainWindow created OK', flush=True)
    app.destroy()
except Exception as e:
    print(f'ERROR: {type(e).__name__}: {e}', flush=True)
    traceback.print_exc()

root.destroy()
print('DONE', flush=True)
