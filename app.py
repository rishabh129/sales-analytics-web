"""
Sales Performance Analytics Web App
Flask backend with SQLite database and Pandas analytics
Includes Data Validation Layer for production-ready analytics
"""

import os
import sqlite3
import random
import json
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import numpy as np

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'data', 'uploads')
REPORTS_FOLDER = os.path.join(os.path.dirname(__file__), 'reports')
DATABASE = os.path.join(os.path.dirname(__file__), 'data', 'sales.db')
VALIDATION_FILE = os.path.join(os.path.dirname(__file__), 'data', 'validation_result.json')
ALLOWED_EXTENSIONS = {'csv'}

# Required schema definition
REQUIRED_SCHEMA = {
    'order_id': {'type': 'string', 'required': True},
    'order_date': {'type': 'date', 'required': True},
    'customer_id': {'type': 'string', 'required': True},
    'product_id': {'type': 'string', 'required': True},
    'quantity': {'type': 'numeric', 'required': True, 'min': 0},
    'unit_price': {'type': 'numeric', 'required': True, 'min': 0},
    'region': {'type': 'string', 'required': False}
}

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORTS_FOLDER, exist_ok=True)


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ============================================
# DATA VALIDATION LAYER
# ============================================

def validate_schema(df):
    """Validate CSV schema - check required columns exist"""
    issues = []
    required_cols = [col for col, spec in REQUIRED_SCHEMA.items() if spec.get('required', False)]
    
    for col in required_cols:
        if col not in df.columns:
            issues.append({
                'check_type': 'Missing Column',
                'column': col,
                'issue': f'Required column "{col}" not found',
                'count': 1,
                'severity': 'error'
            })
    
    return issues


def validate_data_types(df):
    """Validate data types for each column"""
    issues = []
    
    for col, spec in REQUIRED_SCHEMA.items():
        if col not in df.columns:
            continue
            
        col_type = spec['type']
        
        if col_type == 'date':
            # Check for invalid dates
            try:
                parsed = pd.to_datetime(df[col], errors='coerce')
                invalid_count = parsed.isna().sum() - df[col].isna().sum()
                if invalid_count > 0:
                    issues.append({
                        'check_type': 'Invalid Date Format',
                        'column': col,
                        'issue': 'Cannot parse date values',
                        'count': int(invalid_count),
                        'severity': 'error'
                    })
            except Exception:
                issues.append({
                    'check_type': 'Invalid Date Format',
                    'column': col,
                    'issue': 'Date parsing failed',
                    'count': len(df),
                    'severity': 'error'
                })
                
        elif col_type == 'numeric':
            # Check for non-numeric values
            numeric_col = pd.to_numeric(df[col], errors='coerce')
            invalid_count = numeric_col.isna().sum() - df[col].isna().sum()
            if invalid_count > 0:
                issues.append({
                    'check_type': 'Non-Numeric Values',
                    'column': col,
                    'issue': 'Contains non-numeric values',
                    'count': int(invalid_count),
                    'severity': 'error'
                })
    
    return issues


def validate_data_quality(df):
    """Check data quality rules"""
    issues = []
    
    # Check for missing values in each column
    for col in df.columns:
        if col in REQUIRED_SCHEMA:
            null_count = df[col].isna().sum()
            if null_count > 0:
                severity = 'error' if REQUIRED_SCHEMA[col].get('required', False) else 'warning'
                issues.append({
                    'check_type': 'Missing Values',
                    'column': col,
                    'issue': 'Null/empty values found',
                    'count': int(null_count),
                    'severity': severity
                })
    
    # Check for negative values in numeric columns
    for col, spec in REQUIRED_SCHEMA.items():
        if col not in df.columns:
            continue
        if spec['type'] == 'numeric' and spec.get('min', None) is not None:
            numeric_col = pd.to_numeric(df[col], errors='coerce')
            negative_count = (numeric_col < spec['min']).sum()
            if negative_count > 0:
                issues.append({
                    'check_type': 'Invalid Values',
                    'column': col,
                    'issue': f'Values below minimum ({spec["min"]})',
                    'count': int(negative_count),
                    'severity': 'error'
                })
    
    # Check for duplicate order IDs
    if 'order_id' in df.columns:
        duplicate_count = df['order_id'].duplicated().sum()
        if duplicate_count > 0:
            issues.append({
                'check_type': 'Duplicate Records',
                'column': 'order_id',
                'issue': 'Duplicate order IDs found',
                'count': int(duplicate_count),
                'severity': 'warning'
            })
    
    # Check for outliers in numeric columns (values > 3 std deviations)
    for col in ['quantity', 'unit_price']:
        if col in df.columns:
            numeric_col = pd.to_numeric(df[col], errors='coerce').dropna()
            if len(numeric_col) > 0:
                mean = numeric_col.mean()
                std = numeric_col.std()
                if std > 0:
                    outliers = ((numeric_col < mean - 3*std) | (numeric_col > mean + 3*std)).sum()
                    if outliers > 0:
                        issues.append({
                            'check_type': 'Outliers Detected',
                            'column': col,
                            'issue': 'Values outside 3 standard deviations',
                            'count': int(outliers),
                            'severity': 'warning'
                        })
    
    return issues


def run_full_validation(df):
    """Run all validation checks and return comprehensive result"""
    all_issues = []
    
    # Schema validation
    schema_issues = validate_schema(df)
    all_issues.extend(schema_issues)
    
    # Only run further checks if schema is valid
    if not any(issue['severity'] == 'error' for issue in schema_issues):
        # Data type validation
        type_issues = validate_data_types(df)
        all_issues.extend(type_issues)
        
        # Data quality validation
        quality_issues = validate_data_quality(df)
        all_issues.extend(quality_issues)
    
    # Classify overall status
    error_count = sum(1 for issue in all_issues if issue['severity'] == 'error')
    warning_count = sum(1 for issue in all_issues if issue['severity'] == 'warning')
    
    if error_count > 0:
        status = 'error'
        status_message = f'{error_count} blocking error(s) found - Analytics blocked'
    elif warning_count > 0:
        status = 'warning'
        status_message = f'{warning_count} warning(s) found - Analytics can proceed'
    else:
        status = 'passed'
        status_message = 'All quality checks passed'
    
    return {
        'status': status,
        'status_message': status_message,
        'error_count': error_count,
        'warning_count': warning_count,
        'total_records': len(df),
        'issues': all_issues,
        'can_analyze': error_count == 0
    }


def apply_auto_corrections(df):
    """Apply safe auto-corrections to the data"""
    corrections = []
    df_corrected = df.copy()
    
    # 1. Drop duplicate order IDs (keep first)
    if 'order_id' in df_corrected.columns:
        duplicates = df_corrected['order_id'].duplicated().sum()
        if duplicates > 0:
            df_corrected = df_corrected.drop_duplicates(subset='order_id', keep='first')
            corrections.append({
                'action': 'Removed duplicate order IDs',
                'count': int(duplicates)
            })
    
    # 2. Fill missing region with "Unknown"
    if 'region' in df_corrected.columns:
        missing_region = df_corrected['region'].isna().sum()
        empty_region = (df_corrected['region'].astype(str).str.strip() == '').sum()
        total_missing = missing_region + empty_region
        if total_missing > 0:
            df_corrected['region'] = df_corrected['region'].replace('', 'Unknown')
            df_corrected['region'] = df_corrected['region'].fillna('Unknown')
            corrections.append({
                'action': 'Filled missing region values with "Unknown"',
                'count': int(total_missing)
            })
    
    # 3. Fix negative quantity values (convert to absolute)
    if 'quantity' in df_corrected.columns:
        negative_qty = (pd.to_numeric(df_corrected['quantity'], errors='coerce') < 0).sum()
        if negative_qty > 0:
            df_corrected['quantity'] = pd.to_numeric(df_corrected['quantity'], errors='coerce').abs()
            corrections.append({
                'action': 'Converted negative quantities to positive',
                'count': int(negative_qty)
            })
    
    # 4. Fix negative unit_price values (convert to absolute)
    if 'unit_price' in df_corrected.columns:
        negative_price = (pd.to_numeric(df_corrected['unit_price'], errors='coerce') < 0).sum()
        if negative_price > 0:
            df_corrected['unit_price'] = pd.to_numeric(df_corrected['unit_price'], errors='coerce').abs()
            corrections.append({
                'action': 'Converted negative prices to positive',
                'count': int(negative_price)
            })
    
    # 5. Recalculate revenue after quantity/price fixes
    if 'quantity' in df_corrected.columns and 'unit_price' in df_corrected.columns:
        df_corrected['revenue'] = df_corrected['quantity'] * df_corrected['unit_price']
        df_corrected['revenue'] = df_corrected['revenue'].round(2)
    
    # 6. Trim whitespace from string columns
    string_cols = ['order_id', 'customer_id', 'product_id', 'region']
    for col in string_cols:
        if col in df_corrected.columns and df_corrected[col].dtype == 'object':
            df_corrected[col] = df_corrected[col].astype(str).str.strip()
    
    # 7. Standardize date format and fill missing dates
    if 'order_date' in df_corrected.columns:
        try:
            # First, handle missing/empty dates
            missing_dates = df_corrected['order_date'].isna().sum()
            empty_dates = (df_corrected['order_date'].astype(str).str.strip() == '').sum()
            invalid_dates = 0
            
            # Convert to datetime, marking invalid as NaT
            df_corrected['order_date'] = pd.to_datetime(df_corrected['order_date'], errors='coerce')
            invalid_dates = df_corrected['order_date'].isna().sum() - missing_dates
            
            # Fill all NaT (missing/invalid) with today's date
            total_fixed = df_corrected['order_date'].isna().sum()
            if total_fixed > 0:
                df_corrected['order_date'] = df_corrected['order_date'].fillna(pd.Timestamp.now())
                corrections.append({
                    'action': 'Filled missing/invalid dates with current date',
                    'count': int(total_fixed)
                })
            
            df_corrected['order_date'] = df_corrected['order_date'].dt.strftime('%Y-%m-%d')
            corrections.append({
                'action': 'Standardized date format to YYYY-MM-DD',
                'count': len(df_corrected)
            })
        except Exception:
            pass
    
    return df_corrected, corrections


def save_validation_result(result):
    """Save validation result to file"""
    with open(VALIDATION_FILE, 'w') as f:
        json.dump(result, f)


def load_validation_result():
    """Load saved validation result"""
    try:
        with open(VALIDATION_FILE, 'r') as f:
            return json.load(f)
    except:
        return None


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


def load_csv_to_db(filepath, apply_fixes=False):
    """Load CSV data into SQLite database"""
    # Read CSV file with encoding fallback
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    df = None
    
    for encoding in encodings:
        try:
            df = pd.read_csv(filepath, encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
    
    if df is None:
        raise ValueError("Could not read CSV file. Please check the file encoding.")
    
    # Apply auto-corrections if requested
    if apply_fixes:
        df, _ = apply_auto_corrections(df)
    
    # Validate required columns
    required_columns = ['order_id', 'order_date', 'customer_id', 'product_id', 
                       'quantity', 'unit_price', 'region']
    
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")
    
    # Calculate revenue
    df['revenue'] = pd.to_numeric(df['quantity'], errors='coerce') * pd.to_numeric(df['unit_price'], errors='coerce')
    
    # Convert date format
    df['order_date'] = pd.to_datetime(df['order_date'], errors='coerce').dt.strftime('%Y-%m-%d')
    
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
    """Handle CSV file upload - validates and saves file"""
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
        
        # Read and validate
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        df = None
        for encoding in encodings:
            try:
                df = pd.read_csv(filepath, encoding=encoding)
                break
            except UnicodeDecodeError:
                continue
        
        if df is None:
            return jsonify({'error': 'Could not read CSV file. Check encoding.'}), 400
        
        # Run validation
        validation_result = run_full_validation(df)
        save_validation_result(validation_result)
        
        return jsonify({
            'success': True,
            'message': f'File uploaded: {len(df)} records found',
            'records': len(df),
            'validation': validation_result
        })
    
    except Exception as e:
        return jsonify({'error': f'Error processing file: {str(e)}'}), 500


@app.route('/validate', methods=['GET'])
def validate_data():
    """Return current validation status"""
    result = load_validation_result()
    if result:
        return jsonify(result)
    return jsonify({'error': 'No data uploaded yet'}), 400


@app.route('/auto-fix', methods=['POST'])
def auto_fix_data():
    """Apply safe auto-corrections and re-validate"""
    try:
        filepath = os.path.join(UPLOAD_FOLDER, 'sales_data.csv')
        if not os.path.exists(filepath):
            return jsonify({'error': 'No file uploaded'}), 400
        
        # Read file
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        df = None
        for encoding in encodings:
            try:
                df = pd.read_csv(filepath, encoding=encoding)
                break
            except UnicodeDecodeError:
                continue
        
        if df is None:
            return jsonify({'error': 'Could not read CSV file'}), 400
        
        # Apply corrections
        df_corrected, corrections = apply_auto_corrections(df)
        
        # Save corrected file
        df_corrected.to_csv(filepath, index=False)
        
        # Re-validate
        validation_result = run_full_validation(df_corrected)
        validation_result['corrections_applied'] = corrections
        save_validation_result(validation_result)
        
        # If can_analyze, also load into database for immediate analysis
        if validation_result.get('can_analyze', False):
            load_csv_to_db(filepath, apply_fixes=True)
        
        return jsonify({
            'success': True,
            'message': f'Applied {len(corrections)} auto-corrections',
            'corrections': corrections,
            'validation': validation_result
        })
    
    except Exception as e:
        return jsonify({'error': f'Auto-fix failed: {str(e)}'}), 500


@app.route('/proceed-analysis', methods=['POST'])
def proceed_with_analysis():
    """Load data into DB and enable analysis (only if validation allows)"""
    try:
        validation = load_validation_result()
        if not validation or not validation.get('can_analyze', False):
            return jsonify({'error': 'Cannot proceed - fix blocking errors first'}), 400
        
        filepath = os.path.join(UPLOAD_FOLDER, 'sales_data.csv')
        record_count = load_csv_to_db(filepath, apply_fixes=True)
        
        return jsonify({
            'success': True,
            'message': f'Loaded {record_count} records for analysis',
            'records': record_count
        })
    
    except Exception as e:
        return jsonify({'error': f'Failed to load data: {str(e)}'}), 500


@app.route('/analyze', methods=['GET'])
def analyze():
    """Perform analytics and return results"""
    try:
        # Check if analysis is allowed
        validation = load_validation_result()
        if validation and not validation.get('can_analyze', True):
            return jsonify({'error': 'Cannot analyze - fix blocking errors first'}), 400
        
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


@app.route('/download-quality-report', methods=['GET'])
def download_quality_report():
    """Download data quality report as CSV"""
    try:
        validation = load_validation_result()
        if not validation:
            return jsonify({'error': 'No validation data available'}), 400
        
        # Create quality report DataFrame
        report_data = []
        report_data.append({'Section': '=== DATA QUALITY REPORT ===', 'Details': ''})
        report_data.append({'Section': 'Status', 'Details': validation['status'].upper()})
        report_data.append({'Section': 'Message', 'Details': validation['status_message']})
        report_data.append({'Section': 'Total Records', 'Details': validation['total_records']})
        report_data.append({'Section': 'Errors', 'Details': validation['error_count']})
        report_data.append({'Section': 'Warnings', 'Details': validation['warning_count']})
        report_data.append({'Section': '', 'Details': ''})
        report_data.append({'Section': '=== ISSUES FOUND ===', 'Details': ''})
        
        for issue in validation.get('issues', []):
            report_data.append({
                'Section': f"[{issue['severity'].upper()}] {issue['check_type']}",
                'Details': f"{issue['column']}: {issue['issue']} (Count: {issue['count']})"
            })
        
        df = pd.DataFrame(report_data)
        report_path = os.path.join(REPORTS_FOLDER, 'data_quality_report.csv')
        df.to_csv(report_path, index=False)
        
        return send_file(
            report_path,
            mimetype='text/csv',
            as_attachment=True,
            download_name='data_quality_report.csv'
        )
    except Exception as e:
        return jsonify({'error': f'Quality report failed: {str(e)}'}), 500


@app.route('/generate-sample', methods=['POST'])
def generate_sample_data():
    """Generate random sample data (50,000 - 150,000 records)"""
    try:
        # Check if bad data should be included
        include_bad_data = False
        if request.is_json:
            include_bad_data = request.json.get('include_bad_data', False)
        
        # Random record count between 50,000 and 150,000
        num_records = random.randint(50000, 150000)
        
        # Configuration - dynamic customer count based on records (roughly 1 customer per 25 orders)
        num_customers = max(1000, num_records // 25)
        regions = ['North', 'South', 'East', 'West', 'Central']
        bad_regions = ['Unknown', 'N/A', '', '  North  ', 'WEST', 'south']
        products = [f'P{str(i).zfill(3)}' for i in range(1, 101)]  # 100 products
        customers = [f'C{str(i).zfill(5)}' for i in range(1, num_customers + 1)]  # Dynamic customers
        start_date = datetime(2023, 1, 1)
        end_date = datetime(2025, 12, 25)
        date_range = (end_date - start_date).days
        
        # Bad data configuration (percentage of records with issues)
        bad_data_rate = 0.02 if include_bad_data else 0  # 2% bad records
        duplicate_rate = 0.005 if include_bad_data else 0  # 0.5% duplicates
        
        # Generate data
        data = []
        duplicate_ids = set()
        
        for i in range(1, num_records + 1):
            order_date = start_date + timedelta(days=random.randint(0, date_range))
            quantity = random.randint(1, 20)
            unit_price = round(random.uniform(9.99, 299.99), 2)
            
            # Determine if this record should have issues
            is_bad_record = include_bad_data and random.random() < bad_data_rate
            is_duplicate = include_bad_data and random.random() < duplicate_rate and len(duplicate_ids) > 0
            
            record = {
                'order_id': random.choice(list(duplicate_ids)) if is_duplicate else i,
                'order_date': order_date.strftime('%Y-%m-%d'),
                'customer_id': random.choice(customers),
                'product_id': random.choice(products),
                'quantity': quantity,
                'unit_price': unit_price,
                'region': random.choice(regions),
                'revenue': round(quantity * unit_price, 2)
            }
            
            # Add various data quality issues
            if is_bad_record:
                issue_type = random.choice(['missing', 'invalid_date', 'negative', 'bad_region', 'whitespace'])
                
                if issue_type == 'missing':
                    field = random.choice(['customer_id', 'product_id', 'region'])
                    record[field] = '' if random.random() > 0.5 else None
                elif issue_type == 'invalid_date':
                    record['order_date'] = random.choice(['2023/01/15', '15-01-2023', 'Jan 15, 2023', 'invalid', ''])
                elif issue_type == 'negative':
                    if random.random() > 0.5:
                        record['quantity'] = -random.randint(1, 10)
                    else:
                        record['unit_price'] = -round(random.uniform(9.99, 99.99), 2)
                elif issue_type == 'bad_region':
                    record['region'] = random.choice(bad_regions)
                elif issue_type == 'whitespace':
                    field = random.choice(['customer_id', 'product_id', 'region'])
                    if record[field]:
                        record[field] = f"  {record[field]}  "
            
            # Track IDs for potential duplicates
            if not is_duplicate and i <= num_records * 0.1:  # Track first 10% of IDs
                duplicate_ids.add(i)
            
            data.append(record)
        
        # Create DataFrame and load into database
        df = pd.DataFrame(data)
        
        # Save to CSV for validation (if bad data included)
        if include_bad_data:
            filepath = os.path.join(UPLOAD_FOLDER, 'sales_data.csv')
            df.to_csv(filepath, index=False, encoding='utf-8')
            # Run actual validation
            validation_result = run_full_validation(df)
            validation_result['is_sample_data'] = True
            save_validation_result(validation_result)
        else:
            # Clean data - save passed validation
            validation_result = {
                'status': 'passed',
                'status_message': 'Sample data generated - All quality checks passed',
                'error_count': 0,
                'warning_count': 0,
                'total_records': num_records,
                'issues': [],
                'can_analyze': True,
                'is_sample_data': True
            }
            save_validation_result(validation_result)
        
        conn = get_db_connection()
        conn.execute('DELETE FROM sales')
        df.to_sql('sales', conn, if_exists='append', index=False)
        conn.commit()
        conn.close()
        
        message = f'Generated {num_records:,} sample records'
        if include_bad_data:
            message += f' (with ~{int(num_records * 0.02):,} quality issues for testing)'
        
        return jsonify({
            'success': True,
            'message': message,
            'records': num_records,
            'validation': validation_result
        })
    
    except Exception as e:
        return jsonify({'error': f'Sample generation failed: {str(e)}'}), 500


# Initialize database on startup
init_db()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
