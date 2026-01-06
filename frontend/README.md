
# 📊 AI Financial Analyst Dashboard

Welcome to your Financial Dashboard! This application allows you to verify your monthly Excel reports and chat with an AI Analyst to uncover hidden insights.

## 🚀 Getting Started

1.  **Upload**: Drag and drop your Excel file (Sales, Expenses, or Combined) into the upload zone.
2.  **Dashboard**: Instantly view your KPI cards, Revenue vs Cost charts, and more.
3.  **Chat**: Click "Ask AI" to query your data using natural language.

---

## 🤖 Available AI Queries

You can ask the AI Analyst any of the following questions:

### 💰 Profitability & Sales
*   **"Show Margins"**: View top high-margin items.
*   **"Most Profitable Products"**: See which products generate the most profit (Revenue - COGS).
*   **"Customer Profitability"**: Identify which customers bring the most net profit.
*   **"Best selling products"**: List top products by quantity sold.

### 📈 Trends & Forecasts
*   **"Show Trend"** / **"Growth"**: Visualize monthly revenue growth.
*   **"Show Daily Trend"**: View revenue trend day by day.
*   **"Sales Forecast"** / **"Predict next month"**: Get a revenue prediction based on your historical growth rate.
*   **"Compare monthly"**: Compare this month's performance vs. last month.
*   **"Compare range"**: detailed table overview of all months.

### 📉 Expenses & Stock
*   **"Highest Spending Month"**: Find out when expenses were highest.
*   **"Expenses for [Category]"**: Drill down (e.g., "Expenses for Office Supplies").
*   **"Slow Moving"** / **"Low Stock"**: List items that are selling the least.

### 🤝 Partners
*   **"Top Customers"**: Who are your biggest revenue sources?

---

## 🛠️ Technical Stack
*   **Frontend**: Next.js, React, Tailwind CSS, Recharts
*   **Backend**: Python, FastAPI, Pandas
*   **AI**: Heuristic-based NLP (Simple Analyst Engine)

## 💻 Developer Commands

### Start the Server
*   **Backend**: `py -m uvicorn main:app --reload --port 8000` (Run in `backend/` folder)
*   **Frontend**: `npm run dev` (Run in `frontend/` folder)

### Restarting
*   **Kill Server**: `taskkill /F /IM python.exe` (Windows) or `Ctrl+C`
*   **Restart**: Kill the server first, then run the start command again.
