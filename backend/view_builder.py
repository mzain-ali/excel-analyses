def build_dashboard_view(data: dict) -> dict:
    """
    Constructs the SDUI JSON response based on the processed data.
    """
    if not data.get("data_exists"):
        error_msg = data.get("error")
        return {
            "type": "layout-grid",
            "props": {"className": "min-h-screen flex items-center justify-center bg-gray-50"},
            "children": [
                 {
                    "type": "upload-zone",
                    "props": {
                        "title": "Upload Monthly Report", 
                        "description": "Drag & drop your Excel file here to generate insights.",
                        "error": error_msg  # Pass error to frontend
                    }
                }
            ]
        }

    revenue = data.get("revenue", 0)
    cogs = data.get("cogs", 0)
    expenses = data.get("expenses", 0) # This is OpEx
    profit = data.get("net_profit", 0)
    
    # Logic for UI variations
    profit_color = "text-green-600" if profit >= 0 else "text-red-600"
    
    # KPI Cards
    kpi_cards = [
        {
            "type": "card",
            "props": {"title": "Total Revenue", "value": f"OMR {revenue:,.2f}", "icon": "trending-up", "className": "bg-white"}
        }
    ]
    
    if cogs > 0:
        kpi_cards.append({
            "type": "card",
            "props": {"title": "Cost of Goods (COGS)", "value": f"OMR {cogs:,.2f}", "icon": "trending-down", "className": "bg-white"}
        })
        
    kpi_cards.append({
        "type": "card",
        "props": {"title": "Operating Expenses", "value": f"OMR {expenses:,.2f}", "icon": "trending-down", "className": "bg-white"}
    })
    
    kpi_cards.append({
        "type": "card",
        "props": {"title": "Net Profit", "value": f"OMR {profit:,.2f}", "valueClassName": profit_color, "icon": "dollar-sign", "className": "bg-white"}
    })
    
    # Grid columns based on card count
    grid_cols = "grid-cols-1 md:grid-cols-4" if len(kpi_cards) == 4 else "grid-cols-1 md:grid-cols-3"

    return {
        "type": "layout-grid",
        "props": {"className": "p-8 max-w-7xl mx-auto space-y-8"},
        "children": [
            # Header
            {
                "type": "text",
                "props": {"content": "Financial Dashboard", "variant": "h1", "className": "text-3xl font-bold text-gray-900"}
            },
            
            # KPI Cards Row
            {
                "type": "layout-grid",
                "props": {"className": f"grid {grid_cols} gap-6"},
                "children": kpi_cards
            },
            
            # Chart Section
            {
                "type": "layout-grid",
                "props": {"className": "grid grid-cols-1 lg:grid-cols-2 gap-8"},
                "children": [
                    # Main Bar Chart
                    {
                        "type": "card",
                        "props": {"title": "Revenue vs Costs", "className": "p-6 bg-white rounded-xl shadow-sm"},
                        "children": [
                            {
                                "type": "chart",
                                "props": {
                                    "type": "bar",
                                    "data": [
                                        {"name": "Revenue", "value": revenue},
                                        {"name": "Costs (COGS + OpEx)", "value": cogs + expenses}
                                    ],
                                    "height": 300,
                                    "colors": ["#4F46E5", "#EF4444"]
                                }
                            }
                        ]
                    },
                    # Expense Breakdown (Pie Chart) - Only if we have category data
                    *(
                        [{
                            "type": "card",
                            "props": {"title": "Operating Expense Breakdown", "className": "p-6 bg-white rounded-xl shadow-sm"},
                            "children": [
                                {
                                    "type": "pie-chart",
                                    "props": {
                                        "data": [{"name": k, "value": v} for k, v in data.get("expenses_by_category", {}).items()],
                                        "height": 300,
                                        "colors": ["#F87171", "#FB923C", "#FBBF24", "#34D399", "#60A5FA"]
                                    }
                                }
                            ]
                        }] if data.get("expenses_by_category") else []
                    ),
                    
                    # Top Customers (Bar Chart) - NEW
                    *(
                        [{
                            "type": "card",
                            "props": {"title": "Top 5 Customers by Revenue", "className": "p-6 bg-white rounded-xl shadow-sm"},
                            "children": [
                                {
                                    "type": "chart",
                                    "props": {
                                        "type": "bar",
                                        "data": [
                                            {
                                                "name": str(item["name"])[:15] + "...", 
                                                "value": item["value"],
                                                "invoice_count": item.get("invoice_count", 0)
                                            } 
                                            for item in data.get("top_customers", [])
                                        ],
                                        "height": 300,
                                        "colors": ["#8B5CF6"] # Purple
                                    }
                                }
                            ]
                        }] if data.get("top_customers") else []
                    )
                ]
            },
            
            # Transactions Table - Only if we have transactions
             *(
                [{
                    "type": "card",
                    "props": {"title": "Recent Transactions", "className": "p-6 bg-white rounded-xl shadow-sm col-span-full"},
                    "children": [
                        {
                            "type": "table",
                            "props": {
                                "data": data.get("transactions", []),
                                "columns": [
                                    {"key": k, "label": k.title()} 
                                    for k in (data.get("transactions")[0].keys() if data.get("transactions") else [])
                                ]
                            }
                        }
                    ]
                }] if data.get("transactions") else []
            )
        ]
    }
