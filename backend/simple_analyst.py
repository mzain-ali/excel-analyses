from view_builder import build_dashboard_view
import pandas as pd

def analyze_query(message: str, df: pd.DataFrame) -> dict:
    """
    Analyzes the user's natural language query and returns an SDUI view using the provided DataFrame.
    """
    msg = message.lower()
    
    print(f"Analyst Query: {msg}")
    print(f"Available Columns: {df.columns.tolist()}")

    # Intent 1: "Margin" - Show Bar Chart of Margin vs Description
    if "margin" in msg:
        # Check if we have margin data
        target_col = 'margin'
        if 'margin' not in df.columns:
            if 'revenue' in df.columns and 'expenses' in df.columns:
                print("Calculating Margin from Revenue - Expenses")
                df['margin'] = df['revenue'] - df['expenses']
            else:
                return text_response(f"I couldn't find 'Margin' column. Columns available: {df.columns.tolist()}")
        
        # Aggregate logic: Top 10 High Margin items
        if df['margin'].dtype == 'object':
             # Handle European format (1.234,56) vs US (1,234.56) if needed. 
             # For now, assume US (comma as thousands sep). 
             # If european, we might lose decimals if we just strip comma.
             print("Cleaning margin column (object type)...")
             df['margin'] = pd.to_numeric(df['margin'].astype(str).str.replace(r'[$,£€]', '', regex=True).replace(',', '', regex=False), errors='coerce').fillna(0)
        
        print(f"Margin Stats: {df['margin'].describe()}")

        # Ensure description exists
        desc_col = 'description'
        if 'description' not in df.columns:
             # Fallback to category or invoice_id
             if 'category' in df.columns: desc_col = 'category'
             elif 'invoice_id' in df.columns: desc_col = 'invoice_id'
        
        top_margin = df.groupby(desc_col)['margin'].sum().sort_values(ascending=False).head(10)
        print(f"Top Margin Data:\n{top_margin}")

        chart_data = [{"name": str(desc)[:15] + "..." if len(str(desc))>15 else str(desc), "value": float(val)} for desc, val in top_margin.items()]
        
        if not chart_data or all(d['value'] == 0 for d in chart_data):
            return text_response("I found the 'Margin' column, but I couldn't extract any non-zero values. Please check the number format.")
        
        return {
            "type": "card",
            "props": {"title": "Top 10 High Margin Items", "className": "p-4 bg-white rounded-xl shadow-sm"},
            "children": [
                 {
                    "type": "chart",
                    "props": {
                        "type": "bar",
                        "data": chart_data,
                        "height": 300,
                        "colors": ["#10B981"] # Green for margin
                    }
                }
            ]
        }

    # Intent 2: "Trend" - Revenue over time
    if "trend" in msg or "growth" in msg or "over time" in msg:
         if 'date' not in df.columns:
             return text_response("I couldn't find a 'Date' column to calculate trends.")
             
         try:
             # Create temp copy
             temp_df = df.copy()
             temp_df['date'] = pd.to_datetime(temp_df['date'], errors='coerce')
             # Drop NaT
             temp_df = temp_df.dropna(subset=['date'])
             
             # Group by Month (using string format YYYY-MM to sort)
             temp_df['month'] = temp_df['date'].dt.strftime('%Y-%m')
             
             trend_data = temp_df.groupby('month')['revenue'].sum().sort_index()
             
             chart_data = [{"name": m, "value": float(v)} for m, v in trend_data.items()]
             
             return {
                "type": "card",
                "props": {"title": "Monthly Revenue Trend", "className": "p-4 bg-white rounded-xl shadow-sm"},
                "children": [
                     {
                        "type": "line-chart",
                        "props": {
                            "data": chart_data,
                            "height": 300,
                            "colors": ["#4F46E5"]
                        }
                    }
                ]
            }
         except Exception as e:
             return text_response(f"Error calculating trend: {str(e)}")

    # Intent 3: "Top Customers" / "Partners"
    if "customer" in msg or "partner" in msg or "who" in msg:
         # 'category' was mapped from 'Invoice Partner Display Name'
         groupby_col = 'category' if 'category' in df.columns else None
         if not groupby_col:
              return text_response("I couldn't find 'Partner Name' or 'Category' column.")
         
         if not groupby_col:
              return text_response("I couldn't find 'Partner Name' or 'Category' column.")
         
         # Determine aggregation columns
         rev_col = 'revenue' if 'revenue' in df.columns else ('sales' if 'sales' in df.columns else 'amount')
         inv_col = 'invoice_id' if 'invoice_id' in df.columns else None
         
         aggs = {rev_col: 'sum'}
         if inv_col: aggs[inv_col] = 'nunique'
         
         # Filter by income if using generic amount column
         if rev_col == 'amount' and 'type' in df.columns:
             cust_df = df[df['type'].str.lower() == 'income']
         else:
             cust_df = df
             
         try:
             top_cust_df = cust_df.groupby(groupby_col).agg(aggs)
             top_cust_df = top_cust_df.rename(columns={rev_col: 'value', inv_col: 'invoice_count'})
             
             # Sort
             dataset = top_cust_df.sort_values(by='value', ascending=False).head(10)
             
             chart_data = []
             for cat, row in dataset.iterrows():
                 item = {"name": str(cat)[:15] + "...", "value": float(row['value'])}
                 if 'invoice_count' in row:
                     item['invoice_count'] = int(row['invoice_count'])
                 chart_data.append(item)

         except Exception as e:
             return text_response(f"Error analyzing customers: {str(e)}")
         
         return {
            "type": "card",
            "props": {"title": "Top 10 Customers by Revenue", "className": "p-4 bg-white rounded-xl shadow-sm"},
            "children": [
                 {
                    "type": "chart", # Bar Chart
                    "props": {
                        "data": chart_data,
                        "height": 300,
                        "colors": ["#8B5CF6"] # Purple
                    }
                }
            ]
        }

    # Intent 4: "Best Selling Products"
    if ("product" in msg or "selling" in msg or "item" in msg) and "profit" not in msg:
         groupby_col = 'part number' if 'part number' in df.columns else 'description'
         
         # We want to show: Part Number, Description, Quantity, Revenue
         # Define aggregation rules
         agg_rules = {}
         if 'quantity' in df.columns: agg_rules['quantity'] = 'sum'
         if 'revenue' in df.columns: agg_rules['revenue'] = 'sum'
         # If grouping by part number, get the first description
         if groupby_col == 'part number' and 'description' in df.columns:
             agg_rules['description'] = 'first'
         
         if not agg_rules:
             return text_response("I couldn't find 'Quantity' or 'Revenue' columns to analyze products.")

         top_products = df.groupby(groupby_col).agg(agg_rules)
         
         # Sort by quantity if available, else revenue
         # Default to quantity unless user asks for revenue
         sort_by_revenue = "revenue" in msg
         if sort_by_revenue and 'revenue' in top_products.columns:
             sort_col = 'revenue'
             label = "Revenue"
         else:
             sort_col = 'quantity' if 'quantity' in top_products.columns else 'revenue'
             label = "Quantity" if sort_col == 'quantity' else "Revenue"

         top_products = top_products.sort_values(by=sort_col, ascending=False).head(10)
         
         # Prepare table data
         table_data = []
         for idx, row in top_products.iterrows():
             item = {"Product": str(idx)}
             if 'description' in row: item['Description'] = str(row['description'])
             if 'quantity' in row: item['Quantity'] = str(int(row['quantity']))
             if 'revenue' in row: item['Revenue'] = f"OMR {row['revenue']:,.2f}"
             table_data.append(item)
         
         columns = [{"key": "Product", "label": "Part Number"}]
         if 'description' in df.columns: columns.append({"key": "Description", "label": "Description"})
         if 'quantity' in df.columns: columns.append({"key": "Quantity", "label": "Qty Sold"})
         if 'revenue' in df.columns: columns.append({"key": "Revenue", "label": "Revenue"})

         return {
            "type": "card",
            "props": {"title": f"Top 10 Best Selling Items (by {label})", "className": "p-4 bg-white rounded-xl shadow-sm"},
            "children": [
                 {
                    "type": "table",
                    "props": {
                        "data": table_data,
                        "columns": columns
                    }
                }
            ]
        }

    # Intent 5: "Picking" - Show Table
    if "picking" in msg:
        cols_to_show = [c for c in df.columns if c in ['picking', 'part number', 'quantity', 'description']]
        if not cols_to_show:
             return text_response("I couldn't find 'Picking' related columns.")
        
        # Get first 10 for now
        records = df[cols_to_show].head(10).to_dict(orient='records')
        # Format for table
        formatted_records = [{k: str(v) for k,v in r.items()} for r in records]
        
        return {
            "type": "card",
            "props": {"title": "Picking Slips (Preview)", "className": "p-4 bg-white rounded-xl shadow-sm overflow-hidden"},
            "children": [
                 {
                    "type": "table",
                    "props": {
                        "data": formatted_records,
                        "columns": [{"key": k, "label": k.title()} for k in cols_to_show]
                    }
                }
            ]
        }
        
    # Intent 6: "Summary" or "Total"
    if "summary" in msg or "total" in msg or "dashboard" in msg:
        # 1. Revenue
        rev = 0
        if 'revenue' in df.columns: rev = df['revenue'].sum()
        elif 'sales' in df.columns: rev = df['sales'].sum()
        elif 'amount' in df.columns and 'type' in df.columns:
            rev = df[df['type'].str.lower() == 'income']['amount'].sum()

        # 2. COGS
        cogs = df['cogs'].sum() if 'cogs' in df.columns else 0

        # 3. Operating Expenses
        exp = 0
        if 'expenses' in df.columns: exp += df['expenses'].sum()
        if 'amount' in df.columns and 'type' in df.columns:
             exp += df[df['type'].str.lower() == 'expense']['amount'].sum()

        profit = rev - cogs - exp
        
        # 4. Gross Sales & Returns (New extraction from logic if available)
        gross_sales = df['gross_sales'].sum() if 'gross_sales' in df.columns else rev
        sales_returns = df['sales_returns'].sum() if 'sales_returns' in df.columns else 0.0

        # Prepare Cards in Pipeline Order
        cards = []
        
        # Gross Sales
        cards.append({"type": "card", "props": {"title": "Gross Sales", "value": f"OMR {gross_sales:,.2f}"}})
        
        # Returns (only if non-zero)
        if sales_returns > 0:
            cards.append({"type": "card", "props": {"title": "Returns", "value": f"OMR {sales_returns:,.2f}", "valueClassName": "text-red-500"}})
            
        # Net Sales
        cards.append({"type": "card", "props": {"title": "Net Sales", "value": f"OMR {rev:,.2f}"}})
        
        # COGS
        cards.append({"type": "card", "props": {"title": "COGS", "value": f"OMR {cogs:,.2f}"}})
            
        # Expenses
        cards.append({"type": "card", "props": {"title": "Op Expenses", "value": f"OMR {exp:,.2f}"}})
        
        # Net Profit
        cards.append({"type": "card", "props": {"title": "Net Profit", "value": f"OMR {profit:,.2f}", "valueClassName": "text-green-600" if profit >= 0 else "text-red-600"}})

        # Determine Grid Columns
        # Use responsive grid up to 6 columns, triggering on lg (laptops)
        cols = "grid-cols-2 md:grid-cols-3 lg:grid-cols-6"

        return {
            "type": "layout-grid",
             "props": {"className": f"grid {cols} gap-4 w-full"}, # Full width grid
             "children": cards
        }

    # Intent 7: "Compare" - Conversational Flow
    if "compare" in msg or "comparison" in msg:
        if 'date' not in df.columns:
             return text_response("I need a 'Date' column to perform comparisons.")
        
        # Check specific types
        is_monthly = "monthly" in msg or "month" in msg
        is_range = "range" in msg or "multiple" in msg or "overview" in msg
        
        # If ambiguous (just "compare"), ask user
        if not is_monthly and not is_range:
             return text_response("Would you like a **Monthly** comparison (Recent vs Previous) or a **Range** overview (All months)?")
        
        # Prepare Monthly Data
        try:
             temp_df = df.copy()
             temp_df['date'] = pd.to_datetime(temp_df['date'], errors='coerce')
             temp_df = temp_df.dropna(subset=['date'])
             temp_df['period'] = temp_df['date'].dt.to_period('M')
             
             monthly_data = temp_df.groupby('period')[['revenue', 'expenses']].sum().sort_index()
             
             if is_monthly:
                 if len(monthly_data) < 2:
                     return text_response("I only found one month of data. I need at least two months to compare.")
                 
                 # Compare last two months
                 current = monthly_data.iloc[-1]
                 prev = monthly_data.iloc[-2]
                 
                 curr_rev = current['revenue']
                 prev_rev = prev['revenue']
                 rev_change = ((curr_rev - prev_rev) / prev_rev) * 100 if prev_rev else 0
                 
                 curr_exp = current['expenses']
                 prev_exp = prev['expenses']
                 exp_change = ((curr_exp - prev_exp) / prev_exp) * 100 if prev_exp else 0
                 
                 return {
                    "type": "card",
                    "props": {"title": f"Comparison: {current.name} vs {prev.name}", "className": "p-4 bg-white rounded-xl shadow-sm"},
                    "children": [
                         {
                            "type": "layout-grid",
                            "props": {"className": "grid grid-cols-2 gap-4"},
                            "children": [
                                {
                                    "type": "card", 
                                    "props": {
                                        "title": "Revenue Change", 
                                        "value": f"{rev_change:+.1f}%", 
                                        "icon": "trending-up" if rev_change > 0 else "trending-down",
                                        "valueClassName": "text-green-600" if rev_change > 0 else "text-red-600"
                                    }
                                },
                                {
                                    "type": "card", 
                                    "props": {
                                        "title": "Expenses Change", 
                                        "value": f"{exp_change:+.1f}%",
                                        "icon": "trending-down" if exp_change < 0 else "trending-up", # Expenses going down is good (green?) - keep simple for now
                                        "valueClassName": "text-red-600" if exp_change > 0 else "text-green-600"
                                    }
                                }
                            ]
                        },
                        {
                             "type": "text", 
                             "props": {"content": f"Revenue moved from OMR {prev_rev:,.0f} to OMR {curr_rev:,.0f}.", "className": "mt-4 text-sm text-gray-500"}
                        }
                    ]
                }
             
             elif is_range:
                 # Show table of all months
                 table_rows = []
                 for period, row in monthly_data.iterrows():
                     table_rows.append({
                         "Month": str(period),
                         "Revenue": f"OMR {row['revenue']:,.2f}",
                         "Expenses": f"OMR {row['expenses']:,.2f}",
                         "Net": f"OMR {(row['revenue'] - row['expenses']):,.2f}"
                     })
                 
                 return {
                    "type": "card",
                    "props": {"title": "Multi-Month Overview", "className": "p-4 bg-white rounded-xl shadow-sm"},
                    "children": [
                         {
                            "type": "table",
                            "props": {
                                "data": table_rows,
                                "columns": [
                                    {"key": "Month", "label": "Month"},
                                    {"key": "Revenue", "label": "Revenue"},
                                    {"key": "Expenses", "label": "Expenses"},
                                    {"key": "Net", "label": "Net Profit"}
                                ]
                            }
                        }
                    ]
                }

        except Exception as e:
             return text_response(f"Error processing dates: {str(e)}")

    # Intent 8: Category Drill-down "Expenses for [Category]"
    if "expenses for" in msg or "details for" in msg:
        # Extract potential category
        # Naive approach: check which category from the dataframe is present in the message
        found_category = None
        if 'category' in df.columns:
            unique_cats = df['category'].unique()
            for cat in unique_cats:
                if str(cat).lower() in msg:
                    found_category = cat
                    break
        
        if found_category:
            # Filter Data
            subset = df[df['category'] == found_category]
            
            # Sort by expenses/amount
            sort_col = 'expenses' if 'expenses' in subset.columns else 'amount'
            if sort_col in subset.columns:
                subset = subset.sort_values(by=sort_col, ascending=False).head(10)
            
            # Prepare Table
            records = subset[['date', 'description', sort_col]].to_dict(orient='records')
            formatted_records = []
            for r in records:
                formatted_records.append({
                    "Date": str(r.get('date', '-')),
                    "Description": str(r.get('description', 'Unknown')),
                    "Amount": f"OMR {float(r.get(sort_col, 0)):,.2f}"
                })

            return {
                "type": "card",
                "props": {"title": f"Top Expenses: {found_category}", "className": "p-4 bg-white rounded-xl shadow-sm"},
                "children": [
                    {
                        "type": "table",
                        "props": {
                            "data": formatted_records,
                            "columns": [
                                {"key": "Date", "label": "Date"},
                                {"key": "Description", "label": "Description"},
                                {"key": "Amount", "label": "Amount"}
                            ]
                        }
                    }
                ]
            }
        else:
             return text_response("I couldn't identify which category you want to see. Please specify the exact category name.")

    # Intent 9: "Most Profitable Products"
    if "profitable product" in msg or "profit by product" in msg:
        if 'revenue' not in df.columns:
            return text_response("I need 'Revenue' data to calculate product profitability.")
        
        # Determine grouping column
        groupby_col = 'part number' if 'part number' in df.columns else 'description'
        if groupby_col not in df.columns: groupby_col = 'product'
        
        if groupby_col in df.columns:
            # Calculate Profit per Product
            # Profit = Revenue - COGS (if available)
            # If COGS missing, we warn user or just show Revenue (which is technically not profit)
            
            temp_df = df.copy()
            if 'cogs' not in temp_df.columns:
                temp_df['cogs'] = 0
            
            temp_df['gross_profit'] = temp_df['revenue'] - temp_df['cogs']
            
            prod_profit = temp_df.groupby(groupby_col)['gross_profit'].sum().sort_values(ascending=False).head(10)
            
            chart_data = [{"name": str(p)[:15] + "...", "value": float(v)} for p, v in prod_profit.items()]
            
            return {
                "type": "card",
                "props": {"title": "Top 10 Most Profitable Products", "className": "p-4 bg-white rounded-xl shadow-sm"},
                "children": [
                     {
                        "type": "chart",
                        "props": {
                            "type": "bar",
                            "data": chart_data,
                            "height": 300,
                            "colors": ["#10B981"] # Green
                        }
                    },
                     {
                        "type": "text", 
                        "props": {"content": "Profit calculated as Revenue - COGS.", "className": "mt-2 text-xs text-gray-400"}
                    }
                ]
            }
        else:
             return text_response("I couldn't find a Product or Description column.")

    # Intent 10: "Slow Moving" / "Low Stock"
    if "low stock" in msg or "slow moving" in msg or "least sold" in msg:
        if 'quantity' not in df.columns:
            return text_response("I need a 'Quantity' column to identify slow moving items.")
        
        groupby_col = 'part number' if 'part number' in df.columns else 'description'
        if groupby_col in df.columns:
            # Group by product, sum quantity, sort ASCENDING
            slow_movers = df.groupby(groupby_col)['quantity'].sum().sort_values(ascending=True).head(10)
            
            # Filter out non-positives just in case
            slow_movers = slow_movers[slow_movers > 0]
            
            table_data = [{"Product": str(k), "Qty Sold": str(int(v))} for k, v in slow_movers.items()]
            
            return {
                "type": "card",
                "props": {"title": "Slow Moving Items (Least Sold)", "className": "p-4 bg-white rounded-xl shadow-sm"},
                "children": [
                     {
                        "type": "table",
                        "props": {
                            "data": table_data,
                            "columns": [{"key": "Product", "label": "Product"}, {"key": "Qty Sold", "label": "Total Qty Sold"}]
                        }
                    }
                ]
            }
        else:
             return text_response("I need a Product column to identify items.")

    # Intent 11: "Highest Spending Month"
    if "highest spending" in msg or "max expense" in msg or "peak expense" in msg:
        if 'date' not in df.columns or ('expenses' not in df.columns and 'amount' not in df.columns):
             return text_response("I need Date and Expenses columns.")
        
        try:
             temp_df = df.copy()
             temp_df['date'] = pd.to_datetime(temp_df['date'], errors='coerce')
             temp_df = temp_df.dropna(subset=['date'])
             temp_df['month'] = temp_df['date'].dt.strftime('%B %Y') # e.g. January 2024
             
             # Calculate expenses column
             if 'expenses' not in temp_df.columns:
                  # Use amount where type is expense
                  if 'type' in temp_df.columns:
                      temp_df['expenses'] = temp_df.apply(lambda x: x['amount'] if str(x['type']).lower() == 'expense' else 0, axis=1)
                  else:
                      return text_response("I can't distinguish expenses from income.")

             monthly_exp = temp_df.groupby('month')['expenses'].sum().sort_values(ascending=False)
             
             if monthly_exp.empty:
                 return text_response("No expense data found.")
                 
             top_month = monthly_exp.index[0]
             top_val = monthly_exp.iloc[0]
             
             return {
                "type": "card",
                "props": {"title": "Highest Spending Month", "value": f"{top_month}", "className": "p-4 bg-white rounded-xl shadow-sm"},
                "children": [
                    {
                        "type": "text",
                        "props": {"content": f"Total Expenses: OMR {top_val:,.2f}", "className": "text-xl font-bold text-red-500"}
                    }
                ]
            }
        except Exception as e:
            return text_response(f"Error calculating max expense: {str(e)}")

    # Intent 12: "Customer Profitability"
    if "customer profitability" in msg or "profitable customer" in msg:
        if 'category' not in df.columns:
             return text_response("I need a Partner/Category column.")
        
        # Profit = Revenue - COGS per customer
        temp_df = df.copy()
        if 'cogs' not in temp_df.columns: temp_df['cogs'] = 0
        if 'revenue' not in temp_df.columns: 
             if 'sales' in temp_df.columns: temp_df['revenue'] = temp_df['sales']
             elif 'amount' in temp_df.columns: # fallback
                 temp_df['revenue'] = temp_df.apply(lambda x: x['amount'] if str(x.get('type', '')).lower() == 'income' else 0, axis=1)
             else:
                 temp_df['revenue'] = 0

        temp_df['cust_profit'] = temp_df['revenue'] - temp_df['cogs']
        
        cust_profit = temp_df.groupby('category')['cust_profit'].sum().sort_values(ascending=False).head(10)
        
        chart_data = [{"name": str(c)[:15] + "...", "value": float(v)} for c, v in cust_profit.items()]

        return {
            "type": "card",
            "props": {"title": "Most Profitable Customers", "className": "p-4 bg-white rounded-xl shadow-sm"},
            "children": [
                 {
                    "type": "chart",
                    "props": {
                        "type": "bar",
                        "data": chart_data,
                        "height": 300,
                        "colors": ["#10B981"]
                    }
                }
            ]
        }

    # Intent 13: "Sales Forecast"
    if "forecast" in msg or "predict" in msg or "next month" in msg:
        if 'date' not in df.columns or 'revenue' not in df.columns:
             # Try standard map
             if 'sales' in df.columns: target = 'sales'
             elif 'amount' in df.columns: target = 'amount' # risky
             else: return text_response("I need Date and Revenue/Sales data to forecast.")
             df['revenue'] = df[target] if 'revenue' not in df.columns else df['revenue']

        try:
             temp_df = df.copy()
             temp_df['date'] = pd.to_datetime(temp_df['date'], errors='coerce')
             temp_df = temp_df.dropna(subset=['date'])
             temp_df = temp_df.sort_values('date')
             
             # Group by Month
             monthly_rev = temp_df.groupby(temp_df['date'].dt.to_period('M'))['revenue'].sum()
             
             if len(monthly_rev) < 3:
                 return text_response("I need at least 3 months of data to generate a reliable forecast.")
             
             # Calculate simple growth rate
             # (Last Month - First Month) / First Month ... or Avg Monthly Growth
             # Let's do Avg Monthly Growth Rate
             pct_changes = monthly_rev.pct_change().dropna()
             avg_growth = pct_changes.mean()
             
             last_month_val = monthly_rev.iloc[-1]
             next_month_val = last_month_val * (1 + avg_growth)
             
             trend_text = "growing" if avg_growth > 0 else "declining"
             color = "text-green-600" if avg_growth > 0 else "text-red-600"
             
             return {
                "type": "card",
                "props": {"title": "Sales Forecast (Next Month)", "className": "p-4 bg-white rounded-xl shadow-sm"},
                "children": [
                    {
                        "type": "text",
                        "props": {"content": f"OMR {next_month_val:,.2f}", "className": f"text-3xl font-bold {color} mb-2"}
                    },
                    {
                        "type": "text",
                        "props": {"content": f"Based on an average monthly growth of {avg_growth*100:.1f}%. Sales are {trend_text}.", "className": "text-gray-500"}
                    }
                ]
            }
             
        except Exception as e:
            return text_response(f"Error forecasting: {str(e)}")
    # Intent 14: "Daily Trend"
    if "daily" in msg or "day by day" in msg:
        if 'date' not in df.columns:
            return text_response("I couldn't find a 'Date' column.")
            
        try:
             temp_df = df.copy()
             temp_df['date'] = pd.to_datetime(temp_df['date'], errors='coerce')
             temp_df = temp_df.dropna(subset=['date'])
             temp_df = temp_df.sort_values('date')
             
             # Group by Date string (YYYY-MM-DD)
             temp_df['day_str'] = temp_df['date'].dt.strftime('%Y-%m-%d')
             
             daily_rev = temp_df.groupby('day_str')['revenue'].sum()
             
             chart_data = [{"name": day, "value": float(val)} for day, val in daily_rev.items()]
             
             # If too many data points (e.g > 30), maybe just show last 30?
             if len(chart_data) > 60:
                 chart_data = chart_data[-60:] # Last 2 months roughly
             
             return {
                "type": "card",
                "props": {"title": "Daily Revenue Trend", "className": "p-4 bg-white rounded-xl shadow-sm"},
                "children": [
                     {
                        "type": "line-chart",
                        "props": {
                            "data": chart_data,
                            "height": 300,
                            "colors": ["#EC4899"] # Pink/Magenta
                        }
                    }
                ]
            }
        except Exception as e:
            return text_response(f"Error calculating daily trend: {str(e)}")

    # Default
    return text_response("Try asking: 'Show trend', 'Top customers', 'Best selling products', 'Margins', 'Compare monthly', 'Show daily trend', or 'Expenses for [Category Name]'.")

def text_response(text: str):
    return {
        "type": "text",
        "props": {
            "content": text,
            "className": "p-3 bg-gray-100 rounded-lg text-gray-800 max-w-lg"
        }
    }
