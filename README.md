# Sales Performance Analytics Web App

## Overview
A single-page web application that allows users to upload sales data and receive KPI-driven analytics and visualizations using Python and SQL.

## Features
- CSV sales data upload
- Backend analytics using Python and SQL
- KPI calculation and trend analysis
- Interactive charts
- Downloadable reports

## Tech Stack
- Frontend: HTML, CSS, JavaScript, Chart.js
- Backend: Python, Flask, Pandas
- Database: SQLite

## Project Structure
```
sales-analytics-web/
├── app.py
├── requirements.txt
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   └── charts.js
├── data/
│   └── uploads/
├── reports/
│   └── sales_report.csv
└── README.md
```

## Input Data
CSV file with columns:
- `order_id` - Unique order identifier
- `order_date` - Date of the order (YYYY-MM-DD)
- `customer_id` - Customer identifier
- `product_id` - Product identifier
- `quantity` - Quantity sold
- `unit_price` - Price per unit
- `region` - Sales region

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/sales-analytics-web.git
cd sales-analytics-web
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the application:
```bash
python app.py
```

5. Open your browser and navigate to `http://localhost:5000`

## Workflow
1. Upload CSV file
2. Backend ingests data into SQLite database
3. SQL queries generate KPIs
4. Python (Pandas) processes results
5. UI displays charts and insights

## Analytics Performed
- **Total Revenue**: Sum of all sales
- **Monthly Revenue Trend**: Revenue grouped by month
- **Top 5 Products**: Best-selling products by revenue
- **Region-wise Performance**: Sales breakdown by region

## Output
- KPI dashboard with key metrics
- Interactive charts (line, bar, pie)
- Downloadable CSV report

## Deployment (Render)
1. Push code to GitHub
2. Go to [render.com](https://render.com)
3. Create New Web Service
4. Connect GitHub repository
5. Set start command: `gunicorn app:app`

## Use Cases
- Business performance monitoring
- Revenue trend analysis
- Decision support analytics
- Sales team performance tracking

## Future Enhancements
- Cloud storage integration
- User authentication
- Advanced predictive analytics
- Email report scheduling

## Sample Data
Create a CSV file with the following format:
```csv
order_id,order_date,customer_id,product_id,quantity,unit_price,region
1,2024-01-15,C001,P001,5,29.99,North
2,2024-01-16,C002,P002,3,49.99,South
3,2024-01-17,C003,P001,2,29.99,East
```

## License
MIT License

## Conclusion
Demonstrates real-world business analytics using Python and SQL in a web-based solution. Perfect for showcasing data engineering and analytics skills.
