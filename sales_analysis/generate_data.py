import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os

# Set seed for reproducibility
np.random.seed(42)
random.seed(42)

def generate_sales_data(num_records=5000):
    print(f"Generating {num_records} mock sales records...")
    
    # Categories and Products
    products = {
        'Electronics': [('Wireless Earbuds', 149.99), ('Smart Watch', 299.99), ('Laptop', 1299.99), ('Tablet', 499.99)],
        'Clothing': [('T-Shirt', 24.99), ('Jeans', 79.99), ('Jacket', 129.99), ('Sneakers', 119.99)],
        'Home & Garden': [('Coffee Maker', 89.99), ('Blender', 49.99), ('Plant Pot', 19.99), ('Rasa Robot Vacuum', 249.99)],
        'Sports': [('Yoga Mat', 29.99), ('Dumbbells', 59.99), ('Resistance Bands', 14.99), ('Treadmill', 899.99)],
        'Toys': [('Action Figure', 19.99), ('Board Game', 39.99), ('Puzzle', 14.99), ('RC Car', 49.99)]
    }
    
    regions = ['North America', 'Europe', 'Asia', 'South America', 'Oceania']
    
    data = []
    
    # Generate dates over the last 365 days
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    
    for i in range(num_records):
        # Assign random constraints to build a realistic dataset
        order_date = start_date + timedelta(days=random.randint(0, 365), hours=random.randint(0, 23), minutes=random.randint(0, 59))
        
        category = random.choices(list(products.keys()), weights=[35, 25, 20, 10, 10])[0] # Electronics sell more often
        product_item = random.choice(products[category])
        product_name, base_price = product_item
        
        # Apply some random discount/markup (variance)
        price = round(base_price * random.uniform(0.9, 1.1), 2)
        quantity = random.choices([1, 2, 3, 4, 5], weights=[60, 25, 10, 3, 2])[0]
        total_amount = round(price * quantity, 2)
        
        # Customer logic (simulate repeat customers by having fewer customer IDs than records)
        customer_id = f"CUST-{random.randint(1000, 1500)}"
        
        # Determine region, weighting North America and Europe heavier
        region = random.choices(regions, weights=[45, 30, 15, 5, 5])[0]
        
        data.append({
            'order_id': f"ORD-{10000 + i}",
            'date': order_date.strftime('%Y-%m-%d %H:%M:%S'),
            'customer_id': customer_id,
            'region': region,
            'category': category,
            'product': product_name,
            'quantity': quantity,
            'unit_price': price,
            'total_sales': total_amount
        })
    
    df = pd.DataFrame(data)
    
    # Simulate cleaning by inserting some NaN values to be handled
    df.loc[df.sample(frac=0.01).index, 'total_sales'] = np.nan
    df.loc[df.sample(frac=0.02).index, 'region'] = np.nan
    
    # Save the uncleaned version
    output_path = os.path.join(os.path.dirname(__file__), 'raw_sales_data.csv')
    df.to_csv(output_path, index=False)
    print(f"Generated and saved raw data to {output_path}")

if __name__ == "__main__":
    generate_sales_data()
