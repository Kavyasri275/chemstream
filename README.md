
Multi-Agent De Novo Drug Discovery Platform for Dyslipidemia
An end-to-end automated platform that designs, screens, and validates novel molecular leads for heart health. This system leverages a Multi-Agent architecture orchestrated by LangGraph, utilizing Deep Learning and Cheminformatics to accelerate the lead optimization process.

🚀 Overview
The platform allows researchers to discover new drugs through a natural language interface. It automates the transition from raw chemical data to professional pharmacological reports by coordinating specialized AI agents.

🛠️ Tech Stack
Frontend & Backend
UI/UX: React.js (Dynamic, component-based dashboard)

API: FastAPI (High-performance, asynchronous Python backend)

Communication: Axios for seamless Frontend-Backend data exchange

![UI](./images/UI.png)

AI & Machine Learning
Orchestration: LangGraph (State management and agent coordination)

Language Model: Llama 3.3 (Intent routing and NL2Query translation)

Molecular Generation: GRU-based Recurrent Neural Network (RNN)

Property Prediction: Multi-Task GRU with Regression & Classification heads

Embeddings: ChemBERTa-zinc-base-v1 (768-dimensional molecular vectors)

Cheminformatics
Validation: RDKit (Lipinski's Rule of 5, MWT, LogP, HBA/HBD)


🤖 Multi-Agent Architecture
1. The Router (Llama 3.3)
Categorizes user input to distinguish between general inquiries and drug discovery tasks, ensuring efficient resource allocation.

2. The Architect (Generation Agent)
Uses a GRU RNN trained on standardized chemical data to generate 150+ novel SMILES strings.

Performance: Loss reduction from 0.6792 to 0.6283 over 25 epochs.

3. The Predictor (Screening Agent)
A Multi-Task Deep Learning model that assesses molecules across 7 dimensions:

Regression (MSE): Docking Score, QED, Synthetic Accessibility (SA).

Classification (BCE): PAINS, Brenk, SureChEMBL (Safety flags), and IC50 (Activity).

4. The Filter (Validator Agent)
Uses RDKit to enforce "Hard Chemistry" rules. It calculates Physicochemical properties and filters molecules based on Lipinski’s Rule of 5 to ensure oral bioavailability.

5. The Manager (Summarizer Agent)
Ranks leads using Multi-Objective Optimization (MPO) and generates a natural language scientific report explaining the pharmacological benefits of the Top leads.

🔑 Key Features
NL2Query: Translates plain English filters into precise Pandas math code for 100% accurate data retrieval.

Stateful Memory: LangGraph ensures zero data loss as molecules move through the pipeline.

Real-time Dashboard: Track the progress of each agent live through the React interface.

Scientific Accuracy: Combines AI "intuition" with deterministic chemical validation.



⚙️ Installation & Setup
Clone the Repository

Bash
git clone https://github.com/Kavyasri275/drug-discovery-agents.git
Backend Setup (FastAPI)

Bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
Frontend Setup (React)

Bash
cd frontend
npm install
npm start
📈 Future Scope
Integration of 3D Docking simulation directly into the pipeline.

Expanding the Multi-Task model to support oncology and neurodegenerative disease targets.

Implementing Reinforcement Learning (RL) for targeted molecular optimization.


# React + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react/README.md) uses [Babel](https://babeljs.io/) for Fast Refresh
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react-swc) uses [SWC](https://swc.rs/) for Fast Refresh
||||||| empty tree
=======

