# System Architecture Diagram

## High-Level Data Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                     AUTOMATED MARKET TRACKER                         │
│                       ETL Pipeline System                            │
└─────────────────────────────────────────────────────────────────────┘

                              START
                                │
                                ▼
                    ┌───────────────────────┐
                    │   Configuration       │
                    │   (config.py)         │
                    │   • Load .env         │
                    │   • Validate settings │
                    └───────────┬───────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────────────┐
│                         EXTRACTION PHASE                              │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │  src/extract.py                                              │    │
│  │  • CoinGeckoExtractor.fetch_prices()                        │    │
│  │  • Retry logic (3 attempts)                                 │    │
│  │  • Rate limiting                                             │    │
│  │  • Error handling                                            │    │
│  └────────────────────────┬────────────────────────────────────┘    │
│                            │                                          │
│         ┌──────────────────┴──────────────────┐                     │
│         ▼                                       ▼                     │
│  ┌─────────────┐                        ┌──────────────┐            │
│  │ CoinGecko   │                        │ Raw Data     │            │
│  │ API         │────JSON Response───────▶ Backup       │            │
│  │ /simple/    │                        │ (data/raw/)  │            │
│  │ price       │                        └──────────────┘            │
│  └─────────────┘                                                     │
└────────────────────────────┬──────────────────────────────────────────┘
                             │
                             ▼
                  Raw Data List[Dict]
                  [{asset_id, price, ...}]
                             │
                             ▼
┌───────────────────────────────────────────────────────────────────────┐
│                      TRANSFORMATION PHASE                             │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │  src/transform.py                                            │    │
│  │  • DataTransformer.clean_data()                             │    │
│  │  • Schema validation                                         │    │
│  │  • Remove duplicates                                         │    │
│  │  • Handle missing values                                     │    │
│  │  • Standardize types                                         │    │
│  │  • Convert timestamps to UTC                                 │    │
│  │  • Calculate threshold_met flags                             │    │
│  └────────────────────────┬────────────────────────────────────┘    │
│                            │                                          │
│                            ▼                                          │
│                 Load Historical Data                                 │
│                 from Database                                        │
│                            │                                          │
│                            ▼                                          │
│         Compare current vs historical prices                         │
│         If drop > threshold → threshold_met = TRUE                   │
└────────────────────────────┬──────────────────────────────────────────┘
                             │
                             ▼
                    Pandas DataFrame
                    (Cleaned & Validated)
                             │
                             ▼
┌───────────────────────────────────────────────────────────────────────┐
│                         LOADING PHASE                                 │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │  src/load.py                                                 │    │
│  │  • DatabaseLoader.upsert_data()                             │    │
│  │  • SQLAlchemy connection pooling                             │    │
│  │  • Transaction management                                    │    │
│  │  • ON CONFLICT DO UPDATE (upsert)                           │    │
│  └────────────────────────┬────────────────────────────────────┘    │
│                            │                                          │
│                            ▼                                          │
│         ┌──────────────────────────────────────┐                    │
│         │     PostgreSQL Database               │                    │
│         │  ┌─────────────────────────────────┐ │                    │
│         │  │  Table: asset_prices             │ │                    │
│         │  │  • id (PK, serial)              │ │                    │
│         │  │  • asset_id (varchar)           │ │                    │
│         │  │  • price (numeric)              │ │                    │
│         │  │  • volume_24h (numeric)         │ │                    │
│         │  │  • timestamp (timestamptz)      │ │                    │
│         │  │  • threshold_met (boolean)      │ │                    │
│         │  │  UNIQUE(asset_id, timestamp)    │ │                    │
│         │  └─────────────────────────────────┘ │                    │
│         │                                        │                    │
│         │  Indexes:                             │                    │
│         │  • idx_asset_timestamp               │                    │
│         │  • idx_threshold_met                 │                    │
│         └────────────────────────────────────────┘                    │
└────────────────────────────┬──────────────────────────────────────────┘
                             │
                             ▼
                    Check for Breaches
              (threshold_met == TRUE)
                             │
                    ┌────────┴────────┐
                    │                 │
                    ▼                 ▼
                 No Breaches      Breaches Found!
                    │                 │
                    │                 ▼
                    │    ┌────────────────────────┐
                    │    │   ALERTING PHASE       │
                    │    │  src/alerts.py         │
                    │    │  • AlertManager        │
                    │    │  • Create HTML email   │
                    │    │  • Send via SMTP       │
                    │    └────────┬───────────────┘
                    │             │
                    │             ▼
                    │    ┌────────────────────────┐
                    │    │   Email Alert          │
                    │    │  To: admin@email.com   │
                    │    │  🚨 Price Drop Alert   │
                    │    │  Bitcoin: -6.5%        │
                    │    └────────────────────────┘
                    │
                    └─────────────┬────────────────┘
                                  │
                                  ▼
                    ┌──────────────────────────┐
                    │  LOGGING & MONITORING     │
                    │  • logs/pipeline_*.log    │
                    │  • Execution stats        │
                    │  • Error tracking         │
                    └──────────────┬────────────┘
                                   │
                                   ▼
                         ┌─────────────────┐
                         │   END            │
                         │   Exit Code 0    │
                         └─────────────────┘


═══════════════════════════════════════════════════════════════════════
                         SUPPORTING COMPONENTS
═══════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────┐
│  Utilities (src/utils/)                                              │
│  ┌──────────────────┐    ┌──────────────────────────────────────┐  │
│  │  logger.py       │    │  config.py                           │  │
│  │  • setup_logger  │    │  • Config class                      │  │
│  │  • File handler  │    │  • get_db_connection_string()        │  │
│  │  • Console       │    │  • Environment variable management   │  │
│  │  • Rotation      │    │  • Validation                        │  │
│  └──────────────────┘    └──────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│  Orchestration (main.py)                                             │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  MarketTrackerPipeline                                       │   │
│  │  • setup()      → Initialize connections                    │   │
│  │  • extract()    → Call extraction module                    │   │
│  │  • transform()  → Call transformation module                │   │
│  │  • load()       → Call loading module                       │   │
│  │  • send_alerts()→ Call alerting module                      │   │
│  │  • cleanup()    → Close connections                         │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘

═══════════════════════════════════════════════════════════════════════
                            ERROR HANDLING
═══════════════════════════════════════════════════════════════════════

At Each Phase:
  Try:
    Execute phase logic
  Except Exception:
    • Log error details
    • Send error alert email
    • Roll back transaction (if in DB phase)
    • Return failure status
  Finally:
    • Close connections
    • Clean up resources

═══════════════════════════════════════════════════════════════════════
                         EXECUTION SCHEDULE
═══════════════════════════════════════════════════════════════════════

Manual:
  python main.py

Scheduled (Windows Task Scheduler):
  Trigger: Every 15 minutes
  Action: python.exe main.py
  
Scheduled (Python):
  schedule.every(15).minutes.do(pipeline.run)

═══════════════════════════════════════════════════════════════════════
```

## Component Interactions

```
    ┌──────────────┐
    │  main.py     │  ◄── Entry point
    └──────┬───────┘
           │
           ├──────────────────────────────────┐
           │                                   │
           ▼                                   ▼
    ┌─────────────┐                    ┌─────────────┐
    │ extract.py  │                    │ utils/      │
    │ • Fetch API │◄───────────────────│ • config.py │
    └──────┬──────┘                    │ • logger.py │
           │                            └─────────────┘
           ▼                                   ▲
    ┌──────────────┐                          │
    │ transform.py │──────────────────────────┤
    │ • Clean data │                          │
    └──────┬───────┘                          │
           │                                   │
           ▼                                   │
    ┌──────────────┐                          │
    │ load.py      │──────────────────────────┤
    │ • Save to DB │                          │
    └──────┬───────┘                          │
           │                                   │
           ▼                                   │
    ┌──────────────┐                          │
    │ alerts.py    │──────────────────────────┘
    │ • Send email │
    └──────────────┘
```

## Data Transformation Journey

```
Raw API Response (JSON)
    ↓
List[Dict]
    ↓ [clean_data()]
Pandas DataFrame (raw)
    ↓ [validate_schema()]
Validated DataFrame
    ↓ [handle_missing_values()]
Complete DataFrame
    ↓ [standardize_types()]
Type-safe DataFrame
    ↓ [standardize_timestamps()]
UTC-normalized DataFrame
    ↓ [calculate_threshold_flags()]
Enriched DataFrame
    ↓ [upsert_data()]
PostgreSQL Table
```

## File I/O Operations

```
INPUT                     PROCESS                  OUTPUT
─────────────────────────────────────────────────────────────
                          
API Endpoints ─────────▶  extract.py  ────────▶  data/raw/*.json
                                                  
Environment ───────────▶  config.py   ────────▶  Configuration
Variables (.env)                                  

data/raw/*.json ───────▶  transform.py ───────▶  data/processed/*.csv

Pandas DataFrame ──────▶  load.py     ───────▶  PostgreSQL
                                                  
PostgreSQL ────────────▶  alerts.py   ───────▶  Email (SMTP)

All Operations ────────▶  logger.py   ───────▶  logs/pipeline*.log
```
