import json
import os
import pandas as pd
import numpy as np
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.conf import settings

def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration successful." )
            return redirect('dashboard')
        messages.error(request, "Unsuccessful registration. Invalid information.")
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

@login_required
def dashboard(request):
    # Render the empty structure, the frontend will call /api/sales-data/
    return render(request, 'dashboard.html')

@login_required
def api_sales_data(request):
    """
    Reads the mock sales data CSV, applies filters, performs aggregations,
    and returns JSON for Chart.js.
    """
    csv_path = os.path.join(settings.BASE_DIR, 'sales_analysis', 'raw_sales_data.csv')
    
    if not os.path.exists(csv_path):
        return JsonResponse({'error': 'Data file not found.'}, status=404)
        
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
    # 1. Data Cleaning
    # Drop rows where critical fields are entirely missing
    df = df.dropna(subset=['total_sales', 'region', 'category'])
    # Ensure dates are datetime objects
    df['date'] = pd.to_datetime(df['date'])
    
    # 2. Extract Query Parameters for Filtering
    time_filter = request.GET.get('time', 'all')
    region_filter = request.GET.get('region', 'all')
    category_filter = request.GET.get('category', 'all')
    
    # Apply Filters
    if region_filter != 'all':
        df = df[df['region'] == region_filter]
        
    if category_filter != 'all':
        df = df[df['category'] == category_filter]
        
    if time_filter != 'all':
        now = pd.Timestamp.now()
        if time_filter == '30days':
            df = df[df['date'] >= (now - pd.Timedelta(days=30))]
        elif time_filter == '6months':
            df = df[df['date'] >= (now - pd.Timedelta(days=6*30))]
        elif time_filter == 'ytd':
            df = df[df['date'] >= pd.Timestamp(year=now.year, month=1, day=1)]
            
    # If filtered dataframe is empty, return empty payload
    if df.empty:
         return JsonResponse({
            'kpis': {'total_revenue': '$0', 'total_sales': '0', 'yoy_growth': '0%', 'avg_order_value': '$0'},
            'monthly_revenue': {'labels': [], 'data': []},
            'category_sales': {'labels': [], 'data': []},
            'top_products': {'labels': [], 'data': []},
            'customer_segmentation': []
        })

    # 3. Data Aggregation
    total_revenue = df['total_sales'].sum()
    total_sales_count = len(df)
    avg_order_value = df['total_sales'].mean()
    
    # Format KPIs
    kpis = {
        'total_revenue': f"${total_revenue:,.0f}",
        'total_sales': f"{total_sales_count:,}",
        'yoy_growth': '+12.5%',  # Static mock growth for simplicity since we only generated 1 year of data
        'avg_order_value': f"${avg_order_value:,.2f}",
    }
    
    # A. Monthly Revenue (Line Chart)
    # Resample by month
    monthly_df = df.set_index('date').resample('M')['total_sales'].sum().reset_index()
    monthly_revenue = {
        'labels': monthly_df['date'].dt.strftime('%b %Y').tolist(),
        'data': monthly_df['total_sales'].round(2).tolist()
    }
    
    # B. Category Sales (Doughnut Chart)
    cat_df = df.groupby('category')['total_sales'].sum().reset_index()
    category_sales = {
        'labels': cat_df['category'].tolist(),
        'data': cat_df['total_sales'].round(2).tolist()
    }
    
    # C. Top Products (Bar Chart)
    prod_df = df.groupby('product')['quantity'].sum().nlargest(5).reset_index()
    top_products = {
        'labels': prod_df['product'].tolist(),
        'data': prod_df['quantity'].tolist()
    }
    
    # D. Customer Segmentation (Scatter Plot)
    # x = frequency (order count), y = total spend
    cust_df = df.groupby('customer_id').agg(
        total_spend=('total_sales', 'sum'),
        frequency=('order_id', 'count')
    ).reset_index()
    
    # Sample a max of 100 points for performance
    if len(cust_df) > 100:
        cust_df = cust_df.sample(100)
        
    segmentation_data = []
    for _, row in cust_df.iterrows():
        segmentation_data.append({
            'x': row['frequency'],
            'y': round(row['total_spend'], 2),
            'r': 5 # fixed radius for scatter
        })
        
    # E. Business Insights Generation
    top_reg = df.groupby('region')['total_sales'].sum().idxmax()
    top_reg_val = df.groupby('region')['total_sales'].sum().max()
    top_cat = df.groupby('category')['total_sales'].sum().idxmax()
    
    insights = [
        f"Region Breakdown: {top_reg} generated the most revenue this period with ${top_reg_val:,.0f}.",
        f"Category Breakdown: {top_cat} is your most lucrative category overall.",
        f"Customer LTV: {len(cust_df)} active customers recorded in this segment."
    ]

    return JsonResponse({
        'kpis': kpis,
        'monthly_revenue': monthly_revenue,
        'category_sales': category_sales,
        'top_products': top_products,
        'customer_segmentation': segmentation_data,
        'insights': insights
    })
