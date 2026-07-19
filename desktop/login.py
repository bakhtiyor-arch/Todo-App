import customtkinter as ctk
from tkinter import messagebox
import asyncio
from desktop.admin_panel import AdminPanel
from desktop.worker_panel import WorkerPanel
from database.db import get_worker_by_id
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from config import config






def run_async(coro):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


class LoginPage:
    def __init__(self, root):
        self.root = root
        self.root.title("Todo App — Kirish")
        self.build_ui()

    def build_ui(self):
        main_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        main_frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            main_frame,
            text="📋",
            font=ctk.CTkFont(size=52)
        ).pack(pady=(0, 5))

        ctk.CTkLabel(
            main_frame,
            text="Todo App",
            font=ctk.CTkFont(size=28, weight="bold")
        ).pack(pady=(0, 5))

        ctk.CTkLabel(
            main_frame,
            text="Telegram ID ingiz bilan kiring",
            font=ctk.CTkFont(size=13),
            text_color="gray"
        ).pack(pady=(0, 25))


        ctk.CTkLabel(
            main_frame,
            text="Telegram ID:",
            font=ctk.CTkFont(size=12),
            anchor="w",
        ).pack(fill="x")

        self.id_entry = ctk.CTkEntry(
            main_frame,
            font=ctk.CTkFont(size=14),
            width=320,
            height=42,
            placeholder_text="Masalan: 123456789"
        )
        self.id_entry.pack(pady=(5, 15))
        self.id_entry.bind("<Return>", lambda e: self.login())

        ctk.CTkButton(
            main_frame,
            text="Kirish →",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=320,
            height=42,
            command=self.login
        ).pack(pady=(0, 10))


        self.error_label = ctk.CTkLabel(
            main_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#e74c3c"
        )
        self.error_label.pack()
    def login(self):
        telegram_id = self.id_entry.get().strip()

        if not telegram_id.isdigit():
            self.error_label.configure(text="❌ Telegram ID faqat raqamdan iborat!")
            return

        user_id = int(telegram_id)
        is_adm = run_async(self.check_admin(user_id))

        if is_adm:
            self.open_admin_panel(user_id)
            return

        worker = run_async(get_worker_by_id(user_id))
        if worker:
            self.open_worker_panel(user_id, worker[1])
        else:
            self.error_label.configure(
                text="❌ Siz ro'yxatda yo'qsiz!\nAvval Telegram botga /start bosing."
            )
    async def check_admin(self, user_id: int) -> bool:
        bot = Bot(
            token=config.bot_token.get_secret_value(),
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
        try:
            group_id = int(config.group_id.get_secret_value())
            admins = await bot.get_chat_administrators(group_id)
            return any(admin.user.id == user_id for admin in admins)
        except:
            return False
        finally:
            await bot.session.close()

    def open_admin_panel(self, user_id: int):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.root.geometry("1200x750")
        self.root.resizable(True, True)
        self.root.after(10, lambda:self.root.eval('tk::PlaceWindow . center'))
        AdminPanel(self.root, user_id)

    def open_worker_panel(self, user_id: int, full_name: str):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.root.geometry("900x650")
        self.root.resizable(True, True)
        self.root.after(10, lambda: self.root.eval('tk::PlaceWindow . center'))
        WorkerPanel(self.root, user_id, full_name)
























