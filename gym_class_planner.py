# gym_class_planner.py
import sys
import json
import random
from datetime import datetime, timedelta
from collections import defaultdict
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

# Sample historical data for training (simulated)
HISTORICAL_DATA = {
    'Monday': {'Morning': [28, 32, 25, 30, 27, 35, 29, 31, 33, 26, 30, 28],
               'Afternoon': [22, 25, 20, 28, 24, 26, 23, 27, 21, 29, 25, 22],
               'Evening': [35, 38, 32, 40, 36, 42, 34, 39, 37, 33, 38, 35]},
    'Tuesday': {'Morning': [26, 30, 24, 28, 27, 31, 25, 29, 32, 26, 28, 30],
                'Afternoon': [20, 23, 18, 25, 22, 24, 19, 26, 21, 27, 23, 20],
                'Evening': [33, 36, 30, 38, 34, 40, 32, 37, 35, 31, 36, 33]},
    'Wednesday': {'Morning': [29, 33, 27, 31, 30, 34, 28, 32, 35, 29, 31, 33],
                  'Afternoon': [24, 27, 22, 29, 26, 28, 23, 30, 25, 31, 27, 24],
                  'Evening': [37, 40, 35, 42, 38, 44, 36, 41, 39, 34, 40, 37]},
    'Thursday': {'Morning': [27, 31, 25, 29, 28, 32, 26, 30, 33, 27, 29, 31],
                 'Afternoon': [23, 26, 21, 28, 25, 27, 22, 29, 24, 30, 26, 23],
                 'Evening': [36, 39, 33, 41, 37, 43, 35, 40, 38, 32, 39, 36]},
    'Friday': {'Morning': [24, 28, 22, 26, 25, 29, 23, 27, 30, 24, 26, 28],
               'Afternoon': [18, 21, 16, 23, 20, 22, 17, 24, 19, 25, 21, 18],
               'Evening': [31, 34, 28, 36, 32, 38, 30, 35, 33, 28, 34, 31]},
    'Saturday': {'Morning': [20, 24, 18, 22, 21, 25, 19, 23, 26, 20, 22, 24],
                 'Afternoon': [15, 18, 13, 20, 17, 19, 14, 21, 16, 22, 18, 15],
                 'Evening': [28, 31, 25, 33, 29, 35, 27, 32, 30, 26, 31, 28]}
}


class AttendancePredictor:
    """Simple prediction algorithm using moving average + trend"""

    def __init__(self):
        self.historical = HISTORICAL_DATA

    def predict(self, day, time_slot, num_weeks=4):
        """Predict attendance using weighted moving average"""
        if day not in self.historical or time_slot not in self.historical[day]:
            return 25  # default fallback

        data = self.historical[day][time_slot]

        # Use last 'num_weeks' data points with higher weight on recent
        recent = data[-num_weeks:] if len(data) >= num_weeks else data

        # Weighted average (more weight to recent weeks)
        weights = [i + 1 for i in range(len(recent))]
        weighted_sum = sum(r * w for r, w in zip(recent, weights))
        weighted_avg = weighted_sum / sum(weights)

        # Add small random variation for realism
        variation = random.uniform(-2, 2)

        return round(max(0, weighted_avg + variation))

    def predict_peak_time(self, day):
        """Predict which time slot has highest attendance"""
        if day not in self.historical:
            return 'Evening'

        predictions = {}
        for slot in self.historical[day]:
            predictions[slot] = self.predict(day, slot)

        return max(predictions, key=predictions.get)


class GymClass:
    def __init__(self, name, day, time_slot, capacity=40):
        self.name = name
        self.day = day
        self.time_slot = time_slot
        self.capacity = capacity
        self.registered = 0
        self.attendance_history = []

    def set_registered(self, count):
        self.registered = min(count, self.capacity)

    def add_attendance_record(self, attendance):
        self.attendance_history.append(attendance)


class GymPlannerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.predictor = AttendancePredictor()
        self.classes = []
        self.current_file = None
        self.init_ui()
        self.load_sample_data()
        self.update_display()

    def init_ui(self):
        self.setWindowTitle("Gym Class Capacity Planner")
        self.setGeometry(100, 100, 1200, 800)

        # Set style
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f4f8;
            }
            QLabel {
                font-family: 'Segoe UI';
                color: #2c3e50;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton#danger {
                background-color: #e74c3c;
            }
            QPushButton#danger:hover {
                background-color: #c0392b;
            }
            QPushButton#success {
                background-color: #2ecc71;
            }
            QPushButton#success:hover {
                background-color: #27ae60;
            }
            QTableWidget {
                background-color: white;
                alternate-background-color: #f8f9fa;
                gridline-color: #dee2e6;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QHeaderView::section {
                background-color: #34495e;
                color: white;
                padding: 8px;
                border: none;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #bdc3c7;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px;
                color: #2c3e50;
            }
            QComboBox, QSpinBox, QLineEdit {
                padding: 6px;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: white;
            }
            QComboBox:focus, QSpinBox:focus, QLineEdit:focus {
                border-color: #3498db;
            }
        """)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # Top: Title
        title = QLabel("🏋️ Gym Class Capacity Planner")
        title.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #2c3e50;
            padding: 10px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #3498db, stop:1 #2ecc71);
            color: white;
            border-radius: 8px;
        """)
        main_layout.addWidget(title)

        # Menu bar
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")

        new_action = QAction("New Schedule", self)
        new_action.triggered.connect(self.new_schedule)
        file_menu.addAction(new_action)

        load_action = QAction("Load Schedule", self)
        load_action.triggered.connect(self.load_schedule)
        file_menu.addAction(load_action)

        save_action = QAction("Save Schedule", self)
        save_action.triggered.connect(self.save_schedule)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        export_action = QAction("Export Report", self)
        export_action.triggered.connect(self.export_report)
        file_menu.addAction(export_action)

        file_menu.addSeparator()

        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        help_menu = menubar.addMenu("Help")
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

        # Content area
        content = QHBoxLayout()
        main_layout.addLayout(content)

        # Left panel - Input & Controls
        left_panel = QWidget()
        left_panel.setFixedWidth(350)
        left_layout = QVBoxLayout(left_panel)

        # Add Class Group
        add_group = QGroupBox("Add/Edit Class")
        add_layout = QVBoxLayout(add_group)

        # Class name
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("Class:"))
        self.class_name = QLineEdit()
        self.class_name.setPlaceholderText("e.g., Yoga, Zumba, CrossFit")
        name_layout.addWidget(self.class_name)
        add_layout.addLayout(name_layout)

        # Day
        day_layout = QHBoxLayout()
        day_layout.addWidget(QLabel("Day:"))
        self.day_combo = QComboBox()
        self.day_combo.addItems(['Monday', 'Tuesday', 'Wednesday',
                                 'Thursday', 'Friday', 'Saturday', 'Sunday'])
        day_layout.addWidget(self.day_combo)
        add_layout.addLayout(day_layout)

        # Time slot
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("Time:"))
        self.time_combo = QComboBox()
        self.time_combo.addItems(['Morning (6-12)', 'Afternoon (12-17)', 'Evening (17-22)'])
        time_layout.addWidget(self.time_combo)
        add_layout.addLayout(time_layout)

        # Capacity
        cap_layout = QHBoxLayout()
        cap_layout.addWidget(QLabel("Capacity:"))
        self.capacity_spin = QSpinBox()
        self.capacity_spin.setRange(5, 100)
        self.capacity_spin.setValue(40)
        cap_layout.addWidget(self.capacity_spin)
        cap_layout.addStretch()
        add_layout.addLayout(cap_layout)

        # Buttons
        btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("➕ Add Class")
        self.add_btn.clicked.connect(self.add_class)
        btn_layout.addWidget(self.add_btn)

        self.update_btn = QPushButton("🔄 Update")
        self.update_btn.setStyleSheet("background-color: #f39c12;")
        self.update_btn.clicked.connect(self.update_class)
        self.update_btn.setEnabled(False)
        btn_layout.addWidget(self.update_btn)

        add_layout.addLayout(btn_layout)

        # Delete button
        self.delete_btn = QPushButton("🗑️ Delete Selected")
        self.delete_btn.setObjectName("danger")
        self.delete_btn.clicked.connect(self.delete_class)
        add_layout.addWidget(self.delete_btn)

        left_layout.addWidget(add_group)

        # Prediction Group
        pred_group = QGroupBox("📊 Attendance Prediction")
        pred_layout = QVBoxLayout(pred_group)

        self.prediction_label = QLabel("Select a class to see prediction")
        self.prediction_label.setWordWrap(True)
        self.prediction_label.setStyleSheet("padding: 8px; background: #e8f4fd; border-radius: 4px;")
        pred_layout.addWidget(self.prediction_label)

        # Quick predict for day
        pred_day_layout = QHBoxLayout()
        pred_day_layout.addWidget(QLabel("Predict day:"))
        self.pred_day_combo = QComboBox()
        self.pred_day_combo.addItems(['Monday', 'Tuesday', 'Wednesday',
                                      'Thursday', 'Friday', 'Saturday', 'Sunday'])
        self.pred_day_combo.currentTextChanged.connect(self.update_quick_predict)
        pred_day_layout.addWidget(self.pred_day_combo)
        pred_layout.addLayout(pred_day_layout)

        self.quick_pred_label = QLabel("")
        self.quick_pred_label.setWordWrap(True)
        self.quick_pred_label.setStyleSheet("padding: 8px; background: #fef9e7; border-radius: 4px;")
        pred_layout.addWidget(self.quick_pred_label)

        left_layout.addWidget(pred_group)

        # Class List Group
        list_group = QGroupBox("📋 Class Schedule")
        list_layout = QVBoxLayout(list_group)

        self.class_list = QListWidget()
        self.class_list.itemClicked.connect(self.on_class_selected)
        list_layout.addWidget(self.class_list)

        left_layout.addWidget(list_group)

        left_layout.addStretch()
        content.addWidget(left_panel)

        # Right panel - Table display
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        # Toolbar
        toolbar = QHBoxLayout()
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(['All Days', 'Monday', 'Tuesday', 'Wednesday',
                                    'Thursday', 'Friday', 'Saturday', 'Sunday'])
        self.filter_combo.currentTextChanged.connect(self.update_display)
        toolbar.addWidget(QLabel("Filter:"))
        toolbar.addWidget(self.filter_combo)
        toolbar.addStretch()

        self.auto_predict_btn = QPushButton("🔮 Run Auto-Predict All")
        self.auto_predict_btn.setObjectName("success")
        self.auto_predict_btn.clicked.connect(self.auto_predict_all)
        toolbar.addWidget(self.auto_predict_btn)

        right_layout.addLayout(toolbar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(['Class', 'Day', 'Time Slot',
                                              'Capacity', 'Registered', 'Predicted'])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.itemClicked.connect(self.on_table_click)
        right_layout.addWidget(self.table)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        content.addWidget(right_panel)

        # Set layout proportions
        content.setStretchFactor(left_panel, 1)
        content.setStretchFactor(right_panel, 3)

        # Update quick predict
        self.update_quick_predict()

    def load_sample_data(self):
        """Load sample gym classes"""
        sample_classes = [
            GymClass("Yoga Flow", "Monday", "Morning", 35),
            GymClass("HIIT Burn", "Monday", "Evening", 40),
            GymClass("Zumba Dance", "Tuesday", "Afternoon", 30),
            GymClass("CrossFit", "Wednesday", "Morning", 45),
            GymClass("Spin Class", "Wednesday", "Evening", 35),
            GymClass("Pilates", "Thursday", "Morning", 25),
            GymClass("Boot Camp", "Friday", "Evening", 40),
            GymClass("Yoga Flow", "Saturday", "Morning", 30),
            GymClass("Zumba Dance", "Saturday", "Afternoon", 25),
        ]

        # Set registered counts (simulated)
        for cls in sample_classes:
            pred = self.predictor.predict(cls.day, cls.time_slot.split()[0])
            cls.set_registered(int(pred * random.uniform(0.7, 1.0)))

        self.classes = sample_classes
        self.refresh_list()

    def add_class(self):
        name = self.class_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Warning", "Please enter a class name")
            return

        day = self.day_combo.currentText()
        time_slot = self.time_combo.currentText().split()[0]
        capacity = self.capacity_spin.value()

        # Check for duplicate
        for cls in self.classes:
            if cls.name.lower() == name.lower() and cls.day == day and cls.time_slot == time_slot:
                QMessageBox.warning(self, "Warning", "Class already exists at this time")
                return

        new_class = GymClass(name, day, time_slot, capacity)
        pred = self.predictor.predict(day, time_slot)
        new_class.set_registered(int(pred * random.uniform(0.7, 1.0)))
        self.classes.append(new_class)

        self.class_name.clear()
        self.refresh_list()
        self.update_display()
        self.status_bar.showMessage(f"Added {name} on {day} ({time_slot})")

    def update_class(self):
        current = self.class_list.currentRow()
        if current < 0:
            return

        name = self.class_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Warning", "Please enter a class name")
            return

        day = self.day_combo.currentText()
        time_slot = self.time_combo.currentText().split()[0]
        capacity = self.capacity_spin.value()

        old_class = self.classes[current]
        old_class.name = name
        old_class.day = day
        old_class.time_slot = time_slot
        old_class.capacity = capacity

        self.class_name.clear()
        self.update_btn.setEnabled(False)
        self.add_btn.setEnabled(True)
        self.class_list.clearSelection()
        self.refresh_list()
        self.update_display()
        self.status_bar.showMessage(f"Updated {name}")

    def delete_class(self):
        current = self.class_list.currentRow()
        if current < 0:
            QMessageBox.information(self, "Info", "Please select a class to delete")
            return

        cls = self.classes[current]
        reply = QMessageBox.question(self, "Confirm Delete",
                                     f"Delete '{cls.name}' on {cls.day} ({cls.time_slot})?",
                                     QMessageBox.Yes | QMessageBox.No)

        if reply == QMessageBox.Yes:
            del self.classes[current]
            self.class_name.clear()
            self.update_btn.setEnabled(False)
            self.add_btn.setEnabled(True)
            self.refresh_list()
            self.update_display()
            self.status_bar.showMessage(f"Deleted {cls.name}")

    def on_class_selected(self, item):
        index = self.class_list.row(item)
        if 0 <= index < len(self.classes):
            cls = self.classes[index]
            self.class_name.setText(cls.name)
            self.day_combo.setCurrentText(cls.day)

            # Match time slot
            slot_map = {'Morning': 'Morning (6-12)', 'Afternoon': 'Afternoon (12-17)',
                       'Evening': 'Evening (17-22)'}
            self.time_combo.setCurrentText(slot_map.get(cls.time_slot, cls.time_slot))
            self.capacity_spin.setValue(cls.capacity)

            self.add_btn.setEnabled(False)
            self.update_btn.setEnabled(True)

            # Update prediction
            pred = self.predictor.predict(cls.day, cls.time_slot)
            status = "⚠️ Over Capacity" if pred > cls.capacity else "✅ Under Capacity"
            utilization = (cls.registered / cls.capacity * 100) if cls.capacity > 0 else 0

            self.prediction_label.setText(
                f"📈 {cls.name} ({cls.day}, {cls.time_slot})\n"
                f"Predicted Attendance: {pred} people\n"
                f"Current Registered: {cls.registered}\n"
                f"Capacity: {cls.capacity} | Utilization: {utilization:.1f}%\n"
                f"Status: {status}"
            )

    def on_table_click(self, item):
        row = item.row()
        if row < len(self.classes):
            self.class_list.setCurrentRow(row)
            self.on_class_selected(self.class_list.item(row))

    def refresh_list(self):
        self.class_list.clear()
        for cls in sorted(self.classes, key=lambda x: (x.day, x.time_slot)):
            self.class_list.addItem(f"{cls.day} - {cls.name} ({cls.time_slot})")

    def update_display(self):
        filter_day = self.filter_combo.currentText()

        filtered = self.classes
        if filter_day != 'All Days':
            filtered = [c for c in self.classes if c.day == filter_day]

        self.table.setRowCount(len(filtered))

        for i, cls in enumerate(filtered):
            pred = self.predictor.predict(cls.day, cls.time_slot)
            utilization = (cls.registered / cls.capacity * 100) if cls.capacity > 0 else 0

            self.table.setItem(i, 0, QTableWidgetItem(cls.name))
            self.table.setItem(i, 1, QTableWidgetItem(cls.day))
            self.table.setItem(i, 2, QTableWidgetItem(cls.time_slot))
            self.table.setItem(i, 3, QTableWidgetItem(str(cls.capacity)))
            self.table.setItem(i, 4, QTableWidgetItem(str(cls.registered)))

            # Predicted with color coding
            pred_item = QTableWidgetItem(str(pred))
            if pred > cls.capacity:
                pred_item.setBackground(QColor(255, 200, 200))  # Red - over capacity
            elif pred > cls.capacity * 0.8:
                pred_item.setBackground(QColor(255, 255, 200))  # Yellow - near capacity
            else:
                pred_item.setBackground(QColor(200, 255, 200))  # Green - under capacity
            self.table.setItem(i, 5, pred_item)

        self.table.resizeColumnsToContents()

    def update_quick_predict(self):
        day = self.pred_day_combo.currentText()
        peak = self.predictor.predict_peak_time(day)

        morning = self.predictor.predict(day, 'Morning')
        afternoon = self.predictor.predict(day, 'Afternoon')
        evening = self.predictor.predict(day, 'Evening')

        self.quick_pred_label.setText(
            f"📊 {day} Predictions:\n"
            f"🌅 Morning: {morning} | ☀️ Afternoon: {afternoon} | 🌙 Evening: {evening}\n"
            f"🏆 Peak time: {peak} (Best to schedule popular classes)"
        )

    def auto_predict_all(self):
        """Run prediction for all classes and suggest capacity adjustments"""
        suggestions = []
        for cls in self.classes:
            pred = self.predictor.predict(cls.day, cls.time_slot)
            if pred > cls.capacity:
                suggestions.append(
                    f"⚠️ {cls.name} on {cls.day} ({cls.time_slot}): "
                    f"Predicted {pred} > Capacity {cls.capacity} "
                    f"(Increase by {pred - cls.capacity})"
                )
            elif pred < cls.capacity * 0.5:
                suggestions.append(
                    f"💡 {cls.name} on {cls.day} ({cls.time_slot}): "
                    f"Predicted {pred} vs Capacity {cls.capacity} "
                    f"(Consider reducing capacity or merging)"
                )

        if suggestions:
            msg = "📋 Auto-Prediction Suggestions:\n\n" + "\n".join(suggestions)
            QMessageBox.information(self, "Prediction Report", msg)
        else:
            QMessageBox.information(self, "Prediction Report",
                                   "✅ All classes are within optimal capacity range!")

        self.update_display()
        self.status_bar.showMessage("Auto-prediction completed")

    def new_schedule(self):
        if self.classes and QMessageBox.question(self, "New Schedule",
                                                 "Clear current schedule?",
                                                 QMessageBox.Yes | QMessageBox.No) == QMessageBox.No:
            return
        self.classes = []
        self.current_file = None
        self.refresh_list()
        self.update_display()
        self.status_bar.showMessage("New schedule created")

    def save_schedule(self):
        if not self.classes:
            QMessageBox.warning(self, "Warning", "No classes to save")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Save Schedule",
                                                   "gym_schedule.json",
                                                   "JSON Files (*.json)")
        if not file_path:
            return

        data = []
        for cls in self.classes:
            data.append({
                'name': cls.name,
                'day': cls.day,
                'time_slot': cls.time_slot,
                'capacity': cls.capacity,
                'registered': cls.registered
            })

        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)

        self.current_file = file_path
        self.status_bar.showMessage(f"Saved to {file_path}")

    def load_schedule(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Load Schedule",
                                                   "", "JSON Files (*.json)")
        if not file_path:
            return

        with open(file_path, 'r') as f:
            data = json.load(f)

        self.classes = []
        for item in data:
            cls = GymClass(item['name'], item['day'], item['time_slot'], item['capacity'])
            cls.set_registered(item.get('registered', 0))
            self.classes.append(cls)

        self.current_file = file_path
        self.refresh_list()
        self.update_display()
        self.status_bar.showMessage(f"Loaded from {file_path}")

    def export_report(self):
        if not self.classes:
            QMessageBox.warning(self, "Warning", "No data to export")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Export Report",
                                                   "gym_report.txt",
                                                   "Text Files (*.txt)")
        if not file_path:
            return

        with open(file_path, 'w') as f:
            f.write("=" * 60 + "\n")
            f.write("🏋️ GYM CLASS CAPACITY PLANNER - REPORT\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
            f.write("=" * 60 + "\n\n")

            for cls in sorted(self.classes, key=lambda x: (x.day, x.time_slot)):
                pred = self.predictor.predict(cls.day, cls.time_slot)
                util = (cls.registered / cls.capacity * 100) if cls.capacity > 0 else 0
                status = "OVER" if pred > cls.capacity else "OK"

                f.write(f"📌 {cls.name}\n")
                f.write(f"   Day: {cls.day} | Time: {cls.time_slot}\n")
                f.write(f"   Capacity: {cls.capacity} | Registered: {cls.registered}\n")
                f.write(f"   Predicted: {pred} | Utilization: {util:.1f}%\n")
                f.write(f"   Status: {status}\n\n")

            # Summary
            f.write("-" * 60 + "\n")
            f.write("📊 SUMMARY\n")
            total_capacity = sum(c.capacity for c in self.classes)
            total_registered = sum(c.registered for c in self.classes)
            total_predicted = sum(self.predictor.predict(c.day, c.time_slot) for c in self.classes)
            f.write(f"Total Classes: {len(self.classes)}\n")
            f.write(f"Total Capacity: {total_capacity}\n")
            f.write(f"Total Registered: {total_registered}\n")
            f.write(f"Total Predicted: {total_predicted}\n")
            f.write(f"Overall Utilization: {(total_registered/total_capacity*100):.1f}%\n")

            # Day-wise summary
            f.write("\n📅 DAY-WISE SUMMARY\n")
            days = set(c.day for c in self.classes)
            for day in sorted(days):
                day_classes = [c for c in self.classes if c.day == day]
                day_pred = sum(self.predictor.predict(c.day, c.time_slot) for c in day_classes)
                day_cap = sum(c.capacity for c in day_classes)
                f.write(f"  {day}: {len(day_classes)} classes, "
                       f"Predicted: {day_pred}, Capacity: {day_cap}\n")

        QMessageBox.information(self, "Success", f"Report exported to {file_path}")
        self.status_bar.showMessage(f"Report exported to {file_path}")

    def show_about(self):
        QMessageBox.about(self, "About Gym Class Capacity Planner",
                          "🏋️ Gym Class Capacity Planner v1.0\n\n"
                          "A smart scheduling tool for gym class management.\n\n"
                          "Features:\n"
                          "• Attendance prediction using historical data\n"
                          "• Capacity planning and utilization tracking\n"
                          "• Auto-suggestions for capacity adjustments\n"
                          "• Export reports for management\n\n"
                          "Developed with PyQt5 ❤️")


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    window = GymPlannerApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
