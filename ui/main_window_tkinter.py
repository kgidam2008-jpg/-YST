
import tkinter as tk
import tkinter.font as tf
from tkinter import ttk

from config.settings import (
    APP_TITLE,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    MIN_WIDTH,
    MIN_HEIGHT,
    COLORS
)

from core.database import get_stats


class MainWindow:
    def __init__(self, root):
        self.root = root
        self.current_page = None
        self.page_frame = None
        self.anim_id = None
        self.menu_buttons = {}

        self.pages = [
            "구독 현황",
            "채널 관리",
            "구독 기록",
            "통계 분석",
            "환경 설정"
        ]

        self.setup()
        self.show_page("구독 현황")

    def get_font(self):
        families = tf.families(self.root)

        candidates = [
            "Malgun Gothic",
            "맑은 고딕",
            "Noto Sans CJK KR",
            "Noto Sans KR",
            "NanumGothic",
            "DejaVu Sans"
        ]

        for name in candidates:
            if name in families:
                return name

        return "TkDefaultFont"

    def setup(self):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()

        scale = min(sw / 1440, sh / 900)
        scale = max(0.9, min(scale, 1.15))

        self.base_size = round(10 * scale)
        self.font_family = self.get_font()

        self.root.title(APP_TITLE)
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.minsize(MIN_WIDTH, MIN_HEIGHT)
        self.root.configure(bg="#F4F5F7")

        self.root.option_add(
            "*Font",
            (self.font_family, self.base_size)
        )

        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.style.configure(
            "YST.TButton",
            font=(self.font_family, self.base_size),
            padding=(20, 9),
            background="#E9EAED",
            foreground="#222222",
            borderwidth=0
        )

        self.style.map(
            "YST.TButton",
            background=[
                ("active", "#DDE0E5"),
                ("pressed", "#D3D6DC")
            ]
        )

        self.header = tk.Frame(
            self.root,
            bg="#171717",
            height=62
        )
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        tk.Label(
            self.header,
            text="YST",
            bg="#171717",
            fg="#FFFFFF",
            font=(self.font_family, round(18 * scale), "bold")
        ).pack(expand=True)

        self.body = tk.Frame(
            self.root,
            bg="#F4F5F7"
        )
        self.body.pack(fill="both", expand=True)

        sidebar_width = max(155, min(210, int(sw * 0.13)))

        self.sidebar = tk.Frame(
            self.body,
            bg="#ECEEF1",
            width=sidebar_width
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(
            self.sidebar,
            text="메뉴",
            bg="#ECEEF1",
            fg="#777777",
            font=(self.font_family, self.base_size, "bold"),
            anchor="w"
        ).pack(fill="x", padx=20, pady=(28, 16))

        for page in self.pages:
            item = tk.Frame(
                self.sidebar,
                bg="#ECEEF1"
            )
            item.pack(fill="x", padx=8, pady=2)

            indicator = tk.Frame(
                item,
                bg="#ECEEF1",
                width=3
            )
            indicator.pack(side="left", fill="y")

            btn = tk.Button(
                item,
                text=page,
                command=lambda p=page: self.show_page(p),
                bg="#ECEEF1",
                fg="#333333",
                activebackground="#FFFFFF",
                activeforeground="#222222",
                font=(self.font_family, self.base_size),
                relief="flat",
                bd=0,
                highlightthickness=0,
                anchor="w",
                padx=16,
                pady=12,
                cursor="hand2"
            )
            btn.pack(side="left", fill="x", expand=True)

            btn.bind(
                "<Enter>",
                lambda e, p=page: self.hover_menu(p, True)
            )
            btn.bind(
                "<Leave>",
                lambda e, p=page: self.hover_menu(p, False)
            )

            self.menu_buttons[page] = (btn, indicator)

        self.content = tk.Frame(
            self.body,
            bg="#F4F5F7"
        )
        self.content.pack(
            side="left",
            fill="both",
            expand=True
        )

    def hover_menu(self, page, active):
        if page == self.current_page:
            return

        btn, indicator = self.menu_buttons[page]

        color = "#E1E4E9" if active else "#ECEEF1"

        btn.configure(bg=color)
        indicator.configure(bg=color)

    def update_menu(self, page):
        for name, (btn, indicator) in self.menu_buttons.items():
            if name == page:
                btn.configure(
                    bg="#FFFFFF",
                    fg="#171717",
                    font=(self.font_family, self.base_size, "bold")
                )
                indicator.configure(bg="#222222")
            else:
                btn.configure(
                    bg="#ECEEF1",
                    fg="#444444",
                    font=(self.font_family, self.base_size)
                )
                indicator.configure(bg="#ECEEF1")

    def clear_page(self):
        if self.anim_id:
            self.root.after_cancel(self.anim_id)
            self.anim_id = None

        if self.page_frame:
            self.page_frame.destroy()

        self.page_frame = None

    def show_page(self, page):
        if page == self.current_page and self.page_frame:
            return

        self.current_page = page
        self.clear_page()
        self.update_menu(page)

        frame = tk.Frame(
            self.content,
            bg="#F4F5F7"
        )

        self.page_frame = frame

        if page == "구독 현황":
            self.show_dashboard(frame)
        else:
            self.show_empty_page(frame, page)

        self.animate_page(frame)

    def animate_page(self, frame, step=0):
        if not frame.winfo_exists():
            return

        steps = 10
        progress = min(step / steps, 1)
        easing = 1 - (1 - progress) ** 3

        offset = round(18 * (1 - easing))

        frame.place(
            x=offset,
            y=0,
            relwidth=1,
            relheight=1
        )

        if step < steps:
            self.anim_id = self.root.after(
                16,
                lambda: self.animate_page(frame, step + 1)
            )
        else:
            self.anim_id = None

    def show_dashboard(self, parent):
        stats = get_stats()

        values = [
            ("현재 구독", stats["active"]),
            ("누적 구독", stats["subs"]),
            ("구독 취소", stats["unsubs"]),
            ("순증감", stats["subs"] - stats["unsubs"])
        ]

        area = tk.Frame(
            parent,
            bg="#F4F5F7"
        )
        area.place(
            relx=0.5,
            rely=0.46,
            anchor="center",
            relwidth=0.82
        )

        tk.Label(
            area,
            text="구독 현황",
            bg="#F4F5F7",
            fg="#171717",
            font=(
                self.font_family,
                round(self.base_size * 2.1),
                "bold"
            )
        ).pack(pady=(0, 26))

        cards = tk.Frame(
            area,
            bg="#F4F5F7"
        )
        cards.pack(fill="x")

        cards.grid_columnconfigure(0, weight=1, uniform="card")
        cards.grid_columnconfigure(1, weight=1, uniform="card")

        for i, (name, value) in enumerate(values):
            card = tk.Frame(
                cards,
                bg="#FFFFFF",
                height=128,
                highlightbackground="#E5E7EB",
                highlightthickness=1
            )

            card.grid(
                row=i // 2,
                column=i % 2,
                padx=7,
                pady=7,
                sticky="nsew"
            )

            card.grid_propagate(False)

            tk.Label(
                card,
                text=name,
                bg="#FFFFFF",
                fg="#777777",
                font=(self.font_family, self.base_size)
            ).pack(pady=(22, 7))

            tk.Label(
                card,
                text=f"{value:,}",
                bg="#FFFFFF",
                fg="#171717",
                font=(
                    self.font_family,
                    round(self.base_size * 2.2),
                    "bold"
                )
            ).pack()

        ttk.Button(
            area,
            text="새로고침",
            style="YST.TButton",
            command=lambda: self.show_page("구독 현황")
        ).pack(pady=22)

    def show_empty_page(self, parent, page):
        area = tk.Frame(
            parent,
            bg="#F4F5F7"
        )
        area.place(
            relx=0.5,
            rely=0.46,
            anchor="center"
        )

        tk.Label(
            area,
            text=page,
            bg="#F4F5F7",
            fg="#171717",
            font=(
                self.font_family,
                round(self.base_size * 2.1),
                "bold"
            )
        ).pack(pady=12)

        tk.Label(
            area,
            text="해당 기능은 아직 준비 중입니다.",
            bg="#F4F5F7",
            fg="#777777",
            font=(self.font_family, self.base_size)
        ).pack()


def create_window(root):
    return MainWindow(root)
