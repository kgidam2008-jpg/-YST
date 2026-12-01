from PySide6 import QtWidgets as qw
from PySide6 import QtCore as qc
from core.database import get_conn, get_stats

class AnalyticsPage(qw.QWidget):
    def __init__(self):
        super().__init__()
        self.setup()
        self.load_stats()

    def setup(self):
        main = qw.QVBoxLayout(self)
        main.setContentsMargins(35, 30, 35, 30)
        main.setSpacing(20)

        title = qw.QLabel("통계 분석")
        title.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 21pt; font-weight: bold;"
        )
        main.addWidget(title)

        cards = qw.QHBoxLayout()
        cards.setSpacing(12)

        self.values = {}

        items = [
            ("active", "현재 구독 채널"),
            ("subs", "누적 구독 횟수"),
            ("unsubs", "누적 구독 취소"),
            ("net", "순증감"),
        ]

        for key, name in items:
            panel = qw.QFrame()
            panel.setStyleSheet("""
                QFrame {
                    background: white;
                    border: 1px solid #E2E8F0;
                }
            """)

            box = qw.QVBoxLayout(panel)
            box.setContentsMargins(10, 20, 10, 20)
            box.setSpacing(12)

            label = qw.QLabel(name)
            label.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet(
                "color: #64748B; border: none; font-size: 10pt;"
            )

            number = qw.QLabel("0")
            number.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
            number.setStyleSheet(
                "font-size: 23pt; font-weight: bold; "
                "color: #253858; border: none;"
            )

            box.addWidget(label)
            box.addWidget(number)
            cards.addWidget(panel)

            self.values[key] = number

        main.addLayout(cards)

        section = qw.QLabel("시간별 구독 통계")
        section.setStyleSheet(
            "font-size: 15pt; font-weight: bold;"
        )
        main.addWidget(section)

        self.table = qw.QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([
            "년-월-일 및 시간",
            "구독",
            "구독 취소",
            "순증감",
            "총 활동"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            qw.QHeaderView.ResizeMode.Stretch
        )

        self.table.setEditTriggers(
            qw.QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            qw.QAbstractItemView.SelectionBehavior.SelectRows
        )

        main.addWidget(self.table)

        refresh = qw.QPushButton("통계 새로고침")
        refresh.clicked.connect(self.load_stats)
        main.addWidget(refresh)

        self.status = qw.QLabel("")
        self.status.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        main.addWidget(self.status)

    def load_stats(self):
        stats = get_stats()

        net = stats["subs"] - stats["unsubs"]

        self.values["active"].setText(
            f"{stats['active']:,}"
        )
        self.values["subs"].setText(
            f"{stats['subs']:,}"
        )
        self.values["unsubs"].setText(
            f"{stats['unsubs']:,}"
        )
        self.values["net"].setText(
            f"{net:+,}"
        )

        with get_conn() as conn:
            rows = conn.execute("""
                SELECT
                    substr(event_date, 1, 10) || ' ' ||
                    substr(event_date, 12, 2) || '시' AS event_hour,
                    SUM(CASE
                        WHEN event_type = 'SUBSCRIBE' THEN 1
                        ELSE 0
                    END) AS subs,
                    SUM(CASE
                        WHEN event_type = 'UNSUBSCRIBE' THEN 1
                        ELSE 0
                    END) AS unsubs
                FROM subscription_events
                GROUP BY substr(event_date, 1, 13)
                ORDER BY substr(event_date, 1, 13) DESC
            """).fetchall()

        self.table.setRowCount(len(rows))

        for row, data in enumerate(rows):
            subs = data["subs"] or 0
            unsubs = data["unsubs"] or 0
            net = subs - unsubs
            total = subs + unsubs

            values = [
                data["event_hour"],
                subs,
                unsubs,
                f"{net:+,}",
                total
            ]

            for col, value in enumerate(values):
                item = qw.QTableWidgetItem(str(value))
                item.setTextAlignment(
                    qc.Qt.AlignmentFlag.AlignCenter
                )
                self.table.setItem(row, col, item)

        self.status.setText(
            f"총 {len(rows):,}시간 구간의 통계 자료"
        )