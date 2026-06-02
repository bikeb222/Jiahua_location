import sys
import json
import os
import re

import pyodbc
from PyQt5.QtCore import Qt, QEvent, QPoint
from PyQt5.QtGui import QColor, QFont, QGuiApplication, QPainter, QPolygon
from PyQt5.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


DSN_NAME = "test"

BASE_FONT_SIZE = 15
HEADER_FONT_SIZE = 16
TABLE_FONT_SIZE = 15
STATUS_FONT_SIZE = 13
BASE_SCREEN_WIDTH = 1366
BASE_SCREEN_HEIGHT = 768
BASE_WINDOW_WIDTH = round(BASE_SCREEN_WIDTH * 2 / 3)
BASE_WINDOW_HEIGHT = round(BASE_SCREEN_HEIGHT * 2 / 3)
LOCATION_BARCODE_MAP_FILE = "location_barcode_map.json"
UPDATED_LOCATION_COLOR = QColor(255, 242, 204)


class LargeArrowComboBox(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)

        arrow_box_width = max(26, round(self.height() * 0.82))
        arrow_size = max(12, round(self.height() * 0.34))
        center_x = self.width() - arrow_box_width // 2
        center_y = self.height() // 2
        half = arrow_size // 2

        points = QPolygon(
            [
                QPoint(center_x - half, center_y - half // 3),
                QPoint(center_x + half, center_y - half // 3),
                QPoint(center_x, center_y + half // 2),
            ]
        )

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#4a4a4a"))
        painter.drawPolygon(points)


class ChangeLocationApp(QWidget):
    PREVIOUS_VALUE_ROLE = Qt.UserRole + 1
    HAS_PREVIOUS_ROLE = Qt.UserRole + 2

    ITEM_CODE_COLUMN = 0
    DESCRIPTION_COLUMN = 1
    CURRENT_LOCATION_COLUMN = 2
    PREVIOUS_LOCATION_COLUMN = 3
    STATUS_COLUMN = 4
    DELETE_COLUMN = 5

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Change Location")
        self.last_update_snapshot = []
        self.location_barcode_map, self.location_values = self.load_location_barcode_map()
        self.locations_by_prefix = self.group_locations_by_prefix(self.location_values)
        self.window_width, self.window_height = self.compute_window_size()
        self.ui_scale = self.compute_ui_scale()
        self.base_font_size = round(BASE_FONT_SIZE * self.ui_scale)
        self.header_font_size = round(HEADER_FONT_SIZE * self.ui_scale)
        self.table_font_size = round(TABLE_FONT_SIZE * self.ui_scale)
        self.status_font_size = round(STATUS_FONT_SIZE * self.ui_scale)
        self.setFixedSize(self.window_width, self.window_height)
        self.setup_ui()

    def compute_window_size(self):
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return BASE_WINDOW_WIDTH, BASE_WINDOW_HEIGHT

        geometry = screen.availableGeometry()
        return round(geometry.width() * 2 / 3), round(geometry.height() * 2 / 3)

    def compute_ui_scale(self):
        width_scale = self.window_width / BASE_WINDOW_WIDTH
        height_scale = self.window_height / BASE_WINDOW_HEIGHT
        return max(0.8, min(width_scale, height_scale, 1.6))

    def scaled(self, value):
        return round(value * self.ui_scale)

    def control_height(self):
        return self.scaled(40)

    def button_height(self):
        return self.scaled(42)

    def resource_path(self, file_name):
        candidate_dirs = []
        if getattr(sys, "frozen", False):
            candidate_dirs.append(getattr(sys, "_MEIPASS", ""))
            candidate_dirs.append(os.path.dirname(sys.executable))
        candidate_dirs.append(os.path.dirname(os.path.abspath(__file__)))
        candidate_dirs.append(os.getcwd())

        for base_dir in candidate_dirs:
            if not base_dir:
                continue
            path = os.path.join(base_dir, file_name)
            if os.path.exists(path):
                return path
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), file_name)

    def load_location_barcode_map(self):
        map_path = self.resource_path(LOCATION_BARCODE_MAP_FILE)
        try:
            with open(map_path, "r", encoding="utf-8") as map_file:
                payload = json.load(map_file)
        except Exception:
            return {}, []

        barcode_map = {}
        for barcode, location in payload.get("barcode_to_location", {}).items():
            normalized_barcode = self.normalize_text(barcode)
            normalized_location = self.normalize_location(location)
            if normalized_barcode and normalized_location:
                barcode_map[normalized_barcode] = normalized_location

        locations = []
        seen_locations = set()
        for location in payload.get("locations", []):
            normalized_location = self.normalize_location(location)
            if normalized_location and normalized_location not in seen_locations:
                seen_locations.add(normalized_location)
                locations.append(normalized_location)

        locations.sort(key=self.location_sort_key)
        return barcode_map, locations

    def location_sort_key(self, value):
        return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", value)]

    def group_locations_by_prefix(self, locations):
        grouped = {}
        for location in locations:
            prefix = location[0].upper() if location else "#"
            if not prefix.isalpha():
                prefix = "#"
            grouped.setdefault(prefix, []).append(location)
        return grouped

    def setup_ui(self):
        self.setStyleSheet(
            f"""
            QWidget {{
                font-size: {self.base_font_size}px;
            }}
            QLabel {{
                font-size: {self.base_font_size}px;
            }}
            QLineEdit {{
                font-size: {self.base_font_size}px;
                padding: 0 {self.scaled(10)}px;
                min-height: {self.control_height()}px;
                max-height: {self.control_height()}px;
                border: 1px solid #bdbdbd;
                border-radius: {self.scaled(4)}px;
                background-color: #ffffff;
            }}
            QComboBox {{
                font-size: {self.base_font_size}px;
                padding: 0 {self.scaled(36)}px 0 {self.scaled(10)}px;
                min-height: {self.control_height()}px;
                max-height: {self.control_height()}px;
                border: 1px solid #bdbdbd;
                border-radius: {self.scaled(4)}px;
                background-color: #ffffff;
            }}
            QComboBox::drop-down {{
                width: {self.scaled(34)}px;
                border-left: 1px solid #bdbdbd;
            }}
            QComboBox::down-arrow {{
                image: none;
                width: 0px;
                height: 0px;
            }}
            QComboBox QAbstractItemView {{
                color: #111111;
                background-color: #ffffff;
                selection-background-color: #dbeafe;
                selection-color: #111111;
                outline: 0;
            }}
            QComboBox QAbstractItemView::item:selected {{
                color: #111111;
                background-color: #dbeafe;
            }}
            QPushButton {{
                font-size: {self.base_font_size}px;
                font-weight: bold;
                padding: 0 {self.scaled(12)}px;
                min-height: {self.button_height()}px;
                max-height: {self.button_height()}px;
                border-radius: {self.scaled(4)}px;
            }}
            QHeaderView::section {{
                font-size: {self.header_font_size}px;
                font-weight: bold;
                padding: {self.scaled(6)}px;
            }}
            QTableWidget {{
                font-size: {self.table_font_size}px;
                gridline-color: #d0d0d0;
            }}
            QTableView::item {{
                padding: {self.scaled(4)}px;
            }}
            """
        )

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(self.scaled(10))
        main_layout.setContentsMargins(
            self.scaled(12),
            self.scaled(12),
            self.scaled(12),
            self.scaled(12),
        )

        controls_layout = QGridLayout()
        controls_layout.setHorizontalSpacing(self.scaled(10))
        controls_layout.setVerticalSpacing(self.scaled(10))
        controls_layout.setColumnMinimumWidth(0, self.scaled(70))
        controls_layout.setColumnMinimumWidth(1, self.scaled(104))
        controls_layout.setColumnMinimumWidth(2, self.scaled(86))
        controls_layout.setColumnMinimumWidth(3, self.scaled(210))
        controls_layout.setColumnMinimumWidth(5, self.scaled(148))
        controls_layout.setColumnMinimumWidth(6, self.scaled(118))
        controls_layout.setColumnStretch(4, 1)

        scan_label = QLabel("Scan:")
        scan_label.setFixedHeight(self.control_height())
        scan_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        controls_layout.addWidget(scan_label, 0, 0)

        self.scan_input = QLineEdit()
        self.scan_input.setFixedHeight(self.control_height())
        self.scan_input.setPlaceholderText("Scan products first, then scan one location barcode...")
        self.scan_input.returnPressed.connect(self.handle_scan)
        self.scan_input.installEventFilter(self)
        controls_layout.addWidget(self.scan_input, 0, 1, 1, 4)

        self.btn_add = QPushButton("Scan")
        self.btn_add.setFixedSize(self.scaled(148), self.button_height())
        self.btn_add.setStyleSheet("background-color: #62c86e; color: white; font-weight: bold;")
        self.btn_add.clicked.connect(self.handle_scan)
        controls_layout.addWidget(self.btn_add, 0, 5)

        self.btn_reset = QPushButton("Refresh")
        self.btn_reset.setFixedSize(self.scaled(118), self.button_height())
        self.btn_reset.setStyleSheet("background-color: #ff7d73; color: white; font-weight: bold;")
        self.btn_reset.clicked.connect(self.reset_table)
        controls_layout.addWidget(self.btn_reset, 0, 6)

        letter_label = QLabel("Letter:")
        letter_label.setFixedHeight(self.control_height())
        letter_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        controls_layout.addWidget(letter_label, 1, 0)

        self.letter_combo = LargeArrowComboBox()
        self.letter_combo.setFixedSize(self.scaled(104), self.control_height())
        self.letter_combo.currentTextChanged.connect(self.handle_letter_changed)
        controls_layout.addWidget(self.letter_combo, 1, 1)

        tail_label = QLabel("Location:")
        tail_label.setFixedHeight(self.control_height())
        tail_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        controls_layout.addWidget(tail_label, 1, 2)

        self.tail_combo = LargeArrowComboBox()
        self.tail_combo.setFixedSize(self.scaled(210), self.control_height())
        controls_layout.addWidget(self.tail_combo, 1, 3)

        self.btn_update = QPushButton("Update Location")
        self.btn_update.setFixedSize(self.scaled(148), self.button_height())
        self.btn_update.setStyleSheet("background-color: #4285f4; color: white; font-weight: bold;")
        self.btn_update.clicked.connect(self.update_selected_location)
        controls_layout.addWidget(self.btn_update, 1, 5)

        self.btn_restore = QPushButton("Restore")
        self.btn_restore.setFixedSize(self.scaled(118), self.button_height())
        self.btn_restore.setEnabled(False)
        self.btn_restore.setStyleSheet("background-color: #9e9e9e; color: white; font-weight: bold;")
        self.btn_restore.clicked.connect(self.restore_selected_location)
        controls_layout.addWidget(self.btn_restore, 1, 6)
        main_layout.addLayout(controls_layout)

        status_layout = QHBoxLayout()
        self.status_label = QLabel("Ready. Scan one or more product barcodes or item numbers.")
        self.status_label.setStyleSheet(
            f"color: #555; padding-left: {self.scaled(4)}px; font-size: {self.status_font_size}px;"
        )
        self.status_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        status_layout.addWidget(self.status_label, 1)
        main_layout.addLayout(status_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            [
                "Item\nCode",
                "Description",
                "Current\nLocation",
                "Previous\nLocation",
                "Status",
                "Delete",
            ]
        )
        self.table.verticalHeader().setDefaultSectionSize(self.scaled(54))
        self.table.verticalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table.verticalHeader().setFixedWidth(self.scaled(42))
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setWordWrap(True)
        self.table.itemSelectionChanged.connect(self.update_restore_button_state)
        self.setup_table_headers()
        main_layout.addWidget(self.table)

        self.populate_letter_combo()
        self.scan_input.setFocus()

    def setup_table_headers(self):
        header = self.table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignCenter)
        header.setStretchLastSection(False)
        header.setFixedHeight(self.scaled(52))
        header.setMinimumSectionSize(self.scaled(58))

        available_width = (
            self.window_width
            - self.scaled(24)
            - self.scaled(42)
            - self.scaled(18)
        )
        widths = {
            self.ITEM_CODE_COLUMN: round(available_width * 0.13),
            self.DESCRIPTION_COLUMN: round(available_width * 0.36),
            self.CURRENT_LOCATION_COLUMN: round(available_width * 0.14),
            self.PREVIOUS_LOCATION_COLUMN: round(available_width * 0.14),
            self.STATUS_COLUMN: round(available_width * 0.16),
            self.DELETE_COLUMN: round(available_width * 0.07),
        }
        for column, width in widths.items():
            header.setSectionResizeMode(column, QHeaderView.Fixed)
            self.table.setColumnWidth(column, width)

    def populate_letter_combo(self):
        self.letter_combo.blockSignals(True)
        self.letter_combo.clear()
        prefixes = sorted(self.locations_by_prefix.keys())
        self.letter_combo.addItems(prefixes)
        self.letter_combo.blockSignals(False)

        if prefixes:
            self.handle_letter_changed(prefixes[0])
        else:
            self.tail_combo.clear()
            self.status_label.setText(
                "Location barcode map is missing. Please keep location_barcode_map.json next to the app."
            )

    def handle_letter_changed(self, letter):
        self.tail_combo.clear()
        locations = self.locations_by_prefix.get(letter, [])
        self.tail_combo.addItems(locations)

    def get_selected_manual_location(self):
        return self.normalize_location(self.tail_combo.currentText())

    def eventFilter(self, watched, event):
        if watched is self.scan_input and event.type() == QEvent.KeyPress and event.key() == Qt.Key_Tab:
            self.handle_scan()
            return True
        return super().eventFilter(watched, event)

    def get_connection(self):
        return pyodbc.connect(f"DSN={DSN_NAME};")

    def parse_multi_input(self, raw_text):
        values = []
        normalized_text = raw_text.replace(",", "\n").replace("\t", "\n").replace(";", "\n")
        for part in normalized_text.splitlines():
            cleaned = part.strip()
            if cleaned:
                values.append(cleaned)
        return values

    def normalize_text(self, value):
        return "" if value is None else str(value).strip()

    def normalize_location(self, value):
        return self.normalize_text(value).upper()

    def make_table_item(self, text, alignment=Qt.AlignCenter, tooltip=None):
        item = QTableWidgetItem(text)
        item.setTextAlignment(alignment)
        if tooltip:
            item.setToolTip(tooltip)
        font = QFont(item.font())
        font.setPixelSize(self.table_font_size)
        item.setFont(font)
        return item

    def find_row_by_item_code(self, item_code):
        normalized_code = self.normalize_text(item_code)
        for row_idx in range(self.table.rowCount()):
            if self.get_item_text(row_idx, self.ITEM_CODE_COLUMN) == normalized_code:
                return row_idx
        return -1

    def get_item_text(self, row_idx, column):
        item = self.table.item(row_idx, column)
        return item.text() if item is not None else ""

    def set_previous_location_cell(self, row_idx, previous_location, has_previous):
        display_text = previous_location if has_previous else ""
        item = self.make_table_item(display_text, alignment=Qt.AlignCenter, tooltip=display_text)
        item.setData(self.PREVIOUS_VALUE_ROLE, previous_location)
        item.setData(self.HAS_PREVIOUS_ROLE, bool(has_previous))
        self.table.setItem(row_idx, self.PREVIOUS_LOCATION_COLUMN, item)

    def get_previous_location_state(self, row_idx):
        item = self.table.item(row_idx, self.PREVIOUS_LOCATION_COLUMN)
        if item is None:
            return "", False
        has_previous = bool(item.data(self.HAS_PREVIOUS_ROLE))
        previous_location = item.data(self.PREVIOUS_VALUE_ROLE)
        if previous_location is None:
            previous_location = item.text()
        return self.normalize_text(previous_location), has_previous

    def update_restore_button_state(self):
        enabled = bool(self.last_update_snapshot)
        self.btn_restore.setEnabled(enabled)
        if enabled:
            self.btn_restore.setStyleSheet("background-color: #f39c12; color: white; font-weight: bold;")
        else:
            self.btn_restore.setStyleSheet("background-color: #9e9e9e; color: white; font-weight: bold;")

    def handle_scan(self):
        raw_value = self.scan_input.text().strip()
        if not raw_value:
            return

        value_list = self.parse_multi_input(raw_value)
        if not value_list:
            self.scan_input.clear()
            self.scan_input.setFocus()
            return

        for value in value_list:
            self.process_scan_value(value)

        self.scan_input.clear()
        self.scan_input.setFocus()

    def process_scan_value(self, value):
        location = self.resolve_location_barcode(value)
        if location:
            self.handle_location_scan(location)
            return

        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            row = self.query_one_lookup(cursor, value)
            cursor.close()
            conn.close()
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Query failed:\n{exc}")
            self.status_label.setText("Query failed. Please check the database connection.")
            return

        if row is None:
            QMessageBox.warning(self, "Barcode Not Found", f"No matching product was found:\n\n{value}")
            self.status_label.setText("Barcode not found. Scan a product barcode or item number.")
            return

        item_code = self.normalize_text(row[0])
        existing_row_idx = self.find_row_by_item_code(item_code)
        if existing_row_idx >= 0:
            self.table.selectRow(existing_row_idx)
            self.status_label.setText(f"{item_code} is already in the update list.")
            return

        self.append_result_row(row)

    def resolve_location_barcode(self, value):
        for candidate in self.build_lookup_candidates(value):
            location = self.location_barcode_map.get(candidate)
            if location:
                return location
        return ""

    def handle_location_scan(self, location):
        if self.table.rowCount() == 0:
            QMessageBox.information(
                self,
                "Scan Product First",
                f"Location barcode {location} was scanned.\n\nPlease scan a product first.",
            )
            self.status_label.setText("Scan a product first, then scan the location barcode.")
            return

        self.confirm_and_update_all(location, source_label="barcode")

    def is_valid_row(self, row_idx):
        return 0 <= row_idx < self.table.rowCount()

    def query_one_lookup(self, cursor, lookup_value):
        candidates = self.build_lookup_candidates(lookup_value)
        if not candidates:
            return None

        placeholders = ", ".join("?" for _ in candidates)
        params = tuple(candidates + candidates + candidates)
        cursor.execute(self.lookup_sql(placeholders), params)
        return cursor.fetchone()

    def build_lookup_candidates(self, lookup_value):
        raw = self.normalize_text(lookup_value)
        compact = "".join(raw.split())

        candidates = []

        def add_candidate(value):
            cleaned = self.normalize_text(value)
            if cleaned and cleaned not in candidates:
                candidates.append(cleaned)

        add_candidate(raw)
        add_candidate(compact)

        if compact.isdigit():
            without_leading_zeroes = compact.lstrip("0")
            add_candidate(without_leading_zeroes)

            if len(compact) > 1:
                add_candidate(compact[:-1])

            if len(without_leading_zeroes) > 1:
                add_candidate(without_leading_zeroes[:-1])

            if compact.startswith("0") and len(compact) > 1:
                add_candidate(compact[1:])

            if compact.startswith("0") and len(compact) > 12:
                add_candidate(compact[1:-1])

        return candidates

    def lookup_sql(self, placeholders):
        return f"""
            SELECT TOP 1
                i.[PROD_CD] AS [Item Code],
                i.[DESCRIP] AS [Description],
                NULLIF(LTRIM(RTRIM(CONVERT(VARCHAR(100), i.[unit_color]))), '') AS [Location]
            FROM [omsdata].[dbo].[inv] i
            LEFT JOIN [omsdata].[dbo].[inv_upc] iu
                ON i.[PROD_CD] = iu.[PROD_CD]
            WHERE LTRIM(RTRIM(i.[PROD_CD])) IN ({placeholders})
               OR LTRIM(RTRIM(i.[UPC_CD])) IN ({placeholders})
               OR LTRIM(RTRIM(iu.[UPC_CD])) IN ({placeholders})
            ORDER BY i.[PROD_CD]
        """

    def append_result_row(self, row):
        row_idx = self.table.rowCount()
        self.table.insertRow(row_idx)

        item_code = self.normalize_text(row[0])
        description = " ".join(self.normalize_text(row[1]).split())
        current_location = self.normalize_text(row[2])

        self.table.setItem(
            row_idx,
            self.ITEM_CODE_COLUMN,
            self.make_table_item(item_code, alignment=Qt.AlignCenter, tooltip=item_code),
        )
        self.table.setItem(
            row_idx,
            self.DESCRIPTION_COLUMN,
            self.make_table_item(description, alignment=Qt.AlignVCenter | Qt.AlignLeft, tooltip=description),
        )
        self.table.setItem(
            row_idx,
            self.CURRENT_LOCATION_COLUMN,
            self.make_table_item(current_location, alignment=Qt.AlignCenter, tooltip=current_location),
        )
        self.set_previous_location_cell(row_idx, "", has_previous=False)
        self.table.setItem(
            row_idx,
            self.STATUS_COLUMN,
            self.make_table_item("Ready", alignment=Qt.AlignCenter),
        )
        self.table.selectRow(row_idx)
        self.refresh_delete_buttons()
        self.update_restore_button_state()
        self.table.scrollToBottom()
        self.status_label.setText(
            f"Added {item_code}. Scan more products, then scan a location barcode or choose a location below."
        )

    def refresh_delete_buttons(self):
        for row_idx in range(self.table.rowCount()):
            button_holder = QWidget()
            button_layout = QHBoxLayout(button_holder)
            button_layout.setContentsMargins(0, 0, 0, 0)
            button_layout.setSpacing(0)
            button_layout.addStretch(1)

            delete_button = QPushButton("×")
            delete_button.setFixedSize(self.scaled(34), self.scaled(30))
            delete_button.setStyleSheet(
                f"background-color: #e53935; color: white; font-size: {self.scaled(20)}px; "
                f"font-weight: bold; padding: 0; border-radius: {self.scaled(4)}px;"
            )
            delete_button.clicked.connect(lambda _, current_row=row_idx: self.delete_row(current_row))
            button_layout.addWidget(delete_button)
            button_layout.addStretch(1)

            self.table.setCellWidget(row_idx, self.DELETE_COLUMN, button_holder)

    def delete_row(self, target_row):
        if 0 <= target_row < self.table.rowCount():
            self.table.removeRow(target_row)
            self.refresh_delete_buttons()
            self.update_restore_button_state()
            self.status_label.setText("Row deleted.")
            self.scan_input.setFocus()

    def reset_table(self):
        self.table.setRowCount(0)
        self.last_update_snapshot = []
        self.update_restore_button_state()
        self.status_label.setText("Refreshed. Scan records cleared; ready for the next scan.")
        self.scan_input.clear()
        self.scan_input.setFocus()

    def update_selected_location(self):
        new_location = self.get_selected_manual_location()
        if not new_location:
            QMessageBox.warning(self, "Missing Location", "Please choose a location from the dropdowns.")
            self.tail_combo.setFocus()
            return

        if self.table.rowCount() == 0:
            QMessageBox.information(self, "Info", "Please scan one or more products first.")
            self.scan_input.setFocus()
            return

        self.confirm_and_update_all(new_location, source_label="dropdown")

    def confirm_and_update_all(self, new_location, source_label):
        update_rows = self.build_current_update_rows(new_location)
        results, error_text = self.update_product_locations(update_rows)
        if error_text:
            QMessageBox.critical(self, "Update Failed", f"Location update failed:\n{error_text}")
            for row in update_rows:
                self.set_row_status(row["row_idx"], "Update Failed")
            self.status_label.setText("Update failed. Current location was not changed in the table.")
            self.scan_input.setFocus()
            return

        self.last_update_snapshot = []
        not_updated = []
        for row in update_rows:
            affected_count = results.get(row["item_code"], 0)
            if affected_count > 0:
                self.last_update_snapshot.append(
                    {
                        "item_code": row["item_code"],
                        "previous_location": row["previous_location"],
                    }
                )
                self.set_row_location_status(
                    row["row_idx"],
                    new_location,
                    row["previous_location"],
                    f"Updated ({source_label})",
                    select_row=False,
                )
            else:
                not_updated.append(row["item_code"])
                self.set_row_status(row["row_idx"], "Not Updated")

        if not_updated:
            QMessageBox.warning(
                self,
                "Some Items Not Updated",
                "These item(s) were not updated in inv:\n\n" + "\n".join(not_updated),
            )

        self.update_restore_button_state()
        self.status_label.setText(
            f"Updated {len(self.last_update_snapshot)} product(s) to {new_location}. Restore is available once."
        )
        self.scan_input.setFocus()

    def build_current_update_rows(self, new_location):
        rows = []
        for row_idx in range(self.table.rowCount()):
            item_code = self.get_item_text(row_idx, self.ITEM_CODE_COLUMN)
            previous_location = self.get_item_text(row_idx, self.CURRENT_LOCATION_COLUMN)
            if item_code:
                rows.append(
                    {
                        "row_idx": row_idx,
                        "item_code": item_code,
                        "previous_location": previous_location,
                        "new_location": new_location,
                    }
                )
        return rows

    def update_product_location(self, item_code, new_location):
        results, error_text = self.update_product_locations(
            [{"item_code": item_code, "new_location": new_location}]
        )
        return results.get(item_code, 0), error_text

    def update_product_locations(self, update_rows):
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            results = {}
            for row in update_rows:
                cursor.execute(
                    """
                    UPDATE [omsdata].[dbo].[inv]
                    SET [unit_color] = ?
                    WHERE LTRIM(RTRIM([PROD_CD])) = ?
                    """,
                    (row["new_location"], row["item_code"]),
                )
                results[row["item_code"]] = cursor.rowcount
            conn.commit()
            cursor.close()
            conn.close()
            return results, ""
        except Exception as exc:
            if conn is not None:
                try:
                    conn.rollback()
                except Exception:
                    pass
                try:
                    conn.close()
                except Exception:
                    pass
            return {}, str(exc)

    def restore_selected_location(self):
        if not self.last_update_snapshot:
            self.update_restore_button_state()
            return

        restore_rows = [
            {
                "item_code": row["item_code"],
                "new_location": row["previous_location"],
            }
            for row in self.last_update_snapshot
        ]
        results, error_text = self.update_product_locations(restore_rows)
        if error_text:
            QMessageBox.critical(self, "Restore Failed", f"Location restore failed:\n{error_text}")
            for snapshot_row in self.last_update_snapshot:
                row_idx = self.find_row_by_item_code(snapshot_row["item_code"])
                if row_idx >= 0:
                    self.set_row_status(row_idx, "Restore Failed")
            self.scan_input.setFocus()
            return

        not_restored = []
        restored_count = 0
        for snapshot_row in self.last_update_snapshot:
            item_code = snapshot_row["item_code"]
            previous_location = snapshot_row["previous_location"]
            affected_count = results.get(item_code, 0)
            row_idx = self.find_row_by_item_code(item_code)
            if affected_count > 0:
                restored_count += 1
                if row_idx >= 0:
                    self.table.setItem(
                        row_idx,
                        self.CURRENT_LOCATION_COLUMN,
                        self.make_table_item(
                            previous_location,
                            alignment=Qt.AlignCenter,
                            tooltip=previous_location,
                        ),
                    )
                    self.set_previous_location_cell(row_idx, "", has_previous=False)
                    self.set_row_status(row_idx, "Restored")
            else:
                not_restored.append(item_code)
                if row_idx >= 0:
                    self.set_row_status(row_idx, "Not Restored")

        self.last_update_snapshot = []
        self.update_restore_button_state()
        if not_restored:
            QMessageBox.warning(
                self,
                "Some Items Not Restored",
                "These item(s) were not restored in inv:\n\n" + "\n".join(not_restored),
            )
        self.status_label.setText(f"Restored {restored_count} product(s). Restore is now disabled.")
        self.scan_input.setFocus()

    def set_row_location_status(self, row_idx, new_location, previous_location, status_text, select_row=True):
        location_item = self.make_table_item(new_location, alignment=Qt.AlignCenter, tooltip=new_location)
        location_item.setBackground(UPDATED_LOCATION_COLOR)
        self.table.setItem(row_idx, self.CURRENT_LOCATION_COLUMN, location_item)
        self.set_previous_location_cell(row_idx, previous_location, has_previous=True)
        self.set_row_status(row_idx, status_text)
        if select_row:
            self.table.selectRow(row_idx)
        self.update_restore_button_state()

    def set_row_status(self, row_idx, status_text):
        self.table.setItem(
            row_idx,
            self.STATUS_COLUMN,
            self.make_table_item(status_text, alignment=Qt.AlignCenter, tooltip=status_text),
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = ChangeLocationApp()
    window.show()
    sys.exit(app.exec_())
