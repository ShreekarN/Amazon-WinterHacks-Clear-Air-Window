# Architecture

Clear Air Window is a software-only AWS application. Local development uses SQLite and demonstration fixtures.

```mermaid
flowchart TD
    A[OpenAQ API v3] --> D[Ingestion Lambda]
    B[Open-Meteo Air Quality API] --> D
    C[EventBridge Scheduled Rules] --> D
    D --> E[DynamoDB]
    C --> F[Forecast Evaluation Lambda]
    E --> F
    F --> E
    G[React Frontend on Amplify] --> H[Lambda Function URL]
    H --> I[FastAPI Recommendation Lambda]
    I --> E
    I --> A
    I --> B
    I --> J[Activity Window Engine]
    I --> K[Historical Pattern Engine]
    I --> L[Recovery Detection Engine]
    I --> M[Data Reliability Engine]
    I --> N[Forecast Evaluation Results]
    J --> O[Combined Recommendation]
    K --> O
    L --> O
    M --> O
    N --> O
    O --> G
```
