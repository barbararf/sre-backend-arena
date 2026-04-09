import os
import asyncio
import zlib
import time
from typing import Dict, Any
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Response
from prometheus_fastapi_instrumentator import Instrumentator
import httpx

# 1. Carregamento das Configurações
load_dotenv()
HP_API_URL = os.getenv("HP_API_URL")
APP_PORT = int(os.getenv("APP_PORT", 8000))
API_TIMEOUT = float(os.getenv("API_TIMEOUT", 20.0))

app = FastAPI(title="Wizard Intelligence Network - SRE Edition")

# 2. Estrutura de Cache (Hash-Table)
# O(1) de busca: essencial para bater 10k RPS
cache_bruxos: Dict[str, Dict[str, Any]] = {}
app_ready = False 

# Ativa métricas para o Prometheus (Monitoramento)
Instrumentator().instrument(app).expose(app)

# 3. Lógica de População de Dados
def calcular_power_score(name: str) -> int:
    """Gera um score fixo baseado no nome (Zero custo de CPU em runtime)"""
    return (zlib.adler32(name.encode()) % 100) + 1

async def sincronizar_ministerio():
    """Baixa os dados uma única vez e prepara o cache"""
    global cache_bruxos, app_ready
    
    async with httpx.AsyncClient() as client:
        try:
            print(f"🔮 Sincronizando com: {HP_API_URL}")
            response = await client.get(HP_API_URL, timeout=API_TIMEOUT)
            response.raise_for_status()
            dados = response.json()

            # Criamos a Hash-Table com os campos transformados
            temp_cache = {}
            for char in dados:
                nome = char.get("name")
                if nome:
                    temp_cache[nome.lower()] = {
                        "name": nome,
                        "house": char.get("house") or "N/A",
                        "species": char.get("species") or "unknown",
                        "wizard": char.get("wizard", True),
                        "powerScore": calcular_power_score(nome)
                    }
            
            cache_bruxos = temp_cache
            app_ready = True 
            print(f"✅ Cache pronto! {len(cache_bruxos)} registros em memória.")
            
        except Exception as e:
            print(f"🚨 Erro no Startup: {e}")
            # Se não carregar, o app não fica 'Ready' e o K8s reinicia o pod
            app_ready = False

@app.on_event("startup")
async def startup_event():
    # Roda a sincronização em background assim que o app inicia
    asyncio.create_task(sincronizar_ministerio())

# 4. Endpoints

@app.get("/health")
async def health(response: Response):
    """Liveness/Readiness Probe para o Kubernetes"""
    if not app_ready:
        response.status_code = 503
        return {"status": "initializing"}
    return {"status": "ready", "total_wizards": len(cache_bruxos)}

@app.get("/wizard/{name}")
async def get_wizard(name: str):
    """Busca ultra-rápida no dicionário local"""
    wizard = cache_bruxos.get(name.lower())
    if not wizard:
        raise HTTPException(status_code=404, detail="Bruxo não registrado.")
    return wizard

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=APP_PORT)