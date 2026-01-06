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
         
         top_customers = df.groupby(groupby_col)['revenue'].sum().sort_values(ascending=False).head(10)
         
         chart_data = [{"name": str(c)[:15] + "...", "value": float(v)} for c, v in top_customers.items()]
         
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
    if "product" in msg or "selling" in msg or "item" in msg:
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
        rev = df['revenue'].sum() if 'revenue' in df.columns else 0
        exp = df['expenses'].sum() if 'expenses' in df.columns else 0
        profit = rev - exp
        return {
            "type": "layout-grid",
             "props": {"className": "grid grid-cols-3 gap-4"},
             "children": [
                 {"type": "card", "props": {"title": "Revenue", "value": f"OMR {rev:,.2f}"}},
                 {"type": "card", "props": {"title": "Expenses", "value": f"OMR {exp:,.2f}"}},
                 {"type": "card", "props": {"title": "Net Profit", "value": f"OMR {profit:,.2f}", "valueClassName": "text-green-600"}}
             ]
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

    # Default
    return text_response("Try asking: 'Show trend', 'Top customers', 'Best selling products', 'Margins', or 'Compare monthly'.")

def text_response(text: str):
    return {
        "type": "text",
        "props": {
            "content": text,
            "className": "p-3 bg-gray-100 rounded-lg text-gray-800 max-w-lg"
        }
    }
