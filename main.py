import sys
import tkinter as tk

if __name__ == "__main__":
    if "--classica" in sys.argv:  # interface anterior
        from interface_classica import App
    else:
        from interface import App
    root = tk.Tk()
    App(root)
    root.mainloop()
