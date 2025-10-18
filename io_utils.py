"""
File Input/Output Utilities
Handles reading wallet files and saving CSV results
"""
from typing import List, Tuple
from datetime import date
import os

def read_wallets(file_path: str) -> List[str]:
    """
    Read wallet addresses from a text file
    
    Args:
        file_path: Path to the wallet file
        
    Returns:
        List of wallet address strings
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Wallet file not found: {file_path}")
    
    wallets = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            wallet = line.strip()
            if wallet:  # Skip empty lines
                wallets.append(wallet)
    
    return wallets

async def save_to_csv(wallet_balances: List[Tuple[str, str]], output_file: str):
    """
    Save wallet balances to CSV file
    
    Args:
        wallet_balances: List of (wallet_address, balance) tuples
        output_file: Path to save the CSV file
    """
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('Wallet Address,Balance\n')
        
        total = 0.0
        for wallet, balance in wallet_balances:
            f.write(f'{wallet},{balance}\n')
            
            # Calculate total (remove commas and convert to float)
            try:
                balance_float = float(balance.replace(',', ''))
                total += balance_float
            except ValueError:
                # If balance can't be converted to float, skip it
                pass
        
        # Add total row
        f.write(f',Total:,{total:,.2f}\n')

def get_default_csv_name() -> str:
    """
    Generate default CSV filename with current date
    
    Returns:
        Default CSV filename string
    """
    return f"balance @ {date.today()}.csv"