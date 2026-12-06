import sys
import os
import ctypes
import queue
import re
import time
import threading
import subprocess
from collections import OrderedDict

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if sys.platform == "win32":
    try:
        os.add_dll_directory(BASE_DIR)
    except AttributeError:
        pass
    os.environ["PATH"] = BASE_DIR + os.pathsep + os.environ.get("PATH", "")

ASSETS_DIR = os.path.join(BASE_DIR, "assets").replace("\\", "/")

from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QSlider, QLabel, QFileDialog, QMessageBox, QStyle, QStyleOptionSlider, QListWidget, QListWidgetItem, QAbstractItemView,
                               QTableWidget, QTableWidgetItem, QHeaderView, QCheckBox, QComboBox, QLineEdit, QStyledItemDelegate, QStyleOptionViewItem, QFrame, QProgressDialog, QMenu, QStatusBar, QSizePolicy, QDialog)
from PySide6.QtCore import Qt, QTime, QPoint, QRect, QRectF, Signal, QObject, QEvent, QSize, QTimer, QThread
from PySide6.QtGui import QPainter, QColor, QPen, QIcon, QShortcut, QKeySequence, QPixmap, QImage, QCursor, QRegion, QLinearGradient, QFontMetrics
from PySide6.QtSvg import QSvgRenderer
import mpv
import video_cutter
from i18n import tr, set_current_language, get_current_language, init_language, SUPPORTED_LANGUAGES

def get_asset_path(filename):
    return os.path.join(ASSETS_DIR, filename).replace("\\", "/")

def get_asset_icon(filename):
    return QIcon(get_asset_path(filename))

class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("about_title"))
        self.setWindowIcon(get_asset_icon("icon.ico"))
        self.setFixedSize(420, 260)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog {
                background-color: #232323;
                border: 1px solid #3d3d3d;
            }
            QLabel {
                color: #e0e0e0;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)
        
        # Header: Icon + Info
        header_layout = QHBoxLayout()
        header_layout.setSpacing(16)
        
        icon_label = QLabel(self)
        svg_path = get_asset_path("icon.svg")
        ico_path = get_asset_path("icon.ico")
        
        pixmap = QPixmap()
        if os.path.exists(svg_path):
            renderer = QSvgRenderer(svg_path)
            if renderer.isValid():
                img = QImage(56, 56, QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(Qt.GlobalColor.transparent)
                p = QPainter(img)
                renderer.render(p, QRectF(0, 0, 56, 56))
                p.end()
                pixmap = QPixmap.fromImage(img)
        
        if pixmap.isNull() and os.path.exists(ico_path):
            pixmap = QIcon(ico_path).pixmap(56, 56)
            
        if not pixmap.isNull():
            icon_label.setPixmap(pixmap)
        icon_label.setFixedSize(56, 56)
        header_layout.addWidget(icon_label)
        
        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        
        title_label = QLabel(tr("app_title"), self)
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff;")
        
        version_label = QLabel(tr("about_version"), self)
        version_label.setStyleSheet("font-size: 12px; font-weight: bold; color: #58a6ff;")
        
        date_label = QLabel(tr("about_release_date"), self)
        date_label.setStyleSheet("font-size: 12px; color: #8b949e;")
        
        title_box.addWidget(title_label)
        title_box.addWidget(version_label)
        title_box.addWidget(date_label)
        title_box.addStretch()
        
        header_layout.addLayout(title_box)
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Description Card
        desc_frame = QFrame(self)
        desc_frame.setStyleSheet("""
            QFrame {
                background-color: #2b2b2b;
                border: 1px solid #3a3a3a;
                border-radius: 6px;
                padding: 8px;
            }
        """)
        desc_layout = QVBoxLayout(desc_frame)
        desc_layout.setContentsMargins(10, 8, 10, 8)
        desc_label = QLabel(tr("about_desc"), desc_frame)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("font-size: 12px; color: #cccccc; border: none; background: transparent;")
        desc_layout.addWidget(desc_label)
        layout.addWidget(desc_frame)
        
        # Bottom Button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        close_btn = QPushButton(tr("btn_close"), self)
        close_btn.setFixedSize(85, 30)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #383838;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 4px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
                border-color: #777777;
            }
            QPushButton:pressed {
                background-color: #2e2e2e;
            }
        """)
        close_btn.clicked.connect(self.accept)
        close_btn.setDefault(True)
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)

class ExportButton(QPushButton):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._action_enabled = False
        # 한글 언어 팩 '내보내기' 기준 고정 크기 (너비 92px, 높이 32px)
        self.setFixedSize(92, 32)
        self.update_style()

    def setEnabled(self, enabled):
        self._action_enabled = bool(enabled)
        self.update_style()

    def isEnabled(self):
        return self._action_enabled

    def update_style(self):
        if self._action_enabled:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            # 활성화 상태: 기본 상태가 이전의 호버 색상(#4a4a4a, #777777)이고,
            # 이 활성화 상태에서만 마우스 호버 효과(#5c5c5c, #aaaaaa)가 적용됨
            self.setStyleSheet("""
                QPushButton {
                    background-color: #4a4a4a;
                    color: #ffffff;
                    border: 1px solid #777777;
                    border-radius: 4px;
                    font-size: 12px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #5c5c5c;
                    border-color: #aaaaaa;
                    color: #ffffff;
                }
                QPushButton:pressed {
                    background-color: #383838;
                }
            """)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            # 비활성화 상태: 마우스 호버 기능 완전 제거! (호버해도 색 변화 없음)
            self.setStyleSheet("""
                QPushButton {
                    background-color: #383838;
                    color: #888888;
                    border: 1px solid #555555;
                    border-radius: 4px;
                    font-size: 12px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #383838;
                    border-color: #555555;
                    color: #888888;
                }
                QPushButton:pressed {
                    background-color: #383838;
                }
            """)

    def mousePressEvent(self, event):
        if not self._action_enabled:
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if not self._action_enabled:
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if not self._action_enabled:
            event.accept()
            return
        super().keyPressEvent(event)

class ElidedLabel(QLabel):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self._text = text
        self.setToolTip(text)

    def setText(self, text):
        self._text = text
        self.setToolTip(text)
        super().setText(text)

    def paintEvent(self, event):
        if not self.isVisible() or self.width() <= 0 or self.height() <= 0:
            return
        painter = QPainter(self)
        if not painter.isActive():
            return
        metrics = painter.fontMetrics()
        elided = metrics.elidedText(self._text, Qt.TextElideMode.ElideMiddle, self.width())
        painter.drawText(self.rect(), self.alignment(), elided)
        painter.end()

class ThumbnailGrabberThread(QObject):
    thumbnail_ready = Signal(int, bytes)  # emits (msec, raw_jpeg_bytes)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ThumbnailGrabberThread")
        self.request_queue = queue.Queue()
        self.running = True
        self.current_video_path = ""
        self._cache = OrderedDict()
        self._max_cache_size = 150
        self._lock = threading.Lock()
        self.thread = threading.Thread(target=self.run, daemon=True)

    def start(self):
        self.thread.start()

    def get_cached(self, video_path, time_msec):
        """0.2초 단위 버킷 키로 캐시된 썸네일 바이트를 조회하여 반환 (히트 시 최신화)"""
        key = (video_path, round(time_msec / 200.0))
        with self._lock:
            if key in self._cache:
                data = self._cache[key]
                self._cache.move_to_end(key)
                return data
        return None

    def clear_cache(self):
        """새 영상 로드 시 이전 캐시 정리"""
        with self._lock:
            self._cache.clear()

    def clear_queue(self):
        """슬라이더에서 마우스가 벗어났을 때 대기 중인 불필요한 요청 제거"""
        while not self.request_queue.empty():
            try:
                self.request_queue.get_nowait()
            except queue.Empty:
                break

    def request_thumbnail(self, video_path, time_msec):
        # 캐시에 이미 존재하면 서브프로세스를 생성하지 않고 즉시 시그널 방출
        cached_data = self.get_cached(video_path, time_msec)
        if cached_data is not None:
            self.thumbnail_ready.emit(time_msec, cached_data)
            return

        # 최신 요청만 큐에 유지하여 마우스 이동 지연 방지
        self.clear_queue()
        self.request_queue.put((video_path, time_msec))

    def run(self):
        creation_flags = 0
        if sys.platform == "win32":
            creation_flags = subprocess.CREATE_NO_WINDOW
            
        while self.running:
            try:
                item = self.request_queue.get(timeout=0.1)
                if not item: continue
                
                # 가장 최신의 요청만 남기고 드레인
                while not self.request_queue.empty():
                    try:
                        item = self.request_queue.get_nowait()
                    except queue.Empty:
                        break
                        
                if not item: continue
                video_path, time_msec = item
                self.current_video_path = video_path

                # 캐시 재확인
                cached_data = self.get_cached(video_path, time_msec)
                if cached_data is not None:
                    self.thumbnail_ready.emit(time_msec, cached_data)
                    continue

                # 초고속 최적화 썸네일 추출 (I-프레임 기반 고속 탐색 및 288폭 고정)
                cmd = [
                    video_cutter.resolve_bin("ffmpeg"), "-y", "-hide_banner", "-loglevel", "quiet",
                    "-ss", f"{time_msec / 1000.0:.3f}",
                    "-i", os.path.abspath(video_path),
                    "-vframes", "1",
                    "-an", "-sn",
                    "-q:v", "8",
                    "-vf", "scale=288:-2",
                    "-f", "image2pipe",
                    "-vcodec", "mjpeg",
                    "-"
                ]
                
                proc = subprocess.run(cmd, capture_output=True, creationflags=creation_flags, timeout=2)
                
                if proc.returncode == 0 and proc.stdout:
                    key = (video_path, round(time_msec / 200.0))
                    with self._lock:
                        if len(self._cache) >= self._max_cache_size:
                            self._cache.popitem(last=False)
                        self._cache[key] = proc.stdout
                    self.thumbnail_ready.emit(time_msec, proc.stdout)
            
            except queue.Empty:
                continue
            except Exception:
                pass

    def stop(self):
        self.running = False
        self.clear_queue()
        self.request_queue.put(None)

class ThumbnailTooltip(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        
        # Frame for styling
        self.frame = QFrame(self)
        self.frame.setStyleSheet("""
            QFrame {
                background-color: rgba(30, 30, 30, 220);
                border: 1px solid #555;
                border-radius: 6px;
            }
        """)
        frame_layout = QVBoxLayout(self.frame)
        frame_layout.setContentsMargins(4, 4, 4, 4)
        frame_layout.setSpacing(2)
        
        # Image label
        self.img_label = QLabel()
        self.img_label.setFixedSize(288, 162)
        self.img_label.setStyleSheet("background-color: black;")
        self.img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Time label
        self.time_label = QLabel("00:00:00")
        self.time_label.setStyleSheet("color: white; font-size: 11px; font-weight: bold;")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        frame_layout.addWidget(self.img_label)
        frame_layout.addWidget(self.time_label)
        layout.addWidget(self.frame)

class MergeItemWidget(QWidget):
    def __init__(self, text, item, main_window):
        super().__init__()
        self.item = item
        self.main_window = main_window
        self._last_click_time = 0
        
        layout = QHBoxLayout()
        layout.setContentsMargins(5, 3, 5, 3)
        
        self.label = ElidedLabel(text)
        self.label.setStyleSheet("background: transparent;")
        self.label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        
        layout.addWidget(self.label, 1) # Stretch factor 1
        
        assets_dir = ASSETS_DIR
        
        up_style = f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/list_up.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/list_up_hover.svg); }} QPushButton:pressed {{ border-image: url({assets_dir}/list_up.svg); }} QPushButton:disabled {{ border-image: url({assets_dir}/list_up_disabled.svg); }}"
        down_style = f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/list_down.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/list_down_hover.svg); }} QPushButton:pressed {{ border-image: url({assets_dir}/list_down.svg); }} QPushButton:disabled {{ border-image: url({assets_dir}/list_down_disabled.svg); }}"
        delete_style = f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/list_delete.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/list_delete_hover.svg); }} QPushButton:pressed {{ border-image: url({assets_dir}/list_delete.svg); }}"
        
        self.btn_up = QPushButton("")
        self.btn_up.setFixedSize(20, 20)
        self.btn_up.setStyleSheet(up_style)
        self.btn_up.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_up.clicked.connect(self.move_up)
        
        self.btn_down = QPushButton("")
        self.btn_down.setFixedSize(20, 20)
        self.btn_down.setStyleSheet(down_style)
        self.btn_down.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_down.clicked.connect(self.move_down)
        
        self.btn_delete = QPushButton("")
        self.btn_delete.setFixedSize(20, 20)
        self.btn_delete.setStyleSheet(delete_style)
        self.btn_delete.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_delete.clicked.connect(self.delete_item)
        
        layout.addWidget(self.btn_up)
        layout.addWidget(self.btn_down)
        layout.addWidget(self.btn_delete)
        
        self.setLayout(layout)
        
    def move_up(self):
        self.main_window.move_queue_item_up(self.item)
        
    def move_down(self):
        self.main_window.move_queue_item_down(self.item)
        
    def delete_item(self):
        self.main_window.delete_queue_item_by_obj(self.item)
        
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            current_time = time.time() * 1000
            interval = QApplication.doubleClickInterval()
            if current_time - self._last_click_time < interval:
                self._last_click_time = 0
                self.main_window.play_multi_merge_item(self.item)
            else:
                self._last_click_time = current_time
                event.ignore()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        event.ignore()

class SegmentItemWidget(QWidget):
    def __init__(self, text, item, main_window):
        super().__init__()
        self.item = item
        self.main_window = main_window
        self._last_click_time = 0
        
        layout = QHBoxLayout()
        layout.setContentsMargins(5, 3, 5, 3)
        
        self.label = ElidedLabel(text)
        self.label.setStyleSheet("background: transparent;")
        self.label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        
        layout.addWidget(self.label, 1) # Stretch factor 1
        
        assets_dir = ASSETS_DIR
        delete_style = f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/list_delete.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/list_delete_hover.svg); }} QPushButton:pressed {{ border-image: url({assets_dir}/list_delete.svg); }}"
        
        self.btn_delete = QPushButton("")
        self.btn_delete.setFixedSize(20, 20)
        self.btn_delete.setStyleSheet(delete_style)
        self.btn_delete.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_delete.clicked.connect(self.delete_item)
            
        layout.addWidget(self.btn_delete)
        self.setLayout(layout)
        
    def delete_item(self):
        self.main_window.delete_segment_by_obj(self.item)
        
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            current_time = time.time() * 1000
            interval = QApplication.doubleClickInterval()
            if current_time - self._last_click_time < interval:
                self._last_click_time = 0
                self.main_window.seek_to_segment(self.item)
            else:
                self._last_click_time = current_time
                event.ignore()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        event.ignore()

class ClickableVideoWidget(QWidget):
    """
    A custom QWidget that emits a clicked signal on mouse release after the double click interval, 
    or a doubleClicked signal manually calculated via timing mousePressEvents.
    """
    clicked = Signal()
    doubleClicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._last_click_time = 0
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.timeout.connect(self._on_click_timeout)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            self._click_timer.stop() # 이전 클릭 취소 방어
            
            current_time = time.time() * 1000
            interval = QApplication.doubleClickInterval()
            if current_time - self._last_click_time < interval:
                self._last_click_time = 0
                self.doubleClicked.emit()
            else:
                self._last_click_time = current_time

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            if self._last_click_time != 0:
                self._click_timer.start(250)

    def mouseDoubleClickEvent(self, event):
        # 방어벽
        super().mouseDoubleClickEvent(event)

    def _on_click_timeout(self):
        self.clicked.emit()
        self._last_click_time = 0

class SeekSlider(QSlider):
    """
    A custom QSlider that allows clicking to seek to a specific position.
    Also visualizes multiple selected cut ranges with distinct markers.
    Displays a thumbnail tooltip on hover.
    """
    hover_time_changed = Signal(int, QPoint) # emits (time_msec, global_pos)
    hover_left = Signal()

    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.segments = [] # List of tuples (start, end)
        self.current_start = -1
        self.current_end = -1
        self.setMouseTracking(True) # Ensure we get mouseMoveEvent without pressing buttons

    def set_current_selection(self, start, end):
        self.current_start = start
        self.current_end = end
        self.update()

    def set_segments(self, segments):
        self.segments = segments
        self.update()

    def mouseMoveEvent(self, event):
        val = self.pixelPosToRangeValue(event.position().x())
        if self.maximum() > 0:
            # Map value to an estimated milliseconds based on MainWindow state
            # This requires external connection to know the total duration, we emit the raw slider 'value'.
            # It's better to pass the value and let MainWindow handle conversion, or pass fraction.
            frac = val / self.maximum()
            pos = event.globalPosition().toPoint()
            # Convert to just passing the raw value or fraction, letting main window do math
            self.hover_time_changed.emit(val, pos)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self.hover_left.emit()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            val = self.pixelPosToRangeValue(event.position().x())
            self.setValue(val)
            self.sliderMoved.emit(val)  # Emit signal to update playback
            event.accept()
        super().mousePressEvent(event)

    _cached_start_marker = None
    _cached_end_marker = None

    @classmethod
    def _get_marker_images(cls):
        if cls._cached_start_marker is not None and cls._cached_end_marker is not None:
            return cls._cached_start_marker, cls._cached_end_marker

        def _render_marker(svg_path):
            renderer = QSvgRenderer(svg_path)
            if not renderer.isValid():
                return None
            sz = renderer.defaultSize()
            target_w = max(1, int(sz.width()))
            target_h = max(1, int(sz.height()))
            img = QImage(target_w, target_h, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(Qt.GlobalColor.transparent)
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            renderer.render(p, QRectF(0, 0, target_w, target_h))
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            p.fillRect(img.rect(), Qt.GlobalColor.white)
            p.end()
            return img

        cls._cached_start_marker = _render_marker(get_asset_path("start_check_point.svg"))
        cls._cached_end_marker = _render_marker(get_asset_path("end_check_point.svg"))
        return cls._cached_start_marker, cls._cached_end_marker

    def _compute_marker_layout(self, slider_min_pos, slider_length, val_range):
        def get_px(val):
            if val < 0:
                return -1
            ratio = (val - self.minimum()) / val_range
            return slider_min_pos + int(ratio * slider_length)

        raw_entries = []
        for idx, (start, end) in enumerate(self.segments):
            raw_entries.append((idx, get_px(start), get_px(end), False))
        active_s = get_px(self.current_start)
        active_e = get_px(self.current_end)
        if active_s >= 0 or active_e >= 0:
            raw_entries.append((len(self.segments), active_s, active_e, True))

        min_gap = 4
        half_shift = min_gap // 2
        layout = []
        for idx, s_px, e_px, is_active in raw_entries:
            s_shift = 0
            e_shift = 0
            if s_px >= 0:
                if any(oidx != idx and oe >= 0 and abs(s_px - oe) < min_gap for oidx, _, oe, _ in raw_entries):
                    s_shift = half_shift
            if e_px >= 0:
                if any(oidx != idx and os_ >= 0 and abs(os_ - e_px) < min_gap for oidx, os_, _, _ in raw_entries):
                    e_shift = half_shift
            if s_px >= 0 and e_px >= 0:
                max_total = max(0, (e_px - s_px) - 2)
                if s_shift + e_shift > max_total:
                    half = max_total // 2
                    s_shift = min(s_shift, half)
                    e_shift = min(e_shift, max_total - s_shift)
            draw_s = (s_px + s_shift) if s_px >= 0 else -1
            draw_e = (e_px - e_shift) if e_px >= 0 else -1
            layout.append((draw_s, draw_e, is_active))
        return layout

    def paintEvent(self, event):
        # 1. First draw the default QSlider (Track and Handle)
        super().paintEvent(event)
        
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)

        val_range = self.maximum() - self.minimum()
        if val_range <= 0:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Get the rect of the slider handle
        sr = self.style().subControlRect(QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderHandle, self)
        
        # Clip out the handle's exact box, so anything drawn under this painter will NOT overwrite the handle!
        clip_region = QRegion(self.rect()).subtracted(QRegion(sr))
        painter.setClipRegion(clip_region)

        # 2. Add Groove helper stats
        gr = self.style().subControlRect(QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderGroove, self)
        slider_length = gr.width()
        slider_min_pos = gr.x()
        rect_height = gr.height()
        rect_y = gr.y()

        marker_layout = self._compute_marker_layout(slider_min_pos, slider_length, val_range)

        # 3. Draw our custom selection segments
        bar_height = 4
        bar_y = rect_y + (rect_height - bar_height) // 2

        for draw_s, draw_e, is_active in marker_layout:
            if draw_s >= 0 and draw_e > draw_s:
                if is_active:
                    painter.setBrush(QColor(0, 120, 215, 255))
                else:
                    painter.setBrush(QColor("#ffd700"))
                painter.setPen(QPen(QColor("#777777"), 1))
                painter.drawRoundedRect(draw_s, bar_y, draw_e - draw_s, bar_height, 2, 2)

        # 4. Draw Cached Markers (Zero disk I/O, zero SVG re-parsing)
        start_img, end_img = self._get_marker_images()

        def draw_marker(img, x_pos, align="start"):
            if img is None:
                return
            target_w = img.width()
            target_h = img.height()
            raw_x = x_pos if align == "start" else x_pos - target_w
            max_x = max(slider_min_pos, slider_min_pos + slider_length - target_w)
            target_x = max(slider_min_pos, min(raw_x, max_x))
            target_y = bar_y - (target_h / 2.0) + (bar_height / 2.0)
            painter.drawImage(QRectF(target_x, target_y, target_w, target_h), img)

        for draw_s, draw_e, _ in marker_layout:
            if draw_s >= 0:
                draw_marker(start_img, draw_s, align="start")
            if draw_e >= 0:
                draw_marker(end_img, draw_e, align="end")

        painter.end()

    def pixelPosToRangeValue(self, pos):
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        gr = self.style().subControlRect(QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderGroove, self)
        sr = self.style().subControlRect(QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderHandle, self)

        if self.orientation() == Qt.Orientation.Horizontal:
            sliderLength = sr.width()
            sliderMin = gr.x()
            sliderMax = gr.right() - sliderLength + 1
        else:
            sliderLength = sr.height()
            sliderMin = gr.y()
            sliderMax = gr.bottom() - sliderLength + 1
        
        pr = pos - sliderLength / 2
        value = QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), int(pr),
                                               sliderMax - sliderMin, opt.upsideDown)
        return value

class ExportWorker(QThread):
    progress = Signal(int)
    log = Signal(str)
    finished = Signal(bool, list, str)

    def __init__(self, tasks, parent=None):
        super().__init__(parent)
        self.tasks = tasks
        self.running = True
        self.process = None

    def run(self):
        total_duration_ms = sum(t.get('duration_ms', 0) for t in self.tasks)
        completed_ms = 0
        success_count = 0
        generated_files = []
        fail_messages = []
        
        for task in self.tasks:
            if not self.running:
                break
                
            cmd = task['cmd']
            desc = task.get('desc', tr('dialog_preparing'))
            self.log.emit(desc)
            task_duration = task.get('duration_ms', 0)
            
            try:
                self.process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    universal_newlines=True,
                    encoding='utf-8',
                    errors='replace',
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                )
            except Exception as e:
                fail_messages.append(f"{desc} - {tr('dialog_export_fail_title')}: {e}")
                continue

            time_pattern = re.compile(r"time=(\d+):(\d+):(\d+\.\d+)")
            last_err_lines = []
            
            while True:
                if not self.running:
                    try:
                        self.process.kill()
                    except:
                        pass
                    break
                    
                try:
                    line = self.process.stderr.readline()
                except Exception as e:
                    fail_messages.append(f"{desc} - {tr('status_error')}: {e}")
                    break
                    
                if not line and self.process.poll() is not None:
                    break
                
                if line:
                    stripped = line.strip()
                    if stripped:
                        last_err_lines.append(stripped)
                        if len(last_err_lines) > 20:
                            last_err_lines.pop(0)

                match = time_pattern.search(line)
                if match and total_duration_ms > 0:
                    h, m, s = match.groups()
                    current_ms = int(h) * 3600000 + int(m) * 60000 + float(s) * 1000
                    overall_progress_ms = completed_ms + current_ms
                    percent = int((overall_progress_ms / total_duration_ms) * 100)
                    self.progress.emit(min(99, percent))
            
            self.process.wait()
            if 'cleanup_file' in task and os.path.exists(task['cleanup_file']):
                try: os.remove(task['cleanup_file'])
                except: pass
                
            if self.process.returncode == 0 and self.running:
                success_count += 1
                if 'output' in task:
                    generated_files.append(task['output'])
            elif self.running:
                err_summary = "\n".join(l for l in last_err_lines[-5:] if not l.startswith("frame=") and not l.startswith("size="))
                if err_summary:
                    fail_messages.append(f"{desc} - {tr('status_error')}:\n{err_summary}")
                else:
                    fail_messages.append(f"{desc} - {tr('status_error')} (code: {self.process.returncode})")
            
            completed_ms += task_duration
        
        if not self.running:
            self.finished.emit(False, generated_files, tr("task_cancelled_user"))
        elif fail_messages:
            self.finished.emit(False, generated_files, "\n".join(fail_messages))
        else:
            self.progress.emit(100)
            self.finished.emit(True, generated_files, tr("task_all_complete"))

    def cancel(self):
        self.running = False
        if self.process:
            try:
                self.process.kill()
            except:
                pass


class _InlineEditEscFilter(QObject):
    """Handles Escape key on inline table QLineEdit to cancel without affecting main window shortcuts."""
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            self.main_window._close_active_cell_editor(commit=False)
            return True
        return super().eventFilter(obj, event)


class _TrackRowDelegate(QStyledItemDelegate):
    """Paints beveled 3D hover and warm gold selection highlight across the entire track row."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.hovered_row = -1

    def set_hovered_row(self, row):
        self.hovered_row = row

    def paint(self, painter, option, index):
        row = index.row()
        col = index.column()
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        is_hovered = (row == self.hovered_row)
        rect = option.rect

        painter.save()
        if is_selected:
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            grad.setColorAt(0.0, QColor("#564018"))
            grad.setColorAt(1.0, QColor("#3f2e10"))
            painter.fillRect(rect, grad)
            painter.setPen(QColor("#8c6b2a"))
            painter.drawLine(rect.left(), rect.top(), rect.right(), rect.top())
            painter.setPen(QColor("#e5b800"))
            painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())
            if col == 0:
                painter.fillRect(QRect(rect.left(), rect.top(), 3, rect.height()), QColor("#ffcc00"))
        elif is_hovered:
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            grad.setColorAt(0.0, QColor("#434343"))
            grad.setColorAt(1.0, QColor("#333333"))
            painter.fillRect(rect, grad)
            painter.setPen(QColor("#5e5e5e"))
            painter.drawLine(rect.left(), rect.top(), rect.right(), rect.top())
            painter.setPen(QColor("#1e1e1e"))
            painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())
        else:
            painter.fillRect(rect, QColor("#292929") if (row % 2 == 0) else QColor("#252525"))
        painter.restore()

        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        if col > 0:
            opt.rect = opt.rect.adjusted(4, 0, -4, 0)
        opt.state &= ~QStyle.StateFlag.State_Selected
        opt.state &= ~QStyle.StateFlag.State_HasFocus
        opt.state &= ~QStyle.StateFlag.State_MouseOver
        opt.backgroundBrush = Qt.BrushStyle.NoBrush
        if is_selected:
            opt.palette.setColor(opt.palette.ColorRole.Text, QColor("#ffffff"))
        elif is_hovered:
            opt.palette.setColor(opt.palette.ColorRole.Text, QColor("#f5f5f5"))
        super().paint(painter, opt, index)


class _TrackHoverFilter(QObject):
    """Tracks mouse movement over the tracks table viewport for whole-row hover feedback."""
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window

    def eventFilter(self, obj, event):
        etype = event.type()
        if etype == QEvent.Type.MouseMove:
            pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
            idx = self.main_window.tracks_table.indexAt(pos)
            self.main_window._set_track_hovered_row(idx.row() if idx.isValid() else -1)
        elif etype == QEvent.Type.Leave:
            self.main_window._set_track_hovered_row(-1)
        return super().eventFilter(obj, event)


class _TrackActionCellWidget(QWidget):
    """Transparent action container in the rightmost track column keeping row hover/click intact."""
    def __init__(self, main_window, row, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.row = row
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent; border: none;")

    def enterEvent(self, event):
        self.main_window._set_track_hovered_row(self.row)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.main_window._set_track_hovered_row(-1)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
            if 0 <= self.row < self.main_window.tracks_table.rowCount():
                self.main_window.tracks_table.selectRow(self.row)
        super().mousePressEvent(event)


class MainWindow(QMainWindow):
    COL_SELECT = 0
    COL_TYPE = 1
    COL_CODEC = 2
    COL_CHANNELS = 3
    COL_COPY = 4
    COL_LANG = 5
    COL_NAME = 6
    COL_ID = 7
    COL_DEFAULT = 8
    COL_FORCED = 9
    COL_ACTIONS = 10

    def __init__(self):
        super().__init__()
        init_language()
        self.setWindowTitle(tr("app_title"))
        icon_path = get_asset_path("icon.svg")
        self.setWindowIcon(QIcon(icon_path))
        
        # Apply Dark Mode to Windows Title Bar
        try:
            hwnd = self.winId()
            # 20 is DWMWA_USE_IMMERSIVE_DARK_MODE in Windows 11 (and newer Win 10)
            # 19 was used in older Win 10 versions. We try 20 first, then 19.
            DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            set_window_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
            rendering_policy = ctypes.c_int(1)
            result = set_window_attribute(int(hwnd), DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.byref(rendering_policy), ctypes.sizeof(rendering_policy))
            if result != 0:
                DWMWA_USE_IMMERSIVE_DARK_MODE_OLD = 19
                set_window_attribute(int(hwnd), DWMWA_USE_IMMERSIVE_DARK_MODE_OLD, ctypes.byref(rendering_policy), ctypes.sizeof(rendering_policy))
        except Exception:
            pass
        
        # Apply Modern Dark Theme
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QWidget {
                background-color: #2b2b2b;
                color: #ffffff;
                font-family: 'Segoe UI', sans-serif;
                font-size: 14px;
            }
            QPushButton {
                background-color: #3d3d3d;
                border: 1px solid #555555;
                border-radius: 5px;
                padding: 8px 16px;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #4d4d4d;
                border-color: #0078d7;
            }
            QPushButton:pressed {
                background-color: #252525;
            }
            QPushButton:disabled {
                background-color: #2b2b2b;
                border-color: #333333;
                color: #777777;
            }
            QLabel {
                color: #dddddd;
            }
            QSlider#playbackSlider::groove:horizontal {
                border: 1px solid #3d3d3d;
                height: 6px;
                background: #1e1e1e;
                margin: 2px 0;
                border-radius: 3px;
            }
            QSlider#playbackSlider::sub-page:horizontal {
                background: #6b6b6b;
                height: 2px;
                border-radius: 1px;
                margin: 4px 0;
            }
            QSlider#playbackSlider::handle:horizontal {
                background: white;
                border: 1px solid black;
                width: 12px;
                height: 12px;
                margin: -4px 0px;
                border-radius: 7px;
            }
            QSlider#playbackSlider::handle:horizontal:hover {
                background: skyblue;
            }
            QSlider#volumeSlider::groove:horizontal {
                height: 4px;
                background: #1e1e1e;
                margin: 0px 4px;
                border-radius: 2px;
            }
            QSlider#volumeSlider::sub-page:horizontal {
                background: gold;
                border-radius: 2px;
            }
            QSlider#volumeSlider::add-page:horizontal {
                background: transparent;
            }
            QSlider#volumeSlider::handle:horizontal {
                background: #ffffff;
                width: 12px;
                height: 12px;
                margin: -4px -4px;
                border-radius: 6px;
            }
            QSlider#volumeSlider::handle:horizontal:hover {
                background: skyblue;
            }
            QTableWidget {
                gridline-color: #777777;
                border: 1px solid #777777;
                margin-top: 4px;
                margin-bottom: 4px;
            }
            QTableWidget::item {
                border-right: 1px solid #777777;
                border-bottom: 1px solid #777777;
                padding: 2px;
            }
            QHeaderView::section {
                background-color: #3d3d3d;
                border: 1px solid #777777;
                font-weight: bold;
                padding-top: 2px;
                padding-bottom: 2px;
                padding-left: 4px;
                padding-right: 4px;
            }
            QListWidget {
                border: 1px solid #777777;
                background-color: #2b2b2b;
            }
            QListWidget::item {
                border-bottom: 1px solid #444444;
            }
            QListWidget::item:hover {
                background-color: #3d3d3d;
            }
            QListWidget::item:selected {
                background-color: #4f3b15;
                color: #ffffff;
                border-left: 4px solid #ffcc00;
                border-bottom: 1px solid #3c2d10;
            }
            QWidget#videoCanvas {
                background-color: black;
            }
        """)

        # MPV Player - initialized after video widget is ready
        self._mpv_prev_pause_state = True
        
        # UI Components
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)

        # Video Widget (MPV renders directly onto this native window)
        self.video_widget = ClickableVideoWidget(self.central_widget)
        self.video_widget.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors)
        self.video_widget.setAttribute(Qt.WidgetAttribute.WA_NativeWindow)
        # Prevent Qt from painting background to avoid flickering or theme interference
        self.video_widget.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.video_widget.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.video_widget.setMinimumSize(1344, 756)
        self.video_widget.setObjectName("videoCanvas")
        self.video_widget.setStyleSheet("QWidget#videoCanvas { background-color: #000000; }")
        # Ensure the stylesheet and custom painting are respected
        self.video_widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.video_widget.clicked.connect(self.toggle_play)
        self.video_widget.doubleClicked.connect(self.handle_video_double_click)
        self.video_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.video_widget.customContextMenuRequested.connect(self.show_context_menu)
        self.layout.addWidget(self.video_widget, stretch=1)

        # Initialize MPV with hardware-accelerated GPU rendering and memory optimizations
        mpv_kwargs = {
            'wid': str(int(self.video_widget.winId())),
            'hwdec': 'auto-safe',
            'vo': 'gpu',
            'keep_open': 'yes',
            'osd_level': 0,
            'cursor_autohide': 'no',
            'input_cursor': 'no',
            'input_default_bindings': 'no',
            'input_vo_keyboard': 'no',
            'sub_shadow_offset': 2,
            'sub_shadow_color': '#000000',
            'sub_border_size': 2,
            # Memory & Resource Optimization: prevent massive demuxer RAM cache bloat
            'demuxer_max_bytes': 64 * 1024 * 1024,      # RAM cache capped at 64MB (default can be 150MB~1GB)
            'demuxer_max_back_bytes': 32 * 1024 * 1024, # Rewind cache capped at 32MB
            'demuxer_readahead_secs': 5,                # Read-ahead duration 5s
            'hr_seek': 'yes',                           # Precise seek
        }
        if sys.platform == "win32":
            mpv_kwargs['gpu_context'] = 'd3d11'

        self.player = mpv.MPV(**mpv_kwargs)
        self.player.volume = 100

        # Timer for polling MPV state (optimized to 100ms / 10fps for minimal CPU overhead)
        self._mpv_timer = QTimer(self)
        self._mpv_timer.setInterval(100)
        self._mpv_timer.timeout.connect(self._mpv_poll)
        self._mpv_timer.start()

        # Top Panel Container (for fullscreen hover display)
        self.top_panel = QWidget(self.central_widget)
        self.top_panel.setStyleSheet("background-color: rgba(0, 0, 0, 180);")
        self.top_panel.hide()
        self.top_panel_layout = QHBoxLayout(self.top_panel)
        self.top_panel_layout.setContentsMargins(10, 10, 10, 10)
        self.top_title_label = QLabel("")
        self.top_title_label.setStyleSheet("color: white; font-size: 16px; font-weight: bold; background: transparent;")
        self.top_panel_layout.addWidget(self.top_title_label)

        # Bottom Panel Container
        self.bottom_panel = QWidget()
        self.bottom_panel_layout = QVBoxLayout(self.bottom_panel)
        self.bottom_panel_layout.setContentsMargins(0, 0, 0, 0)
        self.bottom_panel_layout.setSpacing(4)
        
        # Timeline Slider
        self.slider = SeekSlider(Qt.Orientation.Horizontal)
        self.slider.setObjectName("playbackSlider")
        self.slider.setRange(0, 0)
        self.slider.sliderMoved.connect(self.set_position)
        self.slider.sliderPressed.connect(self.slider_pressed)
        self.slider.sliderReleased.connect(self.slider_released)
        self.bottom_panel_layout.addWidget(self.slider)

        # Thumbnail setup
        self.thumbnail_thread = ThumbnailGrabberThread(self)
        self.thumbnail_thread.thumbnail_ready.connect(self.on_thumbnail_ready)
        self.thumbnail_thread.start()
        
        self.thumbnail_tooltip = ThumbnailTooltip(self)

        self.slider.hover_time_changed.connect(self.on_slider_hovered)
        self.slider.hover_left.connect(self.on_slider_leave)

        # Time Labels and Controls Layout
        self.controls_layout = QHBoxLayout()
        self.bottom_panel_layout.addLayout(self.controls_layout)

        # Pre Frame Button (1 Frame Back)
        self.pre_frame_icon = get_asset_icon("pre_frame.svg")
        self.pre_frame_button = QPushButton()
        self.pre_frame_button.setIcon(self.pre_frame_icon)
        self.pre_frame_button.setIconSize(QSize(42, 36))
        self.pre_frame_button.setFixedSize(42, 36)
        self.pre_frame_button.setStyleSheet("background-color: transparent; border: none;")
        self.pre_frame_button.setToolTip(tr("tooltip_pre_frame"))
        self.pre_frame_button.clicked.connect(self.step_backward)
        self.pre_frame_button.setEnabled(False)
        self.controls_layout.addWidget(self.pre_frame_button)

        # Previous Keyframe Button (replaces 5s Rewind button)
        self.rewind_icon = get_asset_icon("rewind.svg")
        self.rewind_button = QPushButton()
        self.rewind_button.setIcon(self.rewind_icon)
        self.rewind_button.setIconSize(QSize(42, 36))
        self.rewind_button.setFixedSize(42, 36)
        self.rewind_button.setStyleSheet("background-color: transparent; border: none;")
        self.rewind_button.setToolTip(tr("tooltip_rewind"))
        self.rewind_button.clicked.connect(self.jump_prev_keyframe)
        self.rewind_button.setEnabled(False)
        self.controls_layout.addWidget(self.rewind_button)

        # Play/Pause Button
        self.play_icon = get_asset_icon("play.svg")
        self.pause_icon = get_asset_icon("pause.svg")
        self.play_button = QPushButton()
        self.play_button.setIcon(self.play_icon)
        self.play_button.setIconSize(QSize(42, 36))
        self.play_button.setFixedSize(42, 36)
        self.play_button.setStyleSheet("background-color: transparent; border: none;")
        self.play_button.setToolTip(tr("tooltip_play_or_open"))
        self.play_button.clicked.connect(self.toggle_play)
        self.play_button.setEnabled(True) # 빈 상태일 때 눌러서 파일 열 수 있게 활성화 유지
        self.controls_layout.addWidget(self.play_button)

        # Stop Button
        self.stop_icon = get_asset_icon("stop.svg")
        self.stop_button = QPushButton()
        self.stop_button.setIcon(self.stop_icon)
        self.stop_button.setIconSize(QSize(42, 36))
        self.stop_button.setFixedSize(42, 36)
        self.stop_button.setStyleSheet("background-color: transparent; border: none;")
        self.stop_button.setToolTip(tr("tooltip_stop"))
        self.stop_button.clicked.connect(self.stop_and_clear)
        self.stop_button.setEnabled(False) # 비활성화 기본값
        self.controls_layout.addWidget(self.stop_button)

        # Next Keyframe Button (replaces 5s Fast Forward button)
        self.fast_forward_icon = get_asset_icon("fast_forward.svg")
        self.fast_forward_button = QPushButton()
        self.fast_forward_button.setIcon(self.fast_forward_icon)
        self.fast_forward_button.setIconSize(QSize(42, 36))
        self.fast_forward_button.setFixedSize(42, 36)
        self.fast_forward_button.setStyleSheet("background-color: transparent; border: none;")
        self.fast_forward_button.setToolTip(tr("tooltip_fast_forward"))
        self.fast_forward_button.clicked.connect(self.jump_next_keyframe)
        self.fast_forward_button.setEnabled(False)
        self.controls_layout.addWidget(self.fast_forward_button)

        # Next Frame Button
        self.next_frame_icon = get_asset_icon("next_frame.svg")
        self.next_frame_button = QPushButton()
        self.next_frame_button.setIcon(self.next_frame_icon)
        self.next_frame_button.setIconSize(QSize(42, 36))
        self.next_frame_button.setFixedSize(42, 36)
        self.next_frame_button.setStyleSheet("background-color: transparent; border: none;")
        self.next_frame_button.setToolTip(tr("tooltip_next_frame"))
        self.next_frame_button.clicked.connect(self.step_forward)
        self.next_frame_button.setEnabled(False)
        self.controls_layout.addWidget(self.next_frame_button)

        # Open File Button
        self.open_icon = get_asset_icon("open.svg")
        self.open_button = QPushButton()
        self.open_button.setIcon(self.open_icon)
        self.open_button.setIconSize(QSize(42, 36))
        self.open_button.setFixedSize(42, 36)
        self.open_button.setStyleSheet("background-color: transparent; border: none;")
        self.open_button.setToolTip(tr("tooltip_open"))
        self.open_button.clicked.connect(self.open_file)
        self.controls_layout.addWidget(self.open_button)

        # Time Label
        self.time_label = QLabel("00:00:00 / 00:00:00")
        self.controls_layout.addWidget(self.time_label)
        
        # Volume Button & Slider
        self.volume_icon = get_asset_icon("volume_max.svg")
        self.volume_mute_icon = get_asset_icon("volume_mute.svg")
        self.volume_button = QPushButton()
        self.volume_button.setIcon(self.volume_icon)
        self.volume_button.setIconSize(QSize(24, 24))
        self.volume_button.setFixedSize(30, 30)
        self.volume_button.setStyleSheet("background-color: transparent; border: none;")
        self.volume_button.setToolTip(tr("tooltip_mute"))
        self.volume_button.setProperty("hover_color", "red")
        self.volume_button.clicked.connect(self.toggle_mute)
        self.controls_layout.addWidget(self.volume_button)
        
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setObjectName("volumeSlider")
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        self.volume_slider.setFixedWidth(80)
        self.volume_slider.valueChanged.connect(self.set_volume)
        self.controls_layout.addWidget(self.volume_slider)
        
        # Spacer
        self.controls_layout.addStretch()

        # Cut Controls
        self.start_time = 0
        self.end_time = 0
        self.segments = [] # List of (start, end)
        
        self.start_icon = get_asset_icon("start_point.svg")
        self.set_start_btn = QPushButton()
        self.set_start_btn.setIcon(self.start_icon)
        self.set_start_btn.setIconSize(QSize(42, 36))
        self.set_start_btn.setFixedSize(42, 36)
        self.set_start_btn.setStyleSheet("background-color: transparent; border: none;")
        self.set_start_btn.setToolTip(tr("tooltip_set_start"))
        self.set_start_btn.setProperty("hover_color", "gold")
        self.set_start_btn.setEnabled(False)
        self.set_start_btn.clicked.connect(self.set_start_mark)
        self.controls_layout.addWidget(self.set_start_btn)
        
        self.end_icon = get_asset_icon("end_point.svg")
        self.set_end_btn = QPushButton()
        self.set_end_btn.setIcon(self.end_icon)
        self.set_end_btn.setIconSize(QSize(42, 36))
        self.set_end_btn.setFixedSize(42, 36)
        self.set_end_btn.setStyleSheet("background-color: transparent; border: none;")
        self.set_end_btn.setToolTip(tr("tooltip_set_end"))
        self.set_end_btn.setProperty("hover_color", "gold")
        self.set_end_btn.setEnabled(False)
        self.set_end_btn.clicked.connect(self.set_end_mark)
        self.controls_layout.addWidget(self.set_end_btn)

        self.move_start_point_icon = get_asset_icon("move_start_point.svg")
        self.move_start_point_btn = QPushButton()
        self.move_start_point_btn.setIcon(self.move_start_point_icon)
        self.move_start_point_btn.setIconSize(QSize(42, 36))
        self.move_start_point_btn.setFixedSize(42, 36)
        self.move_start_point_btn.setStyleSheet("background-color: transparent; border: none;")
        self.move_start_point_btn.setToolTip(tr("tooltip_jump_start"))
        self.move_start_point_btn.setProperty("hover_color", "gold")
        self.move_start_point_btn.clicked.connect(self.jump_to_start)
        self.move_start_point_btn.setEnabled(False)
        self.controls_layout.addWidget(self.move_start_point_btn)
        
        self.move_end_point_icon = get_asset_icon("move_end_point.svg")
        self.move_end_point_btn = QPushButton()
        self.move_end_point_btn.setIcon(self.move_end_point_icon)
        self.move_end_point_btn.setIconSize(QSize(42, 36))
        self.move_end_point_btn.setFixedSize(42, 36)
        self.move_end_point_btn.setStyleSheet("background-color: transparent; border: none;")
        self.move_end_point_btn.setToolTip(tr("tooltip_jump_end"))
        self.move_end_point_btn.setProperty("hover_color", "gold")
        self.move_end_point_btn.clicked.connect(self.jump_to_end)
        self.move_end_point_btn.setEnabled(False)
        self.controls_layout.addWidget(self.move_end_point_btn)

        self.inverse_btn = QPushButton()
        self.inverse_btn.setIcon(get_asset_icon("select_inverse.svg"))
        self.inverse_btn.setIconSize(QSize(42, 36))
        self.inverse_btn.setFixedSize(42, 36)
        self.inverse_btn.setStyleSheet("background-color: transparent; border: none;")
        self.inverse_btn.setToolTip(tr("tooltip_inverse"))
        self.inverse_btn.setProperty("hover_color", "gold")
        self.inverse_btn.setEnabled(False)
        self.inverse_btn.clicked.connect(self.inverse_segments)
        self.controls_layout.addWidget(self.inverse_btn)

        self.clear_btn = QPushButton()
        self.clear_btn.setIcon(get_asset_icon("deselect.svg"))
        self.clear_btn.setIconSize(QSize(42, 36))
        self.clear_btn.setFixedSize(42, 36)
        self.clear_btn.setStyleSheet("background-color: transparent; border: none;")
        self.clear_btn.setToolTip(tr("tooltip_clear"))
        self.clear_btn.setProperty("hover_color", "gold")
        self.clear_btn.setEnabled(False)
        self.clear_btn.clicked.connect(self.clear_segments)
        self.controls_layout.addWidget(self.clear_btn)

        self.screenshot_btn = QPushButton()
        self.screenshot_btn.setIcon(get_asset_icon("screen_shot.svg"))
        self.screenshot_btn.setIconSize(QSize(42, 36))
        self.screenshot_btn.setFixedSize(42, 36)
        self.screenshot_btn.setStyleSheet("background-color: transparent; border: none;")
        self.screenshot_btn.setToolTip(tr("tooltip_screenshot"))
        self.screenshot_btn.setProperty("hover_color", "gold")
        self.screenshot_btn.setEnabled(False)
        self.screenshot_btn.clicked.connect(self.take_screenshot)
        self.controls_layout.addWidget(self.screenshot_btn)
        self.controls_layout.addSpacing(30)

        check_path = get_asset_path("check_white.svg")
        self.merge_checkbox = QCheckBox(tr("merge_checkbox"))
        self.merge_checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
        self.merge_checkbox.setStyleSheet(f"""
            QCheckBox {{
                background: transparent;
                color: #ffffff;
                spacing: 6px;
            }}
            QCheckBox:disabled {{
                color: #9e9e9e;
            }}
            QCheckBox::indicator {{
                width: 13px;
                height: 13px;
                background-color: transparent;
                border: 1px solid white;
                border-radius: 2px;
            }}
            QCheckBox::indicator:hover {{
                border: 1px solid #aaa;
            }}
            QCheckBox::indicator:checked {{
                border: 1px solid white;
                image: url("{check_path.replace(chr(92), '/')}");
            }}
            QCheckBox::indicator:disabled {{
                border: 1px solid #777777;
                background-color: transparent;
            }}
            QCheckBox::indicator:disabled:checked {{
                border: 1px solid #777777;
                image: url("{check_path.replace(chr(92), '/')}");
            }}
        """)
        self.merge_checkbox.setEnabled(False)
        self.controls_layout.addWidget(self.merge_checkbox)

        self.export_btn = ExportButton(tr("btn_export"))
        self.export_btn.clicked.connect(self.export_video)
        self.export_btn.setEnabled(False)
        self.controls_layout.addWidget(self.export_btn)

        # Add Horizontal Line Separator
        self.separator = QFrame()
        self.separator.setFrameShape(QFrame.Shape.HLine)
        self.separator.setFrameShadow(QFrame.Shadow.Sunken)
        self.separator.setStyleSheet("background-color: #3d3d3d;")
        self.bottom_panel_layout.addWidget(self.separator)

        # Tracks Table Widget Header
        self.tracks_header_layout = QHBoxLayout()
        self.tracks_header_layout.setContentsMargins(0, 0, 0, 0)
        
        self.tracks_label = QLabel(tr("label_tracks"))
        self.tracks_label.setStyleSheet("color: gold; font-weight: bold; margin-top: 4px; margin-bottom: 4px;")
        self.tracks_header_layout.addWidget(self.tracks_label)
        
        self.tracks_header_layout.addStretch()
        
        assets_dir = ASSETS_DIR
        
        self.btn_maximize = QPushButton()
        self.btn_maximize.setFixedSize(20, 20)
        self.btn_maximize.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_maximize.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/max_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/max_screen_hover.svg); }}")
        self.btn_maximize.setToolTip(tr("tooltip_maximize"))
        self.btn_maximize.clicked.connect(self.toggle_maximized)
        self.tracks_header_layout.addWidget(self.btn_maximize)
        
        self.btn_fullscreen = QPushButton()
        self.btn_fullscreen.setFixedSize(20, 20)
        self.btn_fullscreen.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fullscreen.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/full_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/full_screen_hover.svg); }}")
        self.btn_fullscreen.setToolTip(tr("tooltip_fullscreen"))
        self.btn_fullscreen.clicked.connect(self.toggle_true_fullscreen)
        self.tracks_header_layout.addWidget(self.btn_fullscreen)
        
        self.bottom_panel_layout.addLayout(self.tracks_header_layout)
        
        self.tracks_table = QTableWidget(0, 11)
        self.tracks_table.setHorizontalHeaderLabels([
            tr("col_select"), tr("col_type"), tr("col_codec"), tr("col_channels"),
            tr("col_copy"), tr("col_lang"), tr("col_name"), tr("col_id"),
            tr("col_default"), tr("col_forced"), ""
        ])
        
        # Header configuration
        header = self.tracks_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        self.tracks_table.verticalHeader().setVisible(False)
        self.tracks_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tracks_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tracks_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tracks_table.setShowGrid(True)
        self.tracks_table.setMouseTracking(True)
        self.tracks_table.viewport().setMouseTracking(True)
        self.tracks_table.setColumnWidth(self.COL_SELECT, 24) # 체크박스 중앙 정렬용 적절한 폭
        header.setSectionResizeMode(self.COL_SELECT, QHeaderView.ResizeMode.Fixed)
        self._fit_tracks_table_columns()
        self.tracks_table.verticalHeader().setDefaultSectionSize(28)

        self.track_row_delegate = _TrackRowDelegate(self.tracks_table)
        self.tracks_table.setItemDelegate(self.track_row_delegate)
        self.track_hover_filter = _TrackHoverFilter(self, self.tracks_table.viewport())
        self.tracks_table.viewport().installEventFilter(self.track_hover_filter)
        
        self._updating_all_tracks = False
        
        self.header_checkbox = QCheckBox(header.viewport())
        self.header_checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header_checkbox.stateChanged.connect(self.toggle_all_tracks)
        
        header.setSectionsClickable(True)
        header.sectionClicked.connect(self.on_header_clicked)
        
        # Keep checkbox positioned correctly when resizing or scrolling
        header.sectionResized.connect(self.update_header_widgets_geometry)
        self.tracks_table.horizontalScrollBar().valueChanged.connect(self.update_header_widgets_geometry)
        
        # Schedule initial positioning
        QTimer.singleShot(50, self.update_header_widgets_geometry)
        
        self.tracks_table.itemChanged.connect(self.on_track_item_changed)
        self.tracks_table.cellDoubleClicked.connect(self.on_track_cell_double_clicked)
        self.tracks_table.itemSelectionChanged.connect(lambda: self.tracks_table.viewport().update())
        self.tracks_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tracks_table.customContextMenuRequested.connect(self.show_tracks_context_menu)
        
        self.tracks_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        
        # 동적 흰색 체크박스 SVG 아이콘 생성 (이미 존재하거나 읽기 전용 폴더일 경우 건너뜀)
        check_path = get_asset_path("check_white.svg")
        if not os.path.exists(check_path):
            try:
                with open(check_path, "w", encoding="utf-8") as f:
                    f.write('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M5 13L9 17L19 7" stroke="white" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>')
            except OSError:
                pass
            
        self.tracks_table.setStyleSheet(f"""
            QTableWidget {{
                background-color: #262626;
                gridline-color: #4a4a4a;
                border: 1px solid #666666;
                outline: none;
            }}
            QTableWidget::item {{
                background-color: transparent;
                border: none;
                padding: 0px;
                color: #e8e8e8;
            }}
            QTableWidget::item:selected, QTableWidget::item:selected:active, QTableWidget::item:selected:!active {{
                background-color: transparent;
                color: #ffffff;
            }}
            QTableWidget::item:focus {{ outline: none; border: none; }}
            QTableWidget::indicator {{
                width: 13px; height: 13px;
                background-color: transparent;
                border: 1px solid white;
                border-radius: 2px;
                margin-left: 7px;
            }}
            QTableWidget::indicator:checked {{
                image: url("{check_path.replace(chr(92), '/')}");
            }}
            QTableWidget::indicator:hover {{
                border: 1px solid #aaa;
            }}
        """)
        
        self.header_checkbox.setStyleSheet(f"""
            QCheckBox {{
                background: transparent;
            }}
            QCheckBox::indicator {{
                width: 13px; height: 13px;
                background-color: transparent;
                border: 1px solid white;
                border-radius: 2px;
                margin-left: 10px;
            }}
            QCheckBox::indicator:checked {{
                image: url("{check_path.replace(chr(92), '/')}");
            }}
            QCheckBox::indicator:hover {{
                border: 1px solid #aaa;
            }}
        """)
        
        # Increase height to show more rows comfortably
        self.tracks_table.setFixedHeight(140)
        self.bottom_panel_layout.addWidget(self.tracks_table)

        # Add Horizontal Line Separator 2
        self.separator2 = QFrame()
        self.separator2.setFrameShape(QFrame.Shape.HLine)
        self.separator2.setFrameShadow(QFrame.Shadow.Sunken)
        self.separator2.setStyleSheet("background-color: #3d3d3d; margin-top: 4px; margin-bottom: 4px;")
        self.bottom_panel_layout.addWidget(self.separator2)

        # Bottom Lists Layout (Horizontal Split)
        self.bottom_lists_layout = QHBoxLayout()
        self.bottom_panel_layout.addLayout(self.bottom_lists_layout)

        # --- Left: Segments List Widget ---
        self.segments_layout = QVBoxLayout()
        self.segments_label = QLabel(tr("label_segments"))
        self.segments_label.setStyleSheet("color: gold; font-weight: bold; margin-top: 4px; margin-bottom: 4px;")
        self.segments_layout.addWidget(self.segments_label)
        
        self.segments_list = QListWidget()
        self.segments_list.setFixedHeight(75)
        self.segments_list.itemDoubleClicked.connect(self.seek_to_segment)
        
        self.delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.segments_list)
        self.delete_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.delete_shortcut.activated.connect(self.delete_selected_segment)
        
        self.segments_layout.addWidget(self.segments_list)
        self.bottom_lists_layout.addLayout(self.segments_layout)

        # --- Right: Multi-Merge Queue Widget ---
        self.merge_queue_layout = QVBoxLayout()
        self.merge_queue_label = QLabel(tr("label_merge_queue"))
        self.merge_queue_label.setStyleSheet("color: gold; font-weight: bold; margin-top: 4px; margin-bottom: 4px;")
        self.merge_queue_layout.addWidget(self.merge_queue_label)
        
        self.merge_queue_list = QListWidget()
        self.merge_queue_list.setFixedHeight(75)
        self.merge_queue_list.itemDoubleClicked.connect(self.play_multi_merge_item)
        self.merge_queue_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.merge_queue_list.model().rowsMoved.connect(self.sync_merge_queue)
        
        self.merge_delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.merge_queue_list)
        self.merge_delete_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.merge_delete_shortcut.activated.connect(self.delete_merge_queue_item)
        
        self.merge_queue_layout.addWidget(self.merge_queue_list)
        self.bottom_lists_layout.addLayout(self.merge_queue_layout)
        
        # Add the entire bottom panel to the main layout
        self.layout.addWidget(self.bottom_panel)
        
        # StatusBar Override: move inside bottom_panel to prevent QMainWindow gray artifacts
        self.setStatusBar(None)
        status_separator = QFrame(self.bottom_panel)
        status_separator.setFrameShape(QFrame.Shape.HLine)
        status_separator.setFixedHeight(1)
        status_separator.setStyleSheet("background-color: #555555;")
        self.bottom_panel_layout.addWidget(status_separator)
        self.custom_status_bar = QStatusBar(self.bottom_panel)
        self.bottom_panel_layout.addWidget(self.custom_status_bar)
        self.statusBar = lambda: self.custom_status_bar

        self.statusBar().showMessage(tr("status_ready"))
        self.statusBar().setStyleSheet("color: #cccccc; font-size: 12px;")
        self.statusBar().setMinimumHeight(20)

        self.setup_shortcuts()
        
        self._is_true_fullscreen = False
        QApplication.instance().installEventFilter(self)

        self.file_path = ""
        self.is_slider_pressed = False
        self._was_playing_before_slider = False
        self.is_multi_merge_mode = False
        self.multi_merge_files = []
        self.multi_merge_play_idx = -1
        self.keyframe_index = None
        self._last_polled_pos_ms = -1
        self._pending_seek_ms = None
        self._pending_seek_ts = 0.0
        self.track_entries = []
        self._track_uid_seq = 0
        self._tracks_reordered_or_edited = False
        self._active_cell_editor = None
        
        # Setup Hover Filter Class with QPixmap Colorization
        class IconColorizeHoverFilter(QObject):
            def eventFilter(self, obj, event):
                if event.type() == QEvent.Type.Enter:
                    current_icon = obj.icon()
                    if current_icon.isNull():
                        return super().eventFilter(obj, event)
                    
                    obj._icon_normal_backup = current_icon
                    
                    size = obj.iconSize()
                    if size.isEmpty(): size = QSize(42, 36)
                    
                    pm = current_icon.pixmap(size)
                    painter = QPainter(pm)
                    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
                    
                    fill_color = obj.property("hover_color")
                    if not fill_color: fill_color = "skyblue"
                    
                    painter.fillRect(pm.rect(), QColor(fill_color))
                    painter.end()
                    
                    obj.setIcon(QIcon(pm))
                    
                elif event.type() == QEvent.Type.Leave:
                    if hasattr(obj, '_icon_normal_backup'):
                        obj.setIcon(obj._icon_normal_backup)
                
                return super().eventFilter(obj, event)
                
        self.icon_hover_filter = IconColorizeHoverFilter(self)
        
        for child in self.findChildren(QPushButton):
            if child.styleSheet() and "transparent" in child.styleSheet():
                child.installEventFilter(self.icon_hover_filter)
        
        # Enable Drag and Drop (Handled by Global Filter in main.py)
        self.setAcceptDrops(True)
        self._is_centered = False

        self.retranslate_ui()

    def change_language(self, lang_code):
        if set_current_language(lang_code):
            self.retranslate_ui()
            self.statusBar().showMessage(tr("status_lang_changed", lang=SUPPORTED_LANGUAGES.get(lang_code, lang_code)))

    def retranslate_ui(self):
        # 1. Window Title
        if getattr(self, 'file_path', None):
            self.setWindowTitle(tr("app_title_file", name=os.path.basename(self.file_path)))
        elif getattr(self, 'is_multi_merge_mode', False):
            if hasattr(self, 'multi_merge_files') and len(self.multi_merge_files) > 0 and getattr(self, 'multi_merge_play_idx', -1) >= 0:
                self.setWindowTitle(tr("multi_merge_title_idx", curr=self.multi_merge_play_idx+1, total=len(self.multi_merge_files)))
            else:
                self.setWindowTitle(tr("multi_merge_title"))
        else:
            self.setWindowTitle(tr("app_title"))
            
        # 2. Tooltips - Playback controls
        self.pre_frame_button.setToolTip(tr("tooltip_pre_frame"))
        self.rewind_button.setToolTip(tr("tooltip_rewind"))
        self.stop_button.setToolTip(tr("tooltip_stop"))
        self.fast_forward_button.setToolTip(tr("tooltip_fast_forward"))
        self.next_frame_button.setToolTip(tr("tooltip_next_frame"))
        self.open_button.setToolTip(tr("tooltip_open"))
        self.set_start_btn.setToolTip(tr("tooltip_set_start"))
        self.set_end_btn.setToolTip(tr("tooltip_set_end"))
        self.move_start_point_btn.setToolTip(tr("tooltip_jump_start"))
        self.move_end_point_btn.setToolTip(tr("tooltip_jump_end"))
        self.inverse_btn.setToolTip(tr("tooltip_inverse"))
        self.clear_btn.setToolTip(tr("tooltip_clear"))
        self.screenshot_btn.setToolTip(tr("tooltip_screenshot"))
        self.btn_maximize.setToolTip(tr("tooltip_maximize"))
        self.btn_fullscreen.setToolTip(tr("tooltip_fullscreen"))
        
        # Play / Volume dynamic tooltips
        is_playing = False
        try:
            is_playing = not (self.player.pause if self.player.pause is not None else True)
        except: pass
        
        if is_playing:
            self.play_button.setToolTip(tr("tooltip_pause"))
        elif getattr(self, 'file_path', None) or getattr(self, 'is_multi_merge_mode', False):
            self.play_button.setToolTip(tr("tooltip_play"))
        else:
            self.play_button.setToolTip(tr("tooltip_play_or_open"))
            
        is_muted = False
        try:
            is_muted = getattr(self.player, 'mute', False)
        except: pass
        self.volume_button.setToolTip(tr("tooltip_unmute") if is_muted else tr("tooltip_mute"))
        
        # 3. Labels & Checkbox & Export Button
        self.merge_checkbox.setText(tr("merge_checkbox"))
        if getattr(self, 'is_multi_merge_mode', False):
            self.export_btn.setText(tr("btn_start_merge"))
            self.segments_label.setText(f"{tr('label_segments')}{tr('label_segments_merge_disabled')}")
        else:
            self.export_btn.setText(tr("btn_export"))
            self.segments_label.setText(tr("label_segments"))
            
        self.tracks_label.setText(tr("label_tracks"))
        self.merge_queue_label.setText(tr("label_merge_queue"))
        
        # 4. Tracks Table Headers
        self.tracks_table.setHorizontalHeaderLabels([
            tr("col_select"),
            tr("col_type"),
            tr("col_codec"),
            tr("col_channels"),
            tr("col_copy"),
            tr("col_lang"),
            tr("col_name"),
            tr("col_id"),
            tr("col_default"),
            tr("col_forced"),
            ""
        ])
        self._fit_tracks_table_columns()
        
        # Update Table item texts & row action buttons
        if getattr(self, 'track_entries', None):
            cur_row = self.tracks_table.currentRow()
            self._render_tracks_table(select_row=cur_row if 0 <= cur_row < len(self.track_entries) else None)
                
        # 5. Segments List
        self.update_segments_list()
        
        # 6. Merge Queue items tooltips
        for row in range(self.merge_queue_list.count()):
            item = self.merge_queue_list.item(row)
            w = self.merge_queue_list.itemWidget(item)
            if w and hasattr(w, 'btn_up'):
                w.btn_up.setToolTip(tr("tooltip_item_up"))
                w.btn_down.setToolTip(tr("tooltip_item_down"))
                w.btn_delete.setToolTip(tr("tooltip_item_delete"))

    def on_slider_hovered(self, val, global_pos):
        if not hasattr(self, 'file_path') or not self.file_path or self._mpv_dur_ms() <= 0:
            return
            
        duration = self._mpv_dur_ms()
        val_range = self.slider.maximum() - self.slider.minimum()
        if val_range <= 0: return
        
        fraction = val / val_range
        time_msec = int(duration * fraction)
        
        time_str = QTime(0, 0, 0).addMSecs(max(0, time_msec)).toString("hh:mm:ss")
        
        tip_w = self.thumbnail_tooltip.width()
        tip_h = self.thumbnail_tooltip.height()
        
        x = global_pos.x() - tip_w // 2
        y_offset = 30
        y = global_pos.y() - tip_h - y_offset
        
        self.thumbnail_tooltip.time_label.setText(time_str)
        self.thumbnail_tooltip.move(x, y)
        if not self.thumbnail_tooltip.isVisible():
            self.thumbnail_tooltip.show()
            
        if self.file_path:
            # 캐시에 이미 있으면 즉시 렌더링, 없을 때만 백그라운드 요청
            cached_data = self.thumbnail_thread.get_cached(self.file_path, time_msec)
            if cached_data is not None:
                self.on_thumbnail_ready(time_msec, cached_data)
            else:
                self.thumbnail_thread.request_thumbnail(self.file_path, time_msec)

    def on_thumbnail_ready(self, time_msec, img_data):
        if not hasattr(self, 'thumbnail_tooltip') or not self.thumbnail_tooltip.isVisible():
            return
            
        qimg = QImage()
        if qimg.loadFromData(img_data) and not qimg.isNull():
            # FFmpeg에서 이미 288폭으로 최적 출력되었으므로 고비용 소프트웨어 스케일링 생략
            self.thumbnail_tooltip.img_label.setPixmap(QPixmap.fromImage(qimg))

    def on_slider_leave(self):
        if hasattr(self, 'thumbnail_tooltip'):
            self.thumbnail_tooltip.hide()
        if hasattr(self, 'thumbnail_thread'):
            self.thumbnail_thread.clear_queue()

    def setup_shortcuts(self):
        self.app_shortcuts = []
        def add_shortcut(key, func):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
            shortcut.activated.connect(func)
            self.app_shortcuts.append(shortcut)
            
        add_shortcut(Qt.Key.Key_Left, self.jump_prev_keyframe)
        add_shortcut(Qt.Key.Key_Right, self.jump_next_keyframe)
        add_shortcut("Shift+Left", self.skip_backward)
        add_shortcut("Shift+Right", self.skip_forward)
        add_shortcut(Qt.Key.Key_Up, self.volume_up)
        add_shortcut(Qt.Key.Key_Down, self.volume_down)
        add_shortcut(Qt.Key.Key_M, self.toggle_mute)
        add_shortcut(Qt.Key.Key_F, self.step_forward)
        add_shortcut(Qt.Key.Key_D, self.step_backward)
        add_shortcut(Qt.Key.Key_BracketLeft, self.set_start_mark)
        add_shortcut(Qt.Key.Key_BracketRight, self.set_end_mark)
        add_shortcut(Qt.Key.Key_Comma, self.jump_to_start)
        add_shortcut(Qt.Key.Key_Period, self.jump_to_end)
        add_shortcut(Qt.Key.Key_Space, self.toggle_play)
        add_shortcut(Qt.Key.Key_Escape, self.stop_playback)
        add_shortcut(Qt.Key.Key_F8, self.take_screenshot)
        
        alt_enter = QShortcut(QKeySequence("Alt+Return"), self)
        alt_enter.setContext(Qt.ShortcutContext.ApplicationShortcut)
        alt_enter.activated.connect(self.toggle_true_fullscreen)
        
        alt_enter2 = QShortcut(QKeySequence("Alt+Enter"), self)
        alt_enter2.setContext(Qt.ShortcutContext.ApplicationShortcut)
        alt_enter2.activated.connect(self.toggle_true_fullscreen)
        
        # Enter key in fullscreen mode returns to normal mode
        enter_shortcut = QShortcut(QKeySequence("Return"), self)
        enter_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        enter_shortcut.activated.connect(self.exit_fullscreen_on_enter)
        self.app_shortcuts.append(enter_shortcut)
        
        enter2_shortcut = QShortcut(QKeySequence("Enter"), self)
        enter2_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        enter2_shortcut.activated.connect(self.exit_fullscreen_on_enter)
        self.app_shortcuts.append(enter2_shortcut)

    def _set_shortcuts_enabled(self, enabled):
        for sc in getattr(self, 'app_shortcuts', []):
            sc.setEnabled(bool(enabled))
        
    def exit_fullscreen_on_enter(self):
        if self._is_true_fullscreen:
            self.toggle_true_fullscreen()

    def eventFilter(self, obj, event):
        etype = event.type()
        active_ed = getattr(self, '_active_cell_editor', None)
        if active_ed and not active_ed.get("done"):
            editor = active_ed.get("editor")
            if etype == QEvent.Type.MouseButtonPress and editor is not None:
                if isinstance(obj, QWidget) and obj is not editor and not editor.isAncestorOf(obj):
                    gpos = (
                        event.globalPosition().toPoint()
                        if hasattr(event, "globalPosition")
                        else (event.globalPos() if hasattr(event, "globalPos") else QCursor.pos())
                    )
                    ed_rect = QRect(editor.mapToGlobal(QPoint(0, 0)), editor.size())
                    if not ed_rect.contains(gpos):
                        self._close_active_cell_editor(commit=True)
            elif etype == QEvent.Type.WindowDeactivate:
                self._close_active_cell_editor(commit=True)

        if self._is_true_fullscreen and etype == QEvent.Type.MouseMove:
            if hasattr(event, "globalPosition"):
                global_pos = event.globalPosition().toPoint()
            else:
                global_pos = event.globalPos() if hasattr(event, "globalPos") else QCursor.pos()
                
            y = global_pos.y()
            screen = QApplication.primaryScreen()
            if screen:
                screen_h = screen.geometry().height()
                
                # --- Bottom Panel ---
                if self.bottom_panel.isHidden() and self._is_true_fullscreen:
                    if y > screen_h * 0.90:
                        self.bottom_panel.show()
                        self.central_widget.updateGeometry()
                        self.update()
                        
                elif not self.bottom_panel.isHidden() and self._is_true_fullscreen:
                    top_left = self.bottom_panel.mapToGlobal(QPoint(0, 0))
                    panel_rect = QRect(top_left, self.bottom_panel.size())
                    
                    if not panel_rect.contains(global_pos):
                        self.bottom_panel.hide()
                        self.central_widget.updateGeometry()
                        self.update()

                # --- Top Panel ---
                if self.top_panel.isHidden() and self._is_true_fullscreen:
                    if y < 80:
                        self.top_panel.show()
                        self.top_panel.raise_()
                elif not self.top_panel.isHidden() and self._is_true_fullscreen:
                    top_left = self.top_panel.mapToGlobal(QPoint(0, 0))
                    panel_rect = QRect(top_left, self.top_panel.size())
                    # Give an extra 30px tolerance below so it doesn't flicker
                    if not panel_rect.adjusted(0, 0, 0, 30).contains(global_pos):
                        self.top_panel.hide()
                        
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'top_panel'):
            self.top_panel.setGeometry(0, 0, self.central_widget.width(), 50)
    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            assets_dir = ASSETS_DIR
            if hasattr(self, 'btn_maximize'):
                if self.isMaximized():
                    self.btn_maximize.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/min_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/min_screen_hover.svg); }}")
                else:
                    self.btn_maximize.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/max_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/max_screen_hover.svg); }}")
        super().changeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._is_centered:
            self.center_on_screen()
            self._is_centered = True

    def center_on_screen(self):
        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            window_geometry = self.frameGeometry()
            window_geometry.moveCenter(screen_geometry.center())
            self.move(window_geometry.topLeft())

    def handle_video_double_click(self):
        assets_dir = ASSETS_DIR
        if self._is_true_fullscreen:
            self._is_true_fullscreen = False
            self.central_widget.setStyleSheet("QWidget#centralWidget { background-color: transparent; }")
            if hasattr(self, '_normal_margins'):
                self.layout.setContentsMargins(self._normal_margins)
            if hasattr(self, '_normal_bottom_margins'):
                self.bottom_panel_layout.setContentsMargins(self._normal_bottom_margins)
            self.bottom_panel.show()
            self.showNormal()
            if hasattr(self, 'menubar') and self.menubar: self.menubar.show()
            self.statusBar().showMessage(tr("status_normal"))
            if hasattr(self, 'btn_fullscreen'):
                self.btn_fullscreen.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/full_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/full_screen_hover.svg); }}")
            self.central_widget.updateGeometry()
            self.update()
        else:
            self.toggle_maximized()

    def toggle_maximized(self):
        assets_dir = ASSETS_DIR
        
        if self._is_true_fullscreen:
            self._is_true_fullscreen = False
            self.central_widget.setStyleSheet("QWidget#centralWidget { background-color: transparent; }")
            if hasattr(self, '_normal_margins'):
                self.layout.setContentsMargins(self._normal_margins)
            if hasattr(self, '_normal_bottom_margins'):
                self.bottom_panel_layout.setContentsMargins(self._normal_bottom_margins)
            self.bottom_panel.show()
            self.showMaximized()
            if hasattr(self, 'menubar') and self.menubar: self.menubar.show()
            self.statusBar().showMessage(tr("status_maximized"))
            if hasattr(self, 'btn_fullscreen'):
                self.btn_fullscreen.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/full_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/full_screen_hover.svg); }}")
            self.central_widget.updateGeometry()
            self.update()
            return

        if self.isMaximized():
            self.showNormal()
            self.statusBar().showMessage(tr("status_normal"))
            if hasattr(self, 'btn_maximize'):
                self.btn_maximize.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/max_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/max_screen_hover.svg); }}")
        else:
            self.showMaximized()
            self.statusBar().showMessage(tr("status_maximized"))
            if hasattr(self, 'btn_maximize'):
                self.btn_maximize.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/min_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/min_screen_hover.svg); }}")

    def toggle_true_fullscreen(self):
        assets_dir = ASSETS_DIR
        if self.isFullScreen():
            self._is_true_fullscreen = False
            self.central_widget.setStyleSheet("QWidget#centralWidget { background-color: transparent; }")
            if hasattr(self, '_normal_margins'):
                self.layout.setContentsMargins(self._normal_margins)
            if hasattr(self, '_normal_bottom_margins'):
                self.bottom_panel_layout.setContentsMargins(self._normal_bottom_margins)
            self.bottom_panel.show()
            self.top_panel.hide()
            self.showNormal()
            self.statusBar().setMaximumHeight(16777215) # Restore height
            self.statusBar().show()
            if hasattr(self, 'menubar') and self.menubar: self.menubar.show()
            self.statusBar().showMessage(tr("status_normal"))
            if hasattr(self, 'btn_fullscreen'):
                self.btn_fullscreen.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/full_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/full_screen_hover.svg); }}")
            self.central_widget.updateGeometry()
            self.update()
        else:
            self._is_true_fullscreen = True

            self.central_widget.setObjectName("centralWidget")
            self.central_widget.setStyleSheet("QWidget#centralWidget { background-color: black; }")
            
            if not hasattr(self, '_normal_margins'):
                self._normal_margins = self.layout.contentsMargins()
            if not hasattr(self, '_normal_bottom_margins'):
                self._normal_bottom_margins = self.bottom_panel_layout.contentsMargins()
                
            # 전체화면 시 기본 여백만큼을 하단 패널 여백에 합산하여 적용
            ml = self._normal_margins.left() + self._normal_bottom_margins.left()
            mt = self._normal_margins.top() + self._normal_bottom_margins.top()
            mr = self._normal_margins.right() + self._normal_bottom_margins.right()
            mb = self._normal_margins.bottom() + self._normal_bottom_margins.bottom()
            
            self.layout.setContentsMargins(0, 0, 0, 0)
            self.bottom_panel_layout.setContentsMargins(ml, mt, mr, mb)
            
            # Message must be set before hiding so it's ready when auto-hiding triggers
            self.statusBar().showMessage(tr("status_fullscreen"))
            
            self.bottom_panel.hide()
            self.top_panel.hide()
            self.showFullScreen()
            if hasattr(self, 'menubar') and self.menubar: self.menubar.hide()
            if hasattr(self, 'btn_fullscreen'):
                self.btn_fullscreen.setStyleSheet(f"QPushButton {{ background: transparent; border: none; border-image: url({assets_dir}/defalt_screen.svg); }} QPushButton:hover {{ border-image: url({assets_dir}/defalt_screen_hover.svg); }}")
            self.central_widget.updateGeometry()
            self.update()

    def handle_dropped_files(self, file_paths):
        valid_video_exts = {'.mkv', '.mp4', '.avi'}
        video_files = [f for f in file_paths if os.path.splitext(f)[1].lower() in valid_video_exts]
        audio_files = [f for f in file_paths if os.path.splitext(f)[1].lower() in video_cutter.SUPPORTED_AUDIO_EXTENSIONS]

        if video_files:
            if len(video_files) == 1:
                self.load_file(video_files[0])
                if audio_files:
                    self.add_external_audio_files(audio_files)
            else:
                self.load_multi_files(video_files)
            return

        if audio_files:
            if getattr(self, 'file_path', None) and not getattr(self, 'is_multi_merge_mode', False):
                self.add_external_audio_files(audio_files)
            else:
                QMessageBox.information(self, tr("dialog_warn_title"), tr("dialog_need_video_for_audio"))
            return

        QMessageBox.warning(self, tr("dialog_unsupported_title"), tr("dialog_unsupported_msg"))

    def open_file(self):
        file_dialog = QFileDialog(self)
        file_dialog.setNameFilters([f"{tr('filter_video_files')} (*.mkv *.mp4 *.avi)", f"{tr('filter_all_files')} (*.*)"])
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
        if file_dialog.exec():
            files = file_dialog.selectedFiles()
            if files:
                if len(files) == 1:
                    self.load_file(files[0])
                else:
                    self.load_multi_files(files)

    def load_multi_files(self, files):
        self.stop_and_clear()
        self.is_multi_merge_mode = True
        self.multi_merge_files = list(files)
        
        self._refresh_merge_queue_ui()
            
        self.setWindowTitle(tr("multi_merge_title"))
        self.export_btn.setEnabled(True)
        self.export_btn.setText(tr("btn_start_merge"))
        self.statusBar().showMessage(tr("status_files_added", count=len(files)))

        self.play_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.rewind_button.setEnabled(True)
        self.pre_frame_button.setEnabled(True)
        self.fast_forward_button.setEnabled(True)
        self.next_frame_button.setEnabled(True)
        self.move_start_point_btn.setEnabled(False)
        self.move_end_point_btn.setEnabled(False)
        self.set_start_btn.setEnabled(False)
        self.set_end_btn.setEnabled(False)
        self.inverse_btn.setEnabled(False)
        self.clear_btn.setEnabled(False)
        self.screenshot_btn.setEnabled(True)
        self.segments_label.setText(f"{tr('label_segments')}{tr('label_segments_merge_disabled')}")
        self.slider.setEnabled(True)
        
        # 첫 번째 영상부터 재생 시작
        if files:
            self._play_queue_index(0)

    def _play_queue_index(self, index):
        if 0 <= index < len(self.multi_merge_files):
            self.multi_merge_play_idx = index
            file_path = self.multi_merge_files[index]
            self.file_path = file_path
            self.keyframe_index = video_cutter.KeyframeIndex(file_path)
            self._last_polled_pos_ms = -1
            self._pending_seek_ms = None
            
            # Clear previous thumbnail
            if hasattr(self, 'thumbnail_tooltip') and self.thumbnail_tooltip:
                self.thumbnail_tooltip.img_label.clear()
                
            self.player.play(file_path)
            self.play_video()
            self.merge_queue_list.setCurrentRow(index)
            self.top_title_label.setText(os.path.basename(file_path))
            self.setWindowTitle(tr("multi_merge_title_idx", curr=index+1, total=len(self.multi_merge_files)))

    def play_multi_merge_item(self, item):
        if not self.is_multi_merge_mode: return
        row = self.merge_queue_list.row(item)
        self._play_queue_index(row)

    def load_file(self, file_path):
        self.file_path = file_path
        self.keyframe_index = video_cutter.KeyframeIndex(self.file_path)
        self._last_polled_pos_ms = -1
        self._pending_seek_ms = None
        
        # Clear previous thumbnail
        if hasattr(self, 'thumbnail_tooltip') and self.thumbnail_tooltip:
            self.thumbnail_tooltip.img_label.clear()
        if hasattr(self, 'thumbnail_thread') and self.thumbnail_thread:
            self.thumbnail_thread.clear_cache()
            self.thumbnail_thread.clear_queue()
            
        self.top_title_label.setText(os.path.basename(self.file_path))
        self.player.play(self.file_path)
        self.play_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.rewind_button.setEnabled(True)
        self.pre_frame_button.setEnabled(True)
        self.fast_forward_button.setEnabled(True)
        self.next_frame_button.setEnabled(True)
        self.move_start_point_btn.setEnabled(True)
        self.move_end_point_btn.setEnabled(True)
        self.set_start_btn.setEnabled(True)
        self.set_end_btn.setEnabled(True)
        self.inverse_btn.setEnabled(True)
        self.clear_btn.setEnabled(True)
        self.screenshot_btn.setEnabled(True)
        self.segments_label.setText(tr("label_segments"))
        self.play_video()
        self.setWindowTitle(tr("app_title_file", name=os.path.basename(self.file_path)))
        
        # Reset selection
        self.start_time = 0
        self.end_time = 0
        self._has_start_mark = False
        self.segments = []
        self.slider.set_segments(self.segments)
        self.slider.set_current_selection(-1, -1)
        self.update_segments_list()
        
        # Load tracks into table
        self.load_tracks_to_table(self.file_path)
        
        self.check_export_ready()
        self.statusBar().showMessage(tr("status_file_loaded", name=os.path.basename(self.file_path)))

    def stop_and_clear(self):
        self.is_multi_merge_mode = False
        self.multi_merge_files = []
        self._refresh_merge_queue_ui()
        self.file_path = None
        self.keyframe_index = None
        self._last_polled_pos_ms = -1
        self._pending_seek_ms = None
        self.player.command('stop')
        
        self.play_button.setEnabled(True) # 빈 상태일 때 누를 수 있게 유지 (클릭 시 파일 열기)
        self.play_button.setIcon(self.play_icon)
        self.play_button.setToolTip(tr("tooltip_play_or_open"))
        self.stop_button.setEnabled(False)
        self.rewind_button.setEnabled(False)
        self.pre_frame_button.setEnabled(False)
        self.fast_forward_button.setEnabled(False)
        self.next_frame_button.setEnabled(False)
        self.move_start_point_btn.setEnabled(False)
        self.move_end_point_btn.setEnabled(False)
        self.set_start_btn.setEnabled(False)
        self.set_end_btn.setEnabled(False)
        self.inverse_btn.setEnabled(False)
        self.clear_btn.setEnabled(False)
        self.screenshot_btn.setEnabled(False)
        self.segments_label.setText(tr("label_segments"))
        self.multi_merge_play_idx = -1
        self.merge_queue_list.clear()
        self.export_btn.setText(tr("btn_export"))
        self.setWindowTitle(tr("app_title"))
        
        # UI 및 타임라인 초기화
        self.slider.setEnabled(True)
        self.slider.setRange(0, 0)
        self.slider.setValue(0)
        self.time_label.setText("00:00:00 / 00:00:00")
        self._last_time_label_text = "00:00:00 / 00:00:00"
        
        # 선택 구간 초기화
        self.start_time = 0
        self.end_time = 0
        self.segments = []
        self.slider.set_segments(self.segments)
        self.slider.set_current_selection(-1, -1)
        self.update_segments_list()
        self._close_active_cell_editor(commit=False)
        self.track_entries = []
        self._tracks_reordered_or_edited = False
        self._set_track_hovered_row(-1)
        self.tracks_table.setRowCount(0)
        self.check_export_ready()
        if hasattr(self, 'thumbnail_thread') and self.thumbnail_thread:
            self.thumbnail_thread.clear_cache()
            self.thumbnail_thread.clear_queue()
        self.statusBar().showMessage(tr("status_ready"))

    def set_button_icon(self, btn, icon, tooltip=None):
        btn._icon_normal_backup = icon
        if tooltip: btn.setToolTip(tooltip)
        if btn.underMouse():
            size = btn.iconSize()
            if size.isEmpty(): size = QSize(42, 36)
            pm = icon.pixmap(size)
            painter = QPainter(pm)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            fill_color = btn.property("hover_color") or "skyblue"
            painter.fillRect(pm.rect(), QColor(fill_color))
            painter.end()
            btn.setIcon(QIcon(pm))
        else:
            btn.setIcon(icon)

    def media_state_changed(self, is_playing):
        if is_playing:
            self.set_button_icon(self.play_button, self.pause_icon, tr("tooltip_pause"))
            self.statusBar().showMessage(tr("status_playing"))
        else:
            self.set_button_icon(self.play_button, self.play_icon, tr("tooltip_play"))
            self.statusBar().showMessage(tr("status_paused"))

    def toggle_play(self):
        if not self.file_path and not self.is_multi_merge_mode:
            self.open_file()
            return
        try:
            self.player.pause = not self.player.pause
        except:
            pass

    def play_video(self):
        try:
            self.player.pause = False
        except:
            pass

    def pause_video(self):
        try:
            self.player.pause = True
        except:
            pass

    def toggle_subtitles(self):
        if not hasattr(self, 'player'): return
        try:
            current_vis = getattr(self.player, 'sub_visibility', True)
            self.player.sub_visibility = not current_vis
            self.statusBar().showMessage(tr("status_sub_show") if not current_vis else tr("status_sub_hide"))
        except:
            pass

    def show_context_menu(self, pos):
        menu = QMenu(self)
        menu.setWindowFlags(menu.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        menu.setStyleSheet("""
            QMenu {
                background-color: rgba(30, 30, 30, 240);
                color: #e0e0e0;
                border: 1px solid #555555;
                border-radius: 6px;
                padding: 4px 0px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QMenu::item {
                padding: 6px 28px 6px 18px;
                margin: 1px 6px;
                border-radius: 3px;
                background-color: transparent;
            }
            QMenu::item:selected {
                background-color: rgba(255, 255, 255, 25);
                color: #ffffff;
            }
            QMenu::separator {
                height: 1px;
                background-color: #444444;
                margin: 4px 14px;
            }
        """)

        act_open = menu.addAction(tr("menu_open"))
        act_open.triggered.connect(self.open_file)
        menu.addSeparator()

        act_play = menu.addAction(tr("menu_play_pause"))
        act_play.triggered.connect(self.toggle_play)

        act_stop = menu.addAction(tr("menu_stop"))
        act_stop.triggered.connect(self.stop_playback)
        menu.addSeparator()

        act_screenshot = menu.addAction(tr("menu_screenshot"))
        has_file = bool(getattr(self, 'file_path', None) or (getattr(self, 'is_multi_merge_mode', False) and getattr(self, 'multi_merge_files', None)))
        act_screenshot.setEnabled(has_file)
        act_screenshot.triggered.connect(self.take_screenshot)
        menu.addSeparator()

        audio_menu = QMenu(tr("menu_audio"), menu)
        audio_menu.setWindowFlags(audio_menu.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        audio_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        audio_menu.setStyleSheet(menu.styleSheet())
        
        current_mute = False
        try: current_mute = getattr(self.player, 'mute', False)
        except: pass
        
        act_mute_toggle = audio_menu.addAction(tr("menu_mute"))
        act_mute_toggle.setCheckable(True)
        act_mute_toggle.setChecked(bool(current_mute))
        act_mute_toggle.triggered.connect(self.toggle_mute)
        
        audio_menu.addSeparator()
        
        aud_tracks = []
        current_aid = None
        try:
            if hasattr(self, 'player') and self.player is not None:
                current_aid = getattr(self.player, 'aid', None)
                tracks = getattr(self.player, 'track_list', [])
                for t in tracks:
                    if t.get('type') == 'audio':
                        aud_tracks.append(t)
        except: pass
        
        current_aud_title = tr("menu_none")
        if str(current_aid).isdigit():
            for t in aud_tracks:
                if str(t.get('id')) == str(current_aid):
                    title = t.get('title')
                    lang = t.get('lang')
                    if title and lang: current_aud_title = f"{title} [{lang}]"
                    elif title: current_aud_title = title
                    elif lang: current_aud_title = f"{tr('menu_track_format', id=t.get('id'))} [{lang}]"
                    else: current_aud_title = tr('menu_track_format', id=t.get('id'))
                    break
                    
        act_current_aud = audio_menu.addAction(tr("menu_current_audio", title=current_aud_title))
        act_current_aud.setCheckable(True)
        act_current_aud.setChecked(str(current_aid).isdigit())
        act_current_aud.setEnabled(False)
        
        audio_menu.addSeparator()
        
        act_aid_none = audio_menu.addAction(tr("menu_not_used"))
        act_aid_none.setCheckable(True)
        act_aid_none.setChecked(not str(current_aid).isdigit())
        act_aid_none.triggered.connect(lambda: setattr(self.player, 'aid', 'no'))
        
        for t in aud_tracks:
            tid = t.get('id')
            title = t.get('title')
            lang = t.get('lang')
            label_parts = []
            if title: label_parts.append(title)
            if lang: label_parts.append(f"[{lang}]")
            label = " ".join(label_parts) if label_parts else tr("menu_track_format", id=tid)
            act_t = audio_menu.addAction(label)
            act_t.setCheckable(True)
            act_t.setChecked(str(tid) == str(current_aid))
            act_t.triggered.connect(lambda checked=False, id=tid: setattr(self.player, 'aid', id))
            
        menu.addMenu(audio_menu)

        sub_menu = QMenu(tr("menu_sub"), menu)
        sub_menu.setWindowFlags(sub_menu.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        sub_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        sub_menu.setStyleSheet(menu.styleSheet())
        
        act_open_sub = sub_menu.addAction(tr("menu_open_sub"))
        act_open_sub.triggered.connect(self.open_external_sub)
        sub_menu.addSeparator()
        
        current_vis = True
        try: current_vis = getattr(self.player, 'sub_visibility', True)
        except: pass
        
        act_sub_toggle = sub_menu.addAction(tr("menu_show_sub"))
        act_sub_toggle.setCheckable(True)
        act_sub_toggle.setChecked(bool(current_vis))
        act_sub_toggle.triggered.connect(self.toggle_subtitles)
        
        sub_menu.addSeparator()
        
        sub_tracks = []
        current_sid = None
        try:
            if hasattr(self, 'player') and self.player is not None:
                current_sid = getattr(self.player, 'sid', None)
                tracks = getattr(self.player, 'track_list', [])
                for t in tracks:
                    if t.get('type') == 'sub':
                        sub_tracks.append(t)
        except:
            pass
            
        current_sub_title = tr("menu_none")
        if str(current_sid).isdigit():
            for t in sub_tracks:
                if str(t.get('id')) == str(current_sid):
                    title = t.get('title')
                    lang = t.get('lang')
                    if title and lang:
                        current_sub_title = f"{title} [{lang}]"
                    elif title:
                        current_sub_title = title
                    elif lang:
                        current_sub_title = f"{tr('menu_track_format', id=t.get('id'))} [{lang}]"
                    else:
                        current_sub_title = tr('menu_track_format', id=t.get('id'))
                    break
        
        act_current_sub = sub_menu.addAction(tr("menu_current_sub", title=current_sub_title))
        act_current_sub.setCheckable(True)
        act_current_sub.setChecked(str(current_sid).isdigit())
        act_current_sub.setEnabled(False)
        
        sub_menu.addSeparator()
        
        act_sid_none = sub_menu.addAction(tr("menu_not_used"))
        act_sid_none.setCheckable(True)
        act_sid_none.setChecked(not str(current_sid).isdigit())
        act_sid_none.triggered.connect(lambda: setattr(self.player, 'sid', 'no'))
        
        for t in sub_tracks:
            tid = t.get('id')
            title = t.get('title')
            lang = t.get('lang')
            
            label_parts = []
            if title: label_parts.append(title)
            if lang: label_parts.append(f"[{lang}]")
            
            label = " ".join(label_parts) if label_parts else tr("menu_track_format", id=tid)
            
            act_t = sub_menu.addAction(label)
            act_t.setCheckable(True)
            act_t.setChecked(str(tid) == str(current_sid))
            act_t.triggered.connect(lambda checked=False, id=tid: setattr(self.player, 'sid', id))

        menu.addMenu(sub_menu)
        menu.addSeparator()

        # Language Selection Submenu
        lang_menu = QMenu(tr("menu_language"), menu)
        lang_menu.setWindowFlags(lang_menu.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        lang_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        lang_menu.setStyleSheet(menu.styleSheet())
        
        curr_lang = get_current_language()
        for code, name in SUPPORTED_LANGUAGES.items():
            act_lang = lang_menu.addAction(name)
            act_lang.setCheckable(True)
            act_lang.setChecked(code == curr_lang)
            act_lang.triggered.connect(lambda checked=False, c=code: self.change_language(c))
            
        menu.addMenu(lang_menu)
        menu.addSeparator()

        if getattr(self, '_is_true_fullscreen', False):
            act_full = menu.addAction(tr("menu_normal_screen"))
        else:
            act_full = menu.addAction(tr("menu_fullscreen"))
        act_full.triggered.connect(self.toggle_true_fullscreen)
        menu.addSeparator()

        act_shortcuts = menu.addAction(tr("menu_shortcuts"))
        act_shortcuts.triggered.connect(self.show_shortcuts_guide)
        menu.addSeparator()

        act_about = menu.addAction(tr("menu_about"))
        act_about.triggered.connect(self.show_about_dialog)
        menu.addSeparator()

        act_exit = menu.addAction(tr("menu_exit"))
        act_exit.triggered.connect(self.close)

        global_pos = self.video_widget.mapToGlobal(pos)
        menu.exec(global_pos)

    def show_about_dialog(self):
        dlg = AboutDialog(self)
        dlg.exec()

    def show_shortcuts_guide(self):
        msg = QMessageBox(self)
        msg.setWindowTitle(tr("shortcuts_title"))
        msg.setText(tr("shortcuts_html"))
        msg.setStyleSheet("QLabel { color: #e0e0e0; font-size: 13px; } QMessageBox { background-color: #2b2b2b; }")
        msg.exec()

    def open_external_sub(self):
        if not hasattr(self, 'player') or not self.player: return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            tr("dialog_open_sub"),
            os.path.dirname(self.file_path) if getattr(self, 'file_path', None) else "",
            f"{tr('filter_sub_files')} (*.srt *.ass *.vtt *.smi *.sub);;{tr('filter_all_files')} (*.*)"
        )
        if file_path:
            try:
                self.player.command('sub-add', file_path)
                self.statusBar().showMessage(tr("status_external_sub", name=os.path.basename(file_path)))
                self.player.sub_visibility = True
            except Exception as e:
                QMessageBox.warning(self, tr("dialog_sub_fail_title"), tr("dialog_sub_fail_msg", error=e))

    def toggle_mute(self):
        try:
            self.player.mute = not self.player.mute
            is_muted = self.player.mute
        except:
            is_muted = False
        
        if is_muted:
            self.volume_button.setIcon(self.volume_mute_icon)
            self.volume_button.setProperty("hover_color", "skyblue")
            if hasattr(self.volume_button, "_icon_normal_backup"):
                self.volume_button._icon_normal_backup = self.volume_mute_icon
                
            self.volume_button.setToolTip(tr("tooltip_unmute"))
            self.statusBar().showMessage(tr("status_muted"))
        else:
            self.volume_button.setIcon(self.volume_icon)
            self.volume_button.setProperty("hover_color", "red")
            if hasattr(self.volume_button, "_icon_normal_backup"):
                self.volume_button._icon_normal_backup = self.volume_icon
                
            self.volume_button.setToolTip(tr("tooltip_mute"))
            self.statusBar().showMessage(tr("status_unmuted"))

    def volume_up(self):
        val = min(100, self.volume_slider.value() + 5)
        self.volume_slider.setValue(val)
        self.set_volume(val)
        
    def volume_down(self):
        val = max(0, self.volume_slider.value() - 5)
        self.volume_slider.setValue(val)
        self.set_volume(val)

    def stop_playback(self):
        if getattr(self, '_is_true_fullscreen', False):
            self.toggle_true_fullscreen()
            
        self.stop_and_clear()

    def set_volume(self, value):
        # value is 0-100, mpv uses 0-100 directly
        try:
            self.player.volume = value
        except:
            pass
        
        if value == 0:
            self.volume_button.setIcon(self.volume_mute_icon)
            try: self.player.mute = True
            except: pass
            self.statusBar().showMessage(tr("status_muted"))
        else:
            self.volume_button.setIcon(self.volume_icon)
            try: self.player.mute = False
            except: pass
            self.statusBar().showMessage(tr("status_volume", value=value))
            
    def set_position(self, position):
        try:
            self.player.seek(position / 1000.0, "absolute", "exact")
        except:
            pass
        self._pending_seek_ms = None
        QTimer.singleShot(30, self._sync_ui_position)

    def step_backward(self):
        if self.file_path:
            try:
                self.player.frame_back_step()
            except:
                pass
            self._pending_seek_ms = None
            QTimer.singleShot(30, self._sync_ui_position)
            self.statusBar().showMessage(tr("status_step_back"))

    def skip_backward(self):
        if self.file_path:
            try:
                self.player.seek(-5, "relative", "exact")
            except:
                pass
            self._pending_seek_ms = None
            QTimer.singleShot(30, self._sync_ui_position)
            self.statusBar().showMessage(tr("status_skip_back"))

    def skip_forward(self):
        if self.file_path:
            try:
                self.player.seek(5, "relative", "exact")
            except:
                pass
            self._pending_seek_ms = None
            QTimer.singleShot(30, self._sync_ui_position)
            self.statusBar().showMessage(tr("status_skip_fwd"))

    def step_forward(self):
        if self.file_path:
            try:
                self.player.frame_step()
            except:
                pass
            self._pending_seek_ms = None
            QTimer.singleShot(30, self._sync_ui_position)
            self.statusBar().showMessage(tr("status_step_fwd"))

    def _ensure_keyframe_index(self):
        if not self.file_path:
            return None
        if self.keyframe_index is None or os.path.abspath(self.keyframe_index.file_path) != os.path.abspath(self.file_path):
            self.keyframe_index = video_cutter.KeyframeIndex(self.file_path)
        dur_ms = self._mpv_dur_ms()
        if dur_ms > 0:
            self.keyframe_index.set_duration(dur_ms / 1000.0)
        return self.keyframe_index

    def _current_mark_pos_ms(self):
        if (
            getattr(self, "_pending_seek_ms", None) is not None
            and (time.monotonic() - getattr(self, "_pending_seek_ts", 0.0)) < 0.6
        ):
            try:
                if getattr(self.player, "seeking", False):
                    return self._pending_seek_ms
            except Exception:
                pass
        return self._mpv_pos_ms()

    def jump_prev_keyframe(self):
        self._jump_keyframe(-1)

    def jump_next_keyframe(self):
        self._jump_keyframe(1)

    def _jump_keyframe(self, direction):
        if not self.file_path:
            return
        kf_idx = self._ensure_keyframe_index()
        if kf_idx is None:
            return
        cur_ms = self._current_mark_pos_ms()
        dur_ms = self._mpv_dur_ms()
        cur_sec = cur_ms / 1000.0
        dur_sec = dur_ms / 1000.0 if dur_ms > 0 else 0.0

        target_sec = kf_idx.find_prev(cur_sec) if direction < 0 else kf_idx.find_next(cur_sec)
        if target_sec is None:
            if direction > 0:
                # 더 이상 뒤에 키프레임이 없으면 5초씩 이동, 5초 이내 남으면 끝 프레임에 딱 붙기
                if dur_ms <= 0 or cur_ms >= dur_ms - 5:
                    self.statusBar().showMessage(tr("status_no_next_keyframe"))
                    return
                remaining_sec = dur_sec - cur_sec
                if remaining_sec > 5.0:
                    target_sec = cur_sec + 5.0
                    target_ms = int(round(target_sec * 1000))
                    status_msg = tr("status_next_step_5s", time=self.format_time_ms(target_ms))
                else:
                    target_sec = dur_sec
                    target_ms = dur_ms
                    status_msg = tr("status_jump_video_end", time=self.format_time_ms(target_ms))
            else:
                # 더 이상 앞에 키프레임이 없으면 5초씩 이동, 5초 이내 남으면 첫 프레임(00:00:00)에 딱 붙기
                if cur_ms <= 5:
                    self.statusBar().showMessage(tr("status_no_prev_keyframe"))
                    return
                if cur_sec > 5.0:
                    target_sec = cur_sec - 5.0
                    target_ms = int(round(target_sec * 1000))
                    status_msg = tr("status_prev_step_5s", time=self.format_time_ms(target_ms))
                else:
                    target_sec = 0.0
                    target_ms = 0
                    status_msg = tr("status_jump_video_start", time=self.format_time_ms(0))
        else:
            target_ms = int(round(target_sec * 1000))
            msg_key = "status_prev_keyframe" if direction < 0 else "status_next_keyframe"
            status_msg = tr(msg_key, time=self.format_time_ms(target_ms))

        self._pending_seek_ms = target_ms
        self._pending_seek_ts = time.monotonic()
        try:
            self.player.seek(target_sec, "absolute", "exact")
        except Exception:
            pass
        self._last_polled_pos_ms = target_ms
        self.position_changed(target_ms)
        QTimer.singleShot(50, self._sync_ui_position)
        self.statusBar().showMessage(status_msg)

    def jump_to_start(self):
        if getattr(self, 'is_multi_merge_mode', False): return
        if not self.file_path: return
        starts = [s[0] for s in self.segments]
        # 현재 활성화된(저장 대기 중인) 설정 구간이 있다면 포함
        if self.start_time != 0 or self.end_time != 0:
            starts.append(self.start_time)
            
        if not starts:
            self.set_position(self.start_time)
            return
            
        starts = sorted(list(set(starts)))
        current_pos = self._mpv_pos_ms()
        
        # 현재 위치보다 큰(오른쪽에 있는) 첫 번째 시작점 찾기 (약간의 오차 무시 위해 50ms 추가)
        next_start = next((s for s in starts if s > current_pos + 50), None)
        
        if next_start is not None:
            self.set_position(next_start)
        else:
            # 더 이상 우측에 시작점이 없으면 가장 처음(리스트의 첫 번째) 시작점으로 루프
            self.set_position(starts[0])

    def jump_to_end(self):
        if getattr(self, 'is_multi_merge_mode', False): return
        if not self.file_path: return
        ends = [s[1] for s in self.segments]
        # 현재 활성화된 끝점이 있다면 포함
        if self.end_time > 0:
            ends.append(self.end_time)
            
        if not ends:
            if self.end_time > 0:
                self.set_position(self.end_time)
            return
            
        ends = sorted(list(set(ends)))
        current_pos = self._mpv_pos_ms()
        
        # 현재 위치보다 큰(오른쪽에 있는) 첫 번째 끝점 찾기
        next_end = next((e for e in ends if e > current_pos + 50), None)
        
        if next_end is not None:
            self.set_position(next_end)
        else:
            # 더 이상 우측에 끝점이 없으면 가장 처음 끝점으로 루프
            self.set_position(ends[0])

    def slider_pressed(self):
        self.is_slider_pressed = True
        self._was_playing_before_slider = not (self.player.pause if self.player.pause is not None else True)
        try:
            self.player.pause = True
        except:
            pass

    def slider_released(self):
        self.is_slider_pressed = False
        self.set_position(self.slider.value())
        
        if self._was_playing_before_slider:
            try:
                self.player.pause = False
            except:
                pass
            self.play_button.setIcon(self.pause_icon)
            self.play_button.setToolTip(tr("tooltip_pause"))
        else:
            self.play_button.setIcon(self.play_icon)
            self.play_button.setToolTip(tr("tooltip_play"))

    def position_changed(self, position):
        if not self.is_slider_pressed:
            if self.slider.value() != position:
                self.slider.setValue(position)
            
        # 다중 병합 미리보기 모드일 때, 영상 재생이 거의 끝나가면 다음 영상으로 전환
        if self.is_multi_merge_mode and self._mpv_dur_ms() > 0:
            if position >= self._mpv_dur_ms() - 100: # 100ms 오차 허용
                next_idx = self.multi_merge_play_idx + 1
                if next_idx < len(self.multi_merge_files):
                    self._play_queue_index(next_idx)
                else:
                    self.stop_playback() # 모두 재생 완료

        self.update_time_label(position)

    def duration_changed(self, duration):
        self.slider.setRange(0, duration)
        self.update_time_label()

    def update_time_label(self, pos_ms=None):
        pos = self._mpv_pos_ms() if pos_ms is None else pos_ms
        current = self.format_time(pos)
        total = self.format_time(self._mpv_dur_ms())
        text = f"{current} / {total}"
        if getattr(self, '_last_time_label_text', None) != text:
            self._last_time_label_text = text
            self.time_label.setText(text)

    def format_time(self, ms):
        seconds = (ms // 1000) % 60
        minutes = (ms // 60000) % 60
        hours = (ms // 3600000)
        return f"{hours:02}:{minutes:02}:{seconds:02}"

    def format_time_ms(self, ms):
        return video_cutter.format_time_ffmpeg(ms)

    def _mpv_pos_ms(self):
        """Get current MPV position in milliseconds."""
        try:
            tp = self.player.time_pos
            if tp is None:
                return 0
            if getattr(self.player, 'eof_reached', False):
                d = self.player.duration
                if d is not None and d > 0:
                    return int(round(d * 1000))
            return int(round(tp * 1000))
        except:
            return 0

    def _mpv_dur_ms(self):
        """Get current MPV duration in milliseconds."""
        try:
            d = self.player.duration
            return int(round(d * 1000)) if d is not None else 0
        except:
            return 0

    def _sync_ui_position(self):
        if not getattr(self, 'file_path', None) or self.is_slider_pressed:
            return
        pos_ms = self._mpv_pos_ms()
        dur_ms = self._mpv_dur_ms()
        if dur_ms > 0 and self.slider.maximum() != dur_ms:
            self.duration_changed(dur_ms)
        self._last_polled_pos_ms = pos_ms
        self.position_changed(pos_ms)

    def _mpv_poll(self):
        """Timer-based polling to replace Qt media player signals."""
        if not hasattr(self, 'player') or self.player is None:
            return
        if not getattr(self, 'file_path', None):
            return
        try:
            is_paused = True
            try:
                p = self.player.pause
                is_paused = p if p is not None else True
            except:
                pass

            if is_paused != self._mpv_prev_pause_state:
                self._mpv_prev_pause_state = is_paused
                self.media_state_changed(not is_paused)

            pos_ms = self._mpv_pos_ms()
            dur_ms = self._mpv_dur_ms()
            if dur_ms > 0:
                if self.slider.maximum() != dur_ms:
                    self.duration_changed(dur_ms)
                if getattr(self, 'keyframe_index', None) is not None:
                    self.keyframe_index.set_duration(dur_ms / 1000.0)

            # 일시정지 상태이고 슬라이더를 조작 중이지 않더라도 위치가 변경되었다면 UI 즉시 동기화
            if is_paused and not self.is_slider_pressed:
                if pos_ms != getattr(self, '_last_polled_pos_ms', -1):
                    self._last_polled_pos_ms = pos_ms
                    self.position_changed(pos_ms)
                return

            self._last_polled_pos_ms = pos_ms
            self.position_changed(pos_ms)
        except:
            pass

    def update_segments_list(self):
        self.segments_list.clear()
        
        # 우선 현재 마킹 중인 (저장 대기) 구간 표시
        if self.start_time > 0 or self.end_time > 0:
            start_str = self.format_time(self.start_time) if self.start_time > 0 else "00:00:00"
            end_str = self.format_time(self.end_time) if self.end_time > 0 else tr("segment_unspecified")
            text = tr("segment_active_prefix", start=start_str, end=end_str)
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 32))
            item.setData(Qt.ItemDataRole.UserRole, int(self.start_time))
            item.setData(Qt.ItemDataRole.UserRole + 1, "active")
            self.segments_list.addItem(item)
            widget = SegmentItemWidget(text, item, self)
            self.segments_list.setItemWidget(item, widget)
            
        # 저장된 전체 구간 리스트 표시
        for i, (s, e) in enumerate(self.segments):
            text = f"{tr('segment_prefix')} {i+1}: {self.format_time(s)} ~ {self.format_time(e)}"
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 32))
            item.setData(Qt.ItemDataRole.UserRole, int(s))
            item.setData(Qt.ItemDataRole.UserRole + 1, "saved")
            self.segments_list.addItem(item)
            widget = SegmentItemWidget(text, item, self)
            self.segments_list.setItemWidget(item, widget)

    def seek_to_segment(self, item):
        start_ms = item.data(Qt.ItemDataRole.UserRole)
        # Type casting to int to be safe
        try:
            start_ms = int(start_ms) if start_ms is not None else None
        except (ValueError, TypeError):
            start_ms = None
            
        # Fallback parsing directly from the item's text if UserRole failed to retrieve
        if start_ms is None:
            widget = self.segments_list.itemWidget(item)
            text = widget.label.text() if (widget and hasattr(widget, 'label')) else item.text()
            if ": " in text and " ~ " in text:
                try:
                    time_part = text.split(": ", 1)[1].split(" ~ ")[0]
                    parts = time_part.split(":")
                    if len(parts) == 3:
                        h, m, s = map(int, parts)
                        start_ms = (h * 3600 + m * 60 + s) * 1000
                except Exception:
                    pass
            
        if start_ms is not None and self.file_path:
            self.set_position(start_ms)
            self.slider.setValue(start_ms)
            self.statusBar().showMessage(tr("status_jump_start", time=self.format_time(start_ms)))

    def delete_selected_segment(self):
        selected_items = self.segments_list.selectedItems()
        if not selected_items: return
        self.delete_segment_by_obj(selected_items[0])

    def delete_segment_by_obj(self, item):
        row = self.segments_list.row(item)
        if row == -1: return
        item_role = item.data(Qt.ItemDataRole.UserRole + 1)
        has_active = (self.start_time > 0 or self.end_time > 0)
        
        if item_role == "active" or (row == 0 and has_active):
            # 현재 활성화된 마커 취소
            self.start_time = 0
            self.end_time = 0
            self.slider.set_current_selection(-1, -1)
            self.statusBar().showMessage(tr("status_active_cleared"))
        else:
            # 저장된 구간 삭제. offset 확인 필요.
            list_idx = row
            if self.segments_list.count() > len(self.segments):
                # 활성화 마커가 맨 윗줄에 표시되는 경우
                list_idx -= 1
                
            if 0 <= list_idx < len(self.segments):
                self.segments.pop(list_idx)
                self.slider.set_segments(self.segments)
                self.statusBar().showMessage(tr("status_segment_deleted", idx=list_idx+1))

        self.update_segments_list()
        self.check_export_ready()

    def _refresh_merge_queue_ui(self):
        self.merge_queue_list.clear()
        for i, f in enumerate(self.multi_merge_files):
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 32))
            item.setData(Qt.ItemDataRole.UserRole, f)
            self.merge_queue_list.addItem(item)
            
            widget = MergeItemWidget(f"{i+1}. {os.path.basename(f)}", item, self)
            
            # Disable Up on the first item, Down on the last item
            if i == 0:
                widget.btn_up.setEnabled(False)
            if i == len(self.multi_merge_files) - 1:
                widget.btn_down.setEnabled(False)
                
            self.merge_queue_list.setItemWidget(item, widget)
            
            if self.multi_merge_play_idx == i:
                self.merge_queue_list.setCurrentItem(item)

    def sync_merge_queue(self, parent, start, end, destination, row):
        new_files = []
        for i in range(self.merge_queue_list.count()):
            item = self.merge_queue_list.item(i)
            file_path = item.data(Qt.ItemDataRole.UserRole)
            new_files.append(file_path)
            
        self.multi_merge_files = new_files
        
        if self.file_path in self.multi_merge_files:
            self.multi_merge_play_idx = self.multi_merge_files.index(self.file_path)
        else:
            self.multi_merge_play_idx = -1
            
        QTimer.singleShot(0, self._refresh_merge_queue_ui)

    def move_queue_item_up(self, item):
        row = self.merge_queue_list.row(item)
        if row > 0:
            self.multi_merge_files[row-1], self.multi_merge_files[row] = self.multi_merge_files[row], self.multi_merge_files[row-1]
            if self.multi_merge_play_idx == row:
                self.multi_merge_play_idx = row - 1
            elif self.multi_merge_play_idx == row - 1:
                self.multi_merge_play_idx = row
            self._refresh_merge_queue_ui()

    def move_queue_item_down(self, item):
        row = self.merge_queue_list.row(item)
        if row >= 0 and row < len(self.multi_merge_files) - 1:
            self.multi_merge_files[row], self.multi_merge_files[row+1] = self.multi_merge_files[row+1], self.multi_merge_files[row]
            if self.multi_merge_play_idx == row:
                self.multi_merge_play_idx = row + 1
            elif self.multi_merge_play_idx == row + 1:
                self.multi_merge_play_idx = row
            self._refresh_merge_queue_ui()

    def delete_queue_item_by_obj(self, item):
        row = self.merge_queue_list.row(item)
        if row >= 0:
            del self.multi_merge_files[row]
            if self.multi_merge_play_idx == row:
                self.stop_playback()
                self.multi_merge_play_idx = -1
                self.setWindowTitle(tr("multi_merge_title"))
            elif self.multi_merge_play_idx > row:
                self.multi_merge_play_idx -= 1
            self._refresh_merge_queue_ui()
            self.check_export_ready()

    def delete_merge_queue_item(self):
        if not self.is_multi_merge_mode: return
        selected_items = self.merge_queue_list.selectedItems()
        if not selected_items: return
        item = selected_items[0]
        self.delete_queue_item_by_obj(item)
        
    def filter_by_type(self, target_type):
        self._close_active_cell_editor(commit=True)
        self._updating_all_tracks = True
        
        for row in range(self.tracks_table.rowCount()):
            item = self.tracks_table.item(row, self.COL_SELECT)
            type_item = self.tracks_table.item(row, self.COL_TYPE)
            if item and type_item:
                raw_type = type_item.data(Qt.ItemDataRole.UserRole)
                if not raw_type:
                    txt = type_item.text()
                    raw_type = "video" if txt in ["비디오", "Video", "動画", "视频"] else "audio" if txt in ["오디오", "Audio", "音声", "音频"] else "subtitle" if txt in ["자막", "Subtitle", "字幕"] else txt
                    
                checked = (target_type == "all") or (raw_type == target_type)
                item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
                if 0 <= row < len(self.track_entries):
                    self.track_entries[row]["checked"] = checked
                        
        self._updating_all_tracks = False
        self.update_header_checkbox_state()
        self.check_export_ready()

    def on_header_clicked(self, logicalIndex):
        if logicalIndex == 0:
            self.header_checkbox.toggle()
        elif logicalIndex == 1:
            menu = QMenu(self)
            menu.setStyleSheet("QMenu { background-color: #2b2b2b; color: white; border: 1px solid #444; } QMenu::item:selected { background-color: #555; }")
            
            act_all = menu.addAction(tr("menu_type_all"))
            menu.addSeparator()
            act_vid = menu.addAction(tr("menu_type_vid"))
            act_aud = menu.addAction(tr("menu_type_aud"))
            act_sub = menu.addAction(tr("menu_type_sub"))
            
            action = menu.exec(QCursor.pos())
            if action == act_all:
                self.filter_by_type("all")
            elif action == act_vid:
                self.filter_by_type("video")
            elif action == act_aud:
                self.filter_by_type("audio")
            elif action == act_sub:
                self.filter_by_type("subtitle")

    def update_header_widgets_geometry(self, *args):
        header = self.tracks_table.horizontalHeader()
        h = header.height()
        
        if hasattr(self, 'header_checkbox'):
            x0 = header.sectionViewportPosition(0)
            w0 = header.sectionSize(0)
            self.header_checkbox.setGeometry(x0, 0, w0, h)
            self.header_checkbox.show()
            self.header_checkbox.raise_()

    def update_header_checkbox_state(self, item=None):
        if getattr(self, '_updating_all_tracks', False) or not hasattr(self, 'header_checkbox') or not self.tracks_table.rowCount(): return
        if item is not None and item.column() != 0: return
        
        all_checked = True
        for row in range(self.tracks_table.rowCount()):
            chk = self.tracks_table.item(row, 0)
            if chk and chk.checkState() != Qt.CheckState.Checked:
                all_checked = False
                break
        
        self.header_checkbox.blockSignals(True)
        self.header_checkbox.setChecked(all_checked)
        self.header_checkbox.blockSignals(False)

    def toggle_all_tracks(self, state):
        self._close_active_cell_editor(commit=True)
        self._updating_all_tracks = True
        # state could be int (0/2) from QCheckBox, map to Qt.CheckState
        checked = (state == 2)
        chk_state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for row in range(self.tracks_table.rowCount()):
            item = self.tracks_table.item(row, self.COL_SELECT)
            if item:
                item.setCheckState(chk_state)
            if 0 <= row < len(self.track_entries):
                self.track_entries[row]["checked"] = checked
        self._updating_all_tracks = False
        self.check_export_ready()

    def on_track_item_changed(self, item):
        if getattr(self, '_updating_all_tracks', False):
            return
        if item and item.column() == self.COL_SELECT:
            row = item.row()
            if 0 <= row < len(self.track_entries):
                self.track_entries[row]["checked"] = (item.checkState() == Qt.CheckState.Checked)
            self.update_header_checkbox_state(item)
            self.check_export_ready()

    def check_export_ready(self, item=None):
        if self.is_multi_merge_mode:
            self.export_btn.setEnabled(len(self.multi_merge_files) > 1)
            self.export_btn.setText(tr("btn_start_merge"))
            return
            
        if not self.file_path:
            self.export_btn.setEnabled(False)
            self.export_btn.setText(tr("btn_export"))
            return

        ready = False
        
        if len(self.segments) > 0:
            ready = True
            if len(self.segments) > 1:
                self.merge_checkbox.setEnabled(True)
            else:
                self.merge_checkbox.setEnabled(False)
                self.merge_checkbox.setChecked(False)
        else:
            self.merge_checkbox.setEnabled(False)
            self.merge_checkbox.setChecked(False)
            
            # 파일이 로드되었고 최소 하나 이상의 트랙이 선택되어 있으면 컨테이너 리먹싱/내보내기 활성화
            row_count = self.tracks_table.rowCount()
            if row_count == 0:
                ready = True
            else:
                for row in range(row_count):
                    chk_item = self.tracks_table.item(row, 0)
                    if chk_item and chk_item.checkState() == Qt.CheckState.Checked:
                        ready = True
                        break

        self.export_btn.setEnabled(ready)
        self.export_btn.setText(tr("btn_export"))

    def set_start_mark(self):
        if getattr(self, 'is_multi_merge_mode', False): return
        self.start_time = self._current_mark_pos_ms()
        self.end_time = 0 # Reset end time for a new segment
        self._has_start_mark = True
        self.update_segments_list()
        self.slider.set_current_selection(self.start_time, -1)
        self.check_export_ready()

        status_msg = None
        try:
            kf_idx = self._ensure_keyframe_index()
            if kf_idx is not None:
                prev_kf, _, is_on_kf = kf_idx.find_enclosing(self.start_time / 1000.0, timeout=2)
                if prev_kf is not None:
                    start_str = self.format_time_ms(self.start_time)
                    if is_on_kf:
                        status_msg = tr("status_start_set_kf", time=start_str)
                    else:
                        kf_str = self.format_time_ms(int(round(prev_kf * 1000)))
                        status_msg = tr("status_start_set_non_kf", time=start_str, kf_time=kf_str)
        except Exception:
            status_msg = None

        if not status_msg:
            status_msg = tr("status_start_set", time=self.format_time_ms(self.start_time))
        self.statusBar().showMessage(status_msg)

    def set_end_mark(self):
        if getattr(self, 'is_multi_merge_mode', False): return
        if not getattr(self, '_has_start_mark', False):
             QMessageBox.warning(self, tr("dialog_warn_title"), tr("dialog_warn_end_before_start"))
             return
             
        current_pos = self._current_mark_pos_ms()
        if current_pos <= self.start_time:
             QMessageBox.warning(self, tr("dialog_warn_title"), tr("dialog_warn_end_before_start"))
             return
        
        self.end_time = current_pos
        self.update_segments_list()
        
        # Save the segment
        self.segments.append((self.start_time, self.end_time))
        self.slider.set_segments(self.segments)
        self.slider.set_current_selection(-1, -1) # Clear current selection visual after saving
        
        # Reset current selection state so next 'start' can be made cleanly
        self.start_time = 0
        self.end_time = 0
        self._has_start_mark = False
        self.update_segments_list()
        
        self.check_export_ready()
        self.statusBar().showMessage(tr("status_segment_saved", start=self.format_time_ms(self.segments[-1][0]), end=self.format_time_ms(self.segments[-1][1])))

    def clear_segments(self):
        if getattr(self, 'is_multi_merge_mode', False): return
        self.segments = []
        self.start_time = 0
        self.end_time = 0
        self._has_start_mark = False
        self.slider.set_segments(self.segments)
        self.slider.set_current_selection(-1, -1)
        self.update_segments_list()
        self.check_export_ready()
        self.statusBar().showMessage(tr("status_all_cleared"))

    def trigger_screenshot_flash(self):
        try:
            if not hasattr(self, '_flash_widget') or self._flash_widget is None:
                self._flash_widget = QWidget(self.central_widget)
                self._flash_widget.setStyleSheet("background-color: rgba(255, 255, 255, 175);")
                self._flash_widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            
            v_geo = self.video_widget.geometry()
            self._flash_widget.setGeometry(v_geo)
            self._flash_widget.show()
            self._flash_widget.raise_()
            
            QTimer.singleShot(75, self._flash_widget.hide)
        except Exception:
            pass

    def take_screenshot(self):
        if not hasattr(self, 'player') or not self.player:
            return
        
        current_file = getattr(self, 'file_path', None)
        if not current_file and getattr(self, 'is_multi_merge_mode', False):
            if hasattr(self, 'multi_merge_files') and 0 <= getattr(self, 'multi_merge_play_idx', -1) < len(self.multi_merge_files):
                current_file = self.multi_merge_files[self.multi_merge_play_idx]
                
        if not current_file:
            return
            
        save_dir = os.path.dirname(os.path.abspath(current_file))
        if not os.path.exists(save_dir) or not os.access(save_dir, os.W_OK):
            save_dir = os.path.expanduser("~")
            
        base_name = os.path.splitext(os.path.basename(current_file))[0]
        
        pos_sec = 0.0
        try:
            pos_sec = float(self.player.time_pos or 0.0)
        except Exception:
            pos_sec = 0.0
            
        h = int(pos_sec // 3600)
        m = int((pos_sec % 3600) // 60)
        s = int(pos_sec % 60)
        ms = int(round((pos_sec - int(pos_sec)) * 1000))
        if ms >= 1000:
            s += 1
            ms = 0
            
        time_str = f"{h:02d}-{m:02d}-{s:02d}_{ms:03d}"
        file_name = f"{base_name}_shot_{time_str}.png"
        full_path = os.path.join(save_dir, file_name)
        
        counter = 1
        while os.path.exists(full_path):
            full_path = os.path.join(save_dir, f"{base_name}_shot_{time_str}_{counter}.png")
            counter += 1
            
        norm_path = os.path.normpath(full_path)
        try:
            self.player.command('screenshot-to-file', norm_path, 'video')
        except Exception as e:
            print(f"Screenshot failed: {e}")
            return
                
        self.trigger_screenshot_flash()
        
        def on_saved(target_path):
            if os.path.exists(target_path):
                try:
                    pix = QPixmap(target_path)
                    if not pix.isNull():
                        QApplication.clipboard().setPixmap(pix)
                except Exception:
                    pass
            self.statusBar().showMessage(tr("status_screenshot_saved", path=os.path.basename(target_path)), 4000)
            
        QTimer.singleShot(120, lambda: on_saved(full_path))

    def inverse_segments(self):
        if getattr(self, 'is_multi_merge_mode', False): return
        if not self.file_path: return
        total_duration = self._mpv_dur_ms()
        if total_duration <= 0: return

        if not self.segments:
            # 선택 영역이 없으면 전체를 선택
            self.segments = [(0, total_duration)]
        else:
            # 겹치는 구간 병합 후 역순 구간 계산
            sorted_segs = sorted(self.segments, key=lambda x: x[0])
            merged = []
            for s in sorted_segs:
                if not merged:
                    merged.append(s)
                else:
                    last = merged[-1]
                    if s[0] <= last[1]:
                        merged[-1] = (last[0], max(last[1], s[1]))
                    else:
                        merged.append(s)
            
            new_segments = []
            curr_time = 0
            for s, e in merged:
                if s > curr_time:
                    new_segments.append((curr_time, s))
                curr_time = max(curr_time, e)
            
            if curr_time < total_duration:
                new_segments.append((curr_time, total_duration))
                
            self.segments = new_segments
            
        self.slider.set_segments(self.segments)
        self.update_segments_list()
        self.check_export_ready()
        self.statusBar().showMessage(tr("status_inverse"))

    def _fit_tracks_table_columns(self):
        if not hasattr(self, 'tracks_table'):
            return
        header = self.tracks_table.horizontalHeader()
        font = header.font()
        font.setBold(True)
        fm = QFontMetrics(font)
        cell_fm = QFontMetrics(self.tracks_table.font())
        min_widths = {
            self.COL_TYPE: max(
                76,
                cell_fm.horizontalAdvance(tr("type_video")) + 24,
                cell_fm.horizontalAdvance(tr("type_audio")) + 24,
                cell_fm.horizontalAdvance(tr("type_sub")) + 24,
            ),
            self.COL_CODEC: 105,
            self.COL_CHANNELS: 102,
            self.COL_COPY: 85,
            self.COL_LANG: 65,
            self.COL_NAME: 220,
            self.COL_ID: 70,
            self.COL_DEFAULT: 90,
            self.COL_FORCED: 120,
        }
        for col, base_w in min_widths.items():
            h_item = self.tracks_table.horizontalHeaderItem(col)
            h_text = h_item.text() if h_item else ""
            text_w = fm.horizontalAdvance(h_text) + 26 if h_text else 0
            self.tracks_table.setColumnWidth(col, max(base_w, text_w))

    def _set_track_hovered_row(self, row):
        if hasattr(self, 'track_row_delegate') and self.track_row_delegate.hovered_row != row:
            self.track_row_delegate.set_hovered_row(row)
            self.tracks_table.viewport().update()

    @staticmethod
    def _type_rank(type_str):
        return {"video": 0, "audio": 1, "subtitle": 2}.get(type_str, 3)

    def _find_track_row_by_uid(self, uid):
        for idx, entry in enumerate(self.track_entries):
            if entry.get("uid") == uid:
                return idx
        return -1

    def can_move_track_row(self, row, delta):
        target = row + delta
        if not (0 <= row < len(self.track_entries) and 0 <= target < len(self.track_entries)):
            return False
        return self.track_entries[row].get("type") == self.track_entries[target].get("type")

    def _format_audio_channels(self, entry):
        if entry.get("type") != "audio":
            return ""
        ch = int(entry.get("channels", 0) or 0)
        mode = (entry.get("mode") or "copy").lower()
        eff_ch = 6 if (mode in ("eac3", "ac3") and ch > 6) else ch
        layout_map = {
            1: "1.0 (1ch)",
            2: "2.0 (2ch)",
            3: "2.1 (3ch)",
            6: "5.1 (6ch)",
            7: "6.1 (7ch)",
            8: "7.1 (8ch)",
        }
        if eff_ch in layout_map:
            return layout_map[eff_ch]
        return f"{eff_ch}ch" if eff_ch > 0 else ""

    def _format_track_id_label(self, entry):
        origin = entry.get("origin", "original")
        sid = entry.get("source_stream_id", "")
        if origin == "cloned_audio":
            return f"{sid} ({tr('track_origin_clone_badge')})"
        if origin == "external_audio":
            return tr("track_origin_ext_badge")
        return str(sid)

    def _build_track_action_widget(self, row, entry):
        uid = entry["uid"]
        type_str = entry.get("type", "")
        origin = entry.get("origin", "original")

        container = _TrackActionCellWidget(self, row)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 2, 6, 2)
        layout.setSpacing(4)
        layout.addStretch()

        clone_btn_style = """
            QPushButton {
                background-color: #363636; color: #f0d070; border: 1px solid #66582a;
                border-radius: 3px; padding: 1px 7px; font-size: 11px; font-weight: 500;
            }
            QPushButton:hover {
                background-color: #4a4020; border-color: #d4af37; color: #ffffff;
            }
            QPushButton:pressed { background-color: #2b2412; }
        """
        move_btn_style = """
            QPushButton {
                background-color: #383838; color: #e0e0e0; border: 1px solid #555555;
                border-radius: 3px; padding: 0px; font-size: 10px;
            }
            QPushButton:hover:enabled {
                background-color: #4f4f4f; border-color: #999999; color: #ffffff;
            }
            QPushButton:pressed:enabled { background-color: #282828; }
            QPushButton:disabled {
                background-color: #262626; color: #525252; border-color: #383838;
            }
        """
        remove_btn_style = """
            QPushButton {
                background-color: #3a2b2b; color: #e89999; border: 1px solid #6a4444;
                border-radius: 3px; padding: 0px; font-size: 10px; font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5c3333; border-color: #e06666; color: #ffffff;
            }
            QPushButton:pressed { background-color: #2d1e1e; }
        """

        if type_str == "audio":
            btn_clone = QPushButton(tr("btn_track_clone_audio"), container)
            btn_clone.setFixedHeight(20)
            btn_clone.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn_clone.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_clone.setToolTip(tr("tooltip_track_clone_audio"))
            btn_clone.setStyleSheet(clone_btn_style)
            btn_clone.clicked.connect(lambda _c=False, u=uid: self._on_row_clone_btn_clicked(u))
            layout.addWidget(btn_clone)

            if origin in ("cloned_audio", "external_audio"):
                btn_remove = QPushButton("✕", container)
                btn_remove.setFixedSize(20, 20)
                btn_remove.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                btn_remove.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_remove.setToolTip(tr("tooltip_track_remove"))
                btn_remove.setStyleSheet(remove_btn_style)
                btn_remove.clicked.connect(lambda _c=False, u=uid: self.remove_track_row_by_uid(u))
                layout.addWidget(btn_remove)

        btn_up = QPushButton("▲", container)
        btn_up.setFixedSize(22, 20)
        btn_up.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn_up.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_up.setToolTip(tr("tooltip_track_up"))
        btn_up.setStyleSheet(move_btn_style)
        btn_up.setEnabled(self.can_move_track_row(row, -1))
        btn_up.clicked.connect(lambda _c=False, u=uid: self.move_track_row_by_uid(u, -1))
        layout.addWidget(btn_up)

        btn_down = QPushButton("▼", container)
        btn_down.setFixedSize(22, 20)
        btn_down.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn_down.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_down.setToolTip(tr("tooltip_track_down"))
        btn_down.setStyleSheet(move_btn_style)
        btn_down.setEnabled(self.can_move_track_row(row, 1))
        btn_down.clicked.connect(lambda _c=False, u=uid: self.move_track_row_by_uid(u, 1))
        layout.addWidget(btn_down)

        return container

    def _render_tracks_table(self, select_row=None):
        self._close_active_cell_editor(commit=False)
        self._updating_all_tracks = True
        try:
            self.tracks_table.setRowCount(0)
            self.tracks_table.setRowCount(len(self.track_entries))
            for row, entry in enumerate(self.track_entries):
                # 0: 선택 (체크박스)
                chk_item = QTableWidgetItem()
                chk_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                chk_item.setCheckState(Qt.CheckState.Checked if entry.get("checked", True) else Qt.CheckState.Unchecked)
                self.tracks_table.setItem(row, self.COL_SELECT, chk_item)

                # 1: 유형
                type_str = entry.get("type", "")
                lbl = tr("type_video") if type_str == "video" else tr("type_audio") if type_str == "audio" else tr("type_sub") if type_str == "subtitle" else type_str
                type_item = QTableWidgetItem(lbl)
                type_item.setData(Qt.ItemDataRole.UserRole, type_str)
                self.tracks_table.setItem(row, self.COL_TYPE, type_item)

                # 2: 코덱
                mode = (entry.get("mode") or "copy").lower()
                raw_codec = str(entry.get("codec", ""))
                codec_text = f"{raw_codec} → {mode}" if (type_str == "audio" and mode != "copy") else raw_codec
                codec_item = QTableWidgetItem(codec_text)
                codec_item.setData(Qt.ItemDataRole.UserRole, int(entry.get("channels", 0) or 0))
                self.tracks_table.setItem(row, self.COL_CODEC, codec_item)

                # 3: 오디오 채널 (비디오/자막은 빈 칸)
                self.tracks_table.setItem(row, self.COL_CHANNELS, QTableWidgetItem(self._format_audio_channels(entry)))

                # 4: 항목 복사 (원래대로 텍스트 예/아니오 표시)
                copy_text = tr("yes") if mode == "copy" else tr("no")
                self.tracks_table.setItem(row, self.COL_COPY, QTableWidgetItem(copy_text))

                # 5: 언어
                self.tracks_table.setItem(row, self.COL_LANG, QTableWidgetItem(str(entry.get("language", "und"))))

                # 6: 이름
                self.tracks_table.setItem(row, self.COL_NAME, QTableWidgetItem(str(entry.get("title", ""))))

                # 7: ID
                id_item = QTableWidgetItem(self._format_track_id_label(entry))
                id_item.setData(Qt.ItemDataRole.UserRole, entry.get("uid"))
                self.tracks_table.setItem(row, self.COL_ID, id_item)

                # 8: 기본 트랙
                is_def = bool(entry.get("default"))
                def_item = QTableWidgetItem(tr("yes") if is_def else tr("no"))
                def_item.setData(Qt.ItemDataRole.UserRole, is_def)
                self.tracks_table.setItem(row, self.COL_DEFAULT, def_item)

                # 9: Forced display
                is_forced = bool(entry.get("forced"))
                forced_item = QTableWidgetItem(tr("yes") if is_forced else tr("no"))
                forced_item.setData(Qt.ItemDataRole.UserRole, is_forced)
                self.tracks_table.setItem(row, self.COL_FORCED, forced_item)

                # 10: 우측 액션 영역 (+ 변환 복제, ✕ 삭제, ▲, ▼)
                action_item = QTableWidgetItem("")
                action_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.tracks_table.setItem(row, self.COL_ACTIONS, action_item)
                self.tracks_table.setCellWidget(row, self.COL_ACTIONS, self._build_track_action_widget(row, entry))
        finally:
            self._updating_all_tracks = False

        if select_row is not None and 0 <= select_row < len(self.track_entries):
            self.tracks_table.selectRow(select_row)
        self.update_header_checkbox_state()
        self.tracks_table.viewport().update()

    def load_tracks_to_table(self, file_path):
        self._close_active_cell_editor(commit=False)
        tracks = video_cutter.get_media_tracks(file_path)
        self.track_entries = []
        self._tracks_reordered_or_edited = False
        for track in tracks:
            self._track_uid_seq += 1
            self.track_entries.append({
                "uid": self._track_uid_seq,
                "origin": "original",
                "source_path": None,
                "source_stream_id": track.get("id"),
                "type": track.get("type", ""),
                "codec": str(track.get("codec", "")),
                "channels": int(track.get("channels", 0) or 0),
                "mode": "copy",
                "language": str(track.get("language", "und")),
                "title": str(track.get("title", "")),
                "default": bool(track.get("default")),
                "forced": bool(track.get("forced")),
                "checked": True,
            })
        self.track_entries.sort(key=lambda e: self._type_rank(e.get("type")))
        self._render_tracks_table(select_row=0 if self.track_entries else None)

    def _popup_clone_audio_menu(self, target_row):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background-color: #2b2b2b; color: white; border: 1px solid #444; } QMenu::item:selected { background-color: #555; }")
        act_eac3 = menu.addAction(tr("ctx_track_clone_eac3"))
        act_ac3 = menu.addAction(tr("ctx_track_clone_ac3"))
        act_aac = menu.addAction(tr("ctx_track_clone_aac"))
        chosen = menu.exec(QCursor.pos())
        if chosen == act_eac3:
            self.clone_audio_track(target_row, "eac3")
        elif chosen == act_ac3:
            self.clone_audio_track(target_row, "ac3")
        elif chosen == act_aac:
            self.clone_audio_track(target_row, "aac")

    def _on_row_clone_btn_clicked(self, uid):
        row = self._find_track_row_by_uid(uid)
        if row < 0:
            return
        self.tracks_table.selectRow(row)
        self._popup_clone_audio_menu(row)

    def clone_audio_track(self, row, mode):
        self._close_active_cell_editor(commit=True)
        if not (0 <= row < len(self.track_entries)):
            return
        src = self.track_entries[row]
        if src.get("type") != "audio":
            return
        ch = int(src.get("channels", 0) or 0)
        mode = (mode or "eac3").lower()
        mode_tag = (
            "EAC3 5.1" if (mode == "eac3" and ch > 6) else
            "EAC3" if mode == "eac3" else
            "AC3 5.1" if (mode == "ac3" and ch > 6) else
            "AC3" if mode == "ac3" else
            "AAC"
        )
        orig_title = (src.get("title") or "").strip()
        new_title = f"{orig_title} [{mode_tag}]" if orig_title else mode_tag

        self._track_uid_seq += 1
        cloned = dict(src)
        cloned["uid"] = self._track_uid_seq
        cloned["origin"] = "cloned_audio"
        cloned["mode"] = mode
        cloned["default"] = False
        cloned["checked"] = True
        cloned["title"] = new_title

        insert_pos = row + 1
        self.track_entries.insert(insert_pos, cloned)
        self._tracks_reordered_or_edited = True
        self._render_tracks_table(select_row=insert_pos)
        self.check_export_ready()
        self.statusBar().showMessage(tr("status_track_cloned", name=new_title))

    def move_track_row_by_uid(self, uid, delta):
        row = self._find_track_row_by_uid(uid)
        if row >= 0:
            self.move_track_row(delta, row=row)

    def move_track_row(self, delta, row=None):
        self._close_active_cell_editor(commit=True)
        if row is None:
            row = self.tracks_table.currentRow()
        if not self.can_move_track_row(row, delta):
            return
        target = row + delta
        self.track_entries[row], self.track_entries[target] = self.track_entries[target], self.track_entries[row]
        moved_type = self.track_entries[target].get("type")
        if moved_type in ("audio", "subtitle"):
            same_type_indices = [i for i, e in enumerate(self.track_entries) if e.get("type") == moved_type]
            if same_type_indices and same_type_indices[0] == target:
                for idx in same_type_indices:
                    self.track_entries[idx]["default"] = (idx == target)
        self._tracks_reordered_or_edited = True
        self._render_tracks_table(select_row=target)

    def set_track_default(self, row, toggle=False):
        self._close_active_cell_editor(commit=True)
        if not (0 <= row < len(self.track_entries)):
            return
        target_entry = self.track_entries[row]
        target_type = target_entry.get("type")
        new_state = (not bool(target_entry.get("default"))) if toggle else True
        if new_state and target_type in ("audio", "subtitle", "video"):
            for i, e in enumerate(self.track_entries):
                if e.get("type") == target_type:
                    e["default"] = (i == row)
        else:
            target_entry["default"] = new_state
        self._tracks_reordered_or_edited = True
        self._render_tracks_table(select_row=row)

    def open_external_audio_dialog(self):
        if not getattr(self, 'file_path', None) or getattr(self, 'is_multi_merge_mode', False):
            QMessageBox.information(self, tr("dialog_warn_title"), tr("dialog_need_video_for_audio"))
            return
        ext_list = " ".join(f"*{ext}" for ext in sorted(video_cutter.SUPPORTED_AUDIO_EXTENSIONS))
        files, _ = QFileDialog.getOpenFileNames(
            self,
            tr("dialog_open_audio"),
            os.path.dirname(self.file_path) if getattr(self, 'file_path', None) else "",
            f"{tr('filter_audio_files')} ({ext_list});;{tr('filter_all_files')} (*.*)"
        )
        if files:
            self.add_external_audio_files(files)

    def add_external_audio_files(self, file_paths):
        if not getattr(self, 'file_path', None) or getattr(self, 'is_multi_merge_mode', False):
            QMessageBox.information(self, tr("dialog_warn_title"), tr("dialog_need_video_for_audio"))
            return
        added_names = []
        last_row = None
        insert_idx = 0
        for i, e in enumerate(self.track_entries):
            if e.get("type") in ("video", "audio"):
                insert_idx = i + 1
        for path in file_paths:
            tracks = video_cutter.get_media_tracks(path)
            audio_streams = [t for t in tracks if t.get("type") == "audio"]
            if not audio_streams:
                QMessageBox.warning(
                    self,
                    tr("dialog_audio_add_fail_title"),
                    tr("dialog_audio_add_fail_msg", name=os.path.basename(path))
                )
                continue
            fallback_name = os.path.splitext(os.path.basename(path))[0]
            for st in audio_streams:
                self._track_uid_seq += 1
                title = (st.get("title") or "").strip() or fallback_name
                new_entry = {
                    "uid": self._track_uid_seq,
                    "origin": "external_audio",
                    "source_path": path,
                    "source_stream_id": st.get("id", 0),
                    "type": "audio",
                    "codec": str(st.get("codec", "")),
                    "channels": int(st.get("channels", 0) or 0),
                    "mode": "copy",
                    "language": str(st.get("language", "und")),
                    "title": title,
                    "default": False,
                    "forced": False,
                    "checked": True,
                }
                self.track_entries.insert(insert_idx, new_entry)
                last_row = insert_idx
                insert_idx += 1
            try:
                if hasattr(self, 'player') and self.player:
                    self.player.command("audio-add", path, "auto")
            except Exception:
                pass
            added_names.append(os.path.basename(path))

        if added_names:
            self._tracks_reordered_or_edited = True
            self._render_tracks_table(select_row=last_row)
            self.check_export_ready()
            self.statusBar().showMessage(tr("status_external_audio_added", name=", ".join(added_names)))

    def remove_track_row_by_uid(self, uid):
        row = self._find_track_row_by_uid(uid)
        if row >= 0:
            self.remove_track_row(row)

    def remove_track_row(self, row):
        self._close_active_cell_editor(commit=True)
        if not (0 <= row < len(self.track_entries)):
            return
        if self.track_entries[row].get("origin") not in ("cloned_audio", "external_audio"):
            return
        self.track_entries.pop(row)
        self._tracks_reordered_or_edited = True
        next_sel = min(row, len(self.track_entries) - 1) if self.track_entries else None
        self._render_tracks_table(select_row=next_sel)
        self.check_export_ready()
        self.statusBar().showMessage(tr("status_track_removed"))

    def _close_active_cell_editor(self, commit=True, expected_state=None):
        state = getattr(self, '_active_cell_editor', None)
        if expected_state is not None and state is not expected_state:
            return
        if not state or state.get("done"):
            self._set_shortcuts_enabled(True)
            return
        state["done"] = True
        self._active_cell_editor = None
        row = state["row"]
        col = state["col"]
        editor = state["editor"]
        editor.blockSignals(True)
        if commit and 0 <= row < len(self.track_entries):
            new_val = editor.text().strip() if col == self.COL_LANG else editor.text()
            entry = self.track_entries[row]
            key = "language" if col == self.COL_LANG else "title"
            if key == "language" and not new_val:
                new_val = "und"
            if entry.get(key) != new_val:
                entry[key] = new_val
                self._tracks_reordered_or_edited = True
                self.statusBar().showMessage(tr("status_track_renamed"))
            item = self.tracks_table.item(row, col)
            if item:
                item.setText(new_val)
        if 0 <= row < self.tracks_table.rowCount():
            self.tracks_table.removeCellWidget(row, col)
        editor.deleteLater()
        self._set_shortcuts_enabled(True)

    def _open_inline_editor(self, row, col):
        if col not in (self.COL_NAME, self.COL_LANG) or not (0 <= row < len(self.track_entries)):
            return
        self._close_active_cell_editor(commit=True)
        entry = self.track_entries[row]
        init_text = entry.get("language", "und") if col == self.COL_LANG else entry.get("title", "")
        editor = QLineEdit(str(init_text), self.tracks_table)
        editor.setStyleSheet(
            "QLineEdit { background-color: #1e1e1e; color: #ffffff; "
            "border: 1px solid #0078d7; padding: 1px 4px; font-size: 11px; }"
        )
        esc_filter = _InlineEditEscFilter(self, editor)
        editor.installEventFilter(esc_filter)
        state = {
            "row": row,
            "col": col,
            "orig": init_text,
            "editor": editor,
            "esc_filter": esc_filter,
            "done": False,
        }
        self._active_cell_editor = state
        self._set_shortcuts_enabled(False)
        item = self.tracks_table.item(row, col)
        if item:
            self.tracks_table.scrollToItem(item)
        self.tracks_table.setCellWidget(row, col, editor)
        editor.setFocus(Qt.FocusReason.MouseFocusReason)
        editor.selectAll()
        editor.returnPressed.connect(lambda s=state: self._close_active_cell_editor(commit=True, expected_state=s))
        editor.editingFinished.connect(lambda s=state: self._close_active_cell_editor(commit=True, expected_state=s))

    def on_track_cell_double_clicked(self, row, col):
        if not (0 <= row < len(self.track_entries)):
            return
        if col in (self.COL_NAME, self.COL_LANG):
            self._open_inline_editor(row, col)
        elif col == self.COL_DEFAULT:
            self.set_track_default(row, toggle=True)

    def show_tracks_context_menu(self, pos):
        if not getattr(self, 'file_path', None) or getattr(self, 'is_multi_merge_mode', False):
            return
        item = self.tracks_table.itemAt(pos)
        row = item.row() if item else self.tracks_table.currentRow()
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background-color: #2b2b2b; color: white; border: 1px solid #444; } QMenu::item:selected { background-color: #555; }")

        if 0 <= row < len(self.track_entries):
            self.tracks_table.selectRow(row)
            entry = self.track_entries[row]
            if entry.get("type") == "audio":
                clone_sub = menu.addMenu(tr("ctx_track_clone_menu"))
                clone_sub.setStyleSheet(menu.styleSheet())
                act_c_eac3 = clone_sub.addAction(tr("ctx_track_clone_eac3"))
                act_c_ac3 = clone_sub.addAction(tr("ctx_track_clone_ac3"))
                act_c_aac = clone_sub.addAction(tr("ctx_track_clone_aac"))
                menu.addSeparator()
            else:
                act_c_eac3 = act_c_ac3 = act_c_aac = None

            act_up = menu.addAction(tr("ctx_track_move_up"))
            act_up.setEnabled(self.can_move_track_row(row, -1))
            act_down = menu.addAction(tr("ctx_track_move_down"))
            act_down.setEnabled(self.can_move_track_row(row, 1))
            act_def = menu.addAction(tr("ctx_track_set_default"))
            menu.addSeparator()
            act_edit_name = menu.addAction(tr("ctx_track_edit_name"))
            act_edit_lang = menu.addAction(tr("ctx_track_edit_lang"))
            menu.addSeparator()
            act_add_ext = menu.addAction(tr("ctx_track_add_external_audio"))
            act_rem = None
            if entry.get("origin") in ("cloned_audio", "external_audio"):
                act_rem = menu.addAction(tr("ctx_track_remove"))

            chosen = menu.exec(self.tracks_table.viewport().mapToGlobal(pos))
            if not chosen:
                return
            if chosen == act_c_eac3:
                self.clone_audio_track(row, "eac3")
            elif chosen == act_c_ac3:
                self.clone_audio_track(row, "ac3")
            elif chosen == act_c_aac:
                self.clone_audio_track(row, "aac")
            elif chosen == act_up:
                self.move_track_row(-1)
            elif chosen == act_down:
                self.move_track_row(1)
            elif chosen == act_def:
                self.set_track_default(row, toggle=False)
            elif chosen == act_edit_name:
                self._open_inline_editor(row, self.COL_NAME)
            elif chosen == act_edit_lang:
                self._open_inline_editor(row, self.COL_LANG)
            elif chosen == act_add_ext:
                self.open_external_audio_dialog()
            elif act_rem is not None and chosen == act_rem:
                self.remove_track_row(row)
        else:
            act_add_ext = menu.addAction(tr("ctx_track_add_external_audio"))
            chosen = menu.exec(self.tracks_table.viewport().mapToGlobal(pos))
            if chosen == act_add_ext:
                self.open_external_audio_dialog()

    def export_video(self):
        if self.is_multi_merge_mode and len(self.multi_merge_files) > 1:
            extensions = {os.path.splitext(f)[1].lower() for f in self.multi_merge_files}
            if len(extensions) > 1:
                msg_box = QMessageBox(self)
                msg_box.setIcon(QMessageBox.Icon.Warning)
                msg_box.setWindowTitle(tr("dialog_diff_ext_title"))
                msg_box.setText(tr("dialog_diff_ext_msg"))
                
                btn_yes = msg_box.addButton(tr("dialog_btn_force_merge"), QMessageBox.ButtonRole.YesRole)
                btn_cancel = msg_box.addButton(tr("dialog_btn_cancel"), QMessageBox.ButtonRole.RejectRole)
                msg_box.setDefaultButton(btn_cancel)
                
                msg_box.exec()
                if msg_box.clickedButton() == btn_cancel:
                    return

            first_file = self.multi_merge_files[0]
            dir_name = os.path.dirname(first_file)
            base_name, ext = os.path.splitext(os.path.basename(first_file))
            ext = ext.lower() if ext else ".mkv"
            default_output = os.path.join(dir_name, f"{base_name}_merged{ext}")
            
            desc = tr("filter_audio_files") if ext in ['.m4a', '.mp3', '.mka', '.aac', '.flac', '.wav', '.ogg'] else tr("filter_sub_files") if ext in ['.srt', '.mks', '.ass', '.vtt'] else tr("filter_video_files")
            output_path, _ = QFileDialog.getSaveFileName(self, tr("dialog_save_merge"), default_output, f"{desc} (*{ext});;{tr('filter_all_files')} (*)")
            if output_path:
                cmd, lst_file = video_cutter.build_merge_cmd(self.multi_merge_files, output_path)
                if not cmd:
                    QMessageBox.critical(self, tr("dialog_export_fail_title"), lst_file)
                    return
                # Multi-merge specific progress
                tasks = [{'cmd': cmd, 'desc': tr("task_merge_multi"), 'duration_ms': 0, 'cleanup_file': lst_file, 'output': output_path}]
                self.start_export_worker(tasks, [output_path])
            return
            
        self._close_active_cell_editor(commit=True)
        has_segments = len(self.segments) > 0
        has_track_changes = bool(getattr(self, '_tracks_reordered_or_edited', False))
        selected_specs = []
        selected_track_types = []
        selected_track_codecs = []
        any_checked = False
        
        if self.file_path:
            for row, entry in enumerate(self.track_entries):
                chk_item = self.tracks_table.item(row, self.COL_SELECT)
                is_checked = (chk_item.checkState() == Qt.CheckState.Checked) if chk_item else bool(entry.get("checked", True))
                entry["checked"] = is_checked
                if not is_checked or entry.get("origin") != "original":
                    has_track_changes = True
                if is_checked:
                    any_checked = True
                    if entry.get("mode", "copy") != "copy":
                        has_track_changes = True
                    spec = dict(entry)
                    selected_specs.append(spec)
                    selected_track_types.append(spec.get("type", ""))
                    selected_track_codecs.append((spec.get("codec") or "").lower())

        if not self.file_path or (not has_segments and self.tracks_table.rowCount() > 0 and not any_checked):
            return

        dir_name = os.path.dirname(self.file_path)
        base_name, original_ext = os.path.splitext(os.path.basename(self.file_path))
        original_ext = original_ext.lower() if original_ext else ".mkv"
        
        ext = original_ext
        is_subtitle_export = False
        is_audio_export = False
        file_filter = ""
        
        if "video" not in selected_track_types and len(selected_track_types) > 0:
            if all(t == "subtitle" for t in selected_track_types):
                is_subtitle_export = True
                if len(selected_track_types) == 1:
                    codec = selected_track_codecs[0] if selected_track_codecs else ""
                    if "ass" in codec or "ssa" in codec:
                        ext = ".ass"
                    elif "vtt" in codec or "webvtt" in codec:
                        ext = ".vtt"
                    elif "pgs" in codec or "sup" in codec or "dvd" in codec:
                        ext = ".sup"
                    else:
                        ext = ".srt"
                else:
                    ext = ".mks"
                file_filter = f"{tr('filter_sub_files')} (*.srt *.ass *.vtt *.sup *.mks);;SRT (*.srt);;ASS (*.ass);;WebVTT (*.vtt);;PGS (*.sup);;Matroska (*.mks);;{tr('filter_all_files')} (*.*)"
            elif all(t == "audio" for t in selected_track_types):
                is_audio_export = True
                if len(selected_track_types) == 1:
                    conv_mode = selected_specs[0].get("mode", "copy")
                    codec = conv_mode if conv_mode != "copy" else (selected_track_codecs[0] if selected_track_codecs else "")
                    if codec == "aac":
                        ext = ".m4a"
                    elif codec == "eac3":
                        ext = ".eac3"
                    elif codec == "ac3":
                        ext = ".ac3"
                    elif codec == "mp3":
                        ext = ".mp3"
                    elif codec == "flac":
                        ext = ".flac"
                    elif codec == "wav":
                        ext = ".wav"
                    elif codec in ["opus", "vorbis"]:
                        ext = ".ogg"
                    else:
                        ext = ".mka"
                else:
                    ext = ".mka"
                file_filter = f"{tr('filter_audio_files')} (*.m4a *.eac3 *.ac3 *.mp3 *.aac *.flac *.wav *.ogg *.mka);;{tr('filter_all_files')} (*.*)"
            else:
                ext = ".mka"
                file_filter = f"{tr('filter_merge_media')} (*.mka *.mkv);;{tr('filter_all_files')} (*.*)"
        else:
            if original_ext == ".mp4":
                file_filter = f"MP4 (*.mp4);;MKV (*.mkv);;MOV (*.mov);;{tr('filter_all_files')} (*.*)"
            elif original_ext == ".mkv":
                file_filter = f"MKV (*.mkv);;MP4 (*.mp4);;MOV (*.mov);;{tr('filter_all_files')} (*.*)"
            else:
                file_filter = f"{tr('filter_video_files')} (*{original_ext});;MP4 (*.mp4);;MKV (*.mkv);;{tr('filter_all_files')} (*.*)"
        
        if not has_segments:
            suffix = "extracted" if has_track_changes else "remux"
            default_output = os.path.join(dir_name, f"{base_name}_{suffix}{ext}")
        else:
            default_output = os.path.join(dir_name, f"{base_name}_cut{ext}")

        output_path, selected_filter = QFileDialog.getSaveFileName(self, tr("dialog_save_file"), default_output, file_filter)
        
        if output_path:
            output_dir = os.path.dirname(output_path)
            output_base, output_ext = os.path.splitext(os.path.basename(output_path))
            if not output_ext:
                m = re.search(r'\*\.([a-zA-Z0-9]+)', selected_filter)
                if m and m.group(1) != "*":
                    output_ext = "." + m.group(1).lower()
                else:
                    output_ext = ext
                output_path += output_ext

            if os.path.abspath(output_path) == os.path.abspath(self.file_path):
                QMessageBox.warning(self, tr("dialog_warn_title"), tr("dialog_warn_same_file"))
                return

            # Validate PGS to text subtitle conflict
            if is_subtitle_export and output_ext.lower() in [".srt", ".vtt", ".ass", ".ssa"]:
                has_pgs = any("pgs" in c or "sup" in c or "dvd" in c for c in selected_track_codecs)
                if has_pgs:
                    QMessageBox.warning(
                        self,
                        tr("dialog_pgs_warn_title"),
                        tr("dialog_pgs_warn_msg")
                    )
                    return

            process_segments = self.segments if has_segments else [(None, None)]
            total = len(process_segments)
            do_merge = self.merge_checkbox.isChecked() and total > 1
            has_video = ("video" in selected_track_types) or (len(selected_track_types) == 0)
            selected_video_codec = next(((s.get("codec") or "").lower() for s in selected_specs if s.get("type") == "video"), None)

            # MP4 계열 컨테이너로 비디오 내보내기 시 TV/플레이어 호환을 위해 비디오·오디오 트랙만 추출
            export_specs = [dict(s) for s in selected_specs] if selected_specs else None
            if has_video and output_ext.lower() in [".mp4", ".mov", ".m4v"] and export_specs:
                av_specs = [s for s in export_specs if s.get("type") in ("video", "audio")]
                if av_specs:
                    export_specs = av_specs

                # 이미 호환 오디오(AAC/EAC3/AC3 또는 변환 설정 트랙)가 함께 있으면 경고 없이 진행
                audio_specs = [s for s in export_specs if s.get("type") == "audio"]
                incompatible_specs = [
                    s for s in audio_specs
                    if s.get("mode", "copy") == "copy"
                    and video_cutter.is_mp4_incompatible_audio(s.get("codec", ""))
                ]
                has_compatible_audio = any(
                    s.get("mode", "copy") != "copy"
                    or not video_cutter.is_mp4_incompatible_audio(s.get("codec", ""))
                    for s in audio_specs
                )
                if incompatible_specs and not has_compatible_audio:
                    codec_list_str = ", ".join(sorted({(s.get("codec") or "").upper() for s in incompatible_specs if s.get("codec")}))
                    msg_box = QMessageBox(self)
                    msg_box.setIcon(QMessageBox.Icon.Question)
                    msg_box.setWindowTitle(tr("dialog_mp4_audio_title"))
                    msg_box.setText(tr("dialog_mp4_audio_msg", codecs=codec_list_str))
                    btn_eac3 = msg_box.addButton(tr("dialog_btn_conv_eac3"), QMessageBox.ButtonRole.AcceptRole)
                    btn_ac3 = msg_box.addButton(tr("dialog_btn_conv_ac3"), QMessageBox.ButtonRole.ActionRole)
                    btn_aac = msg_box.addButton(tr("dialog_btn_conv_aac"), QMessageBox.ButtonRole.ActionRole)
                    btn_keep = msg_box.addButton(tr("dialog_btn_keep_copy"), QMessageBox.ButtonRole.DestructiveRole)
                    btn_cancel = msg_box.addButton(tr("dialog_cancel"), QMessageBox.ButtonRole.RejectRole)
                    msg_box.setDefaultButton(btn_eac3)
                    msg_box.exec()
                    clicked = msg_box.clickedButton()
                    if clicked == btn_cancel:
                        return
                    elif clicked == btn_eac3:
                        for s in incompatible_specs:
                            s["mode"] = "eac3"
                    elif clicked == btn_ac3:
                        for s in incompatible_specs:
                            s["mode"] = "ac3"
                    elif clicked == btn_aac:
                        for s in incompatible_specs:
                            s["mode"] = "aac"
            
            tasks = []
            generated_files = []
            
            for i, (start_idx, end_idx) in enumerate(process_segments):
                if start_idx is not None and end_idx is not None:
                    duration_ms = max(0, end_idx - start_idx)
                else:
                    duration_ms = self._mpv_dur_ms()
                
                if do_merge:
                    current_output = os.path.join(output_dir, f"{output_base}_temp_part{i+1}{output_ext}")
                elif total > 1:
                    current_output = os.path.join(output_dir, f"{output_base}_{i+1}{output_ext}")
                else:
                    current_output = output_path
                    
                generated_files.append(current_output)
                cmd = video_cutter.build_cut_cmd(
                    self.file_path,
                    start_idx,
                    end_idx,
                    current_output,
                    has_video=has_video,
                    keyframe_index=self.keyframe_index,
                    video_codec=selected_video_codec,
                    total_duration_ms=self._mpv_dur_ms(),
                    faststart=False,
                    track_specs=export_specs,
                )
                task_desc = tr("task_export_sub") if is_subtitle_export else tr("task_export_part", curr=i+1, total=total)
                tasks.append({
                    'cmd': cmd,
                    'desc': task_desc,
                    'duration_ms': duration_ms,
                    'output': current_output
                })
                
            if do_merge:
                merged_output_path = output_path
                merge_cmd, lst_file = video_cutter.build_merge_cmd(
                    generated_files,
                    merged_output_path,
                    has_video=has_video,
                    video_codec=selected_video_codec,
                    faststart=False,
                )
                tasks.append({
                    'cmd': merge_cmd,
                    'desc': tr("task_merge_parts"),
                    'duration_ms': 100, # Small padding for merge time
                    'cleanup_file': lst_file,
                    'output': merged_output_path,
                    'generated_temp_files': generated_files # We need to delete these after
                })
            
            self.start_export_worker(tasks, generated_files if do_merge else [])

    def start_export_worker(self, tasks, temp_files_created):
        self.play_button.setEnabled(False)
        self.export_btn.setEnabled(False)
        self.temp_files_created_by_worker = temp_files_created # to clean up if cancelled/finished
        
        # Create Progress Dialog
        self.progress_dialog = QProgressDialog(tr("dialog_preparing"), tr("dialog_cancel"), 0, 100, self)
        self.progress_dialog.setWindowTitle(tr("dialog_export_progress_title"))
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setValue(0)
        
        self.export_worker = ExportWorker(tasks, self)
        self.export_worker.progress.connect(self.progress_dialog.setValue)
        self.export_worker.log.connect(self.progress_dialog.setLabelText)
        self.export_worker.finished.connect(self.on_export_finished)
        self.progress_dialog.canceled.connect(self.export_worker.cancel)
        
        self.export_worker.start()

    def on_export_finished(self, success, outputs, msg):
        self.play_button.setEnabled(True)
        self.progress_dialog.close()
        
        # Clean up intermediate files from merge step
        if hasattr(self, 'temp_files_created_by_worker'):
            if success:
                # Need to manually clean chunks if everything succeeded but it was a merge
                if any('temp_part' in f for f in self.temp_files_created_by_worker):
                    for f in self.temp_files_created_by_worker:
                        if os.path.exists(f): 
                            try: os.remove(f)
                            except: pass
            else:
                # If cancelled, remove all partial files
                for f in outputs:
                    if os.path.exists(f): 
                        try: os.remove(f)
                        except: pass
                for f in self.temp_files_created_by_worker:
                    if os.path.exists(f): 
                        try: os.remove(f)
                        except: pass
        
        self.check_export_ready() # Sync the button state properly!
        
        if success:
            self.statusBar().showMessage(tr("status_task_complete"))
            QMessageBox.information(self, tr("dialog_done_title"), msg)
        else:
            self.statusBar().showMessage(tr("status_task_failed"))
            QMessageBox.critical(self, tr("dialog_export_fail_title"), msg)

    def closeEvent(self, event):
        try:
            curr_lang = get_current_language()
            set_current_language(curr_lang)
        except Exception:
            pass

        if hasattr(self, '_mpv_timer'):
            self._mpv_timer.stop()
            
        if hasattr(self, 'player'):
            try:
                self.player.terminate()
            except:
                pass
            
        if hasattr(self, 'thumbnail_thread'):
            self.thumbnail_thread.stop()
            
        QApplication.processEvents() # Let Qt internal threads process the stop
        
        if hasattr(self, 'export_worker') and self.export_worker.isRunning():
            self.export_worker.cancel()
        super().closeEvent(event)
