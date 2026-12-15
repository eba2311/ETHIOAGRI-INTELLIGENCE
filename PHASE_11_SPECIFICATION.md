# PHASE 11: Dashboard & UI - Complete Specification

**Phase:** 11 of 17  
**Timeline:** Weeks 21-22 (2 weeks)  
**Effort:** 4,000+ LOC  
**Status:** Ready for Implementation  

---

## Overview

Phase 11 implements the user-facing dashboard and UI layer with React frontend and backend support endpoints. This phase transforms raw data into interactive, real-time visualizations for decision-makers.

---

## Architecture

### Frontend Stack
- **Framework:** React 18+
- **State Management:** Redux Toolkit
- **UI Library:** Material-UI (MUI) v5+
- **Charts:** Recharts / Chart.js
- **Real-time:** WebSocket with Socket.io
- **HTTP Client:** Axios
- **Styling:** Tailwind CSS + MUI
- **Build:** Vite
- **Testing:** Jest + React Testing Library

### Backend Support
- **WebSocket Server:** FastAPI WebSockets
- **Real-time Updates:** Socket.io adapter
- **Data Aggregation:** Service layer
- **Caching:** Redis (optional)
- **API:** Existing Phase 10 endpoints

---

## Dashboard Types (6 total)

### 1. Executive Dashboard
**Purpose:** High-level business overview for executives and management

**Components:**
```
┌─────────────────────────────────────────────┐
│          Executive Dashboard               │
├─────────────────────────────────────────────┤
│  Revenue KPI      │  Profit KPI   │ Growth │
│  [$XXX,XXX]       │  [$XX,XXX]    │  XX%  │
├──────────────┬──────────────┬────────────────┤
│              │              │                │
│ Sales Trend  │ Regional     │ Top Products   │
│ (Line Chart) │ Performance  │ (Bar Chart)    │
│              │ (Heat Map)   │                │
├──────────────┼──────────────┼────────────────┤
│                                              │
│ Supplier Performance (Table)                │
│ Top 5 suppliers by rating/spending          │
│                                              │
└─────────────────────────────────────────────┘
```

**Key Metrics:**
- Total Revenue (Real-time)
- Net Profit
- Growth Rate (%)
- Order Volume
- Average Order Value
- Regional Distribution

**Charts:**
- Sales Trend (Line chart, 30 days)
- Regional Performance (Heat map)
- Top Products (Bar chart, top 10)
- Supplier Ratings (Gauge chart)
- Financial Health (Waterfall chart)

**Refresh:** Real-time updates via WebSocket

### 2. Forecasting Dashboard
**Purpose:** View and analyze demand forecasts with accuracy metrics

**Components:**
```
┌─────────────────────────────────────────────┐
│       Forecasting Dashboard                │
├─────────────────────────────────────────────┤
│ Forecast Accuracy │ MAPE: XX% │ RMSE: X.XX │
├──────────────┬──────────────┬────────────────┤
│              │              │                │
│ Forecast vs  │ By Product   │ Confidence    │
│ Actual       │ Comparison   │ Intervals     │
│ (Line)       │ (Grouped)    │ (Area)        │
├──────────────┼──────────────┼────────────────┤
│                                              │
│ Forecast Accuracy by Product (Table)       │
│ Product | Forecast | Actual | Error | MAPE │
│                                              │
└─────────────────────────────────────────────┘
```

**Key Metrics:**
- Overall Forecast Accuracy (%)
- MAPE (Mean Absolute Percentage Error)
- RMSE (Root Mean Squared Error)
- Number of Products
- Last Updated Time

**Charts:**
- Forecast vs Actual (Line chart, overlay)
- Forecast by Product (Grouped bar chart)
- Confidence Intervals (Area chart)
- Accuracy Trend (Line chart, 90 days)
- Residuals Distribution (Histogram)

**Interactivity:**
- Filter by product category
- Select time period
- Drill-down to product details
- Compare multiple forecasts

### 3. Inventory Dashboard
**Purpose:** Monitor inventory levels, ABC classification, and stock health

**Components:**
```
┌─────────────────────────────────────────────┐
│        Inventory Dashboard                 │
├─────────────────────────────────────────────┤
│ Total Value    │ Stock Coverage │ Items    │
│ [$X,XXX,XXX]   │ XX Days        │ XX,XXX  │
├──────────────┬──────────────┬────────────────┤
│              │              │                │
│ ABC Analysis │ Stock Levels │ Expiration    │
│ (Pie Chart)  │ (Table)      │ Risk (Table)  │
│ A/B/C split  │ Warehouse    │ Items with    │
│              │ Distribution │ <30 days left │
├──────────────┼──────────────┼────────────────┤
│                                              │
│ Stock Movement (Last 30 days)              │
│ (Time series chart)                         │
│                                              │
└─────────────────────────────────────────────┘
```

**Key Metrics:**
- Total Inventory Value
- Stock Coverage (days)
- Low Stock Items
- Overstock Items
- Expiration Risk Items
- ABC Distribution

**Charts:**
- ABC Analysis (Pie chart)
- Stock Levels by Warehouse (Stacked bar)
- Inventory Turnover (Line chart)
- Movement Trend (Area chart)
- Classification Distribution (Gauge)

**Features:**
- Real-time stock updates
- Low stock alerts
- Expiration warnings
- Warehouse drill-down
- Product details modal

### 4. Purchasing Dashboard
**Purpose:** Track purchasing activity, supplier performance, and procurement metrics

**Components:**
```
┌─────────────────────────────────────────────┐
│       Purchasing Dashboard                 │
├─────────────────────────────────────────────┤
│ Total Spending │ Open POs  │ Avg Lead Time │
│ [$XXX,XXX]     │ XX        │ X.X days      │
├──────────────┬──────────────┬────────────────┤
│              │              │                │
│ Spending by  │ Supplier     │ PO Status     │
│ Category     │ Performance  │ Distribution  │
│ (Bar Chart)  │ (Table)      │ (Donut)       │
├──────────────┼──────────────┼────────────────┤
│                                              │
│ Order Timeline (Gantt-style)               │
│ Pending, In Transit, Delivered             │
│                                              │
└─────────────────────────────────────────────┘
```

**Key Metrics:**
- Total Spending (Month/Year)
- Open Purchase Orders
- Average Lead Time
- Supplier Count
- On-time Delivery Rate
- Average Order Value

**Charts:**
- Spending by Category (Bar chart)
- Supplier Performance (Table)
- PO Status (Donut chart)
- Spending Trend (Line chart)
- Lead Time Distribution (Histogram)

**Features:**
- Create new PO
- Track delivery status
- Supplier comparison
- Cost analysis
- Approval workflows

### 5. Financial Dashboard
**Purpose:** Comprehensive financial analysis and reporting

**Components:**
```
┌─────────────────────────────────────────────┐
│        Financial Dashboard                 │
├─────────────────────────────────────────────┤
│ Revenue      │ Expenses    │ Profit Margin │
│ [$X,XXX,XXX] │ [$XXX,XXX]  │ XX.X%         │
├──────────────┬──────────────┬────────────────┤
│              │              │                │
│ Revenue vs   │ Expense      │ Profit Trend  │
│ Expense      │ Breakdown    │ (Line Chart)  │
│ (Line)       │ (Pie Chart)  │               │
├──────────────┼──────────────┼────────────────┤
│                                              │
│ Budget Variance Analysis                   │
│ (Waterfall chart showing vs budget)        │
│                                              │
│ Cash Flow Projection (Next 90 days)        │
│                                              │
└─────────────────────────────────────────────┘
```

**Key Metrics:**
- Total Revenue
- Total Expenses
- Net Profit
- Profit Margin (%)
- Cash Position
- Budget Variance

**Charts:**
- Revenue vs Expense (Line chart, overlay)
- Expense Breakdown (Pie chart)
- Profit Trend (Area chart)
- Budget Variance (Waterfall)
- Cash Flow Projection (Bar chart)

**Features:**
- Period selection (Month/Quarter/Year)
- Budget comparison
- Variance analysis
- Trend analysis
- Export reports

### 6. Geographic Dashboard
**Purpose:** Location-based business intelligence and regional analysis

**Components:**
```
┌─────────────────────────────────────────────┐
│       Geographic Dashboard                 │
├─────────────────────────────────────────────┤
│ Total Regions │ Top Region │ Coverage Area │
│ XX            │ [Region]   │ XX%           │
├──────────────┬──────────────┬────────────────┤
│              │              │                │
│ Regional     │ District     │ Performance   │
│ Heat Map     │ Breakdown    │ Metrics       │
│ (Map)        │ (Table)      │ (Cards)       │
├──────────────┼──────────────┼────────────────┤
│                                              │
│ Sales by Region (Donut chart)              │
│ Distribution and contribution %             │
│                                              │
│ Regional Trends (Line chart)               │
│                                              │
└─────────────────────────────────────────────┘
```

**Key Metrics:**
- Total Regions
- Total Districts
- Coverage Percentage
- Top Performing Region
- Regional Growth Rate
- Market Distribution

**Components:**
- Geographic Heat Map (Interactive)
- Regional Performance Table
- District Breakdown
- Sales Distribution (Donut)
- Trend Analysis (Line chart)

**Features:**
- Zoom and pan map
- Region/district drill-down
- Performance comparison
- Growth analysis
- Custom filters

---

## Backend Support Endpoints (20+)

### Dashboard Data Aggregation

**1. Executive Dashboard Endpoints**
```
GET /api/v1/dashboard/executive/summary
  Returns: {revenue, profit, growth, orders}
  
GET /api/v1/dashboard/executive/sales-trend
  Params: days, interval
  Returns: [{date, sales, orders}]
  
GET /api/v1/dashboard/executive/regional-performance
  Returns: [{region, revenue, growth, ranking}]
  
GET /api/v1/dashboard/executive/top-products
  Params: limit, period
  Returns: [{product, sales, quantity, growth}]
  
GET /api/v1/dashboard/executive/supplier-ratings
  Returns: [{supplier, rating, orders, spent}]
  
GET /api/v1/dashboard/executive/financial-health
  Returns: {revenue, expenses, profit, margin}
```

**2. Forecasting Dashboard Endpoints**
```
GET /api/v1/dashboard/forecasting/accuracy
  Returns: {mape, rmse, mae, accuracy_pct}
  
GET /api/v1/dashboard/forecasting/forecast-vs-actual
  Params: product_id, days
  Returns: [{date, forecast, actual, error}]
  
GET /api/v1/dashboard/forecasting/by-product
  Returns: [{product, forecast, actual, accuracy}]
  
GET /api/v1/dashboard/forecasting/confidence-intervals
  Params: product_id
  Returns: [{date, forecast, lower_bound, upper_bound}]
  
GET /api/v1/dashboard/forecasting/accuracy-trend
  Params: days
  Returns: [{date, accuracy, mape, rmse}]
```

**3. Inventory Dashboard Endpoints**
```
GET /api/v1/dashboard/inventory/health
  Returns: {total_value, coverage_days, low_items, overstock}
  
GET /api/v1/dashboard/inventory/abc-analysis
  Returns: {items_a, items_b, items_c, percentages}
  
GET /api/v1/dashboard/inventory/stock-levels
  Params: warehouse_id
  Returns: [{product, quantity, reorder_level, status}]
  
GET /api/v1/dashboard/inventory/expiration-risk
  Params: days_threshold
  Returns: [{product, quantity, expiration_date, risk}]
  
GET /api/v1/dashboard/inventory/movement-trend
  Params: days, warehouse_id
  Returns: [{date, movement, inbound, outbound}]
  
GET /api/v1/dashboard/inventory/warehouse-distribution
  Returns: [{warehouse, items, value, utilization}]
```

**4. Purchasing Dashboard Endpoints**
```
GET /api/v1/dashboard/purchasing/summary
  Returns: {total_spending, open_pos, avg_lead_time}
  
GET /api/v1/dashboard/purchasing/spending-by-category
  Returns: [{category, amount, percentage, trend}]
  
GET /api/v1/dashboard/purchasing/supplier-performance
  Returns: [{supplier, spending, orders, rating, delivery_rate}]
  
GET /api/v1/dashboard/purchasing/po-status
  Returns: {pending, in_transit, delivered, cancelled}
  
GET /api/v1/dashboard/purchasing/spending-trend
  Params: days, interval
  Returns: [{date, spending, orders}]
  
GET /api/v1/dashboard/purchasing/lead-time-analysis
  Returns: [{supplier, avg_lead_time, min, max, std_dev}]
```

**5. Financial Dashboard Endpoints**
```
GET /api/v1/dashboard/financial/summary
  Returns: {revenue, expenses, profit, margin, cash}
  
GET /api/v1/dashboard/financial/revenue-vs-expense
  Params: period
  Returns: [{date, revenue, expense}]
  
GET /api/v1/dashboard/financial/expense-breakdown
  Returns: [{category, amount, percentage}]
  
GET /api/v1/dashboard/financial/profit-trend
  Params: days
  Returns: [{date, profit, margin}]
  
GET /api/v1/dashboard/financial/budget-variance
  Returns: [{category, budget, actual, variance, variance_pct}]
  
GET /api/v1/dashboard/financial/cash-flow-projection
  Params: days
  Returns: [{date, projected_cash, inflow, outflow}]
```

**6. Geographic Dashboard Endpoints**
```
GET /api/v1/dashboard/geographic/summary
  Returns: {total_regions, total_districts, coverage_pct}
  
GET /api/v1/dashboard/geographic/regional-heat-map
  Returns: [{region, district, metric_value, coordinates}]
  
GET /api/v1/dashboard/geographic/regional-performance
  Returns: [{region, revenue, growth, ranking}]
  
GET /api/v1/dashboard/geographic/district-breakdown
  Params: region_id
  Returns: [{district, sales, orders, ranking}]
  
GET /api/v1/dashboard/geographic/sales-distribution
  Returns: [{region, percentage, revenue}]
  
GET /api/v1/dashboard/geographic/regional-trends
  Params: days
  Returns: [{date, region, sales}]
```

---

## Real-time Updates (WebSocket)

### WebSocket Endpoints

**1. Real-time Metrics Stream**
```javascript
// Connect
socket = io('http://localhost:8000')

// Subscribe to dashboard updates
socket.on('executive_metrics_update', (data) => {
  // {revenue, profit, orders, timestamp}
})

socket.on('inventory_update', (data) => {
  // {warehouse_id, product_id, quantity, timestamp}
})

socket.on('po_status_update', (data) => {
  // {po_id, status, timestamp}
})

socket.on('forecast_update', (data) => {
  // {product_id, forecast, actual, accuracy, timestamp}
})
```

**2. Alert Notifications**
```javascript
socket.on('alert:low_stock', (data) => {
  // {product_id, product_name, current_level, reorder_level}
})

socket.on('alert:expiration_risk', (data) => {
  // {product_id, expiration_date, quantity_at_risk}
})

socket.on('alert:delivery_delayed', (data) => {
  // {po_id, supplier_id, expected_date}
})

socket.on('alert:forecast_accuracy_drop', (data) => {
  // {previous_mape, current_mape, affected_products}
})
```

---

## Frontend Components Structure

```
src/
├── components/
│   ├── Dashboard/
│   │   ├── ExecutiveDashboard.jsx
│   │   ├── ForecastingDashboard.jsx
│   │   ├── InventoryDashboard.jsx
│   │   ├── PurchasingDashboard.jsx
│   │   ├── FinancialDashboard.jsx
│   │   └── GeographicDashboard.jsx
│   ├── Charts/
│   │   ├── LineChart.jsx
│   │   ├── BarChart.jsx
│   │   ├── PieChart.jsx
│   │   ├── AreaChart.jsx
│   │   ├── HeatMap.jsx
│   │   └── GaugeChart.jsx
│   ├── Widgets/
│   │   ├── KPICard.jsx
│   │   ├── StatusCard.jsx
│   │   ├── MetricCard.jsx
│   │   └── AlertCard.jsx
│   ├── Tables/
│   │   ├── DataTable.jsx
│   │   ├── SortableTable.jsx
│   │   └── PaginatedTable.jsx
│   ├── Layout/
│   │   ├── Sidebar.jsx
│   │   ├── Header.jsx
│   │   ├── Footer.jsx
│   │   └── MainLayout.jsx
│   └── Common/
│       ├── Loading.jsx
│       ├── Error.jsx
│       ├── Modal.jsx
│       └── Toast.jsx
├── pages/
│   ├── Dashboard.jsx
│   ├── Reports.jsx
│   └── Settings.jsx
├── services/
│   ├── api.js (Axios instance)
│   ├── dashboardService.js
│   ├── websocketService.js
│   └── authService.js
├── store/
│   ├── store.js (Redux)
│   ├── slices/
│   │   ├── dashboardSlice.js
│   │   ├── authSlice.js
│   │   └── notificationSlice.js
│   └── hooks.js
├── hooks/
│   ├── useDashboard.js
│   ├── useWebSocket.js
│   └── usePagination.js
├── utils/
│   ├── formatters.js
│   ├── validators.js
│   └── constants.js
├── styles/
│   ├── global.css
│   ├── theme.js
│   └── variables.css
└── App.jsx
```

---

## Key Features

### 1. Real-time Updates
- WebSocket connection for live data
- Auto-refresh at configurable intervals
- Reconnection handling
- Offline detection

### 2. Interactivity
- Drill-down capabilities
- Interactive filters
- Date range selection
- Region/product drill-down
- Modal details view

### 3. Responsiveness
- Mobile-first design
- Tablet optimization
- Desktop layout
- Responsive charts
- Touch-friendly controls

### 4. Performance
- Lazy loading components
- Code splitting
- Chart optimization
- Caching strategy
- Efficient re-renders

### 5. Accessibility
- WCAG 2.1 AA compliance
- Keyboard navigation
- Screen reader support
- Color contrast
- Alt text for charts

### 6. Customization
- Theme selection (Light/Dark)
- Dashboard layout customization
- Widget arrangement
- Metric selection
- Refresh rate configuration

---

## State Management (Redux)

### Dashboard Slice
```javascript
// State structure
dashboardState = {
  executive: {
    summary: {},
    salesTrend: [],
    regionalPerformance: [],
    topProducts: [],
    loading: false,
    error: null,
    lastUpdated: null
  },
  forecasting: {
    accuracy: {},
    forecastVsActual: [],
    byProduct: [],
    loading: false,
    error: null
  },
  inventory: {
    health: {},
    abc: {},
    stockLevels: [],
    loading: false,
    error: null
  },
  // ... other dashboards
  filters: {
    dateRange: {start, end},
    selectedRegions: [],
    selectedProducts: [],
    selectedSuppliers: []
  },
  settings: {
    refreshInterval: 30000,
    theme: 'light',
    notifications: true,
    autoRefresh: true
  }
}

// Actions
- fetchDashboardData(dashboardType, filters)
- updateMetric(metric, value)
- setDateRange(start, end)
- toggleAutoRefresh()
- setTheme(theme)
- resetFilters()
```

---

## Testing Strategy

### Unit Tests
- Component rendering
- Redux reducers
- Utility functions
- API service calls

### Integration Tests
- Dashboard data flow
- WebSocket updates
- Filter interactions
- Real-time updates

### E2E Tests
- Login flow
- Navigate dashboards
- Filter data
- Export reports
- Responsive testing

---

## Performance Optimization

### Frontend
- Code splitting per dashboard
- Chart library virtualization
- Memoization of expensive components
- CSS-in-JS optimization
- Image optimization

### Backend
- Data aggregation caching (1 hour TTL)
- Database query optimization
- Index on frequently queried fields
- Pagination for large datasets
- Connection pooling

### Network
- Gzip compression
- Minified CSS/JS
- Lazy loading images
- WebSocket instead of polling
- CDN for static assets

---

## Deployment Architecture

```
┌─────────────────┐
│   React App     │
│  (Vite Build)   │
│   Single Page   │
└────────┬────────┘
         │ HTTPS
         │
┌────────▼─────────────────────┐
│   Nginx (Reverse Proxy)      │
│   - Compression              │
│   - Caching                  │
│   - SSL/TLS                  │
└────────┬──────────┬──────────┘
         │          │
    REST API    WebSocket
         │          │
┌────────▼──────────▼──────────┐
│   FastAPI Backend            │
│   - Dashboard endpoints      │
│   - WebSocket server         │
│   - Service layer            │
└────────┬──────────┬──────────┘
         │          │
         │    ┌─────▼──────┐
         │    │   Redis    │
         │    │ (Cache)    │
         │    └────────────┘
         │
    ┌────▼────────────────┐
    │   PostgreSQL DB     │
    │   - All data        │
    └─────────────────────┘
```

---

## Success Criteria

- ✅ All 6 dashboards fully functional
- ✅ 20+ backend endpoints implemented
- ✅ Real-time WebSocket updates working
- ✅ 95%+ test coverage
- ✅ Responsive on all devices
- ✅ < 2 second initial load
- ✅ < 100ms dashboard switch
- ✅ << 50ms metric update latency
- ✅ Accessibility compliance
- ✅ Full documentation

---

## Timeline

### Week 1
- Setup React project and dependencies
- Create component library
- Implement Executive Dashboard (6 charts)
- Implement Forecasting Dashboard
- Create Redux store structure
- Write 20+ tests

### Week 2
- Implement Inventory Dashboard
- Implement Purchasing Dashboard
- Implement Financial Dashboard
- Implement Geographic Dashboard
- Add WebSocket integration
- Add real-time updates
- Write 20+ integration tests
- Complete documentation

---

## Deliverables

- ✅ React frontend (Fully functional)
- ✅ 6 Dashboard types
- ✅ 20+ Backend endpoints
- ✅ WebSocket integration
- ✅ 40+ Frontend tests
- ✅ 20+ Backend endpoint tests
- ✅ Complete documentation
- ✅ Deployment guide
