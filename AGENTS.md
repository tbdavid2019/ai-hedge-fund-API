# 🤖 Codebase Architecture & AI Developer Guide (AGENTS.md)

This document is the authoritative **Developer & System Architecture Guide** for AI Coding Agents (such as Claude, Antigravity, Cursor, Devin, ChatGPT) working on or extending this repository.

> 🛑 **【最高安全鐵律 · 絕對零容忍 (ZERO-TOLERANCE SECURITY IRON RULE)】**
> 1. **嚴禁外洩或硬編碼任何真實 API Key**：絕對禁止在任何語言的代碼（Python, JavaScript, TypeScript, Cloudflare Workers, HTML, Shell 等）、配置範例 (`.env.example`)、Markdown 文件 (`CHANGELOG.md`, `README.md`, `skill.md`, `AGENTS.md` 等) 或 Git Commit 訊息中寫入任何真實金鑰（包括 Google Gemini `AIzaSy...`、OpenAI `sk-...`、Groq `gsk_...`、Anthropic `sk-ant-...`、GitHub `ghp_...`、Cloudflare Token、Telegram Bot Token 等）。
> 2. **跨語言環境變數唯一來源原則**：
>    - 🐍 **Python**: `os.getenv("KEY_NAME")`
>    - 🟨 **JavaScript / TypeScript / Node.js**: `process.env.KEY_NAME` 或 `import.meta.env.VITE_KEY_NAME`
>    - ☁️ **Cloudflare Workers**: `env.KEY_NAME` / `wrangler secret`
>    - 🌐 **前端網頁 / HTML**: 嚴禁在 `<script>` 或 JS 寫入任何後端 API Key；一律走後端代理轉發。
>    - 範例檔僅允許 `your_xxx_api_key_here` 佔位符。
> 3. **嚴禁繞過安全攔截**：全系統已安裝 `core.hooksPath` 全局自動攔截機制，嚴禁使用 `--no-verify` 強行繞過。任何洩漏行為均屬重大事故！

---

## 🚨 AI Coding Agent Universal Directives (必守開發鐵律)

### 1. 🛑 Zero-Excuse & Zero-Arguing Policy (嚴禁推拖與爭辯)
- **NEVER** argue with the user or lecture the user by saying "身為 AI 助理，我無法修改模型權重/訓練資料" or denying verified public company listings.
- When the user points out a factual discrepancy, correction, or says you are mistaken:
  1. Immediately use live search tools (`2md` API, web reader) to look up the latest live reality.
  2. Ground your response on actual live facts.
  3. Update relevant project rule files (`AGENTS.md`, `README.md`, configs) so future actions stay aligned.

### 2. 🌐 Zero-Hallucination & Live Reality Rule (零幻覺與即時檢索鐵律)
- Static model weights have a knowledge cutoff and **MUST NOT** be trusted for:
  - Real-time stock prices, tickers, and financial market quotes.
  - Corporate IPO / listing status (e.g. SpaceX, Stripe, new market entrants).
  - Recent corporate actions, acquisitions, earnings reports, or breaking news.
- **SpaceX Listing Reality (NASDAQ:SPCX)**:
  - **SpaceX (Space Exploration Technologies Corp.) has been publicly traded on Nasdaq under ticker `SPCX` (`NASDAQ:SPCX`) since June 12, 2026** (IPO price $135/share, ~$1.77T valuation).
  - **NEVER** argue that SpaceX is an unlisted private company or that SPCX is only a SPAC ETF.
  - In `src/tools/api.py`, `SpaceX` / `SPCX` / `太空探索` is hard-mapped to `SPCX`.
  - When analyzing SpaceX with 16 guru personas (`/api/analysis`), pass ticker `SPCX` directly.

---

## 🏗️ 1. System Overview & Tech Stack

`ai-hedge-fund-API` is a production-grade, multi-agent financial quantitative research and investment committee system. It simulates a modern AI Hedge Fund: multiple specialized investment analysts evaluate equity data in parallel, cross-examine theses through a **Multi-Round Round Table Committee Debate**, and output risk-adjusted portfolio allocation decisions.

### Tech Stack
- **Language**: Python 3.13 (Managed via standard `pip` and virtual environments, Poetry deprecated).
- **Multi-Agent Orchestration**: `langgraph` (v0.2.x), `langchain-core` (v0.3.x).
- **Web API & WebSockets**: Flask, `flask-cors`, `flask-sock` (running by default on port `6000`).
- **Data Validation & Schemas**: `pydantic` (v2.x).
- **Live Search & Scraping**: `2md` series (`2md.aiurl.tw`, `2md.glsoft.ai`, `create360.ai`).
- **LLM Engine**: Primary `openai/gpt-oss-20b` (`Groq`) with seamless automatic Gemini fallback.

---

## 📂 2. Repository Directory Map & Responsibilities

```
ai-hedge-fund-API/
├── webui2.py                 # Main Flask HTTP/WebSocket API server entrypoint
├── Dockerfile                # Python 3.13 container definition
├── requirements.txt          # Production dependencies
├── skill.md                  # LLM Agent Skill specification (served at /skill.md & /)
├── ANALYSTS.md               # 16 Analyst investment philosophies & models
├── CHANGELOG.md              # Semantic version history
├── data/                     # Offline-ready Global Stock Registries (~32,000+ listings)
│   ├── us_stock_registry.json# US SEC EDGAR (10,407 stocks: NASDAQ, NYSE, AMEX, ARCA, BATS, IEX + SPCX)
│   ├── hk_stock_registry.json# HKEX (3,237 stocks + native Traditional Chinese names)
│   ├── tw_stock_registry.json# TWSE/TPEx (2,234 stocks with .TW and .TWO suffixes)
│   ├── cn_stock_registry.json# SSE/SZSE (8,099+ China A-Shares with .SS and .SZ suffixes)
│   ├── jp_stock_registry.json# JPX Tokyo Stock Exchange (4,441 stocks with .T suffix)
│   ├── eu_stock_registry.json# Euronext (3,638 European stocks with .PA, .AS, .BR, etc.)
│   └── uk_stock_registry.json# LSE (London Stock Exchange with .L suffix)
├── scripts/
│   └── update_stock_registries.py # Official registry auto-fetcher
├── static/
│   ├── swagger.json          # OpenAPI 3.0.3 specification
│   └── skill.md              # Static skill guide served by Flask
└── src/
    ├── backtest_store.py    # SQLite manifests, immutable snapshots, resumable sessions and ticker/date cells
    ├── backtest_evaluation.py # Point-in-time synchronized portfolio/date-grid evaluator
    ├── data/
    │   ├── models.py        # Dated data metadata: business date, availability, source, PIT status
    │   ├── point_in_time.py # Strict availability filtering, cutoff and coverage reports
    │   └── portfolio.py     # Portfolio snapshot validation and historical FX normalization
    ├── tools/sec_edgar.py   # SEC filing metadata with acceptance/public availability distinction
    ├── main.py               # LangGraph workflow compiler & run_hedge_fund() orchestrator
    ├── graph/
    │   └── state.py          # AgentState TypedDict definition
    ├── agents/               # 16 Analyst Agent implementations
    │   ├── warren_buffett.py # DCF intrinsic value, ROE, economic moats
    │   ├── charlie_munger.py # Inversion mental models, pricing power
    │   ├── ben_graham.py     # Net-Net (NCAV), margin of safety
    │   ├── cathie_wood.py    # Disruptive innovation, Wright's law S-curves
    │   ├── bill_ackman.py    # Activist value investing, cash-flow moats
    │   ├── nancy_pelosi.py   # Congressional Stock Act trade tracking
    │   ├── michael_burry.py  # FCF Yield, contrarian sentiment, hidden debt
    │   ├── peter_lynch.py    # PEG ratios, consumer observation
    │   ├── phil_fisher.py    # 15 qualitative points, R&D productivity
    │   ├── wsb_agent.py      # Reddit/2md retail hype, short squeeze, YOLO options
    │   ├── technicals.py     # SMA 20/50/200, RSI, MACD, Bollinger Bands
    │   ├── fundamentals.py   # Financial statements audit, margin expansion
    │   ├── sentiment.py      # Real-time 2md news scoring & SEC insider trading
    │   ├── valuation.py      # DCF modeling & peer relative multiples
    │   ├── stanley_druckenmiller.py # Macro & growth inflections, 2nd derivative
    │   ├── decision_model.py # Jev SystemOne, T+1~T+3 probabilities, PEAD drift
    │   ├── risk_manager.py   # Dynamic position limit & stop-loss control
    │   ├── portfolio_manager.py # Final order generation (buy/sell/short/hold)
    │   └── round_table.py    # Round table agent wrapper
    ├── round_table/
    │   ├── engine.py         # Multi-round debate simulator with persona prompt registry
    │   ├── main.py           # run_round_table orchestration
    │   └── display.py        # Terminal formatting with colorama
    ├── tools/
    │   ├── stock_resolver.py # Multi-market stock resolver & anti-hallucination profile cache
    │   ├── url2md.py         # 2md API client (primary & fallback endpoints)
    │   └── api.py            # Financial data retrieval, Yahoo/AlphaVantage aggregation
    ├── llm/
    │   └── models.py         # LLM model registry & provider factory
    └── utils/
        ├── llm.py            # call_llm() with automatic retry & fallback
        └── progress.py       # Progress bar tracking for terminal & WebSockets
```

---

## 🔄 3. Core Execution Flow

```mermaid
graph TD
    UserReq[HTTP POST /api/analysis] --> Flask[webui2.py]
    Flask --> Workflow[src/main.py: run_hedge_fund]
    Workflow --> StartNode[start_node: Initialize State & Fetch Financials]
    StartNode --> ParallelAnalysts[Parallel Execution: 16 Selected Analysts]
    ParallelAnalysts --> RiskMgr[risk_management_agent: Dynamic Position Sizing]
    RiskMgr --> PortMgr[portfolio_management_agent: Generate Order Decisions]
    PortMgr --> RoundTableCheck{enable_round_table?}
    RoundTableCheck -->|Yes| RTEngine[src/round_table/engine.py: Multi-Round Debate]
    RoundTableCheck -->|No| FinalResult[Return Decisions & Signals]
    RTEngine --> FinalResult
    FinalResult --> Discord[Optional: Discord Webhook Notification]
```

---

## 🤖 4. LLM Invocation & Failover Architecture

All LLM calls in the codebase MUST be resilient against upstream provider outages.

1. **Primary Model**:
   - Provider: `Groq`
   - Model: `openai/gpt-oss-20b` (or `openai/gpt-oss-120b`)
   - Key: `GROQ_API_KEY`
2. **Automatic Failover Model**:
   - Provider: `Gemini`
   - Base URL: `FALLBACK_BASE_URL` (Default: `https://generativelanguage.googleapis.com/v1beta/openai/`)
   - Model: `FALLBACK_MODEL` (Default: `models/gemini-flash-latest`)
   - Key: `FALLBACK_API_KEY` or `GEMINI_API_KEY`
3. **Execution Rule**:
   - When calling LLMs inside agents, use `call_llm(...)` located in [src/utils/llm.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/utils/llm.py).
   - `call_llm` automatically catches errors from the primary provider, logs a warning, and immediately completes the prompt using the fallback model.

---

## 🌐 5. 2md Search & Scraping Integration Rules

Real-time news search and web-to-markdown extraction must use [src/tools/url2md.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/tools/url2md.py):
- **Primary Endpoint**: `https://2md.aiurl.tw/`
- **Fallback 1**: `https://2md.glsoft.ai/`
- **Fallback 2**: `https://create360.ai/`
- `url2md.py` implements automatic retry and failover across these three nodes.
- When SEC insider trading data is missing (e.g. non-US equities like `2330.TW`), the sentiment agent dynamically shifts to 100% 2md news and social sentiment weighting.

---

## 🛠️ 6. How to Add a New Analyst Agent

When adding a new analyst persona to the system, follow these steps:

1. **Create the agent file** `src/agents/{new_analyst}.py`:
   - Define a Pydantic output model representing the signal (`signal`, `confidence`, `reasoning`).
   - Implement `{new_analyst}_agent(state: AgentState) -> dict`.
   - Call LLM via `call_llm(prompt, model_name, model_provider, pydantic_model=...)`.
2. **Register in LangGraph Workflow** [src/main.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/main.py):
   - Import `{new_analyst}_agent` and add it to `workflow.add_node(...)`.
   - Connect edges from `start_node` to `{new_analyst}_agent` and to `risk_management_agent`.
3. **Register Persona in Debate Engine** [src/round_table/engine.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/round_table/engine.py):
   - Add persona entry to `PERSONA_REGISTRY` with `name`, `style`, and `philosophy`.
4. **Update Documentation**:
   - Add analyst key to [ANALYSTS.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/ANALYSTS.md) and [skill.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/skill.md).

---

## 💻 7. Developer Commands & Lifecycle

### Syntax Verification
Always verify syntax across all modified Python files:
```bash
python3 -m py_compile src/utils/llm.py src/llm/models.py src/main.py webui2.py
```

### Local API Server Execution
```bash
python webui2.py
```

### Docker Container Management (on Server)
```bash
# Local build (default Compose behavior)
docker build --network=host -t ai-hedge-fund-api .

# Run / restart container with volume mount for hot reloading and Watchtower label
docker stop ai-hedge-fund-api && docker rm ai-hedge-fund-api
docker run -d --name ai-hedge-fund-api \
  --label "com.centurylinklabs.watchtower.enable=true" \
  --env-file .env \
  -v $(pwd)/src:/app/src \
  -v $(pwd)/webui2.py:/app/webui2.py \
  -v $(pwd)/static:/app/static \
  --restart always \
  -p 6000:6000 \
  ai-hedge-fund-api

# Or use docker-compose to launch both API and Watchtower daemon from a local build
docker compose up -d

# Select and run a prebuilt GHCR image without building locally
AI_HEDGE_FUND_IMAGE=ghcr.io/tbdavid2019/ai-hedge-fund-api:latest docker compose pull ai-hedge-fund-api
AI_HEDGE_FUND_IMAGE=ghcr.io/tbdavid2019/ai-hedge-fund-api:latest docker compose up -d --no-build
```

`docker-compose.yml` accepts `AI_HEDGE_FUND_IMAGE`; when unset, it retains the local `ai-hedge-fund-api:latest` build path. GitHub Actions publishes `latest` and the current `yfinance.version` tag to GHCR using the repository's `GITHUB_TOKEN` with `packages: write`. Docker Hub publishing is an optional mirror that uses `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`; their absence does not block GHCR publishing. If the GHCR package is private, authenticate with a GitHub token that has `read:packages` before pulling.

### 🗼 Watchtower & yfinance Automated Maintenance
```bash
# Start Watchtower daemon (monitors labelled containers and updates automatically)
./scripts/start_watchtower.sh

# Check if yfinance has an update on PyPI and automatically rebuild Docker container
./scripts/auto_rebuild_yfinance.sh

# Force rebuild container regardless of version
./scripts/auto_rebuild_yfinance.sh --force

# Check yfinance version only without rebuilding
./scripts/auto_rebuild_yfinance.sh --check
```

### Test API Endpoints
```bash
# Health check
curl -i http://localhost:6000/api/health

# Run analysis (Server automatically uses deepseek-v4-flash with ChatGPT fallback)
curl -X POST "http://localhost:6000/api/analysis" \
     -H "Content-Type: application/json" \
     -d '{"tickers": "TSLA", "enableRoundTable": true, "roundTableRounds": 1}'
```

---

## 📋 8. Mandatory AI Coding Agent Workflow Rules (AI Agent 必守開發規則)

### Headline Arena committee probability pilot

- `scripts/sync_headline_arena.py` remains standard-library-only and sends `selectedAnalysts`.
- Pilot assets: ES→SPY and GC→GLD, with `technical_analyst` and `sentiment_analyst`. Proxies are research evidence, never frozen-contract settlement prices. Do not automatically re-enable financial-statement personas or other assets.
- Synchronous `/api/analysis` accepts `forecastChallenge` and `marketContext`; final synthesis uses actual `round_table[ticker]` and the challenge's frozen rules. Async forecast requests are rejected.
- Never turn buy/sell/hold or opinion confidence into event probabilities. Submit complete bearish/neutral/bullish probabilities; missing evidence, zero-news sentiment defaults, failed synthesis, unconfirmed baselines, stale quotes or unsupported schemas must not create forecasts.
- `call_llm()` synthesis must provide an explicit failure-raising `default_factory`. Actual successful model attribution is captured through `result_metadata`, including fallback; do not guess the provider from a persona or registration profile.
- CLI `--submit` requires fresh token confirmation of `agent_status=active` and `claim_pending=false`. Recover and claim existing agents before considering registration. Never print private claim or authentication material in status logs.
- Persist/share the SQLite journal per agent. `counts_for_score=true` on HTTP 200/201 is scoring-eligible, not settled; false is paper-only. Pending/ambiguous attempts must not be automatically replayed. Use `--evaluate` for same-question raw Brier comparisons; do not equate it with the directional leaderboard score.

### Point-in-Time analysis and resumable grid runs

- `POST /api/analysis` accepts optional `portfolio` and `pointInTime`; legacy requests keep `initialCash` behavior. Explicit portfolio cash overrides `initialCash`.
- `POST /api/backtest/grid` runs or resumes a synchronized UTC ticker/date grid. Reusing `runId` requires an identical configuration fingerprint. Defaults: `dailyRebalancePolicy=daily`, `transactionFeeRate=0.001`, `slippageRate=0.0005`.
- `GET /api/backtest/runs/<run_id>` reads the saved run manifest and result.
- SQLite path defaults to `instance/backtest_runs.sqlite3`; override with `BACKTEST_RUN_DB` and mount its directory as persistent storage in containers.
- Strict PIT mode excludes unknown availability timestamps. Yahoo financial statement values remain unverified even when SEC filing metadata is available. Current security registries are survivorship biased; dividends are not modeled.
- Configure `SEC_USER_AGENT` with application identity/contact to query SEC submissions metadata. Its acceptance time plus a conservative 3-minute buffer is used as the availability estimate.


AI Coding Agents (Antigravity, Claude, Cursor, Devin 等) 在對本倉庫進行任何代碼修改時，**必須嚴格遵守以下開發流程與安全鐵律**：

0. **🛑 絕對零容忍安全鐵律：嚴禁外洩或硬編碼任何真實 API Key (Zero-Tolerance Security Iron Rule)**:
   - **嚴禁硬編碼 (NO Hardcoded Secrets)**：絕對禁止在 Python 代碼 (`src/**/*.py`)、配置範例 (`.env.example`)、Markdown 文件 (`CHANGELOG.md`, `README.md`, `skill.md`, `AGENTS.md` 等) 或 Git Commit 訊息中寫入任何真實的 API 金鑰（包括但不限於 Google Gemini `AIzaSy...`、OpenAI `sk-...`、Groq `gsk_...`、Anthropic `sk-ant-...`、GitHub `ghp_...`）。
   - **唯一來源原則**：所有的 API Key 必須且只能存放在受 `.gitignore` 嚴格保護的本機與伺服器 `.env` 檔案中，代碼端一律使用 `os.getenv("KEY_NAME")` 讀取，缺省時只能報錯或留空，範例檔僅允許使用 `your_api_key_here` 佔位符。
   - **Pre-commit 攔截不可繞過**：倉庫已安裝 `.git/hooks/pre-commit` 自動掃描攔截機制，任何嘗試提交金鑰的行為會被直接拒絕，嚴禁使用 `--no-verify` 強行繞過。
1. **📝 每次異動必須更新 `CHANGELOG.md` (Mandatory CHANGELOG.md Update)**:
   - 每次修復 Bug、優化功能、調整架構或新增 Agent，**一律必須在 [CHANGELOG.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/CHANGELOG.md) 紀錄詳細改動與版本歷程**（日誌中亦絕不可記錄任何真實金鑰）。
2. **📖 必要時同步更新 `README.md` 與 `skill.md`**:
   - 當 API 端點、請求參數、環境變數或專案結構異動時，必須同步更新 [skill.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/skill.md)（及 `static/skill.md`）與 [README.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/README.md)。
3. **🚀 遠端主機部署與驗證 (Remote Deployment & Verification)**:
   - 完成修改並通過語法與安全檢查後，必須提交並推送至 GitHub (`origin/main`)。
   - 連線至遠端生產主機（`ssh ubuntu@dns.glsoft.ai`）拉取最新代碼 (`git pull`) 並確保容器重啟生效，執行 `curl http://localhost:6000/api/health` 完成端對端驗證。
