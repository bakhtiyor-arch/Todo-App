import customtkinter as ctk
from tkinter import messagebox
import asyncio
from datetime import datetime
from tkcalendar import DateEntry


def run_async(coro):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


class WorkerPanel:
    def __init__(self, root, user_id: int, full_name: str):
        self.root = root
        self.user_id = user_id
        self.full_name = full_name
        self.selected_task = None
        self.tasks_map = {}
        self.root.title(f"Todo App — {full_name}")
        self.build_ui()
        self.load_tasks()

    def build_ui(self):

        top_bar = ctk.CTkFrame(self.root, height=55, corner_radius=0)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)

        ctk.CTkLabel(
            top_bar,
            text=f"📋  Salom, {self.full_name}!",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(side="left", padx=20, pady=10)

        ctk.CTkButton(
            top_bar, text="🚪 Chiqish",
            width=100, height=32,
            fg_color="#e74c3c", hover_color="#c0392b",
            command=self.logout
        ).pack(side="right", padx=15, pady=10)

        ctk.CTkButton(
            top_bar, text="🔄 Yangilash",
            width=110, height=32,
            command=self.load_tasks
        ).pack(side="right", padx=5, pady=10)


        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=15, pady=15)


        left = ctk.CTkFrame(main, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True)


        tab_frame = ctk.CTkFrame(left, fg_color="transparent")
        tab_frame.pack(fill="x", pady=(0, 10))

        self.current_tab = ctk.StringVar(value="active")

        for text, value in [("🔄 Jarayonda", "active"),
                             ("👀 Review", "review"),
                             ("✅ Bajarilgan", "done")]:
            ctk.CTkButton(
                tab_frame, text=text,
                width=140, height=34,
                command=lambda v=value: self.switch_tab(v)
            ).pack(side="left", padx=(0, 8))


        self.tasks_container = ctk.CTkScrollableFrame(left)
        self.tasks_container.pack(fill="both", expand=True)


        right = ctk.CTkFrame(main, width=310)
        right.pack(side="right", fill="y", padx=(15, 0))
        right.pack_propagate(False)

        self.build_right_panel(right)

    def build_right_panel(self, parent):

        ctk.CTkLabel(
            parent,
            text="➕ Yangi topshiriq",
            font=ctk.CTkFont(size=15, weight="bold")
        ).pack(pady=(15, 10), padx=15, anchor="w")

        ctk.CTkLabel(parent, text="Topshiriq nomi:",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        self.title_entry = ctk.CTkEntry(
            parent, height=36, width=280,
            placeholder_text="Topshiriq nomini kiriting"
        )
        self.title_entry.pack(padx=15, pady=(3, 8), fill="x")

        ctk.CTkLabel(parent, text="Izoh:",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        self.desc_text = ctk.CTkTextbox(parent, height=70, width=280)
        self.desc_text.pack(padx=15, pady=(3, 8), fill="x")

        # ctk.CTkLabel(parent, text="Deadline (DD.MM.YYYY):",
        #              font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        # self.deadline_entry = ctk.CTkEntry(
        #     parent, height=36, width=280,
        #     placeholder_text="25.12.2025"
        # )
        # self.deadline_entry.pack(padx=15, pady=(3, 8), fill="x")
        ctk.CTkLabel(parent, text="Deadline:",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        self.deadline_entry = DateEntry(
            parent,
            width=26,
            background="#1f538d",
            foreground="white",
            borderwidth=2,
            font=("Arial", 11),
            date_pattern="dd.mm.yyyy"
        )
        self.deadline_entry.pack(padx=15, pady=(3, 8), fill="x", ipady=6)

        ctk.CTkButton(
            parent, text="✅ Qo'shish",
            height=40, width=280,
            fg_color="#27ae60", hover_color="#1e8449",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.add_task
        ).pack(padx=15, pady=(5, 15), fill="x")

        ctk.CTkFrame(parent, height=1, fg_color="gray").pack(fill="x", padx=15)

        ctk.CTkLabel(
            parent, text="📌 Tanlangan topshiriq",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(12, 5), padx=15, anchor="w")

        self.detail_label = ctk.CTkLabel(
            parent,
            text="Topshiriqni tanlang...",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            wraplength=270,
            justify="left"
        )
        self.detail_label.pack(padx=15, anchor="w")

        self.review_btn = ctk.CTkButton(
            parent, text="📤 Review ga yuborish",
            height=38,
            fg_color="#3498db", hover_color="#2980b9",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.send_review
        )

    def switch_tab(self, tab: str):
        self.current_tab.set(tab)
        self.render_tasks()

    def load_tasks(self):
        from database.db import get_all_tasks_by_user
        all_tasks = run_async(get_all_tasks_by_user(self.user_id))

        self.tasks_by_status = {"active": [], "review": [], "done": []}
        for task in all_tasks:
            status = task[3]
            if status in self.tasks_by_status:
                self.tasks_by_status[status].append(task)

        self.render_tasks()

    def render_tasks(self):
        for widget in self.tasks_container.winfo_children():
            widget.destroy()

        self.selected_task = None
        self.detail_label.configure(text="Topshiriqni tanlang...")
        self.review_btn.pack_forget()

        tab = self.current_tab.get()
        tasks = self.tasks_by_status.get(tab, [])

        if not tasks:
            ctk.CTkLabel(
                self.tasks_container,
                text="📭 Topshiriqlar yo'q",
                font=ctk.CTkFont(size=13),
                text_color="gray"
            ).pack(pady=30)
            return

        for task in tasks:
            self.create_task_card(task)

    def create_task_card(self, task):
        task_id, title, deadline, status = task

        status_color = {
            "active": "#3498db",
            "review": "#e67e22",
            "done": "#27ae60"
        }.get(status, "gray")

        status_icon = {
            "active": "🔄",
            "review": "👀",
            "done": "✅"
        }.get(status, "")

        card = ctk.CTkFrame(self.tasks_container, corner_radius=8)
        card.pack(fill="x", pady=4, padx=2)

        ctk.CTkFrame(
            card, width=4,
            fg_color=status_color,
            corner_radius=2
        ).pack(side="left", fill="y", padx=(0, 10))

        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True, pady=10)

        ctk.CTkLabel(
            info,
            text=f"{status_icon} #{task_id} — {title}",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w"
        ).pack(fill="x")

        ctk.CTkLabel(
            info,
            text=f"⏰ Deadline: {deadline}",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w"
        ).pack(fill="x")

        if status != "done":
            ctk.CTkButton(
                card, text="Tanlash",
                width=32, height=32,
                fg_color="transparent",
                hover_color="#eeeeee",
                text_color="gray",
                command=lambda t=task: self.select_task(t)
            ).pack(side="right", padx=8)

    def select_task(self, task):
        task_id, title, deadline, status = task
        self.selected_task = task


        from database.db import get_task_by_id
        full_task = run_async(get_task_by_id(task_id))
        if not full_task:
            return

        desc = full_task[2]
        created_by = full_task[7]

        self.detail_label.configure(
            text=(
                f"#{task_id} — {title}\n"
                f"📝 {desc}\n"
                f"⏰ Deadline: {deadline}\n"
                f"👨‍💼 Bergan: {created_by}"
            )
        )

        self.review_btn.pack_forget()
        if status == "active":
            self.review_btn.pack(padx=15, pady=(12, 5), fill="x")

    # def add_task(self):
    #     title = self.title_entry.get().strip()
    #     desc = self.desc_text.get("1.0", "end").strip()
    #     deadline_str = self.deadline_entry.get().strip()
    #
    #     if not all([title, desc, deadline_str]):
    #         messagebox.showerror("Xato", "Barcha maydonlarni to'ldiring!")
    #         return
    #
    #     try:
    #         deadline = datetime.strptime(deadline_str, "%d.%m.%Y")
    #         if deadline.date() < datetime.now().date():
    #             messagebox.showerror("Xato", "Deadline o'tgan sana bo'lishi mumkin emas!")
    #             return
    #     except ValueError:
    #         messagebox.showerror("Xato", "Deadline formati noto'g'ri!\nMasalan: 25.12.2025")
    #         return
    #
    #     from database.db import add_task
    #     task_id = run_async(add_task(
    #         title=title,
    #         description=desc,
    #         assigned_to=self.full_name,
    #         assigned_user_id=self.user_id,
    #         deadline=deadline_str,
    #         created_by=self.full_name
    #     ))
    #
    #     self.title_entry.delete(0, "end")
    #     self.desc_text.delete("1.0", "end")
    #     self.deadline_entry.delete(0, "end")
    #
    #     self.load_tasks()
    #     messagebox.showinfo("✅ Muvaffaqiyat", f"Topshiriq #{task_id} qo'shildi!")
    def add_task(self):
        title = self.title_entry.get().strip()
        desc = self.desc_text.get("1.0", "end").strip()
        deadline_str = self.deadline_entry.get_date().strftime("%d.%m.%Y")

        if not all([title, desc]):
            messagebox.showerror("Xato", "Barcha maydonlarni to'ldiring!")
            return

        deadline = self.deadline_entry.get_date()
        if deadline < datetime.now().date():
            messagebox.showerror("Xato", "Deadline o'tgan sana bo'lishi mumkin emas!")
            return

        from database.db import add_task
        task_id = run_async(add_task(
            title=title,
            description=desc,
            assigned_to=self.full_name,
            assigned_user_id=self.user_id,
            deadline=deadline_str,
            created_by=self.full_name
        ))

        self.title_entry.delete(0, "end")
        self.desc_text.delete("1.0", "end")

        self.load_tasks()
        messagebox.showinfo("✅ Muvaffaqiyat", f"Topshiriq #{task_id} qo'shildi!")

    def send_review(self):
        if not self.selected_task:
            messagebox.showwarning("Ogohlantirish", "Topshiriqni tanlang!")
            return

        task_id = self.selected_task[0]
        title = self.selected_task[1]

        if messagebox.askyesno(
            "Tasdiqlash",
            f"#{task_id} — {title}\n\nReview ga yuborilsinmi?"
        ):
            from database.db import update_task_status
            run_async(update_task_status(task_id, "review"))
            self.load_tasks()
            messagebox.showinfo("✅", "Review ga yuborildi!")

    def logout(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        self.root.after(10, lambda: self.root.eval('tk::PlaceWindow . center'))
        from desktop.login import LoginPage
        LoginPage(self.root)

    #