import datetime as dt
from PySide6 import QtWidgets as qw
from PySide6 import QtCore as qc
from services.subscriptions import get_events, delete_event

class HistoryPage(qw.QWidget):
    records_changed = qc.Signal()

    def __init__(self):
        super().__init__()
        self.setup()
        self.load_events()

    def setup(self):
        main = qw.QVBoxLayout(self)
        main.setContentsMargins(35, 30, 35, 30)
        main.setSpacing(18)

        title = qw.QLabel("구독 기록")
        title.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 21pt; font-weight: bold;"
        )
        main.addWidget(title)
        filters = qw.QHBoxLayout()

        self.search = qw.QLineEdit()
        self.search.setPlaceholderText("채널명 검색")
        self.search.textChanged.connect(self.load_events)

        self.event_filter = qw.QComboBox()
        self.event_filter.addItems([
            "전체 기록",
            "구독",
            "구독 취소"
        ])
        self.event_filter.currentIndexChanged.connect(
            self.load_events
        )

        refresh = qw.QPushButton("새로고침")
        refresh.clicked.connect(self.load_events)

        filters.addWidget(self.search, 3)
        filters.addWidget(self.event_filter, 1)
        filters.addWidget(refresh)

        main.addLayout(filters)

        self.table = qw.QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([
            "날짜 및 시간",
            "채널명",
            "기록 유형",
            "기록 ID"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            qw.QHeaderView.ResizeMode.Stretch
        )

        self.table.setColumnHidden(3, True)

        self.table.setEditTriggers(
            qw.QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            qw.QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            qw.QAbstractItemView.SelectionMode.ExtendedSelection
        )

        self.table.setSortingEnabled(False)
        main.addWidget(self.table)

        buttons = qw.QHBoxLayout()

        delete_button = qw.QPushButton("선택한 기록 삭제")
        delete_button.clicked.connect(self.remove_events)

        buttons.addStretch()
        buttons.addWidget(delete_button)

        main.addLayout(buttons)

        self.status = qw.QLabel("")
        self.status.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        main.addWidget(self.status)

    def format_date(self, value):
        try:
            timestamp = dt.datetime.fromisoformat(value)

            if timestamp.tzinfo is not None:
                timestamp = timestamp.astimezone()

            return timestamp.strftime(
                "%Y-%m-%d %H시 %M분 %S초"
            )

        except (ValueError, TypeError):
            return value

    def load_events(self):
        keyword = self.search.text().strip().lower()
        selected = self.event_filter.currentIndex()

        events = get_events()

        if selected == 1:
            events = [
                event for event in events
                if event["event_type"] == "SUBSCRIBE"
            ]

        elif selected == 2:
            events = [
                event for event in events
                if event["event_type"] == "UNSUBSCRIBE"
            ]

        if keyword:
            events = [
                event for event in events
                if keyword in event["title"].lower()
            ]

        events.sort(
            key=lambda event: event["event_date"],
            reverse=True
        )

        self.table.setRowCount(len(events))

        for row, event in enumerate(events):
            event_type = event["event_type"]

            values = [
                self.format_date(event["event_date"]),
                event["title"],
                "구독" if event_type == "SUBSCRIBE" else "구독 취소",
                str(event["id"])
            ]

            for col, value in enumerate(values):
                item = qw.QTableWidgetItem(str(value))
                item.setTextAlignment(
                    qc.Qt.AlignmentFlag.AlignCenter
                )
                self.table.setItem(row, col, item)

        self.status.setText(
            f"총 {len(events):,}개의 기록"
        )

    def remove_events(self):
        rows = self.table.selectionModel().selectedRows()

        if not rows:
            self.status.setText(
                "삭제할 기록을 선택해 주세요."
            )
            return

        event_ids = sorted({
            int(self.table.item(row.row(), 3).text())
            for row in rows
        })

        answer = qw.QMessageBox.question(
            self,
            "기록 삭제",
            f"선택한 {len(event_ids):,}개의 기록을 삭제하시겠습니까?"
        )

        if answer != qw.QMessageBox.StandardButton.Yes:
            return
        
        deleted = 0

        try:
            for event_id in event_ids:
                delete_event(event_id)
                deleted += 1

            self.load_events()
            self.status.setText(
                f"{deleted:,}개의 기록이 삭제되었습니다."
            )
            self.records_changed.emit()

        except ValueError as e:
            self.load_events()
            self.status.setText(str(e))
            self.records_changed.emit()