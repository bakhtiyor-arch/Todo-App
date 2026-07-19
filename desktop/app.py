import customtkinter as ctk
from desktop.login import LoginPage


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

def run_app():
    root = ctk.CTk()
    root.title("Todo App")
    root.geometry("500x400")
    root.resizable(False, False)
    app = LoginPage(root)
    root.mainloop()


if __name__ == "__main__":
    run_app()


