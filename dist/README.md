# 💰 Wallet Balance Scraper v2.0

A modern Windows desktop application for scraping cryptocurrency wallet balances from DeBank.

## 🚀 Quick Start

1. **Running the Application**:
   - Double-click `WalletBalanceScraper.exe`
   - On first run, the app will automatically install Playwright browsers (one-time setup)
   - Click "Browse..." to select your wallet file (must be a .txt file with one wallet address per line)
   - Click "🚀 Start Scraping" to begin
   - View results in the table and export to CSV when complete

## 📋 Features

- ✅ Modern dark theme GUI
- ✅ Automatic browser setup (no manual installation needed!)
- ✅ Real-time progress tracking
- ✅ Background scraping (UI stays responsive)
- ✅ Cancel scraping anytime
- ✅ Export results to CSV
- ✅ Open results folder directly
- ✅ Error handling and reporting
- ✅ Persistent browser installation (one-time setup per user)

## 📁 File Requirements

### Wallet File Format
Create a text file (e.g., `Sample_Wallet.txt`) with one wallet address per line:
```
0x7bfee91193d9df2ac0bfe90191d40f23c773c060
0x3e8734ec146c981e3ed1f6b582d447dde701d90c
0xabc123def456...
```

### Output
The app generates a CSV file with:
- Wallet Address column
- Balance column (in USD)
- Total sum at the bottom

## 🔧 Troubleshooting

### If the app shows "Setting up Playwright Chromium":
- This is normal on first run - wait for it to complete
- The browser will be installed to your user profile (AppData folder)
- Subsequent runs will be much faster

### If scraping fails:
1. Check that wallet addresses are valid
2. Ensure you have an internet connection
3. Try with fewer wallets first
4. If behind a corporate firewall, contact your IT administrator





## 📞 Support

This is a standalone application built with:
- Python 3.12
- Playwright for browser automation
- PySide6 for the GUI
- PyInstaller for packaging


