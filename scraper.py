"""
DeBank Wallet Balance Scraper Module
Handles the core scraping logic using Playwright
"""
import asyncio
from playwright.async_api import async_playwright
import re
from datetime import date
from typing import List, Tuple

# Improved regex for decimal numbers
BALANCE_REGEX = r'\$[\d,.]+'

async def scrape_balance(page, wallet: str, progress_callback=None) -> Tuple[str, str]:
    """
    Scrape balance for a single wallet
    
    Args:
        page: Playwright page object
        wallet: Wallet address string
        progress_callback: Optional callback function to report progress
        
    Returns:
        Tuple of (wallet_address, balance)
    """
    url = f'https://debank.com/profile/{wallet}'
    
    if progress_callback:
        progress_callback(f"Navigating to {wallet[:10]}...")
    
    print(f"Navigating to {url}")
    await page.goto(url)
    await page.wait_for_load_state('networkidle')
    
    selector = 'div[class*="HeaderInfo_totalAssetInner"]'
    
    try:
        await page.wait_for_selector(selector, timeout=20000)
    except Exception as e:
        print(f"Selector not found for wallet {wallet}: {e}")
        return wallet, '0'
    
    articles = await page.query_selector_all(selector)
    if not articles:
        print(f"No balance elements found for wallet {wallet}")
        return wallet, '0'
    
    for article in articles:
        title = await article.inner_text()
        print(f"Raw title for wallet {wallet}: {title}")
        match = re.search(BALANCE_REGEX, title)
        if match:
            balance = match.group().replace('$', '')
            print(f"Wallet {wallet} has balance of {balance}")
            return wallet, balance
    
    print(f"No balance matched for wallet {wallet}")
    return wallet, '0'

async def run_scrape(wallet_file: str, output_csv: str, progress_callback=None) -> List[Tuple[str, str]]:
    """
    Main scraping function that can be called from the GUI
    
    Args:
        wallet_file: Path to the wallet addresses file
        output_csv: Path where to save the CSV results
        progress_callback: Optional callback function to report progress
        
    Returns:
        List of (wallet_address, balance) tuples
    """
    from io_utils import read_wallets, save_to_csv
    
    try:
        # Read wallet addresses
        if progress_callback:
            progress_callback("Reading wallet addresses...")
        
        wallets = read_wallets(wallet_file)
        if not wallets:
            raise ValueError("No wallet addresses found in file")
        
        wallet_balances = []
        
        if progress_callback:
            progress_callback("Starting browser...")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            total_wallets = len(wallets)
            
            for i, wallet in enumerate(wallets, 1):
                try:
                    if progress_callback:
                        progress_callback(f"Scraping wallet {i}/{total_wallets}: {wallet[:10]}...")
                    
                    result = await scrape_balance(page, wallet, progress_callback)
                    wallet_balances.append(result)
                    
                except Exception as e:
                    print(f"Error scraping {wallet}: {e}")
                    wallet_balances.append((wallet, '0'))
            
            await browser.close()
        
        # Save results
        if progress_callback:
            progress_callback("Saving results to CSV...")
        
        await save_to_csv(wallet_balances, output_csv)
        
        if progress_callback:
            progress_callback("Scraping completed successfully!")
        
        return wallet_balances
        
    except Exception as e:
        if progress_callback:
            progress_callback(f"Error: {str(e)}")
        raise e