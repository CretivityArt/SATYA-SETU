# SatyaSetu front end

## Run ###
- Demo: open `index.html` in a browser.
- With the stub API: run `python server.py`, set `USE_MOCK: false` in `api.js`, then run `python -m http.server 5500` and open http://localhost:5500.

Demo chips always show local sample data.

## API contract
POST /api/v1/verifications (multipart/form-data)
- type: url | text | file
- lang: en | hi | bn | ta
- content (url/text) or file

Response 202: {"id":"abc123"}

GET /api/v1/verifications/{id}?lang=en
- {"status":"processing","stage":0}   (stage 0-3)
- {"status":"failed"}
- {"status":"done","result":{
    "id":"abc123","demo":false,
    "verdict":"true|false|misleading|ai_generated|unverified",
    "confidence":0.0 to 1.0, or null,
    "claim":"...","explanation":"... (in the requested lang)",
    "sources":[{"tier":"A|B|C","title":"...","url":"https://..."}],
    "audioUrl":null}}

## Before going live
- Restrict CORS, add rate limits, check file types on the server, delete uploads after use.
- If the server fetches submitted links, block private and internal addresses (SSRF).
- Keep API keys on the server, never in these files.
- Return "unverified" when evidence is weak. Add human review for political content.
- Have native speakers check the Hindi, Bengali and Tamil text.
- Confirm each fact-checker's current IFCN status before calling it certified.
