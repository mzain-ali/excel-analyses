import pandas as pd
import random
from datetime import datetime, timedelta

# Create dummy data
categories = ['Rent', 'Salaries', 'Utilities', 'Marketing', 'Software', 'Travel']
data = []

# Generate 50 transactions
for i in range(50):
    date = datetime.now() - timedelta(days=random.randint(0, 30))
    category = random.choice(categories)
    amount = random.randint(100, 5000)
    
    data.append({
        'Date': date.strftime('%Y-%m-%d'),
        'Description': f'{category} Payment {i}',
        'Category': category,
        'Amount': amount,
        'Type': 'Expense'
    })

# Add some income
for i in range(10):
    date = datetime.now() - timedelta(days=random.randint(0, 30))
    data.append({
        'Date': date.strftime('%Y-%m-%d'),
        'Description': f'Sale #{i}',
        'Category': 'Sales',
        'Amount': random.randint(5000, 20000),
        'Type': 'Income'
    })

df = pd.DataFrame(data)
df.to_excel('Enhanced_Sample.xlsx', index=False)
print("Enhanced_Sample.xlsx created.")
