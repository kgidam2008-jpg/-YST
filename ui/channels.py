from urllib.request import Request, urlopen
from PySide6 import QtWidgets as qw
from PySide6 import QtCore as qc
from PySide6 import QtGui as qg
from services.subscriptions import (
    get_channels,
    register_channel,
    subscribe_channel,
    unsubscribe_channel,
    archive_channel,
)
from services.youtube_api import resolve_channel, get_channel
from core.database import get_conn

class ThumbnailSignals(qc.QObject):
    loaded = qc.Signal(str, object)

class ThumbnailWorker(qc.QRunnable):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.signals = ThumbnailSignals()

    @qc.Slot()
    def run(self):
        data = None

        try:
            request = Request(
                self.url,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            with urlopen(request, timeout=8) as response:
                data = response.read()

        except Exception:
            pass

        self.signals.loaded.emit(self.url, data)

class ChannelsPage(qw.QWidget):
    data_changed = qc.Signal(str)

    def __init__(self):
        super().__init__()

        self.pool = qc.QThreadPool(self)
        self.pool.setMaxThreadCount(6)

        self.thumbnail_cache = {}
        self.thumbnail_pending = set()
        self.row_by_id = {}
        self.url_by_id = {}

        self.setup()
        self.load_channels()

    def setup(self):
        main = qw.QVBoxLayout(self)
        main.setContentsMargins(30, 25, 30, 25)
        main.setSpacing(16)

        title = qw.QLabel("채널 관리")
        title.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 20pt; font-weight: bold;"
        )
        main.addWidget(title)

        form = qw.QHBoxLayout()
        form.setSpacing(10)

        self.channel_url = qw.QLineEdit()
        self.channel_url.setPlaceholderText(
            "YouTube 채널 URL 또는 @핸들 입력"
        )
        self.channel_url.setMinimumHeight(42)
        self.channel_url.returnPressed.connect(self.add)

        add_button = qw.QPushButton("채널 등록")
        add_button.setMinimumWidth(110)
        add_button.setMinimumHeight(42)
        add_button.clicked.connect(self.add)

        form.addWidget(self.channel_url, 1)
        form.addWidget(add_button)

        main.addLayout(form)

        filters = qw.QHBoxLayout()
        filters.setSpacing(10)

        self.search = qw.QLineEdit()
        self.search.setPlaceholderText("채널명 검색")
        self.search.setMinimumHeight(40)
        self.search.textChanged.connect(self.load_channels)

        refresh = qw.QPushButton("새로고침")
        refresh.setMinimumWidth(110)
        refresh.setMinimumHeight(40)
        refresh.clicked.connect(self.load_channels)

        filters.addWidget(self.search, 1)
        filters.addWidget(refresh)

        main.addLayout(filters)

        self.table = qw.QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([
            "프로필",
            "공식 채널명",
            "개인 별칭",
            "구독 상태",
            "관리"
        ])

        header = self.table.horizontalHeader()
        header.setDefaultAlignment(
            qc.Qt.AlignmentFlag.AlignCenter
        )

        header.setSectionResizeMode(
            0, qw.QHeaderView.ResizeMode.Fixed
        )
        header.setSectionResizeMode(
            1, qw.QHeaderView.ResizeMode.Stretch
        )
        header.setSectionResizeMode(
            2, qw.QHeaderView.ResizeMode.Stretch
        )
        header.setSectionResizeMode(
            3, qw.QHeaderView.ResizeMode.Fixed
        )
        header.setSectionResizeMode(
            4, qw.QHeaderView.ResizeMode.Fixed
        )

        self.table.setColumnWidth(0, 85)
        self.table.setColumnWidth(3, 120)
        self.table.setColumnWidth(4, 125)

        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(78)

        self.table.setSelectionBehavior(
            qw.QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            qw.QAbstractItemView.SelectionMode.SingleSelection
        )
        self.table.setEditTriggers(
            qw.QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.setWordWrap(False)
        self.table.setTextElideMode(
            qc.Qt.TextElideMode.ElideRight
        )

        main.addWidget(self.table, 1)

        self.status = qw.QLabel("")
        self.status.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)
        main.addWidget(self.status)

    def request_thumbnail(self, url):
        if not url or url in self.thumbnail_cache:
            return

        if url in self.thumbnail_pending:
            return

        self.thumbnail_pending.add(url)

        worker = ThumbnailWorker(url)
        worker.signals.loaded.connect(self.thumbnail_loaded)
        self.pool.start(worker)

    def thumbnail_loaded(self, url, data):
        self.thumbnail_pending.discard(url)

        pixmap = None

        if data:
            image = qg.QPixmap()

            if image.loadFromData(data):
                pixmap = image.scaled(
                    55,
                    55,
                    qc.Qt.AspectRatioMode.KeepAspectRatio,
                    qc.Qt.TransformationMode.SmoothTransformation
                )

        self.thumbnail_cache[url] = pixmap

        for channel_id, image_url in self.url_by_id.items():
            if image_url != url:
                continue

            row = self.row_by_id.get(channel_id)

            if row is None:
                continue

            avatar = self.table.cellWidget(row, 0)

            if not avatar:
                continue

            if pixmap:
                avatar.setText("")
                avatar.setPixmap(pixmap)
            else:
                avatar.setPixmap(qg.QPixmap())
                avatar.setText("이미지 없음")

    def load_channels(self):
        keyword = self.search.text().strip().lower()
        channels = get_channels()

        if keyword:
            channels = [
                channel for channel in channels
                if keyword in channel["title"].lower()
                or keyword in (
                    channel.get("custom_name") or ""
                ).lower()
            ]

        self.table.setRowCount(len(channels))

        self.row_by_id = {}
        self.url_by_id = {}

        for row, channel in enumerate(channels):
            channel_id = channel["channel_id"]
            url = channel.get("thumbnail_url")

            self.row_by_id[channel_id] = row
            self.url_by_id[channel_id] = url

            avatar = qw.QLabel()
            avatar.setAlignment(qc.Qt.AlignmentFlag.AlignCenter)

            pixmap = self.thumbnail_cache.get(url) if url else None

            if pixmap:
                avatar.setPixmap(pixmap)
            else:
                avatar.setText("불러오는 중" if url else "이미지 없음")

            self.table.setCellWidget(row, 0, avatar)

            values = [
                channel["title"],
                channel.get("custom_name") or "",
                "구독 중" if channel["is_active"] else "미구독"
            ]

            for col, value in enumerate(values, start=1):
                item = qw.QTableWidgetItem(str(value))
                item.setTextAlignment(
                    qc.Qt.AlignmentFlag.AlignCenter
                )
                item.setToolTip(str(value))
                self.table.setItem(row, col, item)

            button = qw.QToolButton()
            button.setText("관리")
            button.setPopupMode(
                qw.QToolButton.ToolButtonPopupMode.InstantPopup
            )
            button.setMinimumSize(100, 38)

            menu = qw.QMenu(button)

            edit_action = menu.addAction("정보 수정")
            copy_action = menu.addAction("링크 복사")
            menu.addSeparator()

            if channel["is_active"]:
                state_action = menu.addAction("구독 취소")
            else:
                state_action = menu.addAction("구독 시작")

            menu.addSeparator()
            archive_action = menu.addAction("보관함으로 이동")

            edit_action.triggered.connect(
                lambda checked=False, value=channel_id:
                self.edit_channel(value)
            )

            copy_action.triggered.connect(
                lambda checked=False, value=channel.get("channel_url"):
                self.copy_link(value)
            )

            state_action.triggered.connect(
                lambda checked=False,
                value=channel_id,
                active=bool(channel["is_active"]):
                self.change_state(value, active)
            )

            archive_action.triggered.connect(
                lambda checked=False, value=channel_id:
                self.archive(value)
            )

            button.setMenu(menu)
            self.table.setCellWidget(row, 4, button)

        self.status.setText(
            f"총 {len(channels):,}개의 채널"
        )

        for channel in channels:
            self.request_thumbnail(
                channel.get("thumbnail_url")
            )

    def copy_link(self, url):
        if not url:
            self.status.setText(
                "복사할 채널 링크가 없습니다."
            )
            return

        qw.QApplication.clipboard().setText(url)
        self.status.setText("채널 링크가 복사되었습니다.")

    def add(self):
        url = self.channel_url.text().strip()

        if not url:
            self.status.setText(
                "YouTube 채널 URL을 입력해 주세요."
            )
            return

        try:
            self.status.setText(
                "채널 정보를 조회하고 있습니다."
            )
            qw.QApplication.processEvents()

            channel = resolve_channel(url)

            with get_conn() as conn:
                existing = conn.execute("""
                    SELECT is_archived
                    FROM channels
                    WHERE channel_id = ?
                """, (channel["channel_id"],)).fetchone()

            if existing and not existing["is_archived"]:
                self.status.setText(
                    f"{channel['title']} 채널은 이미 등록되어 있습니다."
                )
                return

            register_channel(
                channel["channel_id"],
                channel["title"],
                channel["channel_url"]
            )

            with get_conn() as conn:
                conn.execute("""
                    UPDATE channels
                    SET thumbnail_url = ?,
                        youtube_description = ?,
                        channel_url = ?
                    WHERE channel_id = ?
                """, (
                    channel["thumbnail_url"],
                    channel["youtube_description"],
                    channel["channel_url"],
                    channel["channel_id"]
                ))

            self.channel_url.clear()
            self.status.setText(
                f"{channel['title']} 채널이 등록되었습니다."
            )
            self.load_channels()

        except ValueError as e:
            self.status.setText(str(e))

        except Exception as e:
            self.status.setText(f"오류가 발생했습니다: {e}")

    def change_state(self, channel_id, is_active):
        try:
            if is_active:
                answer = qw.QMessageBox.question(
                    self,
                    "구독 취소",
                    "이 채널의 구독을 취소한 것으로 기록할까요?"
                )

                if answer != qw.QMessageBox.StandardButton.Yes:
                    return

                unsubscribe_channel(channel_id)
                self.status.setText(
                    "구독 취소가 기록되었습니다."
                )

            else:
                subscribe_channel(channel_id)
                self.status.setText(
                    "구독이 시작되었습니다."
                )

            self.load_channels()

        except ValueError as e:
            self.status.setText(str(e))

    def archive(self, channel_id):
        answer = qw.QMessageBox.question(
            self,
            "채널 보관",
            "이 채널을 보관함으로 이동할까요?\n"
            "채널 정보와 구독 기록은 유지됩니다."
        )

        if answer != qw.QMessageBox.StandardButton.Yes:
            return

        try:
            archive_channel(channel_id)
            self.status.setText(
                "채널을 보관함으로 이동했습니다."
            )
            self.load_channels()
            self.data_changed.emit("archived")

        except ValueError as e:
            self.status.setText(str(e))

    def edit_channel(self, channel_id):
        try:
            with get_conn() as conn:
                channel = conn.execute("""
                    SELECT *
                    FROM channels
                    WHERE channel_id = ?
                """, (channel_id,)).fetchone()

            if not channel:
                return

            youtube_description = (
                channel["youtube_description"] or ""
            )

            if not youtube_description.strip():
                self.status.setText(
                    "youtube 자기소개를 불러오고 있습니다."
                )
                qw.QApplication.processEvents()

                try:
                    remote_channel = get_channel(
                        channel_id=channel_id
                    )

                    youtube_description = (
                        remote_channel.get("youtube_description") or ""
                    )

                    with get_conn() as conn:
                        conn.execute("""
                            UPDATE channels
                            SET youtube_description = ?
                            WHERE channel_id = ?
                        """, (
                            youtube_description,
                            channel_id
                        ))

                except Exception as e:
                    self.status.setText(
                        f"youtube 자기소개를 불러오지 못했습니다: {e}"
                    )

            dialog = qw.QDialog(self)
            dialog.setWindowTitle("채널 정보 수정")
            dialog.resize(480, 520)

            layout = qw.QVBoxLayout(dialog)
            layout.setSpacing(9)

            official = qw.QLabel(
                f"공식 채널명: {channel['title']}"
            )

            alias = qw.QLineEdit(channel["custom_name"] or "")
            alias.setPlaceholderText("개인 별칭")
            alias.setMinimumHeight(38)

            memo = qw.QTextEdit()
            memo.setPlaceholderText("이 채널에 대한 개인 메모")
            memo.setPlainText(channel["description"] or "")

            youtube_desc = qw.QTextEdit()
            youtube_desc.setReadOnly(True)
            youtube_desc.setPlainText(
                youtube_description.strip() or "youtube"
            )

            youtube_desc.setMinimumHeight(150)

            save = qw.QPushButton("저장")
            cancel = qw.QPushButton("취소")

            save.setMinimumHeight(38)
            cancel.setMinimumHeight(38)

            buttons = qw.QHBoxLayout()
            buttons.addWidget(save)
            buttons.addWidget(cancel)

            layout.addWidget(official)
            layout.addWidget(qw.QLabel("개인 별칭"))
            layout.addWidget(alias)
            layout.addWidget(qw.QLabel("개인 메모"))
            layout.addWidget(memo)
            layout.addWidget(qw.QLabel("youtube 자기소개 내용"))
            layout.addWidget(youtube_desc)
            layout.addLayout(buttons)

            save.clicked.connect(
                lambda: self.save_channel(
                    channel_id,
                    alias.text(),
                    memo.toPlainText(),
                    dialog
                )
            )
            cancel.clicked.connect(dialog.reject)
            dialog.exec()

        except Exception as e:
            self.status.setText(
                f"채널 정보를 불러오지 못했습니다: {e}"
            )

    def save_channel(self, channel_id, alias, memo, dialog):
        with get_conn() as conn:
            conn.execute("""
                UPDATE channels
                SET custom_name = ?, description = ?
                WHERE channel_id = ?
            """, (alias.strip(), memo.strip(), channel_id))
        dialog.accept()
        self.status.setText(
            "채널 정보가 저장되었습니다."
        )
        self.load_channels()