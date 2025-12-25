"""
Sales Performance Analytics Web App
Flask backend with SQLite database and Pandas analytics
"""

import os
import sqlite3
import random
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'data', 'uploads')
REPORTS_FOLDER = os.path.join(os.path.dirname(__file__), 'reports')
DATABASE = os.path.join(os.path.dirname(__file__), 'data', 'sales.db')
ALLOWED_EXTENSIONS = {'csv'}

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORTS_FOLDER, exist_ok=True)


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_db_connection():
    """Create database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with sales table"""
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT,
            order_date DATE,
            customer_id TEXT,
            product_id TEXT,
            quantity INTEGER,
            unit_price REAL,
            region TEXT,
            revenue REAL
        )
    ''')
    conn.commit()
    conn.close()


def load_csv_to_db(filepath):
    """Load CSV data into SQLite database"""
    # Read CSV file
    df = pd.read_csv(filepath)
    
    # Validate required columns
    required_columns = ['order_id', 'order_date', 'customer_id', 'product_id', 
                       'quantity', 'unit_price', 'region']
    
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")
    
    # Calculate revenue
    df['revenue'] = df['quantity'] * df['unit_price']
    
    # Convert date format
    df['order_date'] = pd.to_datetime(df['order_date']).dt.strftime('%Y-%m-%d')
    
    # Clear existing data and insert new
    conn = get_db_connection()
    conn.execute('DELETE FROM sales')
    
    df.to_sql('sales', conn, if_exists='append', index=False)
    conn.commit()
    conn.close()
    
    return len(df)


def get_total_revenue():
    """Calculate total revenue using SQL"""
    conn = get_db_connection()
    result = conn.execute('''
        SELECT COALESCE(SUM(revenue), 0) as total_revenue,
               COUNT(DISTINCT order_id) as total_orders,
               COUNT(DISTINCT customer_id) as total_customers,
               COALESCE(AVG(revenue), 0) as avg_order_value
        FROM sales
    ''').fetchone()
    conn.close()
    
    return {
        'total_revenue': round(result['total_revenue'], 2),
        'total_orders': result['total_orders'],
        'total_customers': result['total_customers'],
        'avg_order_value': round(result['avg_order_value'], 2)
    }


def get_monthly_revenue():
    """Get monthly revenue trend using SQL GROUP BY"""
    conn = get_db_connection()
    results = conn.execute('''
        SELECT strftime('%Y-%m', order_date) as month,
               SUM(revenue) as monthly_revenue,
               COUNT(order_id) as order_count
        FROM sales
        GROUP BY strftime('%Y-%m', order_date)
        ORDER BY month
    ''').fetchall()
    conn.close()
    
    return [
        {
            'month': row['month'],
            'revenue': round(row['monthly_revenue'], 2),
            'orders': row['order_count']
        }
        for row in results
    ]


def get_top_products():
    """Get top 5 products by revenue using SQL aggregation"""
    conn = get_db_connection()
    results = conn.execute('''
        SELECT product_id,
               SUM(revenue) as total_revenue,
               SUM(quantity) as total_quantity,
               COUNT(order_id) as order_count
        FROM sales
        GROUP BY product_id
        ORDER BY total_revenue DESC
        LIMIT 5
    ''').fetchall()
    conn.close()
    
    return [
        {
            'product_id': row['product_id'],
            'revenue': round(row['total_revenue'], 2),
            'quantity': row['total_quantity'],
            'orders': row['order_count']
        }
        for row in results
    ]


def get_region_performance():
    """Get region-wise performance using SQL GROUP BY"""
    conn = get_db_connection()
    results = conn.execute('''
        SELECT region,
               SUM(revenue) as total_revenue,
               COUNT(order_id) as order_count,
               COUNT(DISTINCT customer_id) as customer_count,
               AVG(revenue) as avg_order_value
        FROM sales
        GROUP BY region
        ORDER BY total_revenue DESC
    ''').fetchall()
    conn.close()
    
    return [
        {
            'region': row['region'],
            'revenue': round(row['total_revenue'], 2),
            'orders': row['order_count'],
            'customers': row['customer_count'],
            'avg_order_value': round(row['avg_order_value'], 2)
        }
        for row in results
    ]


def generate_report():
    """Generate comprehensive analytics report as CSV"""
    conn = get_db_connection()
    
    # Create summary dataframe
    summary_data = []
    
    # KPIs
    kpis = get_total_revenue()
    summary_data.append({'Metric': 'Total Revenue', 'Value': f"${kpis['total_revenue']:,.2f}"})
    summary_data.append({'Metric': 'Total Orders', 'Value': kpis['total_orders']})
    summary_data.append({'Metric': 'Total Customers', 'Value': kpis['total_customers']})
    summary_data.append({'Metric': 'Average Order Value', 'Value': f"${kpis['avg_order_value']:,.2f}"})
    summary_data.append({'Metric': '', 'Value': ''})
    summary_data.append({'Metric': '--- Top 5 Products ---', 'Value': ''})
    
    for product in get_top_products():
        summary_data.append({
            'Metric': f"Product {product['product_id']}", 
            'Value': f"${product['revenue']:,.2f}"
        })
    
    summary_data.append({'Metric': '', 'Value': ''})
    summary_data.append({'Metric': '--- Region Performance ---', 'Value': ''})
    
    for region in get_region_performance():
        summary_data.append({
            'Metric': f"Region {region['region']}", 
            'Value': f"${region['revenue']:,.2f}"
        })
    
    # Create DataFrame and save
    df = pd.DataFrame(summary_data)
    report_path = os.path.join(REPORTS_FOLDER, 'sales_report.csv')
    df.to_csv(report_path, index=False)
    
    conn.close()
    return report_path


# Routes
@app.route('/')
def index():
    """Render main page"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle CSV file upload"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Only CSV files are allowed'}), 400
    
    try:
        # Save file
        filepath = os.path.join(UPLOAD_FOLDER, 'sales_data.csv')
        file.save(filepath)
        
        # Load into database
        record_count = load_csv_to_db(filepath)
        
        return jsonify({
            'success': True,
            'message': f'Successfully loaded {record_count} records',
            'records': record_count
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Error processing file: {str(e)}'}), 500


@app.route('/analyze', methods=['GET'])
def analyze():
    """Perform analytics and return results"""
    try:
        # Get all analytics
        kpis = get_total_revenue()
        monthly = get_monthly_revenue()
        products = get_top_products()
        regions = get_region_performance()
        
        return jsonify({
            'success': True,
            'kpis': kpis,
            'monthly_revenue': monthly,
            'top_products': products,
            'region_performance': regions
        })
    
    except Exception as e:
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500


@app.route('/download-report', methods=['GET'])
def download_report():
    """Generate and download analytics report"""
    try:
        report_path = generate_report()
        return send_file(
            report_path,
            mimetype='text/csv',
            as_attachment=True,
            download_name='sales_analytics_report.csv'
        )
    except Exception as e:
        return jsonify({'error': f'Report generation failed: {str(e)}'}), 500


@app.route('/generate-sample', methods=['POST'])
def generate_sample_data():
    """Generate random sample data (50,000 - 150,000 records)"""
    try:
        # Random record count between 50,000 and 150,000
        num_records = random.randint(50000, 150000)
        
        # Configuration - dynamic customer count based on records (roughly 1 customer per 25 orders)
        num_customers = max(1000, num_records // 25)
        regions = ['North', 'South', 'East', 'West', 'Central']
        products = [f'P{str(i).zfill(3)}' for i in range(1, 101)]  # 100 products
        customers = [f'C{str(i).zfill(5)}' for i in range(1, num_customers + 1)]  # Dynamic customers
        start_date = datetime(2023, 1, 1)
        end_date = datetime(2025, 12, 25)
        date_range = (end_date - start_date).days
        
        # Generate data
        data = []
        for i in range(1, num_records + 1):
            order_date = start_date + timedelta(days=random.randint(0, date_range))
            quantity = random.randint(1, 20)
            unit_price = round(random.uniform(9.99, 299.99), 2)
            data.append({
                'order_id': i,
                'order_date': order_date.strftime('%Y-%m-%d'),
                'customer_id': random.choice(customers),
                'product_id': random.choice(products),
                'quantity': quantity,
                'unit_price': unit_price,
                'region': random.choice(regions),
                'revenue': round(quantity * unit_price, 2)
            })
        
        # Create DataFrame and load into database
        df = pd.DataFrame(data)
        
        conn = get_db_connection()
        conn.execute('DELETE FROM sales')
        df.to_sql('sales', conn, if_exists='append', index=False)
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Generated {num_records:,} sample records',
            'records': num_records
        })
    
    except Exception as e:
        return jsonify({'error': f'Sample generation failed: {str(e)}'}), 500


# Initialize database on startup
init_db()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
