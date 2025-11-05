I created the Business Idea Generator linked to local
LLM through ollama

#### Step 1 
In terminal run
`ollama serve`

#### Step 2 
In project root (saas-ideas) run
`npm run dev`

#### Step 3
In new terminal activate venv and run
`uvicorn server_ollama:app --reload --port 8000`

##### There are 2 branches running locally
- local-ollama 
use  `const evt = new EventSource('/api');`
- local-ollama-fetch
use  fetch 
`const res = await fetch('http://localhost:8000/api'`

