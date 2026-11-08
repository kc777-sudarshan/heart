# System Architecture & Diagrams

This document contains the four diagrams typically required in a final-year
project report: **System Architecture**, **Data Flow Diagram (DFD)**,
**Use Case Diagram**, and **ER Diagram**. All are written in
[Mermaid](https://mermaid.js.org/) syntax — they render automatically on
GitHub, GitLab, VS Code (with the Mermaid extension), and most Markdown
viewers. If your viewer doesn't render Mermaid, paste any block into
https://mermaid.live to see it visually.

---

## 1. System Architecture Diagram

Shows the three logical tiers (Presentation, Application/Logic, Data) and how
they communicate.

```mermaid
flowchart TB
    subgraph Client["Presentation Tier (Browser)"]
        A1[HTML / CSS / Bootstrap Pages]
        A2[JavaScript - fetch API calls]
    end

    subgraph Server["Application Tier (Flask Server)"]
        B1[Flask Routes / Views]
        B2[REST API - /api/predict, /api/metrics]
        B3[Auth Layer - Werkzeug password hashing + session]
        B4[ML Service - loads model.pkl + scaler.pkl]
        B5[PDF Report Generator - ReportLab]
    end

    subgraph MLPipeline["Offline ML Pipeline (trained once, reused every request)"]
        C1[Raw Dataset - heart.csv]
        C2[Preprocessing - cleaning, scaling]
        C3[5 Trained Models - LR, DT, RF, SVM, KNN]
        C4[Best Model Selection]
        C5[(best_model.pkl / scaler.pkl / metrics.json)]
    end

    subgraph DataTier["Data Tier"]
        D1[(SQLite / MySQL Database)]
        D2[users table]
        D3[predictions table]
    end

    A1 <--> A2
    A2 -- HTTP GET/POST --> B1
    B1 --> B2
    B1 --> B3
    B2 --> B4
    B2 --> D1
    B1 --> B5
    B3 --> D1
    D1 --> D2
    D1 --> D3

    C1 --> C2 --> C3 --> C4 --> C5
    C5 -. loaded at startup .-> B4
```

**Key points to mention in a viva:**
- The ML pipeline runs **offline** (`ml/train_model.py`), producing artifacts
  that the Flask app loads once at startup — predictions in production are
  therefore fast (no retraining per request).
- Flask acts as both the web server (serving HTML pages) and a REST API
  provider (`/api/predict`, `/api/metrics`) consumed by the frontend
  JavaScript via `fetch()`.

---

## 2. Data Flow Diagram (DFD) — Level 1

```mermaid
flowchart LR
    User((User))
    Form[Prediction Form]
    API[/Flask REST API\]
    Validate[Validation & Type Casting]
    Scaler[[StandardScaler]]
    Model[[Best ML Model]]
    DB[(Database)]
    Result[Result + Recommendation]

    User -- 1: Enters 13 health parameters --> Form
    Form -- 2: JSON payload --> API
    API -- 3: raw values --> Validate
    Validate -- 4: validated values --> Scaler
    Scaler -- 5: scaled feature vector --> Model
    Model -- 6: prediction + probability --> Result
    API -- 7: stores record --> DB
    Result -- 8: JSON response --> Form
    Form -- 9: Low/High Risk + confidence % --> User
    DB -- 10: history on request --> User
```

---

## 3. Use Case Diagram

```mermaid
flowchart TB
    Guest((Guest))
    User((Registered User))

    subgraph System["Heart Disease Prediction System"]
        UC1([Register Account])
        UC2([Login / Logout])
        UC3([Enter Health Parameters])
        UC4([Get Risk Prediction])
        UC5([View Prediction History])
        UC6([Delete a Prediction Record])
        UC7([Download PDF Report])
        UC8([View Dashboard & Charts])
        UC9([Update Profile])
        UC10([Delete Account])
        UC11([View Model Accuracy / About Page])
    end

    Guest --> UC1
    Guest --> UC2
    Guest --> UC11
    User --> UC2
    User --> UC3 --> UC4
    User --> UC5 --> UC6
    User --> UC5 --> UC7
    User --> UC8
    User --> UC9
    User --> UC10
    User --> UC11
```

---

## 4. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ PREDICTIONS : "makes"

    USERS {
        int id PK
        string full_name
        string email UK
        string password_hash
        int age
        string gender
        datetime created_at
    }

    PREDICTIONS {
        int id PK
        int user_id FK
        int age
        int sex
        int cp
        int trestbps
        int chol
        int fbs
        int restecg
        int thalach
        int exang
        float oldpeak
        int slope
        int ca
        int thal
        int prediction
        float confidence
        string model_used
        datetime created_at
    }
```

**Relationship:** One `USER` can have many `PREDICTIONS` (one-to-many),
enforced with a foreign key (`predictions.user_id -> users.id`) and
`ON DELETE CASCADE` so deleting an account also removes that user's history.
