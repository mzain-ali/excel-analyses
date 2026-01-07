import pandas as pd
import io
import sys
import os

# Ensure we can import logic.py
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from logic import process_business_data

def test_credit_note_logic():
    print("--- Testing Credit Note Integration ---")
    
    # Create Mock Data
    data = {
        'Invoice Number': ['INV-001', 'CN-001'],
        'Invoice/Bill Date': ['2024-01-01', '2024-01-02'],
        'Invoice Partner Display Name': ['Customer A', 'Customer A'],
        'Total': [1000, 200], # Bug Simulation: CN has 200 in Total (Invoice level)
        'Product/Cost': [5, None],
        'Quantity': [10, None],
        
        # Credit Note Columns
        'Credit Note lines/Total': [None, 200], # Line level return
        'Credit Note lines/Quantity': [None, 2],
        'Credit Note lines/Product/Cost': [None, 5],
        'Credit Note lines/Number': [None, 'CN-001'],
        'Credit Note Partner Display Name': [None, 'Customer A'],
        'Credit Note/Bill Date': [None, '2024-01-02']
    }
    
    df_input = pd.DataFrame(data)
    
    # Save to Bytes
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_input.to_excel(writer, index=False)
    file_bytes = output.getvalue()
    
    # Run Logic
    dashboard, processed_df = process_business_data(file_bytes)
    
    print("\n--- Dashboard Results ---")
    print(f"Revenue: {dashboard['revenue']}")
    print(f"COGS: {dashboard['cogs']}")
    print(f"Net Profit: {dashboard['net_profit']}")
    
    # Assertions
    # Revenue: 1000 (Sale) - 200 (Return) = 800
    assert dashboard['revenue'] == 800.0, f"Expected Revenue 800, got {dashboard['revenue']}"
    
    # COGS: 
    # Sale: 10 * 5 = 50
    # Return: -2 * 5 = -10
    # Total: 40
    assert dashboard['cogs'] == 40.0, f"Expected COGS 40, got {dashboard['cogs']}"
    
    print("\n✅ SUCCESS: Credit Note logic verified correctly!")

if __name__ == "__main__":
    test_credit_note_logic()
