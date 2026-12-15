# Phase 9 - Inventory Management

**Project:** ETHIOAGRI INTELLIGENCE  
**Phase:** 9 (Inventory Management)  
**Duration:** Weeks 17-18  
**Status:** 🔄 IN DEVELOPMENT  

---

## Phase Overview

Phase 9 implements comprehensive inventory management for agricultural products across multiple warehouses and districts. This phase tracks stock levels, storage locations, inventory adjustments, expiration management, and integration with purchase orders and forecasts.

---

## Architecture Design

### Core Concepts

**Inventory Model:**
```
Physical Stock (Warehouses)
    ↓
Inventory Transactions (In/Out/Adjust)
    ↓
Stock Levels (Real-time tracking)
    ↓
Expiration Management (Shelf life)
    ↓
Forecasting Integration (Demand vs Supply)
```

### Entity Relationships

```
Product
  └─ Warehouse Stock
      ├─ Inventory Transactions
      ├─ Stock Level History
      └─ Expiration Management

PurchaseOrder
  └─ Inventory Receipt
      └─ Stock Increase

Forecast
  └─ Stock Demand Analysis
      └─ Reorder Points
```

---

## Database Models

### 1. Warehouse

Storage locations for inventory management.

```python
class Warehouse(BaseModel):
    name: str                    # Warehouse name
    code: str                    # Unique warehouse code
    location: str                # Physical location
    district_id: int             # FK to District
    capacity_tons: float         # Total storage capacity
    current_usage_tons: float    # Current usage
    temperature_controlled: bool # Climate control
    is_active: bool
    
    # Relationships
    stocks = relationship("InventoryStock", backref="warehouse")
    transactions = relationship("InventoryTransaction", backref="warehouse")
```

### 2. InventoryStock

Current stock levels by product and warehouse.

```python
class InventoryStock(BaseModel):
    product_id: int              # FK to Product
    warehouse_id: int            # FK to Warehouse
    quantity_in_stock: float     # Current quantity
    unit_of_measure: str         # KG, TONS, BAGS, etc.
    reorder_point: float         # Min quantity before reorder
    reorder_quantity: float      # Quantity to reorder
    last_stock_check: datetime   # Date of last verification
    is_active: bool
    
    # Relationships
    transactions = relationship("InventoryTransaction")
    expiration = relationship("InventoryExpiration")
```

### 3. InventoryTransaction

All inventory movements (in, out, adjustments).

```python
class InventoryTransaction(BaseModel):
    __tablename__ = "inventory_transaction"
    
    product_id: int              # FK to Product
    warehouse_id: int            # FK to Warehouse
    transaction_type: str        # IN, OUT, ADJUST, DAMAGED, EXPIRED
    quantity: float              # Amount changed
    unit_price: float            # Unit cost/value
    reference_id: int            # FK to PO, adjustment, etc.
    reference_type: str          # PURCHASE_ORDER, MANUAL, etc.
    notes: str                   # Details
    recorded_by: int             # User who recorded
    
    # Enum values
    # IN: Received stock (from purchase order)
    # OUT: Issued stock (to district, project)
    # ADJUST: Manual adjustment
    # DAMAGED: Damage during storage
    # EXPIRED: Product expiration
```

### 4. InventoryExpiration

Track product expiration dates.

```python
class InventoryExpiration(BaseModel):
    inventory_stock_id: int      # FK to InventoryStock
    batch_number: str            # Production batch
    expiration_date: date        # Expiration date
    quantity: float              # Quantity in this batch
    alert_days: int              # Days before expiration to alert
    is_expired: bool
    
    # Calculations
    days_until_expiration()      # Property method
    is_near_expiration()         # Within alert days?
```

### 5. StockLevel History

Historical stock level tracking.

```python
class StockLevelHistory(BaseModel):
    inventory_stock_id: int
    snapshot_date: datetime
    quantity_on_hand: float
    value: float                 # Quantity × unit price
    recorded_at: datetime
```

### 6. InventoryAdjustment

Manual stock adjustments with approval workflow.

```python
class InventoryAdjustment(BaseModel):
    product_id: int
    warehouse_id: int
    adjustment_type: str         # DAMAGE, LOSS, GAIN, RECOUNT
    quantity: float
    reason: str
    status: str                  # DRAFT, PENDING, APPROVED, REJECTED
    requested_by: int
    approved_by: int
    approval_date: datetime
    created_at: datetime
```

### 7. WarehouseCapacity

Track warehouse usage and capacity.

```python
class WarehouseCapacity(BaseModel):
    warehouse_id: int
    total_capacity_tons: float
    used_capacity_tons: float
    available_capacity_tons: float
    last_updated: datetime
    
    # Properties
    capacity_percentage()        # Used / Total * 100
    available_percentage()       # Available / Total * 100
```

---

## Service Layer Design

### InventoryService

Core inventory operations.

```python
class InventoryService:
    # Stock Management
    @staticmethod
    def get_stock_level(db, product_id, warehouse_id) → InventoryStock
    
    @staticmethod
    def update_stock_quantity(db, stock_id, quantity_change, reason) → InventoryStock
    
    @staticmethod
    def transfer_stock(db, product_id, from_warehouse, to_warehouse, quantity) → bool
    
    @staticmethod
    def receive_purchase_order(db, purchase_order_id) → List[InventoryStock]
    
    @staticmethod
    def issue_stock(db, product_id, warehouse_id, quantity, reference) → InventoryTransaction
    
    # Transactions
    @staticmethod
    def get_transaction_history(db, product_id, warehouse_id, days=90) → List
    
    @staticmethod
    def record_transaction(db, transaction_data) → InventoryTransaction
    
    # Reorder Management
    @staticmethod
    def check_reorder_points(db) → List[Product]
    
    @staticmethod
    def auto_generate_reorder_suggestions(db) → List[Dict]
```

### ExpirationService

Expiration tracking and management.

```python
class ExpirationService:
    @staticmethod
    def add_batch(db, stock_id, batch_number, exp_date, quantity) → InventoryExpiration
    
    @staticmethod
    def get_expiring_items(db, days_threshold=30) → List
    
    @staticmethod
    def mark_expired(db, expiration_id) → InventoryTransaction
    
    @staticmethod
    def extend_expiration(db, expiration_id, new_date) → InventoryExpiration
    
    @staticmethod
    def get_expiration_report(db, warehouse_id=None) → Dict
```

### WarehouseService

Warehouse management.

```python
class WarehouseService:
    # CRUD
    @staticmethod
    def create_warehouse(db, request) → Warehouse
    
    @staticmethod
    def get_warehouse(db, warehouse_id) → Warehouse
    
    @staticmethod
    def list_warehouses(db, skip, limit) → Tuple[List, int]
    
    @staticmethod
    def update_warehouse(db, warehouse_id, request) → Warehouse
    
    # Capacity Management
    @staticmethod
    def get_capacity_status(db, warehouse_id) → WarehouseCapacity
    
    @staticmethod
    def check_capacity_available(db, warehouse_id, quantity, unit) → bool
    
    @staticmethod
    def get_warehouse_inventory_value(db, warehouse_id) → float
```

### AdjustmentService

Inventory adjustment workflow.

```python
class AdjustmentService:
    @staticmethod
    def create_adjustment(db, user_id, request) → InventoryAdjustment
    
    @staticmethod
    def get_adjustment(db, adjustment_id) → InventoryAdjustment
    
    @staticmethod
    def list_adjustments(db, skip, limit, status=None) → Tuple[List, int]
    
    @staticmethod
    def approve_adjustment(db, adjustment_id, approver_id) → InventoryAdjustment
    
    @staticmethod
    def reject_adjustment(db, adjustment_id, reason) → InventoryAdjustment
```

---

## API Endpoints

### Warehouse Management (8 endpoints)

**Create Warehouse**
```
POST /warehouses/
{
  "name": "Central Warehouse",
  "code": "WH-001",
  "location": "Addis Ababa",
  "district_id": 1,
  "capacity_tons": 1000,
  "temperature_controlled": true
}
```

**Get Warehouse**
```
GET /warehouses/{warehouse_id}
```

**List Warehouses**
```
GET /warehouses/?skip=0&limit=10
```

**Update Warehouse**
```
PUT /warehouses/{warehouse_id}
```

**Delete Warehouse**
```
DELETE /warehouses/{warehouse_id}
```

**Get Warehouse Capacity**
```
GET /warehouses/{warehouse_id}/capacity/
```

**Get Warehouse Inventory Value**
```
GET /warehouses/{warehouse_id}/inventory-value/
```

**List Warehouse Inventory**
```
GET /warehouses/{warehouse_id}/inventory/
```

### Stock Management (12 endpoints)

**Get Stock Level**
```
GET /inventory/{product_id}/warehouse/{warehouse_id}
```

**Update Stock Quantity**
```
PUT /inventory/{stock_id}
{
  "quantity_change": 100,
  "reason": "ADJUSTMENT"
}
```

**Transfer Stock Between Warehouses**
```
POST /inventory/transfer/
{
  "product_id": 1,
  "from_warehouse_id": 1,
  "to_warehouse_id": 2,
  "quantity": 500
}
```

**Receive Purchase Order**
```
POST /inventory/receive-order/{order_id}
{
  "received_quantity": 500
}
```

**Issue Stock**
```
POST /inventory/issue/
{
  "product_id": 1,
  "warehouse_id": 1,
  "quantity": 100,
  "reference": "DISTRIBUTION-001"
}
```

**Get Transaction History**
```
GET /inventory/transactions/?product_id=1&warehouse_id=1&days=30
```

**Get Stock Reorder Points**
```
GET /inventory/reorder-points/
```

**Get Reorder Suggestions**
```
GET /inventory/reorder-suggestions/
```

**Get Warehouse Stock by Product**
```
GET /inventory/warehouse/{warehouse_id}/products/
```

**Get Product Stock Across Warehouses**
```
GET /inventory/product/{product_id}/locations/
```

**Record Transaction**
```
POST /inventory/transactions/
{
  "product_id": 1,
  "warehouse_id": 1,
  "transaction_type": "ADJUST",
  "quantity": 50
}
```

**Get Stock Level History**
```
GET /inventory/{stock_id}/history/?days=30
```

### Expiration Management (8 endpoints)

**Add Batch**
```
POST /expiration/batch/
{
  "inventory_stock_id": 1,
  "batch_number": "BATCH-001",
  "expiration_date": "2024-06-30",
  "quantity": 500
}
```

**Get Expiring Items**
```
GET /expiration/expiring/?days=30&warehouse_id=1
```

**Get Expiration Report**
```
GET /expiration/report/?warehouse_id=1
```

**Mark as Expired**
```
POST /expiration/{expiration_id}/mark-expired/
```

**Extend Expiration**
```
PUT /expiration/{expiration_id}/extend/
{
  "new_expiration_date": "2024-07-30"
}
```

**Get Batch Details**
```
GET /expiration/batch/{batch_id}
```

**List Batches**
```
GET /expiration/batches/?warehouse_id=1
```

**Get Near-Expiration Alert**
```
GET /expiration/alerts/?threshold_days=30
```

### Adjustment Workflow (8 endpoints)

**Create Adjustment**
```
POST /adjustments/
{
  "product_id": 1,
  "warehouse_id": 1,
  "adjustment_type": "DAMAGE",
  "quantity": 50,
  "reason": "Water damage"
}
```

**Get Adjustment**
```
GET /adjustments/{adjustment_id}
```

**List Adjustments**
```
GET /adjustments/?status=PENDING&skip=0&limit=10
```

**Approve Adjustment**
```
POST /adjustments/{adjustment_id}/approve/
```

**Reject Adjustment**
```
POST /adjustments/{adjustment_id}/reject/
{
  "reason": "Insufficient documentation"
}
```

**Get Adjustment History**
```
GET /adjustments/history/?warehouse_id=1&days=30
```

**Get Pending Approvals**
```
GET /adjustments/pending/
```

**Generate Adjustment Report**
```
GET /adjustments/report/?start_date=2024-01-01&end_date=2024-12-31
```

### Reporting & Analytics (10 endpoints)

**Inventory Summary**
```
GET /inventory/summary/
```

**Stock Valuation**
```
GET /inventory/valuation/?warehouse_id=1
```

**Turnover Analysis**
```
GET /inventory/turnover/?product_id=1&days=90
```

**Warehouse Utilization**
```
GET /warehouses/utilization/
```

**Low Stock Alert**
```
GET /inventory/alerts/low-stock/
```

**Overstock Analysis**
```
GET /inventory/overstock/?threshold_months=6
```

**ABC Analysis**
```
GET /inventory/abc-analysis/?warehouse_id=1
```

**Inventory Variance Report**
```
GET /inventory/variance/?start_date=2024-01-01
```

**Stock Movement Report**
```
GET /inventory/movement/?days=30&product_id=1
```

**Forecast vs Actual Comparison**
```
GET /inventory/forecast-vs-actual/?product_id=1&weeks=12
```

---

## Validation Rules

### Stock Operations
- Quantity must be positive
- Warehouse must have available capacity
- Product must be in active status
- Transaction cannot exceed available stock (for OUT)
- Reference must be valid for transaction type

### Expiration Management
- Expiration date must be in the future
- Batch quantity cannot exceed stock quantity
- Alert days must be 1-365
- Cannot mark as expired if already expired

### Adjustments
- Adjustment quantity must be positive
- Reason required for all adjustments
- DAMAGE/LOSS require approval
- GAIN adjustments require documentation

### Warehouse
- Capacity must be positive
- Code must be unique
- Cannot delete warehouse with stock
- Cannot reduce capacity below current usage

---

## Status Enums

**InventoryTransactionType**
- IN - Received from purchase order
- OUT - Issued to distribution
- ADJUST - Manual adjustment
- DAMAGED - Damaged product
- EXPIRED - Product expiration
- RETURN - Returned stock
- LOSS - Unaccounted loss

**AdjustmentStatus**
- DRAFT - Initial creation
- PENDING - Awaiting approval
- APPROVED - Adjustment executed
- REJECTED - Rejected by approver

**AdjustmentType**
- DAMAGE - Physical damage
- LOSS - Unaccounted loss
- GAIN - Surplus found
- RECOUNT - Physical recount variance

---

## Integration Points

### From Phase 8 (Purchasing)
- Link PurchaseOrder → InventoryStock (receive_purchase_order)
- Track purchase order delivery status
- Update supplier performance based on delivery accuracy

### To Phase 7 (Forecasting)
- Compare actual consumption vs forecast
- Adjust forecasts based on actual usage
- Calculate demand accuracy metrics

### With District Management
- Track stock by district
- Support district transfers
- Calculate district demand vs supply

---

## Security & Validation

### Authentication
- All endpoints require JWT token
- Role-based access control

### Authorization
- View-only: Standard users
- Edit: Warehouse managers
- Approve: Supervisors
- Create warehouses: Administrators

### Audit Trail
- User ID on all transactions
- Timestamps on all changes
- Change reason tracking
- Approval history

### Data Validation
- Input validation on all endpoints
- Stock level constraints
- Capacity constraints
- Expiration date validation

---

## Performance Considerations

### Database Indexing
```
CREATE INDEX idx_inventory_product_warehouse 
ON inventory_stock(product_id, warehouse_id);

CREATE INDEX idx_transaction_warehouse_date 
ON inventory_transaction(warehouse_id, created_at);

CREATE INDEX idx_expiration_date 
ON inventory_expiration(expiration_date);

CREATE INDEX idx_adjustment_status 
ON inventory_adjustment(status);
```

### Query Optimization
- Pagination on all list endpoints (max 100)
- Lazy loading for relationships
- Aggregation queries for summaries
- Caching for warehouse capacity

### Scalability
- Support 1,000+ products per warehouse
- Support 100+ warehouses
- Handle 10,000+ transactions daily
- 90-day transaction history by default

---

## Testing Strategy

### Unit Tests (50+ tests)
- InventoryService: 15 tests
- ExpirationService: 10 tests
- WarehouseService: 12 tests
- AdjustmentService: 13 tests

### Integration Tests
- Purchase order receiving
- Stock transfers
- Expiration workflows
- Adjustment approval process

### Validation Tests
- Quantity constraints
- Capacity constraints
- Expiration constraints
- Authorization checks

---

## Error Handling

**Common Errors:**
- InsufficientStockError - Not enough stock available
- InsufficientCapacityError - Warehouse at capacity
- InvalidTransactionError - Invalid transaction type
- ExpirationError - Expiration date in past
- ApprovalRequiredError - Adjustment needs approval

---

## Documentation Requirements

- **API Reference:** 50+ pages
- **Specification:** 25+ pages
- **Completion Summary:** 20+ pages
- **Code Comments:** 100% coverage

---

## Success Criteria

✅ 46 API endpoints  
✅ 50+ unit tests with 95%+ coverage  
✅ 7 database models  
✅ 4 service classes  
✅ Complete documentation  
✅ Full integration with Phase 8 (Purchasing) & Phase 7 (Forecasting)  
✅ Production-ready code

---

## Timeline

**Week 17:** Database models, service layer  
**Week 18:** API routes, tests, documentation  

**Next Phase:** Phase 10 - Reports & Analytics (Weeks 19-20)

---

**Last Updated:** February 1, 2024
