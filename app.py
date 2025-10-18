"""
Wallet Balance App - Main GUI Application
A modern Windows desktop app for scraping wallet balances from DeBank
"""
import sys
import os
import asyncio
import subprocess
from pathlib import Path
from typing import List, Tuple

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget,
    QLabel, QPushButton, QFileDialog, QTableWidget, QTableWidgetItem,
    QProgressBar, QTextEdit, QMessageBox, QHeaderView
)
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QFont, QIcon
import qdarkstyle

from scraper import run_scrape
from io_utils import get_default_csv_name

def ensure_playwright_browsers():
    """
    Ensure Playwright browsers are installed in a user-writable location.
    This fixes the issue where packaged .exe files can't find Chromium.
    """
    # Install browsers into a user-writable folder, e.g. AppData
    local_appdata = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    browsers_path = Path(local_appdata) / "ms-playwright"
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browsers_path)

    # Check if Chromium already exists
    chromium_hint = (
        list(browsers_path.glob("**/chrome-win/chrome.exe")) +
        list(browsers_path.glob("**/chrome-win/headless_shell.exe"))
    )
    if chromium_hint:
        print("Playwright Chromium already installed")
        return

    print("Setting up Playwright Chromium (one-time)...")
    try:
        subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        print("Playwright Chromium installation completed successfully")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Playwright install failed:\n{e.stdout}") from e
    except Exception as e:
        print(f"Error during Playwright installation: {e}")
        # Continue anyway - might work if browsers are already available

class ScrapingWorker(QThread):
    """Worker thread for scraping to keep UI responsive"""
    progress_updated = Signal(str)
    scraping_finished = Signal(list)
    error_occurred = Signal(str)
    
    def __init__(self, wallet_file: str, output_csv: str):
        super().__init__()
        self.wallet_file = wallet_file
        self.output_csv = output_csv
        self.is_cancelled = False
    
    def run(self):
        """Run the scraping in a separate thread"""
        try:
            # Create event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Run the scraping
            result = loop.run_until_complete(
                run_scrape(
                    self.wallet_file, 
                    self.output_csv,
                    progress_callback=self.update_progress
                )
            )
            
            loop.close()
            
            if not self.is_cancelled:
                self.scraping_finished.emit(result)
                
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    def update_progress(self, message: str):
        """Update progress message"""
        if not self.is_cancelled:
            self.progress_updated.emit(message)
    
    def cancel(self):
        """Cancel the scraping operation"""
        self.is_cancelled = True

class WalletBalanceApp(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.wallet_file = ""
        self.output_csv = ""
        self.scraping_worker = None
        
        self.init_ui()
        self.setup_styling()
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Wallet Balance Scraper v2.0")
        self.setGeometry(100, 100, 900, 700)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Title
        title = QLabel("💰 DeBank Wallet Balance Scraper")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 18, QFont.Bold))
        layout.addWidget(title)
        
        # File selection section
        file_section = self.create_file_section()
        layout.addWidget(file_section)
        
        # Control buttons
        control_section = self.create_control_section()
        layout.addWidget(control_section)
        
        # Progress section
        progress_section = self.create_progress_section()
        layout.addWidget(progress_section)
        
        # Results table
        table_section = self.create_table_section()
        layout.addWidget(table_section)
        
        # Export section
        export_section = self.create_export_section()
        layout.addWidget(export_section)
    
    def create_file_section(self):
        """Create file selection section"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Wallet file selection
        wallet_layout = QHBoxLayout()
        wallet_layout.addWidget(QLabel("Wallet File:"))
        
        self.wallet_file_label = QLabel("No file selected")
        self.wallet_file_label.setStyleSheet("QLabel { background-color: #f0f0f0; padding: 8px; border-radius: 4px; }")
        wallet_layout.addWidget(self.wallet_file_label, 1)
        
        self.browse_wallet_btn = QPushButton("Browse...")
        self.browse_wallet_btn.clicked.connect(self.browse_wallet_file)
        wallet_layout.addWidget(self.browse_wallet_btn)
        
        layout.addLayout(wallet_layout)
        return widget
    
    def create_control_section(self):
        """Create control buttons section"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        self.start_btn = QPushButton("🚀 Start Scraping")
        self.start_btn.setMinimumHeight(40)
        self.start_btn.clicked.connect(self.start_scraping)
        self.start_btn.setEnabled(False)
        
        self.cancel_btn = QPushButton("❌ Cancel")
        self.cancel_btn.setMinimumHeight(40)
        self.cancel_btn.clicked.connect(self.cancel_scraping)
        self.cancel_btn.setEnabled(False)
        
        layout.addWidget(self.start_btn)
        layout.addWidget(self.cancel_btn)
        
        return widget
    
    def create_progress_section(self):
        """Create progress section"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("Ready to scrape wallets")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)
        
        return widget
    
    def create_table_section(self):
        """Create results table section"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        layout.addWidget(QLabel("📊 Scraping Results:"))
        
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(2)
        self.results_table.setHorizontalHeaderLabels(["Wallet Address", "Balance ($)"])
        
        # Make table look nice
        header = self.results_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        
        layout.addWidget(self.results_table)
        
        return widget
    
    def create_export_section(self):
        """Create export buttons section"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        self.export_csv_btn = QPushButton("📄 Export to CSV")
        self.export_csv_btn.clicked.connect(self.export_csv)
        self.export_csv_btn.setEnabled(False)
        
        self.open_folder_btn = QPushButton("📂 Open Results Folder")
        self.open_folder_btn.clicked.connect(self.open_results_folder)
        self.open_folder_btn.setEnabled(False)
        
        layout.addWidget(self.export_csv_btn)
        layout.addWidget(self.open_folder_btn)
        layout.addStretch()
        
        return widget
    
    def setup_styling(self):
        """Apply dark theme and styling"""
        # Apply dark theme
        self.setStyleSheet(qdarkstyle.load_stylesheet())
        
        # Custom button styling
        button_style = """
        QPushButton {
            background-color: #0078d4;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 6px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #1084d8;
        }
        QPushButton:pressed {
            background-color: #005a9e;
        }
        QPushButton:disabled {
            background-color: #666666;
            color: #cccccc;
        }
        """
        
        # Apply to specific buttons
        self.start_btn.setStyleSheet(button_style)
        self.cancel_btn.setStyleSheet(button_style.replace("#0078d4", "#d13438").replace("#1084d8", "#d7494c").replace("#005a9e", "#a02d30"))
    
    def browse_wallet_file(self):
        """Open file dialog to select wallet file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Wallet File",
            "",
            "Text files (*.txt);;All files (*.*)"
        )
        
        if file_path:
            self.wallet_file = file_path
            filename = os.path.basename(file_path)
            self.wallet_file_label.setText(filename)
            self.start_btn.setEnabled(True)
            
            # Set default output CSV path
            directory = os.path.dirname(file_path)
            self.output_csv = os.path.join(directory, get_default_csv_name())
    
    def start_scraping(self):
        """Start the scraping process"""
        if not self.wallet_file:
            QMessageBox.warning(self, "Warning", "Please select a wallet file first!")
            return
        
        # Update UI for scraping state
        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        self.status_label.setText("Initializing scraper...")
        
        # Clear previous results
        self.results_table.setRowCount(0)
        
        # Start scraping worker
        self.scraping_worker = ScrapingWorker(self.wallet_file, self.output_csv)
        self.scraping_worker.progress_updated.connect(self.update_progress)
        self.scraping_worker.scraping_finished.connect(self.scraping_completed)
        self.scraping_worker.error_occurred.connect(self.scraping_error)
        self.scraping_worker.start()
    
    def cancel_scraping(self):
        """Cancel the scraping process"""
        if self.scraping_worker:
            self.scraping_worker.cancel()
            self.scraping_worker.wait()  # Wait for thread to finish
        
        self.reset_ui_state()
        self.status_label.setText("Scraping cancelled by user")
    
    def update_progress(self, message: str):
        """Update progress status"""
        self.status_label.setText(message)
    
    def scraping_completed(self, results: List[Tuple[str, str]]):
        """Handle scraping completion"""
        self.reset_ui_state()
        self.status_label.setText(f"✅ Scraping completed! Found {len(results)} wallets")
        
        # Populate results table
        self.populate_results_table(results)
        
        # Enable export buttons
        self.export_csv_btn.setEnabled(True)
        self.open_folder_btn.setEnabled(True)
        
        # Show completion message
        QMessageBox.information(
            self,
            "Scraping Complete",
            f"Successfully scraped {len(results)} wallets!\nResults saved to: {os.path.basename(self.output_csv)}"
        )
    
    def scraping_error(self, error_message: str):
        """Handle scraping errors"""
        self.reset_ui_state()
        self.status_label.setText(f"❌ Error: {error_message}")
        
        QMessageBox.critical(
            self,
            "Scraping Error",
            f"An error occurred during scraping:\n\n{error_message}"
        )
    
    def populate_results_table(self, results: List[Tuple[str, str]]):
        """Populate the results table with wallet data"""
        self.results_table.setRowCount(len(results))
        
        total_balance = 0.0
        
        for row, (wallet, balance) in enumerate(results):
            # Wallet address
            wallet_item = QTableWidgetItem(wallet)
            self.results_table.setItem(row, 0, wallet_item)
            
            # Balance
            balance_item = QTableWidgetItem(f"${balance}")
            balance_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.results_table.setItem(row, 1, balance_item)
            
            # Calculate total
            try:
                balance_float = float(balance.replace(',', ''))
                total_balance += balance_float
            except ValueError:
                pass
        
        # Add total row
        if results:
            row_count = self.results_table.rowCount()
            self.results_table.insertRow(row_count)
            
            total_label = QTableWidgetItem("TOTAL:")
            total_label.setFont(QFont("Arial", 10, QFont.Bold))
            self.results_table.setItem(row_count, 0, total_label)
            
            total_value = QTableWidgetItem(f"${total_balance:,.2f}")
            total_value.setFont(QFont("Arial", 10, QFont.Bold))
            total_value.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.results_table.setItem(row_count, 1, total_value)
    
    def export_csv(self):
        """Export results to CSV file"""
        if not self.output_csv or not os.path.exists(self.output_csv):
            QMessageBox.warning(self, "Warning", "No results to export!")
            return
        
        # Let user choose save location
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save CSV File",
            get_default_csv_name(),
            "CSV files (*.csv);;All files (*.*)"
        )
        
        if save_path:
            try:
                # Copy the existing CSV to new location
                import shutil
                shutil.copy2(self.output_csv, save_path)
                
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Results exported to:\n{save_path}"
                )
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Export Error",
                    f"Failed to export CSV:\n{str(e)}"
                )
    
    def open_results_folder(self):
        """Open the folder containing results"""
        if self.output_csv:
            folder_path = os.path.dirname(self.output_csv)
            os.startfile(folder_path)  # Windows specific
    
    def reset_ui_state(self):
        """Reset UI to default state"""
        self.start_btn.setEnabled(bool(self.wallet_file))
        self.cancel_btn.setEnabled(False)
        self.progress_bar.setVisible(False)

def main():
    """Main application entry point"""
    # Ensure Playwright browsers are installed before starting the app
    try:
        ensure_playwright_browsers()
    except Exception as e:
        print(f"Warning: Could not ensure Playwright browsers: {e}")
        # Continue anyway - the app might still work if browsers are available
    
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("Wallet Balance Scraper")
    app.setApplicationVersion("2.0")
    app.setOrganizationName("WalletTools")
    
    # Create and show main window
    window = WalletBalanceApp()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()