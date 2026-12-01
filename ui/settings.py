import os
import sqlite3 as sql
import datetime as dt
from pathlib import Path as pt
from PySide6 import QtWidgets as qw
from PySide6 import QtCore as qc
from config.settings import (
    APP_NAME,
    APP_VERSION,
    DB_PATH,
    DATA_DIR
)
from services.youtube_api import API_KEY
from services.youtube_auth import TOKEN_FILE, get_youtube
from services.sync import (
    preview_subscriptions,
    apply_subscriptions
)
from core.database import get_conn

BACKUP_DIR = DATA_DIR / "backups"

class SyncWorker(qc.QThread):
    previewed = qc.Signal(dict)
    applied = qc.Signal(dict)
    failed = qc.Signal(str)

    def __init__(self, mode, channels=None, expected_state=None):
        super().__init__()
        self.mode = mode
        self.channels = channels
        self.expected_state = expected_state

    def run(self):
        try:
            if self.mode == "preview":
                result = preview_subscriptions()
                self.previewed.emit(result)
            elif self.mode == "apply":
                result = apply_subscriptions(
                    self.channels,
                    self.expected_state
                )
                self.applied.emit(result)
        except Exception as e:
            self.failed.emit(str(e))

class ConnectWorker(qc.QThread):
    connected = qc.Signal(str)
    failed = qc.Signal(str)

    def run(self):
        try:
            youtube = get_youtube()
            response = youtube.channels().list(
                part="snippet",
                mine=True
            ).execute()

            items = response.get("items", [])

            if not items:
                raise ValueError(
                    "Google 계정에서 YouTube 채널을 확인할 수 없습니다."
                )

            account_name = (
                items[0]
                .get("snippet", {})
                .get("title", "YouTube 계정")
            )

            self.connected.emit(account_name)

        except Exception as e:
            self.failed.emit(str(e))

class SettingsPage(qw.QWidget):
    sync_completed = qc.Signal()

    def __init__(self):
        super().__init__()
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

        self.sync_worker = None
        self.connect_worker = None
        self.preview_result = None
        self.preview_dialog = None
        self.worker_mode = None

        self.setup()
        self.load_settings()
        self.load_backups()
        self.load_sync_info()

    def setup(self):
        root = qw.QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        scroll = qw.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(qw.QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            qc.Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setVerticalScrollBarPolicy(
            qc.Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        scroll.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: #F1F3F6;
                width: 10px;
                margin: 4px 2px 4px 2px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #C4CBD5;
                min-height: 35px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background: #9CA8B8;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)

        content = qw.QWidget()
        content.setObjectName("settingsContent")
        content.setStyleSheet("""
            QWidget#settingsContent {
                background: transparent;
            }
        """)

        main = qw.QVBoxLayout(content)
        main.setContentsMargins(35, 30, 35, 35)
        main.setSpacing(24)

        title = qw.QLabel("환경 설정")
        title.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 22pt; font-weight: bold; color: #172B4D;"
        )
        main.addWidget(title)

        info_panel = qw.QFrame()
        info_panel.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
            }
        """)

        info_layout = qw.QVBoxLayout(info_panel)
        info_layout.setContentsMargins(24, 22, 24, 22)
        info_layout.setSpacing(16)

        info_title = qw.QLabel("프로그램 정보")
        info_title.setStyleSheet(
            "font-size: 15pt; font-weight: bold; color: #243B5A;"
        )
        info_layout.addWidget(info_title)

        info = qw.QFormLayout()
        info.setSpacing(16)
        info.setHorizontalSpacing(24)

        self.app_name = qw.QLabel()
        self.version = qw.QLabel()
        self.api_status = qw.QLabel()
        self.storage = qw.QLabel()

        self.db_path = qw.QLineEdit()
        self.db_path.setReadOnly(True)
        self.db_path.setMinimumHeight(34)

        info.addRow("앱 이름", self.app_name)
        info.addRow("앱 버전", self.version)
        info.addRow("YouTube API", self.api_status)
        info.addRow("저장 방식", self.storage)
        info.addRow("데이터베이스 위치", self.db_path)

        info_layout.addLayout(info)
        main.addWidget(info_panel)

        sync_panel = qw.QFrame()
        sync_panel.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
            }
        """)

        sync_layout = qw.QVBoxLayout(sync_panel)
        sync_layout.setContentsMargins(24, 22, 24, 22)
        sync_layout.setSpacing(14)

        sync_title = qw.QLabel("YouTube 동기화")
        sync_title.setStyleSheet(
            "font-size: 15pt; font-weight: bold; color: #243B5A;"
        )
        sync_layout.addWidget(sync_title)

        sync_description = qw.QLabel(
            "Google 계정의 YouTube 구독 목록을 가져와 "
            "YST 데이터와 비교합니다. 변경 사항은 확인 후 적용됩니다."
        )
        sync_description.setWordWrap(True)
        sync_description.setStyleSheet("color: #64748B;")
        sync_layout.addWidget(sync_description)

        self.account_status = qw.QLabel(
            "YouTube 계정 연결 상태: 확인되지 않음"
        )
        self.account_status.setAlignment(
            qc.Qt.AlignmentFlag.AlignCenter
        )
        self.account_status.setWordWrap(True)
        self.account_status.setStyleSheet("""
            QLabel {
                background: #F5F7FB;
                color: #64748B;
                border-radius: 7px;
                padding: 10px;
            }
        """)
        sync_layout.addWidget(self.account_status)

        self.sync_button = qw.QPushButton("동기화 미리보기")
        self.sync_button.setMinimumHeight(42)
        self.sync_button.clicked.connect(self.start_preview)
        sync_layout.addWidget(self.sync_button)

        self.sync_time = qw.QLabel("마지막 동기화: 기록 없음")
        self.sync_time.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        sync_layout.addWidget(self.sync_time)

        self.sync_status = qw.QLabel("")
        self.sync_status.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        self.sync_status.setWordWrap(True)
        sync_layout.addWidget(self.sync_status)

        main.addWidget(sync_panel)

        backup_title = qw.QLabel("데이터 관리")
        backup_title.setStyleSheet(
            "font-size: 17pt; font-weight: bold; color: #172B4D;"
        )
        main.addWidget(backup_title)

        backup_panel = qw.QFrame()
        backup_panel.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
            }
        """)

        backup_layout = qw.QVBoxLayout(backup_panel)
        backup_layout.setContentsMargins(24, 22, 24, 22)
        backup_layout.setSpacing(14)

        description = qw.QLabel(
            "데이터베이스를 백업하거나 기존 백업 파일을 관리합니다."
        )
        description.setWordWrap(True)
        description.setStyleSheet("color: #64748B;")
        backup_layout.addWidget(description)

        top_buttons = qw.QHBoxLayout()
        top_buttons.setSpacing(10)

        self.backup_button = qw.QPushButton("새 백업 만들기")
        self.restore_button = qw.QPushButton("백업 파일 불러오기")
        self.refresh_button = qw.QPushButton("목록 새로고침")

        for button in (
            self.backup_button,
            self.restore_button,
            self.refresh_button
        ):
            button.setMinimumHeight(40)

        self.backup_button.clicked.connect(self.backup_db)
        self.restore_button.clicked.connect(self.restore_db)
        self.refresh_button.clicked.connect(self.load_backups)

        top_buttons.addWidget(self.backup_button)
        top_buttons.addWidget(self.restore_button)
        top_buttons.addWidget(self.refresh_button)

        backup_layout.addLayout(top_buttons)

        self.backup_table = qw.QTableWidget(0, 3)
        self.backup_table.setHorizontalHeaderLabels([
            "백업 파일",
            "생성 날짜",
            "파일 크기"
        ])

        header = self.backup_table.horizontalHeader()
        header.setDefaultAlignment(
            qc.Qt.AlignmentFlag.AlignCenter
        )
        header.setSectionResizeMode(
            0, qw.QHeaderView.ResizeMode.Stretch
        )
        header.setSectionResizeMode(
            1, qw.QHeaderView.ResizeMode.ResizeToContents
        )
        header.setSectionResizeMode(
            2, qw.QHeaderView.ResizeMode.ResizeToContents
        )

        self.backup_table.verticalHeader().setVisible(False)
        self.backup_table.setSelectionBehavior(
            qw.QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.backup_table.setSelectionMode(
            qw.QAbstractItemView.SelectionMode.SingleSelection
        )
        self.backup_table.setEditTriggers(
            qw.QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.backup_table.setMinimumHeight(180)

        backup_layout.addWidget(self.backup_table)

        bottom_buttons = qw.QHBoxLayout()
        bottom_buttons.setSpacing(10)

        self.restore_selected_button = qw.QPushButton(
            "선택한 백업으로 복원"
        )
        self.delete_button = qw.QPushButton(
            "선택한 백업 삭제"
        )

        self.restore_selected_button.setMinimumHeight(40)
        self.delete_button.setMinimumHeight(40)

        self.restore_selected_button.setEnabled(False)
        self.delete_button.setEnabled(False)

        self.restore_selected_button.clicked.connect(
            self.restore_selected
        )
        self.delete_button.clicked.connect(
            self.delete_selected
        )

        bottom_buttons.addWidget(self.restore_selected_button)
        bottom_buttons.addWidget(self.delete_button)

        backup_layout.addLayout(bottom_buttons)

        self.backup_table.itemSelectionChanged.connect(
            self.update_backup_buttons
        )

        self.backup_count = qw.QLabel("")
        self.backup_count.setAlignment(
            qc.Qt.AlignmentFlag.AlignCenter
        )
        backup_layout.addWidget(self.backup_count)

        main.addWidget(backup_panel)

        management_title = qw.QLabel("관리 영역")
        management_title.setStyleSheet(
            "font-size: 15pt; font-weight: bold; color: #243B5A;"
        )
        main.addWidget(management_title)

        management_panel = qw.QFrame()
        management_panel.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
            }
        """)

        management_layout = qw.QVBoxLayout(management_panel)
        management_layout.setContentsMargins(24, 22, 24, 22)
        management_layout.setSpacing(16)

        management_buttons = qw.QHBoxLayout()
        management_buttons.setSpacing(14)

        self.disconnect_button = qw.QPushButton(
            "개인 YouTube 계정 연결 해제"
        )
        self.disconnect_button.setMinimumHeight(46)
        self.disconnect_button.setStyleSheet("""
            QPushButton {
                background: #EAF2FF;
                color: #2457A7;
                border: 1px solid #D3E2FA;
                border-radius: 7px;
                padding: 9px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #DCEAFF;
            }
            QPushButton:pressed {
                background: #C9DDFB;
            }
        """)
        self.disconnect_button.clicked.connect(
            self.disconnect_youtube
        )

        self.reset_button = qw.QPushButton("데이터 초기화")
        self.reset_button.setMinimumHeight(46)
        self.reset_button.setStyleSheet("""
            QPushButton {
                background: #D9534F;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 9px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #C74440;
            }
            QPushButton:pressed {
                background: #AD3532;
            }
        """)
        self.reset_button.clicked.connect(
            self.choose_reset_mode
        )

        management_buttons.addWidget(self.disconnect_button)
        management_buttons.addWidget(self.reset_button)

        management_layout.addLayout(management_buttons)

        self.connect_button = qw.QPushButton("연동 추가")
        self.connect_button.setMinimumHeight(42)
        self.connect_button.setFixedWidth(180)
        self.connect_button.setCursor(
            qc.Qt.CursorShape.PointingHandCursor
        )
        self.connect_button.setStyleSheet("""
            QPushButton {
                background: #2457C5;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 9px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #1949B0;
            }
            QPushButton:pressed {
                background: #153D91;
            }
            QPushButton:disabled {
                background: #AAB8D0;
            }
        """)
        self.connect_button.clicked.connect(
            self.connect_youtube
        )

        management_layout.addWidget(
            self.connect_button,
            alignment=qc.Qt.AlignmentFlag.AlignHCenter
        )

        main.addWidget(management_panel)

        refresh = qw.QPushButton("설정 정보 새로고침")
        refresh.setMinimumHeight(40)
        refresh.clicked.connect(self.load_settings)
        main.addWidget(refresh)

        self.status = qw.QLabel("")
        self.status.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        self.status.setWordWrap(True)
        main.addWidget(self.status)

        main.addStretch(1)

        scroll.setWidget(content)
        root.addWidget(scroll)

    def connect_youtube(self):
        if self.connect_worker and self.connect_worker.isRunning():
            return

        if self.sync_worker and self.sync_worker.isRunning():
            qw.QMessageBox.warning(
                self,
                "연동 불가",
                "YouTube 동기화가 진행 중입니다.\n"
                "동기화가 끝난 후 다시 시도해 주세요."
            )
            return

        self.connect_button.setEnabled(False)
        self.connect_button.setText("연동 중...")
        self.sync_status.setText(
            "Google 계정 인증 및 YouTube 연결을 확인하고 있습니다."
        )
        self.account_status.setText(
            "YouTube 계정 연결 상태: 확인 중..."
        )

        self.connect_worker = ConnectWorker()
        self.connect_worker.connected.connect(
            self.connection_success
        )
        self.connect_worker.failed.connect(
            self.connection_failed
        )
        self.connect_worker.finished.connect(
            self.connection_finished
        )
        self.connect_worker.start()

    def connection_success(self, account_name):
        self.account_status.setText(
            f"YouTube 계정 연결됨: {account_name}"
        )
        self.account_status.setStyleSheet("""
            QLabel {
                background: #EAF7EF;
                color: #237A45;
                border-radius: 7px;
                padding: 10px;
                font-weight: bold;
            }
        """)

        self.sync_status.setText(
            "Google 계정과 YouTube 연결이 확인되었습니다."
        )

        qw.QMessageBox.information(
            self,
            "연동 완료",
            f"YouTube 계정 연결이 완료되었습니다.\n\n"
            f"연결된 채널: {account_name}\n\n"
            "이제 동기화 미리보기를 사용할 수 있습니다."
        )

    def connection_failed(self, message):
        self.account_status.setText(
            "YouTube 계정 연결 상태: 연결되지 않음"
        )
        self.account_status.setStyleSheet("""
            QLabel {
                background: #FFF1F0;
                color: #B42318;
                border-radius: 7px;
                padding: 10px;
            }
        """)

        self.sync_status.setText(
            f"YouTube 연결 실패: {message}"
        )

        qw.QMessageBox.critical(
            self,
            "YouTube 연동 실패",
            "Google 계정 연결을 완료하지 못했습니다.\n\n"
            f"{message}"
        )

    def connection_finished(self):
        self.connect_button.setEnabled(True)
        self.connect_button.setText("연동 추가")
        self.connect_worker = None

    def load_settings(self):
        self.app_name.setText(APP_NAME)
        self.version.setText(APP_VERSION)
        self.api_status.setText(
            "연결 키 등록됨" if API_KEY else "API 키 미등록"
        )
        self.storage.setText("로컬 SQLite 데이터베이스")
        self.db_path.setText(str(DB_PATH))
        self.status.setText("설정 정보를 불러왔습니다.")

    def load_sync_info(self):
        with get_conn() as conn:
            row = conn.execute("""
                SELECT sync_date, channel_count
                FROM sync_history
                ORDER BY id DESC
                LIMIT 1
            """).fetchone()

        if not row:
            self.sync_time.setText("마지막 동기화: 기록 없음")
            return

        timestamp = dt.datetime.fromisoformat(row["sync_date"])

        if timestamp.tzinfo is not None:
            timestamp = timestamp.astimezone()

        self.sync_time.setText(
            f"마지막 동기화: {timestamp:%Y-%m-%d %H:%M:%S} "
            f"({row['channel_count']:,}개)"
        )

    def start_preview(self):
        if self.connect_worker and self.connect_worker.isRunning():
            qw.QMessageBox.warning(
                self,
                "동기화 불가",
                "YouTube 계정 연동이 진행 중입니다."
            )
            return

        if self.sync_worker and self.sync_worker.isRunning():
            return

        self.preview_result = None
        self.sync_button.setEnabled(False)
        self.sync_button.setText("비교 중...")
        self.sync_status.setText(
            "Google 계정의 구독 목록을 가져오고 있습니다."
        )

        self.run_worker("preview")

    def start_apply(self):
        if not self.preview_result:
            return

        if self.sync_worker and self.sync_worker.isRunning():
            return

        answer = qw.QMessageBox.question(
            self.preview_dialog,
            "동기화 적용",
            "미리보기에서 확인한 변경 사항을 적용할까요?",
            qw.QMessageBox.StandardButton.Yes
            | qw.QMessageBox.StandardButton.No,
            qw.QMessageBox.StandardButton.No
        )

        if answer != qw.QMessageBox.StandardButton.Yes:
            return

        channels = self.preview_result["snapshot"]
        expected_state = self.preview_result["expected_state"]

        self.preview_apply_button.setEnabled(False)
        self.preview_cancel_button.setEnabled(False)
        self.preview_status.setText("변경 사항을 적용하고 있습니다.")

        self.sync_button.setEnabled(False)
        self.sync_button.setText("적용 중...")

        self.run_worker("apply", channels, expected_state)

    def run_worker(self, mode, channels=None, expected_state=None):
        self.worker_mode = mode

        self.sync_worker = SyncWorker(
            mode,
            channels,
            expected_state
        )

        self.sync_worker.previewed.connect(self.preview_success)
        self.sync_worker.applied.connect(self.apply_success)
        self.sync_worker.failed.connect(self.sync_failed)
        self.sync_worker.finished.connect(self.sync_finished)
        self.sync_worker.start()

    def preview_success(self, result):
        self.preview_result = result
        self.show_preview(result)

        self.sync_status.setText(
            "비교 완료. 변경 사항을 확인해 주세요."
        )

    def show_preview(self, result):
        dialog = qw.QDialog(self)
        dialog.setWindowTitle("동기화 미리보기")
        dialog.resize(650, 480)

        self.preview_dialog = dialog

        main = qw.QVBoxLayout(dialog)
        main.setContentsMargins(22, 20, 22, 20)
        main.setSpacing(12)

        title = qw.QLabel("동기화 변경 사항")
        title.setStyleSheet(
            "font-size: 18pt; font-weight: bold;"
        )
        title.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        main.addWidget(title)

        counts = result["counts"]

        summary = qw.QLabel(
            f"YouTube 구독 {result['total']:,}개  |  "
            f"YST 등록 {result['local_total']:,}개\n"
            f"신규 {counts['added']:,}개  |  "
            f"구독 재개 {counts['subscribed']:,}개  |  "
            f"구독 취소 {counts['unsubscribed']:,}개\n"
            f"이름 변경 {counts['renamed']:,}개  |  "
            f"변경 없음 {counts['unchanged']:,}개"
        )
        summary.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        summary.setWordWrap(True)
        summary.setStyleSheet(
            "background: #F5F6F8; padding: 12px;"
        )
        main.addWidget(summary)

        self.preview_table = qw.QTableWidget(0, 3)
        self.preview_table.setHorizontalHeaderLabels([
            "변경 유형",
            "채널명",
            "상세 내용"
        ])

        header = self.preview_table.horizontalHeader()
        header.setSectionResizeMode(
            0, qw.QHeaderView.ResizeMode.ResizeToContents
        )
        header.setSectionResizeMode(
            1, qw.QHeaderView.ResizeMode.Stretch
        )
        header.setSectionResizeMode(
            2, qw.QHeaderView.ResizeMode.Stretch
        )

        self.preview_table.verticalHeader().setVisible(False)
        self.preview_table.setEditTriggers(
            qw.QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.preview_table.setSelectionBehavior(
            qw.QAbstractItemView.SelectionBehavior.SelectRows
        )

        changes = []

        for channel in result["added"]:
            changes.append((
                "신규 등록",
                channel["title"],
                "YST에 새로 추가"
            ))

        for channel in result["subscribed"]:
            changes.append((
                "구독 재개",
                channel["title"],
                "미구독 상태에서 구독 중으로 변경"
            ))

        for channel in result["unsubscribed"]:
            note = (
                "보관함에 보관된 채널"
                if channel["is_archived"]
                else "구독 취소 상태로 변경"
            )

            changes.append((
                "구독 취소",
                channel["title"],
                note
            ))

        for channel in result["renamed"]:
            changes.append((
                "이름 변경",
                channel["new_title"],
                f"이전 이름: {channel['old_title']}"
            ))

        self.preview_table.setRowCount(len(changes))

        for row, values in enumerate(changes):
            for col, value in enumerate(values):
                item = qw.QTableWidgetItem(str(value))
                item.setTextAlignment(
                    qc.Qt.AlignmentFlag.AlignCenter
                )
                self.preview_table.setItem(row, col, item)

        main.addWidget(self.preview_table)

        self.preview_status = qw.QLabel(
            "변경 사항을 확인한 후 적용해 주세요."
        )
        self.preview_status.setAlignment(
            qc.Qt.AlignmentFlag.AlignCenter
        )
        self.preview_status.setWordWrap(True)
        main.addWidget(self.preview_status)

        buttons = qw.QHBoxLayout()

        self.preview_apply_button = qw.QPushButton("변경 사항 적용")
        self.preview_cancel_button = qw.QPushButton("취소")

        self.preview_apply_button.setMinimumHeight(38)
        self.preview_cancel_button.setMinimumHeight(38)

        self.preview_apply_button.clicked.connect(
            self.start_apply
        )
        self.preview_cancel_button.clicked.connect(
            self.cancel_preview
        )

        buttons.addWidget(self.preview_apply_button)
        buttons.addWidget(self.preview_cancel_button)

        main.addLayout(buttons)

        dialog.finished.connect(self.preview_closed)
        dialog.show()

    def cancel_preview(self):
        self.preview_result = None

        if self.preview_dialog:
            self.preview_dialog.close()

        self.sync_status.setText(
            "미리보기를 취소했습니다. 데이터는 변경되지 않았습니다."
        )

    def preview_closed(self):
        if self.worker_mode != "apply":
            self.preview_result = None
            self.preview_dialog = None

    def apply_success(self, result):
        self.load_sync_info()

        self.sync_status.setText(
            f"동기화 완료 | "
            f"전체 {result['total']:,}개 | "
            f"신규 등록 {result['added']:,}개 | "
            f"신규 구독 {result['subscribed']:,}개 | "
            f"구독 취소 {result['unsubscribed']:,}개"
        )

        self.preview_result = None

        if self.preview_dialog:
            self.preview_dialog.close()
            self.preview_dialog = None

        self.sync_completed.emit()

        qw.QMessageBox.information(
            self,
            "동기화 완료",
            "YouTube 구독 목록을 YST에 적용했습니다."
        )

    def sync_failed(self, message):
        self.sync_status.setText(
            f"작업 실패: {message}"
        )

        if self.preview_dialog:
            self.preview_status.setText(
                f"적용 실패: {message}"
            )
            self.preview_apply_button.setEnabled(True)
            self.preview_cancel_button.setEnabled(True)

        qw.QMessageBox.critical(
            self,
            "동기화 오류",
            message
        )

    def sync_finished(self):
        self.sync_button.setEnabled(True)
        self.sync_button.setText("동기화 미리보기")
        self.sync_worker = None
        self.worker_mode = None

    def format_size(self, size):
        if size < 1024:
            return f"{size} B"

        if size < 1024 ** 2:
            return f"{size / 1024:.1f} KB"

        if size < 1024 ** 3:
            return f"{size / (1024 ** 2):.1f} MB"

        return f"{size / (1024 ** 3):.2f} GB"

    def load_backups(self):
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

        files = sorted(
            BACKUP_DIR.glob("*.db"),
            key=lambda path: path.stat().st_mtime,
            reverse=True
        )

        self.backup_table.setRowCount(len(files))

        for row, path in enumerate(files):
            info = path.stat()

            name = qw.QTableWidgetItem(path.name)
            date = qw.QTableWidgetItem(
                dt.datetime.fromtimestamp(
                    info.st_mtime
                ).strftime("%Y-%m-%d %H:%M:%S")
            )
            size = qw.QTableWidgetItem(
                self.format_size(info.st_size)
            )

            name.setData(
                qc.Qt.ItemDataRole.UserRole,
                str(path)
            )

            for item in (name, date, size):
                item.setTextAlignment(
                    qc.Qt.AlignmentFlag.AlignCenter
                )

            self.backup_table.setItem(row, 0, name)
            self.backup_table.setItem(row, 1, date)
            self.backup_table.setItem(row, 2, size)

        self.backup_count.setText(
            f"총 {len(files):,}개의 백업 파일"
        )

        self.update_backup_buttons()

    def selected_backup(self):
        row = self.backup_table.currentRow()

        if row < 0:
            return None

        item = self.backup_table.item(row, 0)

        if not item:
            return None

        return pt(
            item.data(qc.Qt.ItemDataRole.UserRole)
        )

    def update_backup_buttons(self):
        selected = self.selected_backup()
        enabled = selected is not None

        self.restore_selected_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)

    def backup_db(self):
        if not DB_PATH.exists():
            self.status.setText(
                "백업할 데이터베이스를 찾을 수 없습니다."
            )
            return

        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

        default_name = (
            f"YST_backup_{dt.datetime.now():%Y%m%d_%H%M%S}.db"
        )

        path, _ = qw.QFileDialog.getSaveFileName(
            self,
            "YST 데이터 백업",
            str(BACKUP_DIR / default_name),
            "SQLite 데이터베이스 (*.db)"
        )

        if not path:
            return

        if not path.lower().endswith(".db"):
            path += ".db"

        destination_path = pt(path)

        if destination_path.resolve() == DB_PATH.resolve():
            self.status.setText(
                "원본 데이터베이스와 다른 위치를 선택해 주세요."
            )
            return

        source = None
        destination = None

        try:
            source = sql.connect(str(DB_PATH))
            destination = sql.connect(str(destination_path))

            source.backup(destination)

            destination.close()
            destination = None

            source.close()
            source = None

            self.validate_backup(destination_path)
            self.load_backups()
            self.status.setText("데이터 백업이 완료되었습니다.")

            qw.QMessageBox.information(
                self,
                "백업 완료",
                f"백업 파일이 저장되었습니다.\n\n{destination_path}"
            )

        except Exception as e:
            self.status.setText(f"백업 실패: {e}")

            qw.QMessageBox.critical(
                self,
                "백업 실패",
                str(e)
            )

        finally:
            if destination:
                destination.close()

            if source:
                source.close()

    def validate_backup(self, path):
        path = pt(path)

        if not path.is_file():
            raise ValueError("백업 파일을 찾을 수 없습니다.")

        if path.stat().st_size == 0:
            raise ValueError("백업 파일이 비어 있습니다.")

        conn = None

        try:
            uri = path.resolve().as_uri() + "?mode=ro"
            conn = sql.connect(uri, uri=True)

            integrity = conn.execute(
                "PRAGMA integrity_check"
            ).fetchall()

            if not integrity or any(
                row[0] != "ok" for row in integrity
            ):
                raise ValueError(
                    "데이터베이스 무결성 검사에 실패했습니다."
                )

            tables = {
                row[0]
                for row in conn.execute("""
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    AND name NOT LIKE 'sqlite_%'
                """).fetchall()
            }

            required_tables = {
                "channels",
                "subscription_events",
                "sync_history",
                "app_settings"
            }

            missing_tables = required_tables - tables

            if missing_tables:
                raise ValueError(
                    "필수 테이블이 누락되었습니다: "
                    + ", ".join(sorted(missing_tables))
                )

            required_columns = {
                "channels": {
                    "channel_id",
                    "title",
                    "is_active"
                },
                "subscription_events": {
                    "id",
                    "channel_id",
                    "title",
                    "event_type",
                    "event_date"
                },
                "sync_history": {
                    "id",
                    "sync_date",
                    "channel_count"
                },
                "app_settings": {
                    "key",
                    "value"
                }
            }

            for table, required in required_columns.items():
                columns = {
                    row[1]
                    for row in conn.execute(
                        f"PRAGMA table_info({table})"
                    ).fetchall()
                }

                missing = required - columns

                if missing:
                    raise ValueError(
                        f"{table} 테이블의 필수 컬럼이 누락되었습니다: "
                        + ", ".join(sorted(missing))
                    )

            foreign_key_errors = conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            if foreign_key_errors:
                raise ValueError(
                    "외래 키 무결성 검사에 실패했습니다."
                )

            invalid_events = conn.execute("""
                SELECT COUNT(*)
                FROM subscription_events
                WHERE event_type NOT IN (
                    'SUBSCRIBE',
                    'UNSUBSCRIBE'
                )
            """).fetchone()[0]

            if invalid_events:
                raise ValueError(
                    "잘못된 구독 기록이 포함되어 있습니다."
                )

        except sql.DatabaseError as e:
            raise ValueError(
                f"올바른 SQLite 데이터베이스가 아닙니다: {e}"
            ) from e

        finally:
            if conn:
                conn.close()

    def create_automatic_backup(self, prefix):
        if not DB_PATH.is_file():
            raise ValueError(
                "현재 데이터베이스를 찾을 수 없어 백업할 수 없습니다."
            )

        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

        stamp = dt.datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        backup_path = BACKUP_DIR / f"{prefix}_{stamp}.db"

        source = None
        destination = None

        try:
            source = sql.connect(str(DB_PATH))
            destination = sql.connect(str(backup_path))

            source.backup(destination)

            destination.close()
            destination = None

            source.close()
            source = None

            self.validate_backup(backup_path)

            return backup_path

        except Exception:
            if destination:
                destination.close()

            if source:
                source.close()

            if backup_path.exists():
                try:
                    backup_path.unlink()
                except OSError:
                    pass

            raise

    def disconnect_youtube(self):
        if self.connect_worker and self.connect_worker.isRunning():
            qw.QMessageBox.warning(
                self,
                "연결 해제 불가",
                "YouTube 계정 연동이 진행 중입니다."
            )
            return

        answer = qw.QMessageBox.warning(
            self,
            "YouTube 계정 연결 해제",
            "개인 YouTube 계정의 인증 정보를 해제합니다.\n\n"
            "저장된 인증 토큰이 삭제되며, 이후 동기화하려면 "
            "Google 계정에 다시 로그인해야 합니다.\n\n"
            "기존 채널 목록과 구독 기록은 삭제되지 않습니다.\n\n"
            "정말 진행하시겠습니까?",
            qw.QMessageBox.StandardButton.Yes
            | qw.QMessageBox.StandardButton.No,
            qw.QMessageBox.StandardButton.No
        )

        if answer != qw.QMessageBox.StandardButton.Yes:
            return

        try:
            if TOKEN_FILE.exists():
                TOKEN_FILE.unlink()

            self.account_status.setText(
                "YouTube 계정 연결 상태: 연결되지 않음"
            )
            self.account_status.setStyleSheet("""
                QLabel {
                    background: #FFF1F0;
                    color: #B42318;
                    border-radius: 7px;
                    padding: 10px;
                }
            """)

            self.sync_status.setText(
                "YouTube 계정 인증이 해제되었습니다."
            )

            qw.QMessageBox.information(
                self,
                "연결 해제 완료",
                "YouTube 계정 인증 정보가 해제되었습니다.\n\n"
                "기존 채널 목록과 구독 기록은 유지됩니다."
            )

        except Exception as e:
            qw.QMessageBox.critical(
                self,
                "연결 해제 실패",
                str(e)
            )

    def choose_reset_mode(self):
        dialog = qw.QDialog(self)
        dialog.setWindowTitle("데이터 초기화")
        dialog.setMinimumWidth(470)

        layout = qw.QVBoxLayout(dialog)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        title = qw.QLabel("초기화 방식 선택")
        title.setStyleSheet(
            "font-size: 17pt; font-weight: bold;"
        )
        title.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        description = qw.QLabel(
            "원하는 초기화 방식을 선택해 주세요."
        )
        description.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(description)

        self.reset_mode_group = qw.QButtonGroup(dialog)

        self.reset_a = qw.QRadioButton(
            "A. 구독 기록 및 통계 초기화"
        )
        self.reset_a.setChecked(True)

        self.reset_b = qw.QRadioButton(
            "B. 전체 데이터 초기화"
        )

        self.reset_mode_group.addButton(self.reset_a, 1)
        self.reset_mode_group.addButton(self.reset_b, 2)

        layout.addWidget(self.reset_a)

        detail_a = qw.QLabel(
            "구독 및 취소 기록, 누적 횟수, 동기화 기록을 삭제합니다.\n"
            "채널 목록과 현재 구독 상태는 유지됩니다."
        )
        detail_a.setWordWrap(True)
        detail_a.setStyleSheet(
            "color: #64748B; padding-left: 24px;"
        )
        layout.addWidget(detail_a)

        layout.addWidget(self.reset_b)

        detail_b = qw.QLabel(
            "채널 목록까지 모두 삭제하는 전체 초기화입니다."
        )
        detail_b.setWordWrap(True)
        detail_b.setStyleSheet(
            "color: #64748B; padding-left: 24px;"
        )
        layout.addWidget(detail_b)

        buttons = qw.QHBoxLayout()

        next_button = qw.QPushButton("다음")
        cancel_button = qw.QPushButton("취소")

        next_button.setMinimumHeight(38)
        cancel_button.setMinimumHeight(38)

        next_button.clicked.connect(
            lambda: self.confirm_reset(
                self.reset_mode_group.checkedId(),
                dialog
            )
        )
        cancel_button.clicked.connect(dialog.reject)

        buttons.addWidget(next_button)
        buttons.addWidget(cancel_button)

        layout.addLayout(buttons)

        dialog.exec()

    def confirm_reset(self, mode, selection_dialog):
        if mode not in (1, 2):
            return

        selection_dialog.accept()

        if mode == 1:
            title = "구독 기록 및 통계 초기화"
            warning = (
                "구독 기록, 구독 취소 기록, 누적 횟수와 "
                "동기화 기록이 모두 삭제됩니다.\n\n"
                "채널 목록과 현재 구독 상태는 유지됩니다."
            )
            reset_type = "A"
        else:
            title = "전체 데이터 초기화"
            warning = (
                "채널 목록, 현재 구독 상태, 구독 기록, "
                "누적 횟수, 동기화 기록과 앱 설정 데이터가 "
                "모두 삭제됩니다.\n\n"
                "이 작업은 되돌릴 수 없습니다."
            )
            reset_type = "B"

        answer = qw.QMessageBox.warning(
            self,
            title,
            warning + "\n\n"
            "초기화 전에 자동 백업을 생성합니다.\n"
            "정말 진행하시겠습니까?",
            qw.QMessageBox.StandardButton.Yes
            | qw.QMessageBox.StandardButton.No,
            qw.QMessageBox.StandardButton.No
        )

        if answer != qw.QMessageBox.StandardButton.Yes:
            return
        self.execute_reset(reset_type)

    def execute_reset(self, reset_type):
        if self.sync_worker and self.sync_worker.isRunning():
            qw.QMessageBox.warning(
                self,
                "초기화 불가",
                "YouTube 동기화가 진행 중입니다.\n"
                "동기화가 끝난 후 다시 시도해 주세요."
            )
            return
        if self.connect_worker and self.connect_worker.isRunning():
            qw.QMessageBox.warning(
                self,
                "초기화 불가",
                "YouTube 계정 연동이 진행 중입니다."
            )
            return

        try:
            backup_path = self.create_automatic_backup(
                "before_reset"
            )

            with get_conn() as conn:
                conn.execute("BEGIN IMMEDIATE")

                conn.execute(
                    "DELETE FROM subscription_events"
                )
                conn.execute(
                    "DELETE FROM sync_history"
                )

                if reset_type == "B":
                    conn.execute("DELETE FROM channels")
                    conn.execute("DELETE FROM app_settings")

                conn.execute("""
                    DELETE FROM sqlite_sequence
                    WHERE name IN (
                        'subscription_events',
                        'sync_history'
                    )
                """)

                if reset_type == "B":
                    conn.execute("""
                        DELETE FROM sqlite_sequence
                        WHERE name = 'channels'
                    """)

            self.preview_result = None
            self.load_sync_info()
            self.load_backups()

            self.sync_status.setText(
                "데이터 초기화가 완료되었습니다."
            )

            self.sync_completed.emit()

            if reset_type == "A":
                message = (
                    "구독 기록과 통계가 초기화되었습니다.\n\n"
                    "채널 목록과 현재 구독 상태는 유지됩니다."
                )
            else:
                message = (
                    "전체 데이터 초기화가 완료되었습니다.\n\n"
                    "다음 동기화는 최초 동기화로 처리됩니다."
                )

            qw.QMessageBox.information(
                self,
                "초기화 완료",
                message + "\n\n"
                f"초기화 전 자동 백업:\n{backup_path}"
            )

        except Exception as e:
            qw.QMessageBox.critical(
                self,
                "초기화 실패",
                "초기화 과정에서 오류가 발생했습니다.\n\n"
                f"{e}\n\n"
                "초기화 전 백업 파일을 확인해 주세요."
            )

    def restore_db(self):
        path, _ = qw.QFileDialog.getOpenFileName(
            self,
            "YST 데이터 복원",
            str(BACKUP_DIR),
            "SQLite 데이터베이스 (*.db)"
        )
        if not path:
            return

        self.restore_file(pt(path))

    def restore_selected(self):
        path = self.selected_backup()
        if path:
            self.restore_file(path)

    def restore_file(self, source_path):
        source_path = pt(source_path)

        if not source_path.is_file():
            self.status.setText(
                "선택한 백업 파일을 찾을 수 없습니다."
            )
            return
        if source_path.resolve() == DB_PATH.resolve():
            self.status.setText(
                "현재 사용 중인 데이터베이스는 복원할 수 없습니다."
            )
            return
        if not DB_PATH.is_file():
            self.status.setText(
                "현재 데이터베이스가 없어 복원 전 백업을 만들 수 없습니다."
            )
            return

        try:
            self.validate_backup(source_path)

        except Exception as e:
            qw.QMessageBox.critical(
                self,
                "복원 불가",
                str(e)
            )
            return

        answer = qw.QMessageBox.warning(
            self,
            "데이터 복원 확인",
            "선택한 백업 파일로 데이터를 복원할까요?\n\n"
            "현재 데이터베이스는 먼저 별도 백업됩니다.\n"
            "복원 파일은 임시 데이터베이스에서 검증한 뒤 적용됩니다.",
            qw.QMessageBox.StandardButton.Yes
            | qw.QMessageBox.StandardButton.No,
            qw.QMessageBox.StandardButton.No
        )

        if answer != qw.QMessageBox.StandardButton.Yes:
            return

        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)

        stamp = dt.datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        ) 

        backup_path = BACKUP_DIR / (
            f"before_restore_{stamp}.db"
        )

        temp_path = DB_PATH.with_name(
            f"{DB_PATH.name}.restore_{stamp}.tmp"
        )

        recovery_path = DB_PATH.with_name(
            f"{DB_PATH.name}.recovery_{stamp}.tmp"
        )

        source = None
        destination = None
        replaced = False

        try:
            source = sql.connect(str(DB_PATH))
            destination = sql.connect(str(backup_path))

            source.backup(destination)

            destination.close()
            destination = None

            source.close()
            source = None

            self.validate_backup(backup_path)

            source = sql.connect(str(source_path))
            destination = sql.connect(str(temp_path))

            source.backup(destination)

            destination.close()
            destination = None

            source.close()
            source = None

            self.validate_backup(temp_path)

            os.replace(
                str(temp_path),
                str(DB_PATH)
            )
            replaced = True

            self.validate_backup(DB_PATH)

        except Exception as e:
            if destination:
                destination.close()
                destination = None

            if source:
                source.close()
                source = None

            recovery_message = ""

            if replaced:
                recovery_source = None
                recovery_destination = None

                try:
                    recovery_source = sql.connect(
                        str(backup_path)
                    )
                    recovery_destination = sql.connect(
                        str(recovery_path)
                    )

                    recovery_source.backup(
                        recovery_destination
                    )

                    recovery_destination.close()
                    recovery_destination = None

                    recovery_source.close()
                    recovery_source = None

                    self.validate_backup(recovery_path)

                    os.replace(
                        str(recovery_path),
                        str(DB_PATH)
                    )

                    self.validate_backup(DB_PATH)

                    recovery_message = (
                        "\n기존 데이터베이스로 복구했습니다."
                    )

                except Exception as recovery_error:
                    recovery_message = (
                        "\n기존 데이터베이스 자동 복구에도 실패했습니다."
                        f"\n복구 오류: {recovery_error}"
                        f"\n복원 전 백업 파일을 보존해 주세요: {backup_path}"
                    )

                finally:
                    if recovery_destination:
                        recovery_destination.close()
                    if recovery_source:
                        recovery_source.close()
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass
            if recovery_path.exists():
                try:
                    recovery_path.unlink()
                except OSError:
                    pass

            self.status.setText(
                f"복원 실패: {e}{recovery_message}"
            )

            qw.QMessageBox.critical(
                self,
                "복원 실패",
                "복원 과정에서 문제가 발생했습니다.\n\n"
                f"오류 내용: {e}"
                f"{recovery_message}\n\n"
                f"복원 전 백업:\n{backup_path}"
            )
            return

        finally:
            if destination:
                destination.close()
            if source:
                source.close()
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
        if recovery_path.exists():
            try:
                recovery_path.unlink()
            except OSError:
                pass

        self.load_backups()
        self.status.setText(
            "데이터 복원이 완료되었습니다."
        )
        self.sync_completed.emit()

        qw.QMessageBox.information(
            self,
            "복원 완료",
            "데이터 복원이 완료되었습니다.\n\n"
            f"복원 전 백업:\n{backup_path}\n\n"
            "프로그램을 재시작해 주세요."
        )

    def delete_selected(self):
        path = self.selected_backup()
        if not path:
            return

        answer = qw.QMessageBox.question(
            self,
            "백업 삭제",
            f"다음 백업 파일을 삭제할까요?\n\n{path.name}",
            qw.QMessageBox.StandardButton.Yes
            | qw.QMessageBox.StandardButton.No,
            qw.QMessageBox.StandardButton.No
        )

        if answer != qw.QMessageBox.StandardButton.Yes:
            return

        try:
            if not path.exists():
                raise ValueError("파일을 찾을 수 없습니다.")
            path.unlink()
            self.load_backups()
            self.status.setText(
                f"{path.name} 파일을 삭제했습니다."
            )

        except Exception as e:
            self.status.setText(f"삭제 실패: {e}")
            qw.QMessageBox.critical(
                self,
                "삭제 실패",
                str(e)
            )