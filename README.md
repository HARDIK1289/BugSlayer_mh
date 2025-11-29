# BugSlayer_mh

**BugSlayer_mh** is a monorepo developed for the Mumbai Hacks Hackathon. It houses two distinct AI systems focused on **Information Integrity**: verifying the truth of crisis events and analyzing the authenticity of growth metrics.

## 📂 Repository Overview

This repository is divided into two independent projects:

1.  **`crisis-verification/`**: An Autonomous Agentic AI for real-time misinformation detection.
2.  **`growth-analysis/`**: A Data Intelligence engine (GroundTruth) for detecting artificial amplification.

---

## 1. Crisis Verification Agent
**Location:** `/crisis-verification`

This system addresses the spread of misinformation during emergencies. Unlike standard fact-checkers that simply search keywords, this is an **Agentic AI** built on LangGraph. It autonomously plans verification strategies, loops back if evidence is insufficient, and cross-references multiple data points.

### System Architecture
The agent follows a **Think-Plan-Execute** loop:
1.  **Input Analysis:** Uses OCR and Gemini Vision to extract claims from screenshots, images, or text.
2.  **Claim Synthesis:** The LLM formulates a specific, verifiable hypothesis (e.g., "Verify if Mumbai Airport is flooded today").
3.  **Adaptive Planning:** The agent decides which tools to use. If an image is old, it triggers a Reverse Image Search. If a claim is breaking news, it triggers a Tavily Web Search.
4.  **Forensics & Reporting:** It aggregates evidence, calculates a credibility score (0-100), and generates a structured verdict.

**Key Capabilities:**
* Multimodal analysis (Images + Text).
* Visual forensics (Detecting recycled/old images).
* Autonomous decision loops (Self-correction).

---

## 2. Growth Analysis Engine (GroundTruth)
**Location:** `/growth-analysis`

This project focuses on data integrity within social metrics. In an era of bot farms and engagement manipulation, this engine analyzes datasets to distinguish between **organic virality** and **inorganic amplification**.

### How It Works
The system ingests raw engagement data and processes it through a Machine Learning pipeline:
1.  **Data Ingestion:** Parses complex user behavior and interaction datasets.
2.  **Vector Embedding:** Utilizes **ChromaDB** to convert textual and behavioral data into vector space.
3.  **Anomaly Detection:** Identifies semantic clusters that indicate coordinated inauthentic behavior (bot networks).
4.  **Integrity Scoring:** Assigns a "Ground Truth" score to metrics, filtering out noise and manipulation.

---

## 🛠️ Technology Stack

### Core AI & Data
* **LLM:** Google Gemini 2.0 Flash
* **Orchestration:** LangChain, LangGraph (Stateful Agents)
* **Vector DB:** ChromaDB
* **Computer Vision:** Pytesseract (OCR), SerpAPI (Reverse Search)

### Backend & Infrastructure
* **Language:** Python 3.10+
* **API Framework:** FastAPI
* **Search Tools:** Tavily API, Google Search API

### Frontend
* **Framework:** Next.js (React)
* **Styling:** Tailwind CSS
* **HTTP Client:** Axios

---

## 💻 Local Setup Instructions

Since this is a monorepo, you must run the projects independently.

### Setup: Crisis Verification Agent

**1. Backend**
```bash
cd crisis-verification/backend
python -m venv venv
# Windows: .\venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
