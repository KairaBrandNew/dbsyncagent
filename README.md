# AI-Powered Database Synchronization Tool

🔄 **Intelligent database synchronization between Azure Cosmos DB and SQL Server using multi-agent AI orchestration.**

## Features

- ✨ **Natural Language Interface** - Describe sync issues in plain English
- 🤖 **Multi-Agent AI** - 5 specialized AI agents working together
- 🔐 **Safety First** - Multi-layer query validation and approval
- 📊 **Bi-directional Sync** - Automatic data synchronization between databases
- 📈 **Dashboard & Analytics** - Track sync operations and success rates
- 🎯 **Transparent Workflow** - See exactly what each agent does

## Architecture

The system uses a 5-agent pipeline:

1. **🔍 Analyzer Agent** - Analyzes issues and identifies actions
2. **🔄 DBSync Agent** - Plans data retrieval strategy
3. **⚡ Optimizer Agent** - Generates optimized database queries
4. **✅ Reviewer Agent** - Validates query safety
5. **🚀 Python Executor** - Executes approved queries and syncs data

## Quick Start

### Prerequisites

- Python 3.10+
- Azure Cosmos DB account
- SQL Server instance
- Azure OpenAI API access

### Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd Az_Agent_Framework
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   
   Create a `.env` file in the root directory:
   ```env
   # Azure OpenAI
   AZURE_OPENAI_ENDPOINT=https://your-endpoint.openai.azure.com/
   AZURE_OPENAI_API_KEY=your-api-key
   AZURE_OPENAI_DEPLOYMENT=your-deployment-name
   AZURE_OPENAI_API_VERSION=2024-02-15-preview
   
   # Cosmos DB
   COSMOS_URI=https://your-cosmos.documents.azure.com:443/
   COSMOS_KEY=your-cosmos-key
   COSMOS_DB=your-database-name
   
   # SQL Server
   SQL_SERVER=your-server.database.windows.net
   SQL_DATABASE=your-database-name
   SQL_USERNAME=your-username
   SQL_PASSWORD=your-password
   SQL_DRIVER=ODBC Driver 17 for SQL Server
   SQL_TRUSTED_CONNECTION=no
   SQL_TABLE=your-table-name
   ```

5. **Run the application:**
   ```bash
   streamlit run src/ui/app.py
   ```

6. **Open your browser:**
   Navigate to `http://localhost:8501`

## Usage

### Natural Language Sync

1. Go to the **Natural Language Sync** tab
2. Describe your sync issue in plain English:
   - "Address is missing in SQL for ID 4, get it from Cosmos"
   - "Sync customer name from SQL to Cosmos for ID 10"
3. Click **Analyze & Sync**
4. Watch the AI agents work through the pipeline
5. Review results and sync summary

### Manual Query & Compare

1. Go to the **Manual Query & Compare** tab
2. Write custom Cosmos DB and SQL queries
3. Execute queries to view results side-by-side
4. Click **Synchronize Databases** to sync manually

### Monitor Operations

- **Sync History** - View all past sync operations
- **Dashboard** - See analytics and success rates
- **About & Architecture** - Learn about the system design

## Project Structure

```
Az_Agent_Framework/
├── config/              # Configuration and settings
│   ├── settings.py
│   └── constants.py
├── src/
│   ├── agents/         # AI agent definitions
│   │   └── orchestrator.py
│   ├── database/       # Database clients
│   │   ├── cosmos_client.py
│   │   ├── sql_client.py
│   │   └── sync_engine.py
│   ├── utils/          # Utility functions
│   │   ├── type_converter.py
│   │   ├── validators.py
│   │   └── logger.py
│   └── ui/             # Streamlit UI
│       ├── app.py
│       └── components/
├── tests/              # Unit tests
├── .env                # Environment variables (not in git)
├── .gitignore
├── requirements.txt
└── README.md
```

## Safety & Security

- ✅ AI agents have **NO direct database access**
- ✅ All queries reviewed by **Reviewer Agent**
- ✅ Dangerous operations (DROP, DELETE without WHERE) are **blocked**
- ✅ **Multi-layer validation** before execution
- ✅ Complete **audit trail** of all operations

## Technology Stack

- **AI**: Azure OpenAI (GPT-4)
- **Databases**: Azure Cosmos DB, SQL Server
- **UI**: Streamlit
- **Backend**: Python 3.10+, asyncio
- **SDKs**: azure-cosmos, pyodbc, agent-framework

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

[Your License Here]

## Support

For issues and questions, please create an issue in the repository.

---

**Built with Azure OpenAI Multi-Agent Framework** 🤖
