# Quick Start Guide

## Running the New Modular Application

### Step 1: Navigate to Project Directory
```powershell
cd c:\Dk\Az_Agent_Framework
```

### Step 2: Verify Environment Variables
Ensure your `.env` file contains all required variables:
```env
# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=your_endpoint
AZURE_OPENAI_API_KEY=your_api_key
AZURE_OPENAI_DEPLOYMENT=your_deployment_name

# Cosmos DB Configuration
COSMOS_ENDPOINT=your_cosmos_endpoint
COSMOS_KEY=your_cosmos_key
COSMOS_DATABASE=your_database_name

# SQL Server Configuration
SQL_SERVER=your_server_name
SQL_DATABASE=your_database_name
SQL_USERNAME=your_username
SQL_PASSWORD=your_password
```

### Step 3: Run the Application
```powershell
streamlit run src/ui/app.py
```

### Step 4: Test the Application

#### Test Database Connections
1. Click the sidebar
2. Click "🔄 Test Connections"
3. Verify both databases show green checkmarks

#### Test Natural Language Sync
1. Go to "💬 Natural Language Sync" tab
2. Try: `Hi, how are you?` (conversational)
3. Try: `Address is missing in SQL for ID 4, get it from Cosmos` (sync)

#### Test Manual Queries
1. Go to "🔍 Manual Query & Compare" tab
2. Execute Cosmos query: `SELECT * FROM c WHERE c.id = "4"`
3. Execute SQL query: `SELECT * FROM Person WHERE id = 4`
4. Click "🔄 Synchronize Databases"

#### Check History
1. Go to "📜 Sync History" tab
2. View all sync operations

#### View Dashboard
1. Go to "📊 Dashboard" tab
2. See metrics and analytics

#### Read Documentation
1. Go to "📚 About & Architecture" tab
2. Learn about the system architecture

## Troubleshooting

### Import Errors
**Error:** `ModuleNotFoundError: No module named 'src'`

**Fix:** Ensure you're running from the project root:
```powershell
cd c:\Dk\Az_Agent_Framework
streamlit run src/ui/app.py
```

### Missing Dependencies
**Error:** `ModuleNotFoundError: No module named 'streamlit'`

**Fix:** Install dependencies:
```powershell
pip install -r requirements.txt
```

### Database Connection Issues
**Error:** Connection timeout or authentication failed

**Fix:** 
1. Verify `.env` file has correct credentials
2. Check network connectivity
3. Verify firewall settings allow connections

### Environment Variable Errors
**Error:** `ValueError: Missing required environment variable`

**Fix:** Check your `.env` file contains all required variables (see Step 2)

## Features to Try

### 🤖 AI-Powered Sync
- Natural language interface
- Multi-agent pipeline visualization
- Automatic query generation
- Safety validation

### 🔍 Manual Operations
- Direct database queries
- Side-by-side comparison
- Manual synchronization control

### 📊 Monitoring
- Sync history tracking
- Success rate metrics
- Recent activity feed
- Detailed sync records

### 📚 Documentation
- System architecture diagrams
- Agent role explanations
- Security architecture
- Common use cases

## Quick Tips

1. **Be Specific:** Include record IDs in sync requests
2. **Check History:** Review past syncs in the History tab
3. **Test Connections:** Always test connections before syncing
4. **Review Results:** Check the Dashboard for analytics

## Need Help?

See the full documentation:
- `README.md` - Complete setup guide
- `MIGRATION_GUIDE.md` - Migration from old structure
- `REFACTORING_PROGRESS.md` - Project status

## Success! 🎉

You're now running the professional, modular version of the database sync tool with:
- ✅ Clean architecture
- ✅ Proper logging
- ✅ Centralized configuration
- ✅ Testable components
- ✅ Production-ready code

Enjoy your refactored application!
