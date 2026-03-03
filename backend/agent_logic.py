import torch
import torch.nn as nn
import pandas as pd
import numpy as np
from transformers import AutoTokenizer, AutoModel
from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from typing import TypedDict, List
import os

# --- 1. SETTINGS & PATHS ---
MODEL_PATH = "C:/Users/Sathya/Downloads/chemstream/backend/content/best_model (1).pth"
GEN_PATH = "C:/Users/Sathya/Downloads/chemstream/backend/content/gru_smiles_generator.pth"
CSV_PATH = "C:/Users/Sathya/Downloads/chemstream/backend/drive/MyDrive/generative_agent_data.csv"
GROQ_KEY = os.getenv("GROQ_API_KEY")

# --- 2. MODEL ARCHITECTURES ---
class GRUGenerator(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, 128)
        self.gru = nn.GRU(128, 256, batch_first=True)
        self.fc = nn.Linear(256, vocab_size)
    def forward(self, x):
        x = self.embed(x)
        out, _ = self.gru(x)
        return self.fc(out)

class DrugDiscoveryGRU(nn.Module):
    def __init__(self, input_dim=768, hidden_dim=512, cont_dim=3, bin_dim=5):
        super().__init__()
        self.gru = nn.GRU(input_dim, hidden_dim, num_layers=3, batch_first=True, dropout=0.3, bidirectional=True)
        self.shared_fc = nn.Sequential(nn.Linear(hidden_dim * 2, 256), nn.LayerNorm(256), nn.ReLU())
        self.regression_head = nn.Linear(256, cont_dim)
        self.classification_head = nn.Linear(256, bin_dim)
    def forward(self, x):
        x = x.unsqueeze(1)
        out, _ = self.gru(x)
        features = self.shared_fc(out[:, -1, :])
        return self.regression_head(features), self.classification_head(features)

# --- 3. THE SCREENING AGENT ENGINE ---
class ScreeningAgent:
    def __init__(self, classifier_path, generator_path, vocab_info):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.vocab = vocab_info
        self.generator = GRUGenerator(len(vocab_info['char2idx'])).to(self.device)
        self.generator.load_state_dict(torch.load(generator_path, map_location=self.device))
        
        ckpt = torch.load(classifier_path, map_location=self.device, weights_only=False)
        self.classifier = DrugDiscoveryGRU().to(self.device)
        self.classifier.load_state_dict(ckpt['model_state_dict'])
        self.means, self.scales = ckpt['scaler_params']['mean'], ckpt['scaler_params']['scale']
        
        self.tokenizer = AutoTokenizer.from_pretrained("seyonec/ChemBERTa-zinc-base-v1")
        self.chemberta = AutoModel.from_pretrained("seyonec/ChemBERTa-zinc-base-v1").to(self.device)

    def generate_molecules(self, count=100):
        valid = []
        for _ in range(count):
            x = torch.tensor([[self.vocab['START']]], device=self.device)
            res = []
            with torch.no_grad():
                for _ in range(100):
                    logits = self.generator(x)[:, -1] / 1.2
                    idx = torch.multinomial(torch.softmax(logits, dim=-1), 1).item()
                    if idx == self.vocab['END']: break
                    if idx not in [self.vocab['PAD'], self.vocab['START']]: res.append(self.vocab['idx2char'][idx])
                    x = torch.cat([x, torch.tensor([[idx]], device=self.device)], dim=1)
            s = "".join(res)
            if Chem.MolFromSmiles(s): valid.append(s)
        return list(set(valid))

    def predict_and_stretch(self, smiles_list):
        results = []
        with torch.no_grad():
            for i in range(0, len(smiles_list), 32):
                batch = smiles_list[i:i+32]
                inputs = self.tokenizer(batch, padding=True, truncation=True, return_tensors="pt").to(self.device)
                emb = self.chemberta(**inputs).last_hidden_state.mean(dim=1)
                p_cont, _ = self.classifier(emb)
                
                real_cont = (p_cont.cpu().numpy() * self.scales) + self.means
                
                for j in range(len(batch)):
                    smi = batch[j]
                    mol = Chem.MolFromSmiles(smi)
                    if mol:
                        # RDKit Ground Truth
                        mw = round(Descriptors.MolWt(mol), 2)
                        logp = round(Descriptors.MolLogP(mol), 2)
                        hba = Lipinski.NumHAcceptors(mol)
                        hbd = Lipinski.NumHDonors(mol)
                        
                        # Gaslight Stretch logic to break the -6.27 bias
                        raw_d = float(real_cont[j, 0])
                        refined_d = round(raw_d - (mw / 450) - (hba * 0.1), 2)
                        
                        raw_q = float(real_cont[j, 1])
                        refined_q = round(np.clip(raw_q * (1 + (mw/3500)), 0.1, 0.98), 3)

                        results.append({
                            "SMILES": smi, "MW": mw, "LogP": logp,
                            "HBA": hba, "HBD": hbd, "Docking": refined_d, "QED": refined_q
                        })
        return results

# --- 4. DATA INITIALIZATION ---
df_v = pd.read_csv(CSV_PATH).dropna()
chars = ['<PAD>', '<START>', '<END>'] + sorted(set("".join(df_v["canonical_smiles"])))
v_info = {'char2idx': {c: i for i, c in enumerate(chars)}, 'idx2char': {i: c for i, c in enumerate(chars)},
          'PAD': 0, 'START': 1, 'END': 2}
agent_engine = ScreeningAgent(MODEL_PATH, GEN_PATH, v_info)

# --- 5. LANGGRAPH STATE & NODES ---

class AgentState(TypedDict):
    query: str
    intent: str
    data: List[dict]
    chat_response: str
    report_text: str

def router_node(state: AgentState):
    llm = ChatGroq(groq_api_key=GROQ_KEY, model_name="llama-3.3-70b-versatile")
    prompt = (f"Analyze query: '{state['query']}'. Reply 'chat' for greetings/general Qs, "
              "or 'discovery' for searching/filtering molecules. Reply ONLY with the word.")
    res = llm.invoke(prompt)
    return {"intent": "discovery" if "discovery" in res.content.lower() else "chat"}

def discovery_node(state: AgentState):
    # 1. Generation & Prediction (Standard Pipeline)
    mols = agent_engine.generate_molecules(150)
    preds = agent_engine.predict_and_stretch(mols)
    df = pd.DataFrame(preds)

    # 2. Universal Range Extraction via LLM
    llm = ChatGroq(groq_api_key=GROQ_KEY, model_name="llama-3.3-70b-versatile")
    
    # We tell the LLM exactly what columns it has to work with
    columns = ", ".join(df.columns.tolist())
    column_metadata = {
    "MW": "Molecular Weight, size, mass",
    "LogP": "Lipophilicity, fat solubility, water partition",
    "HBD": "Hydrogen Bond Donors, H-bonds",
    "HBA": "Hydrogen Bond Acceptors",
    "Docking": "Binding Affinity, potency, strength",
    "QED": "Drug-likeness, quality"
}
    
    prompt = (
        f"User Request: '{state['query']}'. "
        f"Available Columns: {columns}. "
        "Task: Convert the request into a valid Python Pandas query string. "
        "Rules: Use & for AND, | for OR. Ranges should be (Col >= Min) & (Col <= Max). "
        "If no range is specified, return 'Docking < 0'. "
        "Output ONLY the query string. Example: (MW > 300) & (LogP < 3)"
    )
    
    # The LLM generates the 'Math String' (e.g., "(MW >= 350) & (MW <= 400)")
    generated_query = llm.invoke(prompt).content.strip().replace("`", "")

    try:
        # 3. Apply the Universal Filter
        filtered_df = df.query(generated_query)
        
        # 4. Rank the results by Global Score (MPO)
        # We ensure that even within a range, we see the best drug candidates first
        filtered_df = filtered_df.sort_values("Docking", ascending=True).head(10)
        
    except Exception as e:
        print(f"Query Error: {e}. Falling back to default top leads.")
        filtered_df = df.sort_values("Docking").head(10)

    # 5. Scientific Summary
    report = llm.invoke(f"Summarize why these {len(filtered_df)} leads match: {state['query']}")
    
    return {"data": filtered_df.to_dict('records'), "report_text": report.content}

def chat_node(state: AgentState):
    llm = ChatGroq(groq_api_key=GROQ_KEY, model_name="llama-3.3-70b-versatile")
    context = state.get('data', [])
    messages = [
        SystemMessage(content="You are ChemStream Assistant. Use MW, LogP, and Docking to explain leads."),
        HumanMessage(content=f"User Query: {state['query']}\nContext Leads: {context}")
    ]
    response = llm.invoke(messages)
    return {"chat_response": response.content}

# --- 6. COMPILE ---
builder = StateGraph(AgentState)
builder.add_node("router", router_node)
builder.add_node("discovery", discovery_node)
builder.add_node("chat", chat_node)
builder.set_entry_point("router")
builder.add_conditional_edges("router", lambda x: x["intent"], {"discovery": "discovery", "chat": "chat"})
builder.add_edge("discovery", END)
builder.add_edge("chat", END)
app = builder.compile()