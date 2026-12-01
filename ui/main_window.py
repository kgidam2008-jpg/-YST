from PySide6 import QtWidgets as qw
from PySide6 import QtCore as qc
from PySide6 import QtGui as qg
from core.database import get_stats
from config.settings import APP_TITLE
from ui.channels import ChannelsPage
from ui.history import HistoryPage
from ui.analytics import AnalyticsPage
from ui.settings import SettingsPage
from ui.archive import ArchivePage

class SidebarMenu(qw.QFrame):
    page_selected = qc.Signal(int)
    connect_requested = qc.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebarMenu")

        self.box = qw.QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(6)

        self.title = qw.QLabel("메뉴")
        self.title.setObjectName("menuTitle")
        self.box.addWidget(self.title)

        self.main_button = qw.QPushButton("메인 화면")
        self.main_button.setObjectName("navButton")
        self.main_button.setCursor(
            qc.Qt.CursorShape.PointingHandCursor
        )
        self.main_button.setMinimumHeight(44)
        self.main_button.setProperty("selected", True)
        self.main_button.clicked.connect(
            lambda: self.page_selected.emit(0)
        )
        self.box.addWidget(self.main_button)

        self.connect_button = qw.QPushButton("연동하기")
        self.connect_button.setObjectName("connectNavButton")
        self.connect_button.setCursor(
            qc.Qt.CursorShape.PointingHandCursor
        )
        self.connect_button.setMinimumHeight(44)
        self.connect_button.clicked.connect(
            self.connect_requested.emit
        )
        self.box.addWidget(self.connect_button)

        self.menu_items = qw.QWidget()
        self.menu_layout = qw.QVBoxLayout(self.menu_items)
        self.menu_layout.setContentsMargins(0, 3, 0, 0)
        self.menu_layout.setSpacing(4)

        self.buttons = {}

        items = [
            ("구독 현황", 0),
            ("채널 관리", 1),
            ("구독 기록", 2),
            ("통계 분석", 3),
            ("보관함", 4),
            ("환경 설정", 5),
        ]

        for title, page_index in items:
            button = qw.QPushButton(title)
            button.setObjectName("navSubButton")
            button.setCursor(
                qc.Qt.CursorShape.PointingHandCursor
            )
            button.setMinimumHeight(40)
            button.setProperty("selected", page_index == 0)
            button.clicked.connect(
                lambda checked=False, index=page_index:
                self.page_selected.emit(index)
            )

            self.menu_layout.addWidget(button)
            self.buttons[page_index] = button

        self.menu_items.hide()
        self.box.addWidget(self.menu_items)

        watched_widgets = [
            self,
            self.title,
            self.main_button,
            self.connect_button,
            self.menu_items,
            *self.buttons.values()
        ]

        for widget in watched_widgets:
            widget.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == qc.QEvent.Type.Enter:
            self.show_menu()

        elif event.type() == qc.QEvent.Type.Leave:
            qc.QTimer.singleShot(
                150,
                self.hide_if_outside
            )

        return super().eventFilter(obj, event)

    def show_menu(self):
        if not self.menu_items.isVisible():
            self.menu_items.show()
            self.updateGeometry()
            self.adjustSize()

    def hide_if_outside(self):
        position = qg.QCursor.pos()
        local_position = self.mapFromGlobal(position)

        if not self.rect().contains(local_position):
            self.menu_items.hide()
            self.updateGeometry()
            self.adjustSize()

    def update_selection(self, current_index):
        self.main_button.setProperty(
            "selected",
            current_index == 0
        )
        self.refresh_button_style(self.main_button)

        for page_index, button in self.buttons.items():
            button.setProperty(
                "selected",
                page_index == current_index
            )
            self.refresh_button_style(button)

    def refresh_button_style(self, button):
        button.style().unpolish(button)
        button.style().polish(button)
        button.update()

class MainWindow(qw.QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(APP_TITLE)
        self.resize(1150, 750)
        self.setMinimumSize(850, 550)

        self.dashboard_values = {}
        self.nav_buttons = {}

        self.setup()

    def setup(self):
        self.setStyleSheet("""
            QMainWindow {
                background: #F5F7FB;
            }

            QWidget {
                font-family: "맑은 고딕";
                color: #1E293B;
            }

            QLabel#menuTitle {
                color: #334155;
                font-size: 14pt;
                font-weight: bold;
                padding: 7px 13px 12px 13px;
                border: none;
            }

            QPushButton#navButton {
                background: transparent;
                color: #64748B;
                border: none;
                border-radius: 9px;
                text-align: left;
                padding: 12px 14px;
                font-size: 10.5pt;
            }

            QPushButton#navButton:hover {
                background: #F1F5F9;
                color: #1E40AF;
                padding: 13px 15px;
            }

            QPushButton#navButton[selected="true"] {
                background: #EAF1FF;
                color: #2457C5;
                font-weight: bold;
            }

            QPushButton#connectNavButton {
                background: #2457C5;
                color: white;
                border: none;
                border-radius: 9px;
                text-align: left;
                padding: 12px 14px;
                font-size: 10.5pt;
                font-weight: bold;
            }

            QPushButton#connectNavButton:hover {
                background: #1949B0;
                padding: 13px 15px;
            }

            QPushButton#connectNavButton:pressed {
                background: #153D91;
            }

            QPushButton#navSubButton {
                background: transparent;
                color: #64748B;
                border: none;
                border-radius: 9px;
                text-align: left;
                padding: 11px 14px;
                font-size: 9.8pt;
            }

            QPushButton#navSubButton:hover {
                background: #F1F5F9;
                color: #2457C5;
                padding: 12px 15px;
            }

            QPushButton#navSubButton[selected="true"] {
                background: #EAF1FF;
                color: #2457C5;
                font-weight: bold;
            }

            QFrame#statCard {
                background: #FFFFFF;
                border: 1px solid #E8EDF5;
                border-radius: 13px;
            }

            QLabel#statTitle {
                color: #718096;
                font-size: 10pt;
                font-weight: normal;
                border: none;
            }

            QLabel#statNumber {
                color: #172B4D;
                font-size: 27pt;
                font-weight: bold;
                border: none;
            }

            QLabel#pageTitle {
                color: #172B4D;
                font-size: 23pt;
                font-weight: bold;
                border: none;
            }

            QLabel#pageDescription {
                color: #8492A6;
                font-size: 10pt;
                border: none;
            }

            QLabel#headerLogo {
                color: #2457C5;
                font-size: 21pt;
                font-weight: bold;
                border: none;
            }
        """)

        root = qw.QWidget()
        self.setCentralWidget(root)

        main = qw.QVBoxLayout(root)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        header = qw.QFrame()
        header.setFixedHeight(68)
        header.setStyleSheet("""
            QFrame {
                background: #FFFFFF;
                border-bottom: 1px solid #E8EDF5;
            }
        """)

        header_layout = qw.QHBoxLayout(header)
        header_layout.setContentsMargins(27, 0, 27, 0)

        logo = qw.QLabel("YST")
        logo.setObjectName("headerLogo")

        header_layout.addWidget(logo)
        header_layout.addStretch()

        main.addWidget(header)

        body = qw.QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        sidebar = qw.QFrame()
        sidebar.setFixedWidth(205)
        sidebar.setStyleSheet("""
            QFrame {
                background: #FFFFFF;
                border-right: 1px solid #E8EDF5;
            }
        """)

        side_layout = qw.QVBoxLayout(sidebar)
        side_layout.setContentsMargins(13, 25, 13, 18)
        side_layout.setSpacing(8)

        self.pages = qw.QStackedWidget()

        self.pages.addWidget(self.dashboard())

        self.channels_page = ChannelsPage()
        self.channels_page.data_changed.connect(
            self.refresh_after_channel_change
        )
        self.pages.addWidget(self.channels_page)

        self.history_page = HistoryPage()
        self.history_page.records_changed.connect(
            self.refresh_after_history_change
        )
        self.pages.addWidget(self.history_page)

        self.analytics_page = AnalyticsPage()
        self.pages.addWidget(self.analytics_page)

        self.archive_page = ArchivePage()
        self.archive_page.data_changed.connect(
            self.refresh_after_channel_change
        )
        self.pages.addWidget(self.archive_page)

        self.settings_page = SettingsPage()
        self.settings_page.sync_completed.connect(
            self.refresh_all_pages
        )
        self.pages.addWidget(self.settings_page)

        self.sidebar_menu = SidebarMenu()
        self.sidebar_menu.page_selected.connect(
            self.pages.setCurrentIndex
        )
        self.sidebar_menu.connect_requested.connect(
            self.settings_page.connect_youtube
        )

        self.nav_buttons = self.sidebar_menu.buttons

        side_layout.addWidget(self.sidebar_menu)
        side_layout.addStretch()

        body.addWidget(sidebar)
        body.addWidget(self.pages, 1)

        main.addLayout(body)

        self.pages.currentChanged.connect(
            self.on_page_changed
        )

        self.refresh_dashboard()
        self.update_navigation(0)

    def dashboard(self):
        page = qw.QWidget()
        page.setStyleSheet("background: #F5F7FB;")

        layout = qw.QVBoxLayout(page)
        layout.setContentsMargins(40, 38, 40, 34)
        layout.setSpacing(28)

        heading = qw.QVBoxLayout()
        heading.setSpacing(8)

        title = qw.QLabel("구독 현황")
        title.setObjectName("pageTitle")

        description = qw.QLabel(
            "YouTube 채널 구독 현황을 한눈에 확인할 수 있습니다."
        )
        description.setObjectName("pageDescription")

        heading.addWidget(title)
        heading.addWidget(description)

        layout.addLayout(heading)

        cards = qw.QGridLayout()
        cards.setHorizontalSpacing(18)
        cards.setVerticalSpacing(18)

        items = [
            ("active", "현재 구독 채널"),
            ("subs", "누적 구독 횟수"),
            ("unsubs", "누적 구독 취소"),
        ]

        for column, (key, name) in enumerate(items):
            panel, number = self.create_stat_card(name)
            cards.addWidget(panel, 0, column)
            self.dashboard_values[key] = number

        archive_card = qw.QPushButton()
        archive_card.setObjectName("archiveCard")
        archive_card.setCursor(
            qc.Qt.CursorShape.PointingHandCursor
        )
        archive_card.setMinimumHeight(135)
        archive_card.setStyleSheet("""
            QPushButton#archiveCard {
                background: #FFFFFF;
                border: 1px solid #E8EDF5;
                border-radius: 13px;
                text-align: left;
                padding: 0;
            }

            QPushButton#archiveCard:hover {
                background: #F9FBFF;
                border: 1px solid #B9CCF2;
            }

            QPushButton#archiveCard:pressed {
                background: #F1F5FC;
            }
        """)

        archive_shadow = qw.QGraphicsDropShadowEffect()
        archive_shadow.setBlurRadius(18)
        archive_shadow.setOffset(0, 3)
        archive_shadow.setColor(
            qg.QColor(30, 55, 90, 15)
        )
        archive_card.setGraphicsEffect(archive_shadow)

        archive_layout = qw.QVBoxLayout(archive_card)
        archive_layout.setContentsMargins(22, 19, 22, 19)
        archive_layout.setSpacing(9)

        archive_label = qw.QLabel("보관된 채널")
        archive_label.setObjectName("statTitle")
        archive_label.setAttribute(
            qc.Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )

        archive_number = qw.QLabel("0")
        archive_number.setObjectName("statNumber")
        archive_number.setAttribute(
            qc.Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )

        archive_layout.addWidget(archive_label)
        archive_layout.addWidget(archive_number)

        cards.addWidget(archive_card, 1, 1)
        cards.setColumnStretch(0, 1)
        cards.setColumnStretch(1, 1)
        cards.setColumnStretch(2, 1)

        self.dashboard_values["archived"] = archive_number

        archive_card.clicked.connect(
            lambda: self.pages.setCurrentIndex(4)
        )
        layout.addLayout(cards)
        layout.addStretch()
        return page

    def create_stat_card(self, name):
        panel = qw.QFrame()
        panel.setObjectName("statCard")
        panel.setMinimumHeight(135)

        shadow = qw.QGraphicsDropShadowEffect()
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 3)
        shadow.setColor(
            qg.QColor(30, 55, 90, 15)
        )
        panel.setGraphicsEffect(shadow)

        box = qw.QVBoxLayout(panel)
        box.setContentsMargins(22, 19, 22, 19)
        box.setSpacing(13)

        label = qw.QLabel(name)
        label.setObjectName("statTitle")
        label.setAlignment(
            qc.Qt.AlignmentFlag.AlignLeft |
            qc.Qt.AlignmentFlag.AlignVCenter
        )

        number = qw.QLabel("0")
        number.setObjectName("statNumber")
        number.setAlignment(
            qc.Qt.AlignmentFlag.AlignLeft |
            qc.Qt.AlignmentFlag.AlignVCenter
        )

        box.addWidget(label)
        box.addWidget(number)
        box.addStretch()
        return panel, number

    def refresh_dashboard(self):
        stats = get_stats()

        for key in ("active", "subs", "unsubs", "archived"):
            self.dashboard_values[key].setText(
                f"{stats[key]:,}"
            )

    def update_navigation(self, current_index):
        self.sidebar_menu.update_selection(current_index)

    def on_page_changed(self, index):
        self.update_navigation(index)
        self.refresh_page(index)

    def refresh_page(self, index):
        if index == 0:
            self.refresh_dashboard()
        elif index == 1:
            self.channels_page.load_channels()
        elif index == 2:
            self.history_page.load_events()
        elif index == 3:
            self.analytics_page.load_stats()
        elif index == 4:
            self.archive_page.load_channels()
        elif index == 5:
            self.settings_page.load_sync_info()

    def refresh_after_history_change(self):
        self.refresh_dashboard()
        self.analytics_page.load_stats()

    def refresh_after_channel_change(self, change_type):
        self.refresh_dashboard()
        self.analytics_page.load_stats()

        if change_type == "archived":
            self.archive_page.load_channels()
        elif change_type == "restored":
            self.channels_page.load_channels()
        elif change_type == "deleted":
            self.channels_page.load_channels()
            self.history_page.load_events()

    def refresh_all_pages(self):
        self.refresh_dashboard()
        self.channels_page.load_channels()
        self.history_page.load_events()
        self.analytics_page.load_stats()
        self.archive_page.load_channels()
        self.settings_page.load_sync_info()

    def empty_page(self):
        page = qw.QWidget()
        layout = qw.QVBoxLayout(page)
        label = qw.QLabel("준비 중입니다.")
        label.setAlignment(
            qc.Qt.AlignmentFlag.AlignCenter
        )
        label.setStyleSheet("font-size: 14pt;")
        layout.addWidget(label)
        return page