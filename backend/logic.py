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
            'invoice number': 'invoice_id',
            # --- Credit Note Mappings ---
            'credit note lines/total': 'revenue_cn', 
            'credit note lines/product/cost': 'unit_cost_cn',
            'credit note lines/quantity': 'quantity_cn',
            'credit note partner display name': 'category_cn', 
            'credit note lines/number': 'invoice_id_cn',
            'credit note/bill date': 'date_cn',
            'total': 'revenue'
        }
        
        if is_expense_file:
            print("Detected Expense File Configuration")
            column_mapping['total'] = 'expenses'
        else:
            print("Detected Sales/Income File Configuration")
            # column_mapping['total'] = 'revenue' 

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
        numeric_cols = ['revenue', 'expenses', 'sales', 'unit_cost', 'amount', 'quantity', 'cogs', 
                        'revenue_cn', 'quantity_cn', 'unit_cost_cn']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = df[col].apply(clean_currency)

        # --- LOGIC: Handle Credit Notes (Coalesce & Negate) ---
        # 1. Negate Revenue and Quantity for CNs
        if 'revenue_cn' in df.columns:
             df['revenue_cn'] = df['revenue_cn'] * -1
        if 'quantity_cn' in df.columns:
             df['quantity_cn'] = df['quantity_cn'] * -1

        # 2. Extract Separate Metrics (Gross Sales vs Returns)
        # Assuming 'revenue' currently holds Gross Sales (from Sales sheet)
        # And 'revenue_cn' holds Returns (from CN sheet, already negated)
        
        # Initialize columns if they don't exist
        if 'gross_sales' not in df.columns: df['gross_sales'] = 0.0
        if 'sales_returns' not in df.columns: df['sales_returns'] = 0.0

        if 'revenue' in df.columns:
            # Bug Fix: If this is a Credit Note row (has 'revenue_cn'), the 'revenue' column
            # might have caught the 'Total' from the CN sheet. We must ignore it for Gross Sales.
            # Only count 'revenue' if it's NOT a CN row (or if we strictly separate them).
            
            if 'revenue_cn' in df.columns:
                 # Identify CN rows
                 is_cn = df['revenue_cn'].notna() & (df['revenue_cn'] != 0)
                 # Zero out 'revenue' (Gross) for these rows so they don't count as Sales
                 df.loc[is_cn, 'revenue'] = 0
            
            # Current 'revenue' is purely from Sales sheet -> Gross Sales
            df['gross_sales'] = df['revenue'].fillna(0)
        
        if 'revenue_cn' in df.columns:
            # Current 'revenue_cn' is purely from CN sheet -> Returns (Negative)
            # For reporting, we usually show Returns as a positive number "Returns: $200"
            df['sales_returns'] = df['revenue_cn'].fillna(0).abs()

        # 3. Coalesce into Net Revenue
        for main, cn in [('revenue', 'revenue_cn'), ('quantity', 'quantity_cn')]:
            if cn in df.columns:
                if main not in df.columns: df[main] = 0.0
                df[main] = df[main].fillna(0) + df[cn].fillna(0) # Revenue + (-Returns) = Net Sales
                df = df.drop(columns=[cn])

        for main, cn in [('invoice_id', 'invoice_id_cn'), ('date', 'date_cn'), 
                         ('category', 'category_cn'), ('unit_cost', 'unit_cost_cn')]:
            if cn in df.columns:
                if main not in df.columns: df[main] = pd.NA
                df[main] = df[main].combine_first(df[cn])
                df = df.drop(columns=[cn])
        # --------------------------------------------------------
        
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
        return {"data_exists": False, "error": str(e)}, None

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

        # 4. Gross Sales & Returns (New for detailed breakdown)
        gross_sales = df['gross_sales'].sum() if 'gross_sales' in df.columns else revenue
        returns = df['sales_returns'].sum() if 'sales_returns' in df.columns else 0.0  

        # Recalculate Net Sales explicitly if needed, but 'revenue' variable above should already be Net.
        # Let's trust 'revenue' from DF which is now Net Sales.
        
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
            "gross_sales": float(gross_sales),
            "returns": float(returns),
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
