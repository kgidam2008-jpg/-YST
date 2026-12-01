from PySide6 import QtWidgets as qw
from PySide6 import QtCore as qc
from services.subscriptions import (
    get_channels,
    restore_channel,
    delete_channel,
)

class ArchivePage(qw.QWidget):
    data_changed = qc.Signal(str)

    def __init__(self):
        super().__init__()
        self.setup()
        self.load_channels()

    def setup(self):
        main = qw.QVBoxLayout(self)
        main.setContentsMargins(30, 25, 30, 25)
        main.setSpacing(16)

        title = qw.QLabel("보관함")
        title.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 21pt; font-weight: bold;"
        )
        main.addWidget(title)

        description = qw.QLabel(
            "보관한 채널을 확인하고 복구할 수 있습니다."
        )
        description.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        description.setStyleSheet("color: #64748B;")
        main.addWidget(description)

        filters = qw.QHBoxLayout()

        self.search = qw.QLineEdit()
        self.search.setPlaceholderText("채널명 검색")
        self.search.textChanged.connect(self.load_channels)

        refresh = qw.QPushButton("새로고침")
        refresh.clicked.connect(self.load_channels)

        filters.addWidget(self.search, 3)
        filters.addWidget(refresh, 1)

        main.addLayout(filters)

        self.table = qw.QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([
            "공식 채널명",
            "개인 별칭",
            "구독 상태",
            "관리"
        ])

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            0, qw.QHeaderView.ResizeMode.Stretch
        )
        header.setSectionResizeMode(
            1, qw.QHeaderView.ResizeMode.Stretch
        )
        header.setSectionResizeMode(
            2, qw.QHeaderView.ResizeMode.Fixed
        )
        header.setSectionResizeMode(
            3, qw.QHeaderView.ResizeMode.Fixed
        )

        self.table.setColumnWidth(2, 100)
        self.table.setColumnWidth(3, 230)

        self.table.setEditTriggers(
            qw.QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            qw.QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.verticalHeader().setDefaultSectionSize(55)
        main.addWidget(self.table)

        self.status = qw.QLabel("")
        self.status.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        main.addWidget(self.status)

    def load_channels(self):
        keyword = self.search.text().strip().lower()

        channels = get_channels(include_archived=True)

        channels = [
            channel for channel in channels
            if channel["is_archived"]
        ]
        if keyword:
            channels = [
                channel for channel in channels
                if keyword in channel["title"].lower()
                or keyword in (
                    channel.get("custom_name") or ""
                ).lower()
            ]

        self.table.setRowCount(len(channels))

        for row, channel in enumerate(channels):
            values = [
                channel["title"],
                channel.get("custom_name") or "",
                "구독 중" if channel["is_active"] else "미구독"
            ]

            for col, value in enumerate(values):
                item = qw.QTableWidgetItem(str(value))
                item.setTextAlignment(
                    qc.Qt.AlignmentFlag.AlignCenter
                )
                self.table.setItem(row, col, item)

            actions = qw.QWidget()
            action_layout = qw.QHBoxLayout(actions)
            action_layout.setContentsMargins(3, 3, 3, 3)
            action_layout.setSpacing(5)

            cid = channel["channel_id"]

            restore_button = qw.QPushButton("복구")
            restore_button.clicked.connect(
                lambda checked=False, value=cid:
                self.restore(value)
            )

            delete_button = qw.QPushButton("영구 삭제")
            delete_button.clicked.connect(
                lambda checked=False, value=cid:
                self.remove_channel(value)
            )

            action_layout.addWidget(restore_button)
            action_layout.addWidget(delete_button)

            self.table.setCellWidget(row, 3, actions)

        self.status.setText(
            f"보관된 채널 {len(channels):,}개"
        )

    def restore(self, channel_id):
        try:
            restore_channel(channel_id)
            self.status.setText("채널이 복구되었습니다.")
            self.load_channels()
            self.data_changed.emit("restored")

        except ValueError as e:
            self.status.setText(str(e))

    def remove_channel(self, channel_id):
        answer = qw.QMessageBox.question(
            self,
            "영구 삭제",
            "이 채널과 관련된 구독 기록을 모두 삭제할까요?\n"
            "삭제한 데이터는 복구할 수 없습니다."
        )
        if answer != qw.QMessageBox.StandardButton.Yes:
            return

        try:
            delete_channel(channel_id)
            self.status.setText(
                "채널과 관련 기록이 영구 삭제되었습니다."
            )
            self.load_channels()
            self.data_changed.emit("deleted")

        except ValueError as e:
            self.status.setText(str(e))