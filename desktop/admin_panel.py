import customtkinter as ctk
from tkinter import messagebox
import asyncio
from datetime import datetime
from database.db import get_all_workers, get_all_tasks, update_task_status, add_task
from tkcalendar import DateEntry




def run_async(coro):
    loop =asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


class AdminPanel:
    def __init__(self, root, user_id: int):
        self.root = root
        self.user_id = user_id
        self.selected_task = None
        self.tasks_map = {}
        self.workers_map = {}
        self.root.title("Todo App — Admin Panel")
        self.build_ui()
        self.load_workers()
        self.load_tasks()

    def build_ui(self):
        top_bar = ctk.CTkFrame(self.root, height=55, corner_radius=0)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)

        ctk.CTkLabel(
            top_bar,
            text="📋  Todo App — Admin Panel",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(side="left", padx=20, pady=10)

        ctk.CTkButton(
            top_bar, text="🚪 Chiqish",
            width=100, height=32,
            fg_color="#e74c3c", hover_color="#c0392b",
            command=self.logout
        ).pack(side="right", padx=15, pady=10)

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

        right = ctk.CTkFrame(main, width=330)
        right.pack(side="right", fill="y", padx=(15, 0))
        right.pack_propagate(False)

        self.build_right_panel(right)

    def build_right_panel(self, parent):
        ctk.CTkLabel(
            parent,
            text="➕ Yangi topshiriq",
            font=ctk.CTkFont(size=15, weight="bold")
        ).pack(pady=(15, 10), padx=15, anchor="w")

        ctk.CTkButton(parent, text="Topshiriq nomi:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        self.title_entry = ctk.CTkEntry(parent, height=36, width=300, placeholder_text="Topshiriq nomini kiriting")
        self.title_entry.pack(padx=15, pady=(3, 8), fill="x")

        ctk.CTkLabel(
            parent, text="Izoh:",
            font=ctk.CTkFont(size=15)
        ).pack(anchor="w", padx=15)
        self.desc_text = ctk.CTkTextbox(parent, height=70, width=300)
        self.desc_text.pack(padx=15, pady=(3, 8), fill="x")


        ctk.CTkLabel(parent, text="Bajaruvchi:", font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        self.worker_var = ctk.StringVar()
        self.worker_combo = ctk.CTkComboBox(
            parent, variable=self.worker_var,
            width=300, height=36, state="readonly",
        )
        self.worker_combo.pack(padx=15, pady=(3, 8), fill="x")

        # ctk.CTkLabel(parent, text="Deadline (DD.MM.YYYY):",
        #              font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        # self.deadline_entry = ctk.CTkEntry(parent, height=36, width=300,
        #                                    placeholder_text="25.12.2025")
        # self.deadline_entry.pack(padx=15, pady=(3, 8), fill="x")
        ctk.CTkLabel(parent, text="Deadline:",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15)
        self.deadline_entry = DateEntry(
            parent,
            width=28,
            background="#1f538d",
            foreground="white",
            borderwidth=2,
            font=("Arial", 11),
            date_pattern="dd.mm.yyyy",
            locale="uz_UZ"
        )
        self.deadline_entry.pack(padx=15, pady=(3, 8), fill="x", ipady=6)

        ctk.CTkButton(
            parent, text="✅ Qo'shish",
            height=40, width=300,
            fg_color="#27ae60", hover_color="#1e8449",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.add_task
        ).pack(padx=15, pady=(5, 15), fill="x")

        ctk.CTkFrame(parent, height=1, fg_color="gray").pack(fill="x", padx=15)

        ctk.CTkLabel(
            parent, text="📌 Tanlangan topshiriq",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(12,5), padx=15, anchor="w")

        self.detail_label = ctk.CTkLabel(
            parent,
            text="Topshiriqni tanlang...",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            wraplength=290,
            justify="center",
        )
        self.detail_label.pack(padx=15, anchor="w")

        self.approve_btn = ctk.CTkButton(
            parent, text="✅ Bajarildi",
            height=38, fg_color="#27ae60", hover_color="#1e8449",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.approve_task
        )

        self.reject_btn = ctk.CTkButton(
            parent, text="🔁 Qayta ishlash",
            height=38, fg_color="#e67e22", hover_color="#d35400",
            command=self.reject_task
        )

    def switch_tab(self, tab: str):
        self.current_tab.set(tab)
        self.render_tasks()

    def load_workers(self):
        workers = run_async(get_all_workers())
        self.workers_map = {}
        names = []
        for user_id, full_name, username in workers:
            display = f"{full_name} (@{username})" if username else full_name
            names.append(display)
            self.workers_map[display] = (user_id, full_name, username)
        self.worker_combo.configure(values=names)

    def load_tasks(self):
        all_tasks = run_async(get_all_tasks())

        self.tasks_by_status = {"active": [], "review": [], "done": []}
        for task in all_tasks:
            status = task[6]
            if status in self.tasks_by_status:
                self.tasks_by_status[status].append(task)

        self.render_tasks()

    def render_tasks(self):
        for widget in self.tasks_container.winfo_children():
            widget.destroy()

        self.tasks_map = {}
        self.selected_task = None
        self.detail_label.configure(text="Topshiriqni tanlang...")
        self.approve_btn.pack_forget()
        self.reject_btn.pack_forget()

        tab = self.current_tab.get()
        tasks = self.tasks_by_status.get(tab, [])

        if not tasks:
            ctk.CTkLabel(
                self.tasks_container,
                text="📭 Topshiriqlar yo'q",
                font=ctk.CTkFont(size=13),
                text_color="gray",
            ).pack(pady=30)
            return

        for task in tasks:
            self.create_task_card(task)

    def create_task_card(self, task):
        task_id, title, desc, assigned_to, assigned_user_id, deadline, status, created_by, *_ = task

        status_color = {"active": "#3498db", "review": "#e67e22", "done": "#27ae60"}.get(status, "gray")
        status_icon = {"active": "🔄", "review": "👀", "done": "✅"}.get(status, "")

        card = ctk.CTkFrame(self.tasks_container, corner_radius=8)
        card.pack(fill="x", pady=4, padx=2)

        ctk.CTkFrame(card, width=4, fg_color=status_color, corner_radius=2).pack(fill="both", side="left", padx=(0, 10))
        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True, pady=8)

        ctk.CTkLabel(
            info,
            text=f"{status_icon} #{task_id} — {title}",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w"
        ).pack(fill="x")

        ctk.CTkLabel(
            info,
            text=f"👤 {assigned_to}  |  ⏰ {deadline}",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w"
        ).pack(fill="x")

        ctk.CTkButton(
            card, text="Tanlash",
            width=32, height=32,
            fg_color="transparent",
            hover_color="#eeeeee",
            text_color="gray",
            command=lambda t=task: self.select_task(t)
        ).pack(side="right", padx=8)

        self.tasks_map[task_id] = task

    def select_task(self, task):
        print(f"TANLANDI: {task[0]}, {task[1]}")
        self.selected_task = task
        task_id, title, desc, assigned_to, assigned_user_id, deadline, status, created_by, *_ = task

        self.detail_label.configure(
            text=f"#{task_id} — {title}\n"
                 f"👤 {assigned_to}\n"
                 f"⏰ {deadline}\n"
                 f"📝 {desc}"
        )

        self.approve_btn.pack_forget()
        self.reject_btn.pack_forget()

        if status == "review":
            self.approve_btn.pack(padx=15, pady=(10, 5), fill="x")
            self.reject_btn.pack(padx=15, pady=(0, 8), fill="x")

    # def add_task(self):
    #     title = self.title_entry.get().strip()
    #     desc = self.desc_text.get("1.0", "end").strip()
    #     worker_display = self.worker_var.get()
    #     deadline_str = self.deadline_entry.get().strip()
    #     deadline_str = self.deadline_entry.get_date().strftime("%d.%m.%Y")
    #
    #     if not all([title, desc, worker_display, deadline_str]):
    #         messagebox.showerror("xato", "Barcha maydonlarni to'ldiring!")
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
    #     worker_id, full_name, username = self.workers_map[worker_display]
    #
    #
    #     task_id = run_async(add_task(
    #         title=title,
    #         description=desc,
    #         assigned_to=full_name,
    #         assigned_user_id=worker_id,
    #         deadline=deadline_str,
    #         created_by="Admin (Desktop)"
    #     ))
    #
    #     self.title_entry.delete(0, "end")
    #     self.desc_text.delete("1.0", "end")
    #     self.deadline_entry.delete(0, "end")
    #     self.worker_combo.set("")
    #
    #     self.load_tasks()
    #     messagebox.showinfo("✅ Muvaffaqiyat", f"Topshiriq #{task_id} qo'shildi!")

    def add_task(self):
        title = self.title_entry.get().strip()
        desc = self.desc_text.get("1.0", "end").strip()
        worker_display = self.worker_var.get()
        deadline_str = self.deadline_entry.get_date().strftime("%d.%m.%Y")

        if not all([title, desc, worker_display]):
            messagebox.showerror("Xato", "Barcha maydonlarni to'ldiring!")
            return

        deadline = self.deadline_entry.get_date()
        if deadline < datetime.now().date():
            messagebox.showerror("Xato", "Deadline o'tgan sana bo'lishi mumkin emas!")
            return

        worker_id, full_name, username = self.workers_map[worker_display]

        task_id = run_async(add_task(
            title=title,
            description=desc,
            assigned_to=full_name,
            assigned_user_id=worker_id,
            deadline=deadline_str,
            created_by="Admin (Desktop)"
        ))

        self.title_entry.delete(0, "end")
        self.desc_text.delete("1.0", "end")
        self.worker_combo.set("")

        self.load_tasks()
        messagebox.showinfo("✅ Muvaffaqiyat", f"Topshiriq #{task_id} qo'shildi!")

    def approve_task(self):
        if not self.selected_task:
            messagebox.showwarning("Ogohlantirish", "Topshiriqni tanlang!")
            return

        task_id = self.selected_task[0]
        title = self.selected_task[1]

        if messagebox.askyesno("Tasdiqlash", f"#{task_id} — {title}\n\nBajarildi deb belgilansinmi?"):
            run_async(update_task_status(task_id, "done"))
            self.load_tasks()
            messagebox.showinfo("✅", "Tasdiqlandi!")

    def reject_task(self):
        if not self.selected_task:
            messagebox.showwarning("Ogohlantirish", "Topshiriqni tanlang!")
            return
        RejectDialog(self.root, self.selected_task[0], self.load_tasks)

    def logout(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        self.root.after(10, lambda: self.root.eval('tk::PlaceWindow . center'))
        from desktop.login import LoginPage
        LoginPage(self.root)


class RejectDialog:
    def __init__(self, parent, task_id: int, on_done):
        self.task_id = task_id
        self.on_done = on_done

        self.win = ctk.CTkToplevel(parent)
        self.win.title("🔁 Qayta ishlash")
        self.win.geometry("420x300")
        self.win.resizable(False, False)
        self.win.grab_set()
        self.build_ui()

    def build_ui(self):
        ctk.CTkLabel(
            self.win,
            text=f"Topshiriq #{self.task_id} — qayta ishlash",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(20, 15), padx=20)

        ctk.CTkLabel(self.win, text="Yangi deadline:",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=20)

        # ctk.CTkLabel(self.win, text="Yangi deadline (DD.MM.YYYY):",
        #              font=ctk.CTkFont(size=12)).pack(anchor="w", padx=20)
        # self.deadline_entry = ctk.CTkEntry(self.win, height=36,
        #                                    placeholder_text="25.12.2025")
        # self.deadline_entry.pack(fill="x", padx=20, pady=(3, 12))

        self.deadline_entry = DateEntry(
            self.win,
            width=26,
            background="#1f538d",
            foreground="white",
            borderwidth=2,
            font=("Arial", 11),
            date_pattern="dd.mm.yyyy"
        )
        self.deadline_entry.pack(fill="x", padx=20, pady=(3, 12), ipady=6)

        ctk.CTkLabel(self.win, text="Izoh (nima o'zgartirish kerak):",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=20)
        self.comment_text = ctk.CTkTextbox(self.win, height=70)
        self.comment_text.pack(fill="x", padx=20, pady=(3, 15))

        ctk.CTkButton(
            self.win, text="✅ Yuborish",
            height=40,
            fg_color="#e67e22", hover_color="#d35400",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.submit
        ).pack(fill="x", padx=20)

    # def submit(self):
    #     deadline_str = self.deadline_entry.get().strip()
    #     comment = self.comment_text.get("1.0", "end").strip()
    #
    #     if not deadline_str or not comment:
    #         messagebox.showerror("Xato", "Barcha maydonlarni to'ldiring!", parent=self.win)
    #         return
    #
    #     try:
    #         deadline = datetime.strptime(deadline_str, "%d.%m.%Y")
    #         if deadline.date() < datetime.now().date():
    #             messagebox.showerror("Xato", "O'tgan sana!", parent=self.win)
    #             return
    #     except ValueError:
    #         messagebox.showerror("Xato", "Format noto'g'ri!\nMasalan: 25.12.2025", parent=self.win)
    #         return
    #
    #     from database.db import update_task_deadline
    #     run_async(update_task_deadline(self.task_id, deadline_str, comment))
    #     self.win.destroy()
    #     self.on_done()
    #     messagebox.showinfo("✅", "Topshiriq qaytarildi!")
    def submit(self):
        deadline = self.deadline_entry.get_date()
        deadline_str = deadline.strftime("%d.%m.%Y")
        comment = self.comment_text.get("1.0", "end").strip()

        if not comment:
            messagebox.showerror("Xato", "Izoh kiriting!", parent=self.win)
            return

        if deadline < datetime.now().date():
            messagebox.showerror("Xato", "O'tgan sana!", parent=self.win)
            return

        from database.db import update_task_deadline
        run_async(update_task_deadline(self.task_id, deadline_str, comment))
        self.win.destroy()
        self.on_done()
        messagebox.showinfo("✅", "Topshiriq qaytarildi!")
















