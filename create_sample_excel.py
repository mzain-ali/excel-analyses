import pandas as pd
import random

# Create sample data
data = {
    'Month': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
    'Revenue': [random.randint(50000, 100000) for _ in range(6)],
    'Expenses': [random.randint(30000, 80000) for _ in range(6)]
}

df = pd.DataFrame(data)

# Save to Excel
df.to_excel('sample_sales.xlsx', index=False)
print("Created sample_sales.xlsx")
