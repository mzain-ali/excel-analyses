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
        
        # Detect File Type
        is_expense_file = any(col in df.columns for col in ['expense date', 'paid by', 'employee', 'total untaxed amount in currency'])
        
        # Map User-Specific Columns to Internal Standard
        column_mapping = {
            'product/cost': 'unit_cost',
            'cost': 'unit_cost',
            'invoice/bill date': 'date',
            'expense date': 'date',
            'invoice partner display name': 'category', 
            'invoice number': 'invoice_id' 
        }
        
        if is_expense_file:
            print("Detected Expense File Configuration")
            column_mapping['total'] = 'expenses'
        else:
            print("Detected Sales/Income File Configuration")
            column_mapping['total'] = 'revenue' 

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
        for col in ['revenue', 'expenses', 'sales', 'unit_cost', 'amount', 'quantity', 'cogs']:
            if col in df.columns:
                df[col] = df[col].apply(clean_currency)
        
        # --- DATA CLEANING: Propagate Header Info ---
        # Fixes issue where "Top Customers" stats are wrong because only 
        # the first line of an multi-line invoice has the Customer Name.
        propagate_cols = [col for col in ['invoice_id', 'category', 'date'] if col in df.columns]
        if propagate_cols:
            print(f"Forward filling columns to fix missing line item details: {propagate_cols}")
            df[propagate_cols] = df[propagate_cols].ffill()
        # ---------------------------------------------
        
        # Apply Logic: COGS = Unit Cost * Quantity
        if 'unit_cost' in df.columns and 'quantity' in df.columns:
             print("Applying formula: COGS = Unit Cost * Quantity")
             df['cogs'] = df['unit_cost'] * df['quantity']
        
        # Calculate metrics using the helper function
        dashboard_data = generate_dashboard_data(df)

        return dashboard_data, df
    except Exception as e:
        print(f"Error processing file: {e}")
        return {"data_exists": False, "error": str(e)}

def generate_dashboard_data(df: pd.DataFrame) -> dict:
    """
    Calculates metrics (Revenue, COGS, OpEx, Profit) from a processed DataFrame.
    """
    try:
        # Sanitize DataFrame to prevent JSON errors (NaN/Inf)
        df = df.fillna(0)
        
        # Calculate totals
        revenue = 0
        cogs = 0
        opex = 0 # Operating Expenses
        
        # 1. Revenue
        if 'revenue' in df.columns:
            revenue = df['revenue'].sum()
        elif 'sales' in df.columns:
            revenue = df['sales'].sum()
        elif 'amount' in df.columns and 'type' in df.columns:
            # Income from "Amount" column
            revenue = df[df['type'].str.lower() == 'income']['amount'].sum()
            
        # 2. COGS (Cost of Goods Sold)
        if 'cogs' in df.columns:
            cogs = df['cogs'].sum()
        
        # 3. Operating Expenses (OpEx)
        if 'expenses' in df.columns:
            opex += df['expenses'].sum()
        
        if 'amount' in df.columns and 'type' in df.columns:
             opex += df[df['type'].str.lower() == 'expense']['amount'].sum()

        gross_margin = revenue - cogs
        net_profit = gross_margin - opex
        
        # --- Enhanced Analytics ---
        
        # 1. Expense Breakdown by Category
        expenses_by_category = {}
        if 'category' in df.columns and 'expenses' in df.columns:
            cat_group = df.groupby('category')['expenses'].sum()
            sorted_cats = cat_group.sort_values(ascending=False).head(10)
            expenses_by_category = sorted_cats.to_dict()
        elif 'category' in df.columns and 'amount' in df.columns and 'type' in df.columns:
             expense_df = df[df['type'].str.lower() == 'expense']
             cat_group = expense_df.groupby('category')['amount'].sum()
             sorted_cats = cat_group.sort_values(ascending=False).head(10)
             expenses_by_category = sorted_cats.to_dict()

        # 2. Recent/Top Transactions
        # ...

        # --- New: Top Customers (Revenue + Invoice Count) ---
        top_customers = [] # Changed to list of dicts
        if 'category' in df.columns:
            # Determine Revenue Column
            rev_col = None
            if 'revenue' in df.columns: rev_col = 'revenue'
            elif 'sales' in df.columns: rev_col = 'sales'
            elif 'amount' in df.columns and 'type' in df.columns:
                 # Income rows only
                 rev_col = 'amount' # We'll filter df first
            
            # Determine Invoice ID Column (for counting)
            # We already mapped 'invoice number' -> 'invoice_id'
            inv_col = 'invoice_id' if 'invoice_id' in df.columns else None

            try:
                # Prepare data for aggregation
                if rev_col == 'amount' and 'type' in df.columns:
                    cust_df = df[df['type'].str.lower() == 'income'].copy()
                else:
                    cust_df = df.copy()

                if not cust_df.empty:
                    # Define Aggregations
                    aggs = {rev_col: 'sum'}
                    if inv_col:
                        aggs[inv_col] = 'nunique' # Count unique invoices
                    
                    # Group
                    grouped = cust_df.groupby('category').agg(aggs)
                    
                    # Rename columns to standard names
                    grouped = grouped.rename(columns={rev_col: 'value', inv_col: 'invoice_count'})
                    
                    # Sort by Value (Revenue)
                    grouped = grouped.sort_values(by='value', ascending=False).head(5)
                    
                    # Convert to list of dicts
                    for cat, row in grouped.iterrows():
                        item = {"name": str(cat), "value": float(row['value'])}
                        if 'invoice_count' in row:
                            item['invoice_count'] = int(row['invoice_count'])
                        else:
                            item['invoice_count'] = 0 # Default if no ID column
                        top_customers.append(item)

            except Exception as e:
                print(f"Error calculating top customers: {e}")
                top_customers = []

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
        display_cols = [col for col in ['date', 'description', 'category', 'amount', 'revenue', 'expenses', 'cogs', 'unit_cost'] if col in target_df.columns]
        # Keep top 5
        records = target_df[display_cols].head(5).to_dict(orient='records')
        
        formatted_transactions = []
        for r in records:
            clean_r = {k: (str(v) if not isinstance(v, (int, float)) else v) for k,v in r.items()}
            formatted_transactions.append(clean_r)

        return {
            "revenue": float(revenue) if not pd.isna(revenue) else 0.0,
            "cogs": float(cogs) if not pd.isna(cogs) else 0.0,
            "gross_margin": float(gross_margin) if not pd.isna(gross_margin) else 0.0,
            "expenses": float(opex) if not pd.isna(opex) else 0.0,
            "net_profit": float(net_profit) if not pd.isna(net_profit) else 0.0,
            "expenses_by_category": expenses_by_category,
            "top_customers": top_customers, # NEW
            "transactions": formatted_transactions,
            "data_exists": True
        }
    except Exception as e:
        print(f"Error generating dashboard data: {e}")
        return {"data_exists": False, "error": str(e)}
