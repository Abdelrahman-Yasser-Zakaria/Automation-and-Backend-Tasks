# ABM-Tasks: Automated Browser Manipulation & System Architecture

## Project Overview
**ABM-Tasks** is a comprehensive collection of Python scripts and documentation demonstrating advanced browser automation, web scraping, and CAPTCHA bypass techniques using Playwright. The repository is divided into specific tasks that tackle complex challenges in modern web automation, such as evading bot detection, intercepting network requests, and scraping highly obfuscated DOM structures. Additionally, it includes a scalable backend system architecture design for handling distributed automated tasks.

### Key Features
*   **Minimal Stealth CAPTCHA Bypass (Task 1):** Successfully resolves Cloudflare Turnstile challenges by applying a minimal stealth configuration and bypassing legacy headless detection using Chromium's `--headless=new` mode.
*   **Network Request Interception (Task 2):** Blocks Cloudflare Turnstile scripts from loading at the network level and programmatically injects a pre-solved token directly into the DOM to bypass frontend CAPTCHA execution entirely.
*   **Advanced DOM Scraping (Task 3):** Simulates human visual perception using `document.elementFromPoint()` in JavaScript to pierce through complex DOM obfuscation (stacked elements via z-index) to scrape only truly visible images and text instructions.
*   **Scalable Architecture Design (Task 4):** A highly available, asynchronous system architecture utilizing FastAPI, Celery, RabbitMQ, and PostgreSQL designed for distributed task processing and robust monitoring.

## System Design Diagram
The following Mermaid diagram outlines the highly available, scalable backend architecture for processing automated tasks asynchronously (as detailed in Task 4).

```mermaid
graph TD
    %% Client & API Gateway
    Client([Client / Frontend]) --> API_Gateway[API Gateway / Load Balancer]

    %% Microservices (FastAPI)
    subgraph FastAPI_Microservices [FastAPI Microservices Cluster]
        API_Gateway --> ServiceA[Service A]
        API_Gateway --> ServiceB[Service B]
        API_Gateway --> ServiceC[Service C]
    end

    %% Message Broker
    subgraph Message_Queue [Message Broker]
        ServiceA -- Publish Tasks --> RMQ((RabbitMQ Cluster))
        ServiceB -- Publish Tasks --> RMQ
        ServiceC -- Publish Tasks --> RMQ
    end

    %% Worker Nodes (Celery)
    subgraph Worker_Nodes [Celery Worker Cluster - Horizontal Scaling]
        RMQ -- Consume Tasks --> Worker1[Worker Node 1]
        RMQ -- Consume Tasks --> Worker2[Worker Node 2]
        RMQ -- Consume Tasks --> WorkerN[Worker Node N]
    end

    %% Databases
    subgraph Databases [Data Storage]
        FastAPI_Microservices --> PG_Primary[(PostgreSQL Primary)]
        Worker1 --> PG_Primary
        Worker2 --> PG_Primary
        WorkerN --> PG_Primary

        PG_Primary -. Replication .-> PG_Replica[(PostgreSQL Replica)]
    end

    %% Monitoring Stack
    subgraph Monitoring_Stack [Monitoring & Logging Stack]
        Prometheus[Prometheus]
        Grafana[Grafana]
        ELK[ELK / Loki Stack]

        Prometheus --> Grafana
    end

    %% Monitoring Integration Points
    FastAPI_Microservices -. Metrics / Health .-> Prometheus
    Worker_Nodes -. Metrics / Load .-> Prometheus
    RMQ -. Queue Depth / Health .-> Prometheus
    PG_Primary -. DB Metrics .-> Prometheus

    FastAPI_Microservices -. Error Logging .-> ELK
    Worker_Nodes -. Error Logging .-> ELK

    %% Failover & Recovery Mechanisms
    classDef failover stroke:#f00,stroke-dasharray: 5 5;
    
    API_Gateway -. Failover .-> Standby_Gateway[Standby API Gateway]:::failover
    PG_Primary -. Failover .-> PG_Replica:::failover
    RMQ -. Mirrored Queues .-> RMQ_Node2((RabbitMQ Node 2)):::failover
```

## Directory Structure

```text
.
├── Task1-Stealth-Assessment/
│   ├── script.py                 # Cloudflare Turnstile bypass script
│   ├── script_explanation.md     # Detailed technical explanation
│   ├── cf-page.html              # Target HTML cache/reference
│   └── AI/                       # AI generated assets and prompts
├── Task2-Network-Interception/
│   ├── script.py                 # Network blocking and token injection script
│   ├── script_explanation.md     # Interception workflow explanation
│   ├── .env                      # Environment file holding CF_TURNSTILE_TOKEN
│   └── AI/                       # AI generated assets and prompts
├── Task3-DOM-Scraping/
│   ├── script.py                 # Advanced raycasting DOM scraper
│   ├── script_explanation.md     # Explanation of DOM obfuscation bypass
│   ├── allimages.json            # Output of all DOM images (hidden and visible)
│   ├── visible_images_only.json  # Output of truly visible images
│   └── AI/                       # AI generated assets and prompts
└── Task4-System-Diagram/
    ├── architecture_diagram.md   # Markdown architecture overview
    └── diagram-image.png         # Rendered architecture diagram
```

## Technologies & Tools
*   **Language:** Python 3.10+
*   **Browser Automation:** [Playwright for Python](https://playwright.dev/python/) (`playwright`)
*   **Bot Evasion:** `playwright-stealth`
*   **Environment Management:** `python-dotenv`
*   **Architectural Components (Conceptual):** FastAPI, RabbitMQ, Celery, PostgreSQL, Prometheus, Grafana, ELK Stack

## Getting Started

Follow these instructions to set up the project locally and run the automation scripts.

### 1. Clone the Repository
```bash
git clone https://github.com/Abdelrahman-Yasser-Zakaria/Automation-and-Backend-Tasks.git
cd Automation-and-Backend-Tasks
```

### 2. Set Up a Virtual Environment (Recommended)
It is highly recommended to isolate the project dependencies using a virtual environment.
```bash
# Create the virtual environment
python -m venv venv

# Activate on Linux/macOS
source venv/bin/activate

# Activate on Windows
venv\Scripts\activate
```

### 3. Install Dependencies
Install the required Python packages:
```bash
pip install playwright playwright-stealth python-dotenv
```

### 4. Install Playwright Browsers
Playwright requires its own specific browser binaries to run:
```bash
playwright install chromium
```

### 5. Configuration (For Task 2)
Task 2 requires a valid Cloudflare Turnstile token to inject. Create a `.env` file inside the `Task2-Network-Interception` directory and add a fresh token:
```bash
cd Task2-Network-Interception
echo "CF_TURNSTILE_TOKEN=your_valid_token_here" > .env
cd ..
```

### 6. Run the Scripts
Execute the individual tasks from the project root:

**Task 1: Stealth Assessment**
```bash
python Task1-Stealth-Assessment/script.py
```

**Task 2: Network Interception**
*(Ensure `.env` is configured with a valid token first)*
```bash
python Task2-Network-Interception/script.py
```

**Task 3: DOM Scraping**
```bash
python Task3-DOM-Scraping/script.py
```
*(This will generate `allimages.json` and `visible_images_only.json` in the Task 3 directory).*
