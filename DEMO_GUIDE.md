# Azure Agent Framework - Demo Guide

## 🎯 What We Achieved

### 1. **AI-Powered Multi-Agent Database Synchronization System**
- Built a complete AI orchestration framework using Azure OpenAI
- 5 specialized AI agents working together: Analyzer, DBSync, Optimizer, Reviewer, ConflictResolver
- Natural language interface for database operations

### 2. **Intelligent Bidirectional Sync Engine**
- **Cosmos DB ↔ SQL Server** synchronization
- Smart field-level comparison with case-insensitive matching
- Automatic detection of empty/missing fields
- Whitespace normalization and data type conversion
- Only updates empty fields - never overwrites existing data

### 3. **Advanced Conflict Detection & Resolution**
- **Fuzzy field matching** (75%+ similarity threshold)
- Detects naming conflicts: `DateOfBirth` vs `dataOfBirth`, `PhoneNumber` vs `phoneNumber`
- **AI-powered conflict analysis** with confidence scores
- Human-in-the-loop approval workflow
- Recommendations: sync, delete, rename, or keep conflicting fields

### 4. **Dynamic Parent-Child Relationship Sync** ✨ NEW
- Automatically detects relational data patterns
- Syncs **SQL child tables → Cosmos nested arrays**
- Works with ANY table: Memberships, Orders, Addresses, Transactions, etc.
- Smart foreign key detection (personId, customerId, orderId)
- No hardcoding - fully AI-driven and dynamic

### 5. **Modern Streamlit UI**
- **6 Interactive Tabs**:
  1. Natural Language Query - Talk to AI in plain English
  2. Manual Query & Compare - Run custom SQL/Cosmos queries
  3. Database Dashboard - View sync status and statistics
  4. Conflict Resolution - AI-powered conflict handling
  5. Architecture Overview - System documentation
  6. Sync History - Audit trail of all operations

### 6. **Smart Query Generation**
- AI analyzes user intent (conversational vs technical)
- Auto-discovers database schemas
- Generates safe, sanitized queries
- Handles table selection based on field mentions
- Understands parent-child relationships

### 7. **Robust Error Handling & Validation**
- Query safety review (blocks UPDATE/DELETE/DROP)
- SQL injection protection
- Type conversion for dates, decimals, None values
- Comprehensive logging and debugging

---

## 🎬 Demo Points

### **Demo 1: Natural Language Database Sync**
**What to show:**
- User says: *"Phone number is missing in Cosmos DB for ID 1004, sync from SQL"*
- AI automatically:
  - Generates queries for both databases
  - Compares data
  - Syncs empty `PhoneNumber` field
  - Shows success with updated field count

**Key highlight:** No SQL knowledge needed - just describe the problem!

---

### **Demo 2: Intelligent Conflict Detection**
**What to show:**
- Cosmos has `DateOfBirth` field (empty)
- SQL has `dataOfBirth` field (with value)
- System detects 90.91% similarity
- Flags as conflict instead of creating duplicate
- Shows in Conflict Resolution tab

**Key highlight:** Prevents data duplication from field naming inconsistencies

---

### **Demo 3: AI-Powered Conflict Resolution**
**What to show:**
1. Navigate to Conflict Resolution tab
2. Click "🤖 Analyze Conflicts with AI"
3. AI provides:
   - Recommended action (rename/sync/delete/keep)
   - Confidence score (0-100%)
   - Human-readable reasoning
4. User reviews and applies resolution
5. Conflict resolved automatically

**Key highlight:** AI recommends solutions, human approves - best of both worlds!

---

### **Demo 4: Dynamic Parent-Child Sync** ✨ NEW
**What to show:**
- User says: *"Membership is missing for ID 1004, sync from SQL"*
- AI automatically:
  - Detects `Memberships` table has `personId` foreign key
  - Queries `WHERE personId = 1004` (not membershipId!)
  - Transforms SQL records to Cosmos nested array format
  - Updates `Memberships` array in Person document

**Key highlight:** Handles relational data → document data transformation automatically!

---

### **Demo 5: Smart Field-Level Sync**
**What to show:**
- User mentions ONE missing field (e.g., phone)
- System syncs ALL empty fields in that record
- Shows: `PhoneNumber`, `dataOfBirth`, `Name` all updated
- Only touches empty fields - existing data untouched

**Key highlight:** Intelligent batch sync - one command, complete data fix!

---

### **Demo 6: Manual Query & Compare**
**What to show:**
1. Enter custom Cosmos query: `SELECT * FROM c WHERE c.id = "1004"`
2. Enter custom SQL query: `SELECT * FROM Person WHERE id = 1004`
3. Click Compare
4. Side-by-side normalized field view
5. Click Sync - automatic synchronization

**Key highlight:** Power users can still write custom queries with visual comparison!

---

### **Demo 7: Dashboard & Monitoring**
**What to show:**
- Database connection status (✅ Connected)
- Container/table names auto-discovered
- Real-time sync statistics
- Conflict count tracker
- Quick action buttons

**Key highlight:** Full visibility into system health and data status

---

## 🏆 Technical Achievements

### **AI & Machine Learning**
- ✅ Multi-agent orchestration with Azure OpenAI
- ✅ Natural language understanding (intent detection)
- ✅ Fuzzy string matching for conflict detection
- ✅ AI-powered decision recommendations
- ✅ Context-aware query generation

### **Database Integration**
- ✅ Azure Cosmos DB (SQL API)
- ✅ SQL Server (ODBC)
- ✅ Schema auto-discovery
- ✅ Type conversion & normalization
- ✅ Safe query sanitization

### **Smart Algorithms**
- ✅ Case-insensitive field matching
- ✅ Duplicate field detection (all case variations)
- ✅ Foreign key relationship inference
- ✅ Dynamic table name resolution
- ✅ Conflict aggregation & deduplication

### **User Experience**
- ✅ Conversational AI interface
- ✅ Real-time agent pipeline visualization
- ✅ Color-coded confidence levels
- ✅ One-click conflict resolution
- ✅ Comprehensive error messages

---

## 🎓 Use Cases Demonstrated

### **1. Data Migration**
*"Migrate customer records from SQL to Cosmos while preserving relationships"*

### **2. Data Synchronization**
*"Keep product inventory synchronized between e-commerce SQL DB and Cosmos NoSQL cache"*

### **3. Data Quality**
*"Find and fix field naming inconsistencies across databases"*

### **4. ETL Automation**
*"Transform relational SQL data (orders, memberships) into denormalized Cosmos documents"*

### **5. Database Modernization**
*"Move from legacy SQL schema to modern NoSQL document model"*

---

## 📊 Demo Flow (Recommended Order)

**5-Minute Quick Demo:**
1. **Natural Language Sync** (Demo 1) - 1 min
2. **Conflict Detection** (Demo 2) - 1 min
3. **AI Resolution** (Demo 3) - 2 min
4. **Dashboard Overview** (Demo 7) - 1 min

**15-Minute Full Demo:**
1. Introduction & Architecture (2 min)
2. Natural Language Sync (Demo 1) - 2 min
3. Conflict Detection (Demo 2) - 2 min
4. AI-Powered Resolution (Demo 3) - 3 min
5. Parent-Child Sync (Demo 4) - 3 min
6. Manual Query & Compare (Demo 6) - 2 min
7. Wrap-up & Q&A (1 min)

---

## 💡 Key Differentiators

**vs Traditional ETL Tools:**
- ❌ Traditional: Requires coding, configuration files, manual mapping
- ✅ Our Tool: Natural language, AI-driven, zero configuration

**vs Manual Database Scripts:**
- ❌ Manual: Error-prone, time-consuming, no conflict detection
- ✅ Our Tool: Automated, safe, intelligent conflict handling

**vs Simple Data Copy Tools:**
- ❌ Copy Tools: Overwrites data, no field matching, no validation
- ✅ Our Tool: Smart merge, fuzzy matching, preserves existing data

---

## 🚀 Future Enhancements (Optional to Mention)

- Real-time sync triggers
- Bulk operations (sync entire databases)
- Custom transformation rules
- Scheduled sync jobs
- Multi-database support (MongoDB, PostgreSQL, etc.)
- Export/import conflict resolution templates
- API endpoints for programmatic access

---

## 📝 Technical Stack

- **AI/ML**: Azure OpenAI (GPT-4), agent-framework library
- **Databases**: Azure Cosmos DB (SQL API), SQL Server
- **Backend**: Python 3.14, asyncio, pyodbc
- **Frontend**: Streamlit
- **Algorithms**: Fuzzy matching (difflib.SequenceMatcher)
- **Architecture**: Multi-agent orchestration, event-driven

---

*Last Updated: December 7, 2025*
