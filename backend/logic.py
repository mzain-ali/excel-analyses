import pandas as pd
import io

def process_business_data(file_bytes: bytes) -> tuple:
    """
    Reads an Excel file from bytes and calculates Sales, Expenses, and Profit.
    Expected columns: 'Revenue', 'Expenses' (or similar).
    For MVP, we'll assume a simple structure or sum up numeric columns if names don't match exactly.
    """
    try:
        # Load Excel
        df = pd.read_excel(io.BytesIO(file_bytes))
        
        # Normalize column names to lowercase
        df.columns = df.columns.str.lower().str.strip()
        print(f"Columns found: {df.columns.tolist()}")
        
        # Map User-Specific Columns to Internal Standard
        column_mapping = {
            'total': 'revenue', # Using Total as Revenue for now
            'product/cost': 'expenses',
            'invoice/bill date': 'date',
            'invoice partner display name': 'category',
            'invoice number': 'invoice_id' 
        }
        df = df.rename(columns=column_mapping)
        print(f"Columns after mapping: {df.columns.tolist()}")

        def clean_currency(x):
            if isinstance(x, (int, float)):
                return x
            try:
                if isinstance(x, str):
                    return float(x.replace('$', '').replace(',', '').replace('£', '').replace('€', '').strip())
            except:
                return 0
            return 0

        # Clean numeric columns
        for col in ['revenue', 'expenses', 'sales', 'cost', 'amount', 'quantity']:
            if col in df.columns:
                df[col] = df[col].apply(clean_currency)
        
        # Apply Logic: Expenses = Unit Cost * Quantity
        if 'expenses' in df.columns and 'quantity' in df.columns:
             print("Applying formula: Expenses = Unit Cost * Quantity")
             df['expenses'] = df['expenses'] * df['quantity']
        
        # Clean numeric columns
        for col in ['revenue', 'expenses', 'sales', 'cost', 'amount', 'quantity']:
            if col in df.columns:
                df[col] = df[col].apply(clean_currency)
        
        # Calculate metrics using the helper function
        dashboard_data = generate_dashboard_data(df)

        return dashboard_data, df
    except Exception as e:
        print(f"Error processing file: {e}")
        return {"data_exists": False, "error": str(e)}

def generate_dashboard_data(df: pd.DataFrame) -> dict:
    """
    Calculates metrics (Revenue, Expenses, Profit, etc.) from a processed DataFrame.
    """
    try:
        # Calculate totals
        revenue = 0
        expenses = 0
        
        if 'revenue' in df.columns:
            revenue = df['revenue'].sum()
        elif 'sales' in df.columns:
            revenue = df['sales'].sum()
            
        # Calculate metrics using the helper function
        dashboard_data = generate_dashboard_data(df)

        return dashboard_data, df
    except Exception as e:
        print(f"Error processing file: {e}")
        return {"data_exists": False, "error": str(e)}

def generate_dashboard_data(df: pd.DataFrame) -> dict:
    """
    Calculates metrics (Revenue, Expenses, Profit, etc.) from a processed DataFrame.
    """
    try:
        # Calculate totals
        revenue = 0
        expenses = 0
        
        if 'revenue' in df.columns:
            revenue = df['revenue'].sum()
        elif 'sales' in df.columns:
            revenue = df['sales'].sum()
            
        if 'expenses' in df.columns:
            # Note: Multiplication (Unit Cost * Qty) is already done in the cleaning phase 
            # of process_business_data, so we just sum here.
            expenses = df['expenses'].sum()
        elif 'cost' in df.columns:
            expenses = df['cost'].sum()
            
        # Fallback: if 'amount' exists and 'type' column distinguishes income/expense
        if 'amount' in df.columns and 'type' in df.columns:
            revenue = df[df['type'].str.lower() == 'income']['amount'].sum()
            expenses = df[df['type'].str.lower() == 'expense']['amount'].sum()

        net_profit = revenue - expenses
        
        # --- Enhanced Analytics ---
        
        # 1. Expense Breakdown by Category
        expenses_by_category = {}
        if 'category' in df.columns and ('expenses' in df.columns or 'cost' in df.columns):
            exp_col = 'expenses' if 'expenses' in df.columns else 'cost'
            # Group by category and sum
            cat_group = df.groupby('category')[exp_col].sum()
            # Convert to dict, keep top 5 largest categories
            sorted_cats = cat_group.sort_values(ascending=False).head(5)
            expenses_by_category = sorted_cats.to_dict()
        elif 'category' in df.columns and 'amount' in df.columns and 'type' in df.columns:
             # Filter for expenses first
             expense_df = df[df['type'].str.lower() == 'expense']
             cat_group = expense_df.groupby('category')['amount'].sum()
             sorted_cats = cat_group.sort_values(ascending=False).head(5)
             expenses_by_category = sorted_cats.to_dict()

        # 2. Recent/Top Transactions
        transactions = []
        target_df = df.copy()
        date_col = None
        for col in df.columns:
            if 'date' in col.lower() or 'time' in col.lower():
                date_col = col
                break
        
        if date_col:
            # Sort by date desc
            target_df[date_col] = pd.to_datetime(target_df[date_col], errors='coerce')
            target_df = target_df.sort_values(by=date_col, ascending=False)
            
        # Select relevant columns for display
        display_cols = [col for col in ['date', 'description', 'category', 'amount', 'revenue', 'expenses', 'cost'] if col in target_df.columns]
        # Keep top 5
        records = target_df[display_cols].head(5).to_dict(orient='records')
        
        # specialized formatting for frontend
        formatted_transactions = []
        for r in records:
            clean_r = {k: (str(v) if not isinstance(v, (int, float)) else v) for k,v in r.items()}
            formatted_transactions.append(clean_r)

        return {
            "revenue": float(revenue),
            "expenses": float(expenses),
            "net_profit": float(net_profit),
            "expenses_by_category": expenses_by_category,
            "transactions": formatted_transactions,
            "data_exists": True
        }
    except Exception as e:
        print(f"Error generating dashboard data: {e}")
        return {"data_exists": False, "error": str(e)}
