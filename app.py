import os
from pathlib import Path
from functools import lru_cache
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Literal
from agent import IncidentAgent
from security import DemoSecurity

load_dotenv()
app = FastAPI(title='AegisOps AI')
app.add_middleware(DemoSecurity)

@app.get('/health')
def health():
    return {'status': 'ok'}

class Incident(BaseModel):
    incident: str = Field(min_length=10, max_length=12000)
    use_memory: bool = True

class Feedback(BaseModel):
    incident_id: str = Field(min_length=1,max_length=100)
    incident: str = Field(min_length=10,max_length=12000)
    cause: str = Field(min_length=2,max_length=3000)
    fix: str = Field(min_length=2,max_length=3000)
    outcome: Literal['resolved','failed','partially resolved']

@lru_cache(maxsize=1)
def get_agent():
    from hindsight_client import Hindsight
    from groq import Groq
    if not os.getenv('HINDSIGHT_API_KEY') or not os.getenv('GROQ_API_KEY'):
        raise HTTPException(503, 'Set HINDSIGHT_API_KEY and GROQ_API_KEY in .env first.')
    memory = Hindsight(base_url=os.getenv('HINDSIGHT_API_URL','https://api.hindsight.vectorize.io'), api_key=os.environ['HINDSIGHT_API_KEY'])
    bank = os.getenv('HINDSIGHT_BANK_ID','aegisops-demo')
    return IncidentAgent(memory, Groq(api_key=os.environ['GROQ_API_KEY']), bank, os.getenv('GROQ_MODEL','openai/gpt-oss-120b'))

@app.get('/')
def home():
    return FileResponse(Path(__file__).with_name('index.html'))

@app.post('/api/setup')
def setup():
    try:
        agent=get_agent()
        agent.memory.create_bank(bank_id=agent.bank,name='AegisOps incident memory')
        return {'bank':agent.bank}
    except HTTPException: raise
    except Exception as e: raise HTTPException(502, f'Bank setup failed ({type(e).__name__}). Check credentials and whether the bank already exists.') from e

@app.post('/api/analyze')
def analyze(body: Incident):
    try: return get_agent().analyze(body.incident,body.use_memory)
    except HTTPException: raise
    except Exception as e: raise HTTPException(502, f'Analysis failed ({type(e).__name__}). Check keys, credits, bank and provider status.') from e

@app.post('/api/learn')
def learn(body: Feedback):
    try: return get_agent().learn(**body.model_dump())
    except HTTPException: raise
    except Exception as e: raise HTTPException(502, f'Retain failed ({type(e).__name__}). Check keys, credits and bank.') from e
