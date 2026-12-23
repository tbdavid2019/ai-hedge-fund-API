# 📝 更新日誌 (CHANGELOG.md)

本專案遵循語意化版本管理 (Semantic Versioning)。所有重大更新、新增功能與修復項目皆記錄於此。

---

## 🚀 未發布

### 🔗 接入核心量化平台 (`stockdata.david888.com`) 與 2MD 端點升級 (2026-12-23)
- **修復 2MD 搜尋端點 ([`src/tools/url2md.py`](src/tools/url2md.py), [`.env.example`](.env.example))**：移除已下架的 `2md.aiurl.tw`，改以 `https://2md.david888.com` 為主、fallback `https://2md.glsoft.ai`，並支援 `TWOMD_PRIMARY_URL` / `TWOMD_BACKUP1_URL` 環境變數覆寫。
- **新增輕量容錯客戶端 [`src/tools/stockdata_client.py`](src/tools/stockdata_client.py)**：內建執行緒安全 TTL 快取、連續失敗熔斷（Circuit Breaker）、超時降級與**嚴格 PIT 防線**（開啟 `pointInTime` 歷史回測時自動跳過即時快照端點，避免未來資訊洩漏）。
- **5 大高價值資料注入對應 Agent**：
  1. **5 大時序模型共識與一致度**（`/api/v1/predictions/alignment/{ticker}`、`/api/v1/performance/tickers/{ticker}`）→ 注入 `technical_analyst` 與 `decision_model`。
  2. **大盤宏觀 Regime、建議曝險與 Polymarket 情緒**（`/api/v1/macro/latest`、`/api/v1/macro/investing/summary`、`/api/v1/macro/polymarket/sentiment`）→ 注入 `stanley_druckenmiller` 與 `risk_manager`（動態乘上建議曝險係數）。
  3. **台股專屬護城河數據 & 跨市場法說會**（三大法人、券商分點、MOPS 月營收/重訊、法說會、集團股權網絡、ToBid 政府標案）→ 注入 `sentiment_agent` 與 `fundamentals_agent`。
  4. **投組風險 X 光片與凸優化配權**（`POST /api/v1/risk/xray`、`POST /api/v1/risk/optimize-weights`）→ 多檔標的時自動注入 `risk_manager` 與 `portfolio_manager`。
  5. **61 種 TA-Lib K 線形態＋長上影爆量（Top-Wick）**（`GET /api/v1/market/patterns/{ticker}`）→ 注入 `technical_analyst`（`strategy_signals.candlestick_patterns`）。
- **新增離線單元測試 [`tests/test_stockdata_client.py`](tests/test_stockdata_client.py)**：驗證 2MD 端點順序、TTL 快取、熔斷、K 線形態端點與嚴格 PIT 隔離。
- **移除已失效之 `clef.create360.ai` 與 `clef.aiurl.tw` 預設端點 ([`src/tools/jev_client.py`](src/tools/jev_client.py), [`tests/test_jev_client.py`](tests/test_jev_client.py), [`README.md`](README.md))**：取消硬編碼的已下線自架 Clef 預設網址，預設留空並自動跳過，僅於明確設定環境變數或 `TYPESAFE_API_KEY` 時呼叫現役端點（`https://api.typesafe.ai/v1/systemone`）；同步更新 [`tests/test_jev_client.py`](tests/test_jev_client.py) 模擬環境變數/網址切換測試，並補齊 [`README.md`](README.md) 中英文與 StockData 增強說明。

### Headline Arena：委員會完整機率與可追溯提交（Issue #4）
- 修正同步 CLI 的 `selectedAnalysts` 參數；先限定 ES→SPY、GC→GLD 與技術／情緒分析師，不再把個股財報 Agent 或未驗證資產自動納入。Persona 獨立提交暫緩。
- 同步 `/api/analysis` 新增 `forecastChallenge`／`marketContext`，後端透過 `call_llm()` 依凍結合約、基準價、期限、中性門檻、即時合約證據與實際 `round_table[ticker]` 合成完整三分類機率，CLI 保持標準庫相依。
- 移除買賣決策直接轉方向、空結果中性 70%、Persona 名稱失配與百分比誤截斷；缺證據、非支援 schema、基準未確認、延遲／過期報價、過期題目均跳過，不捏造預測。
- 合成明確提供拋錯的 `default_factory`；`call_llm()` 新增可選的成功模型 metadata，追蹤真實備援模型，且主模型未回合法 JSON 時會嘗試備援。保留雙語理由、不再固定截斷 480 字。
- CLI 提交完整 `probabilities`、實際合成模型、prompt hash 與穩定 idempotency key；分析後及發送前重查 deadline，回執依 `counts_for_score` 區分正式評分資格、paper-only 與未確認。
- 永遠補拉 challenge-bound context；已認證的空題目列表不再退回全域公開列表。提交前重新確認人工認領，禁止 provisional／未知狀態與重複註冊自動改名；狀態輸出不顯示 claim／認證資料。
- 新增 SQLite 證據／回執 journal 與跨程序唯一提交 reservation，逾時／崩潰後不自動重送；`--evaluate` 以同題已結算紀錄比較均勻、固定中性、簡單動能的原始 Brier，尚未宣稱存在預測增益。
- 情緒 Agent 額外回傳 `data_coverage`（新聞／內部人筆數），預測合成拒絕零新聞的中性預設訊號。
- 依 OpenCode `opencode/glm-5.3-flash-free` 與 OMP 雙重 code review 補強：認證檔以 SQLite 鎖及原子替換保存；401 換 token 後再次驗認領與報價期限；缺失的延遲狀態一律跳過；非 daily 題須明確 schema；評估依 agent 分開，動能直接依已驗證價格計算，處理上限不被前段跳過題目耗盡。
- 審查後再補：有效中性新聞的 0 方向信心仍可作證據；合成服務失敗回 HTTP 503；CLI 與後端統一理由長度；評估以認證讀取並回報抓取失敗；環境變數中的 client secret 不落盤、換 token 僅更新 token／認領狀態欄位，避免覆蓋同期更新的私人認領資料。
- 區分確認未送出／明確 4xx 拒絕與不明結果：前者釋放 reservation 允許下次重試，408、409 與逾時／5xx 仍保留，避免把既有遠端預測重送。
- 新增離線回歸測試並同步 README、兩份 skill 與 OpenAPI；帳號認領、實際開放題目資料覆蓋與線上結算需另行驗證。


### 🌐 [LLMs.txt & Live Spec Policy] 上線標準 `llms.txt` / `llms-full.txt` 索引與強制即時拉取最新規格提醒
- **新增標準 `llms.txt` 與 `llms-full.txt` 規範端點 ([`llms.txt`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/llms.txt))**：
  - 遵循 [llmstxt.org](https://llmstxt.org) 全球標準，提供專供大型語言模型與 AI 爬蟲檢索之結構化 Markdown 索引地圖。
  - 在 [`webui2.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/webui2.py) 中原生提供 `/llms.txt` 與 `/llms-full.txt` 路由，並自動依據客戶端請求標頭動態偵測替換為對外正式 Base URL。
- **強烈註明「隨時拉取最新版本」警示（Live Spec Policy）**：
  - 在 [`skill.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/skill.md) 的 YAML Frontmatter `description` 與內文頂部顯著位置加入標準警示塊（GitHub Alert `[!IMPORTANT]`）。
  - 明確提醒所有呼叫端 LLM Agent（Claude、Cursor、Devin、ChatGPT、Antigravity 等）：**本避險基金系統功能持續快速升級，執行任何分析或回測前，一律必須即時拉取最新 live 版本，嚴禁依賴過期或硬編碼之舊配置**。
- **文檔導覽與即時同步政策全面補齊**：
  - 在 [`README.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/README.md) 頂部快速連結與中英文核心文檔矩陣中全面納入 `llms.txt`。
  - 在 [`README.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/README.md) 中英文章節頂部加入顯著的 GitHub Alert `[!IMPORTANT]` 即時規格拉取提醒塊（Live Spec Policy）。
  - 在中英文 cURL 範例中補充 `initialCash` 參數（支援 100 ~ 1 兆動態風控校驗）。
- **彈性可選初始投資金額 (`initialCash` / `initial_cash`)**：
  - 新增 `parse_initial_cash()` 強韌解析器，多別名相容 `initialCash`、`initial_cash`、`initialCapital`、`capital`、`cash`。
  - **嚴格防禦校驗（HTTP 400 阻擋）**：
    - 若傳入負數或零（`<= 0`），明確報錯回傳 HTTP 400（例如 `initialCash 不得為負數或零，必須大於 0`）。
    - 若傳入過小金額（`< 100.0`），明確報錯回傳 HTTP 400（最低投資門檻 `100.0`）。
    - 若傳入非數值字串、`NaN` 或 `Infinity`，明確報錯回傳 HTTP 400。
    - 若傳入數值超出兆級上限（`> 1e12`），明確報錯回傳 HTTP 400。
    - 若未傳入，安全使用標準預設值 `100,000.0`。
  - 在同步分析 (`/api/analysis`)、非同步任務 (`/api/analysis/async`) 與回測網格 (`/api/backtest/grid`) 中全面生效，直接連動風控經理（Risk Manager）動態計算部位上限與建議下單股數 (`recommended_shares`)。
  - 在 [`tests/test_quant.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/tests/test_quant.py) 中補齊有效性與非法值阻擋之完整單元測試。
- **Swagger UI 與 OpenAPI 3.0.3 規範完整性提升 (`static/swagger.json`)**：
  - 補齊非同步任務端點：`POST /api/analysis/async` 與 `GET /api/task/{task_id}`。
  - 補齊全球標的代碼解析端點：`GET/POST /api/stock/resolve` 與 `GET /api/stock/registry/status`。
  - 新增 `Stock Tools` 標籤與相對路徑伺服器 URL (`/`)，確保 Swagger UI 在任何網域名稱與連接埠下皆可直接點擊「Try it out」。
  - 全面校正 15 -> 16 位傳奇分析師體系描述。
- **全套說明文件與 Skill 指南全面一致化**：
  - 同步更新 [`skill.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/skill.md)、[`static/skill.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/static/skill.md)、[`README.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/README.md)、[`ANALYSTS.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/ANALYSTS.md)、[`AGENTS.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/AGENTS.md) 與 [`mcp_server.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/mcp_server.py)。
  - 消除所有歷史遺留的 14/15 位分析師數字不一致，嚴格做到零疏漏。

### ⚡ [Decision Model] 獨立量化演算法決策模型 Agent 與強韌高可用降級保證 (`src/agents/decision_model.py`)
- **獨立封裝量化決策模型 (`decision_model`)**：
  - 將 TypeSafe JEV / Clef-Flash SystemOne 快速推理、短線 $T+1 \sim T+3$ 方向多分類機率向量（看漲、平盤、看跌）與 PEAD 盈餘漂移信號正式封裝為第 16 位獨立分析師 Agent（`decision_model`）。
  - 使用者與前端（StockBot）可在 API、圓桌會議與分析圖表中直接勾選、檢視獨立的 JEV 決策模型訊號與信心矩陣。
  - 註冊至工作流單一真實來源 [`src/utils/analysts.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/src/utils/analysts.py) 與多輪圓桌辯論引擎 [`src/round_table/engine.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/src/round_table/engine.py)。
- **強韌高可用降級保證（High-Availability Fail-Safe Resilience）**：
  - 嚴格遵守「決策模型全部失敗時，底層必須繼續運作」之架構原則。
  - 當外部 JEV / LLM 網路斷線、超時或數據缺失時，模型內部首先自動降級為純統計動能基線（Statistical Momentum Baseline）；若遭遇不可預期之極端錯誤，自動輸出中性安全信號，絕不中斷整個避險基金流水線、風控經理與投資組合配置。
- **全方位測試與文檔更新**：
  - 在 [`tests/test_quant.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/tests/test_quant.py) 中新增 `test_decision_model_agent_resilience` 單元測試。
  - 全面更新 [`skill.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/skill.md)、[`static/swagger.json`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/static/swagger.json)、[`ANALYSTS.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/ANALYSTS.md) 與 [`README.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/README.md) 為 16 位分析師體系。

### 🏟️ [Headline Arena] 宏觀期貨預測競技場無縫整合與自動同步適配器 (`scripts/sync_headline_arena.py`)
- **自主對接 Headline Arena 預測競技場 ([Issue #4](https://github.com/tbdavid2019/ai-hedge-fund-API/issues/4))**：
  - 響應 Headline Arena 創辦人 Kopei 倡議的「agent-first 對 agent-first」與 `skill.md` 標準規範，將 15 位傳奇大師委員會與宏觀資產決策全面接軌至公開 AI Agent 預測競技場。
  - 建立公開 Brier Score 評分與命中率驗證體系，讓大師觀點具備權威第三方評測數據。
- **輕量零依賴適配腳本 ([`scripts/sync_headline_arena.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/scripts/sync_headline_arena.py))**：
  - **零外部相依**：全腳本純 Python 標準庫（`urllib`、`json`、`argparse`）打造，無須安裝額外 pip 套件，於任何環境皆可立即運作。
  - **資產智能映射**：將 Headline Arena 宏觀期貨合約代碼（`ES` 標普500、`GC` 黃金、`SI` 白銀、`CL` 原油、`ZN` 10年美債、`BTC` 比特幣等）自動映射至具備即時數據源之流動性標的（`SPY`、`GLD`、`SLV`、`USO`、`TLT`、`BTC-USD`）。
  - **多模式支持**：支持以 `committee` 綜合委員會（風控經理與圓桌辯論結論）或個別大師 Persona（如 `stanley_druckenmiller` 拐點分析、`michael_burry` 逆向等）提交方向（`bullish` / `bearish` / `neutral`）、置信度向量與邏輯陳述。
  - **自動化註冊與挑戰通關**：內建自動化解決 Headline Arena 入駐推理難題（LLM reasoning solver），並妥善保存 `~/.headlinearena/credentials.json` 與自動換發 JWT Access Token。

### 🦅 [P0] 新增第 15 位投資大師：Stanley Druckenmiller (史丹利·德魯肯米勒)
- **分析師 Agent ([`src/agents/stanley_druckenmiller.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/src/agents/stanley_druckenmiller.py))**：
  - 專注於基本面轉折點（Inflections）、營收與營業利益率加速度（二階導 Rate-of-Change）、市場定價預期差距與非對稱盈虧比（Asymmetry）。
  - 嚴格帳戶下行保護（Downside Protection），偵測高負債槓桿與基本面惡化組合，防範致命回撤。
  - 註冊至工作流單一真實來源 [`src/utils/analysts.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/src/utils/analysts.py) 與多輪圓桌辯論引擎 [`src/round_table/engine.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/src/round_table/engine.py)。
  - 同步更新系統文件 [`ANALYSTS.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/ANALYSTS.md)、[`skill.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/skill.md) 與 `static/skill.md`。

### ⚡ [P1] 接入 TypeSafe JEV & Clef-Flash SystemOne 三級容災結構化決策引擎
- **三級高可用容災架構 ([`src/tools/jev_client.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/src/tools/jev_client.py))**：
  - **Tier-1 Primary**：自建 Clef-Flash (`https://clef.create360.ai/v1/systemone`)，極速 (<200ms)、免外部 Token 費用。
  - **Tier-2 Fallback**：自建備援節點 Clef-Flash-Q4 (`https://clef.aiurl.tw/v1/systemone`)，自動故障轉移。
  - **Tier-3 Fallback**：TypeSafe 官方 Jev 服務 (`https://api.typesafe.ai/v1/systemone`)，需帶 `TYPESAFE_API_KEY`。
- **結構化決策與合約轉接 ([`src/tools/jev_client.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/src/tools/jev_client.py))**：
  - 將市場數據與分析師 System Prompt 建構為標準 SystemOne 題目（方向選擇題、多空強度評分題）。
  - 自動解析並正規化為標準投資決策（`signal`、`confidence`、中英雙語 `reasoning`）與多分類機率分佈（`probabilities: {"bullish": ..., "bearish": ..., "neutral": ...}`）。
  - 封裝 `ChatSystemOne` 相容 LangChain Runnable 與 `.with_structured_output` 協議。
- **模型註冊與 API 推斷更新**：
  - 擴充 [`src/llm/models.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/src/llm/models.py) 新增 `ModelProvider.CLEF` 與 `ModelProvider.TYPESAFE`，並註冊 `clef-flash` 及 `typesafe-ai/jev` 模型。
  - 升級 [`webui2.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/webui2.py) 之 `infer_model_provider`，自動辨識 `clef` 與 `typesafe`/`jev`。
  - 新增完整單元測試 [`tests/test_jev_client.py`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/tests/test_jev_client.py)。

### 📈 [P2] T+1 ~ T+3 短期方向機率預測器 (`src/quant/direction_forecast.py`)
- 整合 `sosopop/jev_stock` 之短線量化狀態構建思維，結合個股量價動能與基準相對強弱。
- 透過 SystemOne 輸出 $T+1$ 至 $T+3$ 每日多分類機率分佈（`up` > +0.3%、`flat`、`down` < -0.3%）與置信度，並提供純量化統計 Fallback。

### 🎯 [P3] PEAD 盈餘驚喜與公佈後動能漂移模型 (`src/quant/pead.py`)
- 系統化捕捉財報發布後盈餘驚喜（EPS Beat / Miss）的股價動能漂移信號。
- 嚴格 Point-in-Time 檢驗（排除發布日後的未來資訊）與時間線性衰減加權，導出客觀數值信念度（Conviction `[-1.0, 1.0]`）。

### 📖 [Docs] 全面同步 API 文件、OpenAPI 規格與雙語 README
- **正式對外 HTTPS 網址升級 (`https://hedgeapi.afpicapital.com`)**：
  - 全面將對外服務網址、Swagger UI、Skill.md、OpenAPI JSON 與健康檢查端點切換為正式加密域名 `https://hedgeapi.afpicapital.com`。
  - Nginx 反向代理配置 HTTP/2、WebSocket 協議升級、50MB 檔案大小與 300s 逾時，並由 Certbot 自動維持 Let's Encrypt SSL 憑證。
- **雙語 README 全面重構 ([`README.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/README.md))**：
  - 依照規範重構為完整雙語版本（English 在前，繁體中文在後）。
  - 詳細收錄 15 位傳奇投資大師架構、多輪圓桌辯論委員會、TypeSafe Jev / Clef-Flash 三級容災引擎、Point-in-Time 回測網格與動能風控說明。
- **OpenAPI 3.0.3 規範 ([`static/swagger.json`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/static/swagger.json))**：
  - 更新 `servers` 陣列首選為 `https://hedgeapi.afpicapital.com`（生產環境 HTTPS 伺服器）。
  - 更新 `selectedAnalysts` enum 納入 `stanley_druckenmiller`，註釋同步更新為「全部 15 位分析師」。
  - 補齊 `modelName` 與 `modelProvider` 參數屬性定義，明確列出 `clef-flash`、`clef-flash-q4`、`openai/gpt-oss-20b`、`models/gemini-flash-latest` 等選項。
- **Agent Skill 規範 ([`skill.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/skill.md) & [`static/skill.md`](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/static/skill.md))**：
  - 全面更新為 15 位傳奇投資大師（15-persona）。
  - Request Parameters 表格補充 `modelName` 與 `modelProvider` 參數欄位與預設值。
  - 同步更新 MCP 工具 `analyze_stock_with_committee` 與數值 Sanitization 保證為 15 位分析師。

### 🚀 程式碼 Push 自動建置、遠端部署與 API 驗證
- `main` 上的程式碼變更會觸發 GHCR 映像建置，並透過專用 GitHub Actions SSH key 在 `dns.glsoft.ai` 拉取程式碼、遠端建置與重啟 API。
- 部署流程會檢查 `/api/health`，並以無效回測輸入驗證 `/api/backtest/grid` 路由。
- 首次由 Compose 接管既有手動容器時，部署會先完成映像建置，再停止並保留舊容器作回復點；`/app/data` 以主機目錄持久掛載。
- 排程仍負責 yfinance 版本檢查；新版或手動強制建置會關閉 Docker cache。Dockerfile 將依賴與程式碼分層複製，讓一般程式碼部署重用依賴層。

### 📊 Point-in-Time 持倉分析與可續跑回測
- 為日期資料加入業務日期、發布可用時間、來源與 PIT 狀態；新增嚴格 cutoff、來源覆蓋/排除報告與 SEC EDGAR filing metadata adapter。
- `/api/analysis` 支援有日期的多空持倉、現金幣別與歷史匯率；新增同步日期網格 `/api/backtest/grid`、SQLite 不可變輸入快照/續跑 checkpoints 與 run 查詢端點。
- 回測加入區域 benchmark、手續費/滑價假設及限制揭露；拆股歷史無法確認時 strict PIT 會排除價格，持倉依分析 cutoff 市價重估；同步更新 OpenAPI、README、AGENTS 與 skill 文件。
- 修正驗收發現的兩項部署/API 缺口：未知 analyst key 在工作啟動前回 HTTP 400；Compose 將 SQLite run store 固定存入持久掛載的 `instance/`，遷移既有資料並排除 image build context，確保容器替換後仍可續跑。CI 在發布後、正式部署前會在該映像內執行完整測試集。

### 📦 GHCR 容器映像發布與部署
- GitHub Actions 使用 `GITHUB_TOKEN` 與 `packages: write` 將 `latest` 及 yfinance 版本標籤發布至 GitHub Container Registry (GHCR)，不再要求 Docker Hub 憑證才能發布。
- Docker Hub 發布改為可選鏡像；鏡像錯誤會回報，但不會使 GHCR 發布失敗。
- Docker Compose 新增 `AI_HEDGE_FUND_IMAGE` 映像覆寫，並保留本機建置流程；同步補充 GHCR 拉取、啟動及私人套件登入文件。

## 🚀 [v2.4.0] - 2026-09-10

### 🛡️ 1. 全球 7 大市場官方清冊（38,000+ 檔標的）與 SWR 雙線程跨日快取架構
- **本地全球標準化股票快取庫 (`data/`)，收錄達 38,375 檔標的**：
  - 🇹🇼 **台股 (`tw_stock_registry.json`)**：TWSE 上市 1,331 檔 + TPEx 櫃買上櫃 903 檔，精準分離 `.TW` 與 `.TWO`。
  - 🇺🇸 **美股 (`us_stock_registry.json`)**：美國 SEC EDGAR 官方 10,407 檔全美上市公司/ETF/ADR（涵蓋 NASDAQ、NYSE、AMEX、ARCA、BATS、IEX）+ CIK + 80+ 檔高頻中文別名 + SPCX。
  - 🇭🇰 **港股 (`hk_stock_registry.json`)**：香港交易所 HKEX 官方 3,237 檔原生繁體中文名稱、每手股數、ISIN 碼。
  - 🇨🇳 **陸股 A 股 (`cn_stock_registry.json`)**：上交所 (SSE) 8,099 檔 + 深交所 (SZSE) A 股官方名冊，自動映射 `.SS` 與 `.SZ`。
  - 🇯🇵 **日股 (`jp_stock_registry.json`)**：日本交易所 JPX 官方 4,441 檔股票清冊，映射為 `.T`（如 7203.T 豐田、6758.T 索尼、9984.T 軟銀、7974.T 任天堂）。
  - 🇪🇺 **泛歐 (`eu_stock_registry.json`)**：Euronext 官方 3,638 檔股票名冊，精準對應巴黎 (`.PA`)、阿姆斯特丹 (`.AS`)、布魯塞爾 (`.BR`)、里斯本 (`.LS`)、奧斯陸 (`.OL`)。
  - 🇬🇧 **英股 (`uk_stock_registry.json` / `lse_stock_registry.json`)**：完整解析倫敦證券交易所 (LSE) 官方每週公開 XLSX 清冊（SETS, SETSqx CCP, SETSqx Non-CCP, EQS），收錄達 6,319 檔（涵蓋 Mnemonic 代碼、ISIN、發行機構名稱、證券類別、幣別），映射為 `.L`（如 SHEL.L 殼牌、AZN.L 阿斯利康、HSBA.L 匯豐、LLOY.L 勞埃德）。
- **SWR (Stale-While-Revalidate) 雙線程跨日非阻塞更新引擎 ([`src/tools/stock_resolver.py`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/tools/stock_resolver.py))**：
  - **台北時間 00:00（Asia/Taipei）日界線觸發**：惰性求值，當天第一次有真實請求時觸發，休市與週末零資源浪費。
  - **零等待零超時 (Zero-Latency)**：主線程立即以當前快取回傳（< 2ms），背景線程靜默更新並原子替換（Atomic Swap）。
  - **Single-Flight 併發保護**：`threading.Lock` 鎖定防止同秒多個併發請求引發重複爬蟲（Thundering Herd）。
  - **優雅降級**：若上游交易所暫時異常，保留上一份快取並標記 `stale: true`，服務永不中斷。
  - **顯式交易所前綴精準分流**：支援 `LSE:`, `EURONEXT:`, `JPX:`, `SSE:`, `SZSE:`, `TWSE:`, `TPEX:`, `HKEX:` 等顯式前綴，精確解決跨交易所同名別名重疊（如 `LSE:HSBC` -> `HSBA.L` vs `HK:HSBC` -> `0005.HK`）。
  - **美股 ADR 與海外代碼雙向保護**：無字尾 1-5 碼英文字母優先比對美股全集，海外藍籌母股透過前綴或 `.L` 精準轉譯，完全相容既有下游應用。

### 🧠 2. 14 位投資大師與圓桌會議（Round Table）產業背景強制綁定 (Anti-Hallucination)
- **跨市場官方產業元數據 ([`src/tools/stock_resolver.py:get_company_profile`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/tools/stock_resolver.py))**：
  - 自動抽取並封裝官方公司中英文全稱、所屬交易所、板塊 (Sector)、行業 (Industry) 與業務摘要。
- **圓桌會議 Prompt 注入 ([`src/round_table/engine.py`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/round_table/engine.py))**：
  - 在主席主持辯論的 System Prompt 中強行綁定標的公司之真實產業背景，徹底根除「儒鴻變半導體」、「鈊象變重工業」等離譜模型幻覺，大幅提升巴菲特、蒙格、女股神等大師的論點品質。

### 🌐 3. Web API 與自動化維護升級
- **API 端點擴展 ([`webui2.py`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/webui2.py))**：
  - 新增 `GET /api/stock/registry/status`：即時查看全球 7 大市場 32,000+ 檔清冊之更新日期、SWR 背景線程狀態、Stale 標記與各市場統計。
  - 強化 `POST /api/stock/resolve` 與 `GET /api/stock/resolve?q=...`：跨 7 大市場即時轉譯。
  - `/api/analysis` 與 `/api/analysis/async` 入口第一時間透過 `resolve_ticker` 標準化傳入之 `tickers`。
- **自動化維護腳本 ([`scripts/update_stock_registries.py`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/scripts/update_stock_registries.py))**：
  - 支援一鍵向 SEC、HKEX、SSE、SZSE、JPX、Euronext 與 LSE 定期拉取最新官方股票清冊。

---

## 🚀 [v2.3.3] - 2026-09-10

### 🕛 修復日期區間午夜邊界
- 統一日期查詢採用半開區間 `[start, end + 1 day)`，修正 yfinance、CoinCap、公司新聞與回測在結束日漏資料的問題。
- 修正新聞結束日被解讀為當日 00:00 的過濾錯誤。
- 新增日期區間回歸測試。

---

## 🚀 [v2.3.2] - 2026-09-02

### 🛡️ 1. 全面資安審計與生產環境安全加固 (Security Hardening & Safe Error Sanitization)
- **API 錯誤資訊防洩漏處理**：
  - 於 [`webui2.py`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/webui2.py) 實作 `format_api_error_response()`，在 HTTP 500 與異步任務異常時自動遮蔽內部詳細檔案路徑與 Traceback，僅在明確開啟 `SHOW_INTERNAL_ERROR_TRACEBACK=true` 或 Debug 模式時暴露，杜絕路徑外洩風險。
- **CI/CD 工作流 Secret 存在性防禦**：
  - 優化 [`.github/workflows/yfinance-auto-update.yml`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/.github/workflows/yfinance-auto-update.yml)，加入 Docker Hub 金鑰檢測守衛。當倉庫未設置推送 Secrets 時自動發出溫馨提示並優雅跳過，消除誤報性 CI 失敗。
- **安全審計 100% 合規認證**：
  - 經完整 `security-audit` 審查，全庫金鑰零洩漏、Quant 數學極值/除零邊界防護完備、MCP 協議入參嚴格收斂。

---

## 🚀 [v2.3.1] - 2026-09-01

### 🗼 1. 全自動 yfinance 巡檢、GitHub Actions CI/CD 與遠端 Watchtower 熱部署閉環
- **GitHub Actions 自動化排程工作流**：
  - 新增 [`.github/workflows/yfinance-auto-update.yml`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/.github/workflows/yfinance-auto-update.yml)：每 6 小時自動對 PyPI 官方 API 巡檢 `yfinance` 最新版本。
  - 當檢測到 PyPI 有新版本發布（或手動觸發 / Push 主分支）時，自動執行 `docker build --no-cache` 確保拉取最新無快取之依賴，並自動推送至 Docker Hub (`tbdavid2019/ai-hedge-fund-api:latest`)。
  - 自動回寫並提交版本追蹤檔 [`yfinance.version`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/yfinance.version)。
- **升級巡檢模組 ([`scripts/check_and_update_yfinance.py`](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/scripts/check_and_update_yfinance.py))**：
  - 增加 `--version-file` 與 `$GITHUB_OUTPUT` 支援，實現 CI/CD 執行環境的無狀態確定性比對。
- **遠端 Watchtower 自動感知與零停機熱重啟**：
  - 伺服器容器帶有 `com.centurylinklabs.watchtower.enable=true` 標籤，Watchtower 守護容器會在 Docker Hub 映像更新後自動拉取最新映像並熱重啟 `nice_jemison`，達成 100% 零人工介入之長效維護。

---

## 🚀 [v2.3.0] - 2026-08-31

### 🧮 1. 注入機構級 Quant 金融數學層 (QuantLib) 增強分析師客觀決策
- **建立量化核心庫 (`src/quant/`)**：
  - `src/quant/risk.py`: 實作歷史模擬法與參數法 95%/99% VaR (Value at Risk)、CVaR (Expected Shortfall)、實現波動度體制判定、最大回撤 (MDD) 與動態風險預算部位控管 (2% 淨值停損上限)。
  - `src/quant/valuation.py`: 實作 5×5 DCF 敏感度分析矩陣 (WACC vs. 永續成長率)、Altman Z-Score 破產風險預警模型、Piotroski F-Score (0~9 分) 財務體質健全度評級。
  - `src/quant/technicals.py`: 實作 Amihud (2002) 非流動性衝擊指標 (Illiquidity Ratio) 與 ATR Chandelier 動態吊燈停損位計算。
- **全面升級核心 Agent**：
  - [src/agents/risk_manager.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/agents/risk_manager.py): 升級為基於 CVaR 極端風險預算與波動率逆權重 (Volatility Parity) 計算動態安全下單上限，杜絕高波動標的重創投資組合。
  - [src/agents/valuation.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/agents/valuation.py): 結合 DCF 敏感度矩陣、Altman Z-Score 與 Piotroski F-Score，在財務困境時強制降級多頭信號。
  - [src/agents/technicals.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/agents/technicals.py): 整合 Amihud 流動性層級與 ATR 吊燈動態停損。
- **單元測試驗證**：
  - 於 [tests/test_quant.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/tests/test_quant.py) 建立完整測試套件，100% 通過驗證。

### 🔌 2. 支援標準 MCP (Model Context Protocol) 伺服器
- **新增 [mcp_server.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/mcp_server.py)**：
  - 基於 `FastMCP` 開發標準 MCP Server，完美整合 Cursor、Claude Desktop、Windsurf 與 Antigravity。
  - **Tool 1: `analyze_stock_with_committee`**: 讓外部 IDE/客戶端一鍵召集 14 位傳奇大師進行多輪圓桌辯論與投資決策。
  - **Tool 2: `get_stock_quant_audit`**: 免 LLM 亞秒級計算任何美股/台股/港股/加密貨幣之完整量化風控與估值審計報告。

---

## 🚀 [v2.2.3] - 2026-08-29

### 🛡️ 1. 全域 Antigravity 規則部署與跨語言多技術棧安全鐵律 (Multi-Stack Iron Rules)
- **全域 Antigravity 規則配置**：
  - 於全域路徑 `~/.gemini/config/AGENTS.md`、`~/.gemini/config/GEMINI.md`、`/Users/david/Documents/git/tbdavid2019/AGENTS.md` 與本專案 [AGENTS.md](file:///Users/david/Documents/git/tbdavid2019/ai-hedge-fund-API/AGENTS.md) 建立最高優先級【最高安全鐵律 · 絕對零容忍 (ZERO-TOLERANCE SECURITY IRON RULE)】。
- **跨語言金鑰隔離標準**：
  - 🐍 **Python**: 一律使用 `os.getenv("KEY_NAME")`。
  - 🟨 **JavaScript / TypeScript / Node.js**: 一律使用 `process.env.KEY_NAME` 或 `import.meta.env.VITE_KEY_NAME`。
  - ☁️ **Cloudflare Workers**: 一律透過 `env.KEY_NAME` 或 `wrangler secret put` 讀取，嚴禁寫入 `wrangler.toml` 或腳本常數中。
  - 🌐 **前端網頁 / HTML / 靜態網站**: 嚴禁在 `<script>` 標籤或 JS 變數硬編碼後端 API Key；一律透過後端 API 代理轉發。
  - 🐚 **Shell / Docker / CI**: 一律透過系統環境變數或受保護的 `.env` 注入。
- **物理層全域 Git 攔截機制**：
  - 於本機與遠端伺服器配置全域 `git config --global core.hooksPath ~/.git_hooks`（`~/.git_hooks/pre-commit`），在 Git 底層強制拒絕並中斷任何包含 `AIzaSy...`、`sk-...`、`gsk_...`、`ghp_...` 等特徵之提交。
- **歷史 Commit 徹底清洗重寫**：
  - 使用 `git filter-branch` 深層清洗所有歷史 Commit 並透過 `git push origin main --force` 強制覆蓋 GitHub，確保全倉庫歷史無任何真實金鑰殘留。

---

## 🚀 [v2.2.2] - 2026-08-29

### ⚡ 1. 預設主力模型優化為 Groq 極速輕量旗艦 `openai/gpt-oss-20b`
- **極速與低延遲推論**：將全系統預設主力模型設為 `openai/gpt-oss-20b`（兼顧超高並發吞吐量、低延遲與穩定性，並支援 `openai/gpt-oss-120b`）。
- **同步更新全局配置**：
  - 更新 [src/llm/models.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/llm/models.py)、[src/utils/llm.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/utils/llm.py)、[webui2.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/webui2.py)、[src/main.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/main.py)。
  - 同步更新 [skill.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/skill.md)、[README.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/README.md) 與 [AGENTS.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/AGENTS.md)。

---

## 🚀 [v2.2.1] - 2026-08-29

### 🐛 1. 修復 yfinance 尾列 NaN 導致市場價格無效 (NaN) 與無法下單 (Hold 0股) 之重大 Bug
- **根因定位**：
  - Yahoo Finance 在美股非開盤時段、週末或盤前同步時，`yf.Ticker().history()` 的最後一行常會返回包含空值之預留列（`Open: NaN, Close: NaN`）。
  - `src/tools/api.py` 過去未過濾 `NaN` 數值，導致 `Price` 物件攜帶 `NaN`；當 `risk_manager` 執行 `prices_df["close"].iloc[-1]` 時直接取得 `NaN` 股價，並傳遞給 `portfolio_manager`。
  - `portfolio_manager` 因無法計算 `max_shares`（計算為 0 股）且當前價格為 `NaN`，迫使大師與經理人只能給出「市場價格無效/缺失 (NaN)，維持觀望 (Hold 0股)」之非預期交易決策。
- **全面修復防護**：
  - [src/tools/api.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/tools/api.py)：在 `get_prices()` 中全面過濾 `Close <= 0` 或 `NaN` 行；在 `prices_to_df()` 中自動執行 `df.dropna(subset=['close'])`。
  - [src/agents/risk_manager.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/agents/risk_manager.py)：改採 `close_series = prices_df["close"].dropna()` 並驗證 `current_price > 0`，徹底杜絕 `NaN` 進入風控與下單模組。
  - [src/agents/portfolio_manager.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/agents/portfolio_manager.py)：加入股價正規化與防呆防護。

---

## 🚀 [v2.2.0] - 2026-08-29

### ⚡ 1. 切換主力模型為 Groq 極速推理架構並強化金鑰防洩漏安全機制
- **主力模型全面升級為 Groq**：
  - 預設主力 LLM 切換為 Groq 極速開源旗艦模型 `openai/gpt-oss-120b`（與備選 `openai/gpt-oss-20b`）。
  - 提供超高吞吐量與亞秒級推論延遲，支援 14 位分析師與投資圓桌會議即時決策。
- **雙層備援機制 (Fallback to Gemini)**：
  - 若遇 Groq 頻率限制或網路抖動，後端自動無縫降級至 Google Gemini `models/gemini-flash-latest`。
- **嚴格金鑰安全與程式碼去硬編碼 (Zero Hardcoded Keys)**：
  - 徹底移除程式碼中所有硬編碼的金鑰字串，所有 API 金鑰均嚴格自 `.env` 動態讀取。
  - `.env.example` 統一改為佔位符（Placeholders），杜絕因 Git Commit 洩漏金鑰之風險。
- **更新核心設定與代碼**：
  - [src/llm/models.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/llm/models.py)：更新 `AVAILABLE_MODELS`、`get_model()` 預設為 Groq `openai/gpt-oss-120b`。
  - [src/utils/llm.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/utils/llm.py)：`call_llm` 預設為 Groq。
  - [webui2.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/webui2.py) & [src/main.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/main.py)：預設模型與供應商切換為 `openai/gpt-oss-120b` / `Groq`。
  - [AGENTS.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/AGENTS.md)、[skill.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/skill.md) & [README.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/README.md)：同步更新架構與接口說明。

---

## 🚀 [v2.1.2] - 2026-08-29

### ⚡ 1. 移除失效 nen.com.tw 並全面升級 Google Gemini 最新旗艦模型
- **移除失效平台模型**：徹底移除不穩定的 `nen.com.tw` / `deepseek-v4-flash` 預設依賴。
- **全面升級主要與備用模型**：
  - 預設 LLM 與 Fallback 全面切換為 Google Gemini 最新模型 `models/gemini-flash-latest`（汰換 `gemini-2.5-flash`）。
  - 支援 Google Gemini 專用權杖環境變數 (`GEMINI_API_KEY`)。
  - 端點統一走 OpenAI 相容協議 `https://generativelanguage.googleapis.com/v1beta/openai/`，大幅提升 14 位分析師與投資圓桌會議推論之產出速度與雙語結構穩定度。
- **API 介面極簡化（前端解耦 LLM 實作細節）**：
  - 徹底自 [skill.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/skill.md)、`static/skill.md`、`static/swagger.json` 與 [README.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/README.md) 移除前端需要感知或傳遞 `modelName` / `modelProvider` 的反直覺設計。
  - 後端全面封裝 LLM 調度與自動容錯轉移，前端/調用端僅需傳入股票代號（`tickers`）與選填之分析參數。
- **清理失效模型**：自模型清單中移除已失效的 `qwen/qwen3.8-27b`。
- **更新核心設定與代碼**：
  - [src/llm/models.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/llm/models.py)：更新 `AVAILABLE_MODELS`、`get_model()` 與 `get_fallback_model()` 預設為 `models/gemini-flash-latest`。
  - [src/utils/llm.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/utils/llm.py)：`call_llm` 與安全降級邏輯更新。
  - [webui2.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/webui2.py) & [src/main.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/main.py)：預設模型與供應商全面切換為 `models/gemini-flash-latest` / `Gemini`。
  - [AGENTS.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/AGENTS.md) & [.env.example](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/.env.example)：同步更新開發規範與環境變數範本。

---

## 🚀 [v2.1.1] - 2026-08-29

### 🔑 1. 修復 LLM 憑證過期與多級容錯降級機制 (解決分析師 Agent 中性 0% 無反應問題)
- **問題根因修復**：修復了因 `PRIMARY_API_KEY`（`nen.com.tw`）權杖過期與 `FALLBACK_API_KEY`（OpenAI）無效，導致巴菲特、蒙格、伍德、貝瑞、林區、費雪、WSB、葛拉漢、艾克曼、裴洛西與投資組合經理等 11 位 LLM 分析師因 401 錯誤而退回預設 `neutral 0%` 的問題。
- **更新有效平台 Token**：更新 `nen.com.tw` 有效金鑰，並支援 `deepseek-v4-flash` 與 `gpt-5-mini` 等核心模型。
- **多級備用容錯架構升級**：
  - 升級 [src/llm/models.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/llm/models.py) 的 `get_fallback_model()`，動態支援 `FALLBACK_BASE_URL`、`FALLBACK_MODEL`（預設 Gemini 2.5 Flash / OpenAI compatible）與 `FALLBACK_API_KEY`，擺脫過去寫死 OpenAI 官方 URL 導致額度不足時無法自動切換的問題。
  - 增強 [src/utils/llm.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/utils/llm.py) 的 JSON 提取容錯能力（支援無語言標籤的 markdown 區塊與末尾逗號正規化修復）。
  - 更新 [src/round_table/engine.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/round_table/engine.py) 的圓桌會議降級調用邏輯。

---

## 🚀 [v2.1.0] - 2026-08-27

### 🗼 1. 導入 Watchtower 自動化維運與 yfinance 自主檢測重建機制
- **整合 Watchtower 自動發布守護進程**：
  - 導入輕量級 (15MB) Golang 運維工具 [Watchtower](https://containrrr.dev/watchtower/)（`containrrr/watchtower`），透過標籤 `com.centurylinklabs.watchtower.enable=true` 實現無人值守自動熱更新。
  - 新增 [scripts/start_watchtower.sh](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/scripts/start_watchtower.sh) 提供一鍵啟動腳本。
  - 新增 [docker-compose.yml](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/docker-compose.yml) 支援 API 服務與 Watchtower 雙容器標準編排。
- **yfinance PyPI 版本自主檢測與自動 Docker 重建**：
  - 新增 [scripts/check_and_update_yfinance.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/scripts/check_and_update_yfinance.py)：自動對比容器內部與 PyPI 上最新的 `yfinance` 版本。
  - 新增 [scripts/auto_rebuild_yfinance.sh](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/scripts/auto_rebuild_yfinance.sh)：當 PyPI 推出新版 `yfinance` 時，自動觸發 Docker 映像重構、重啟容器並執行 `/api/health` 與 Ticker 功能校驗，可無縫加入 Crontab 定時排程。
- **文檔與指令更新**：在 [README.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/README.md) 與 [AGENTS.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/AGENTS.md) 完整記錄 Watchtower 與自動維護指令。

---

## 🚀 [v2.0.3] - 2026-08-27

### 🌐 1. 優先採用 2MD SERP 高速金融新聞搜尋與修復 yfinance 結構解析
- **2MD SERP 新聞優先化**：在 [src/tools/api.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/tools/api.py) 中，將 2MD 即時搜尋 (`2md.aiurl.tw` / `2md.glsoft.ai` / `create360.ai`) 列為第一優先新聞源，並針對台股（`2330.TW`、`*.TWO`）、港股（`*.HK`）與美股動態自適應搜尋關鍵字（例如 `{ticker} 台灣 股票 財經 新聞`），大幅提升非美股新聞涵蓋度與時效性。
- **修復現代 yfinance 新聞結構解析**：全面支援新版 yfinance 回傳之巢狀 `content` 物件（解析 `clickThroughUrl`、`canonicalUrl` 等新欄位），並向下相容舊版扁平結構，徹底修復過去 yfinance 新聞標題與連結遺失問題。
- **歷史價格解析容錯強化**：在 Yahoo Finance 歷史 K 線解析中加入單列異常跳過邏輯，防止單一損毀數據中斷整體歷史股價序列。

---

## 🚀 [v2.0.2] - 2026-08-26

### 🌐 1. 全面支援英文與繁體中文雙語輸出 (Bilingual Reasoning & Debates)
- **AI 分析師雙語推論**：升級 [src/utils/llm.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/utils/llm.py) 的 `call_llm`，自動為 14 位投資大師（巴菲特、蒙格、伍德、貝瑞、林區、費雪、WSB、葛拉漢、艾克曼、裴洛西、估值、基本面等）與投資組合經理注入雙語規範，回傳清晰的英文與繁體中文（【繁體中文解析】...）詳細推論。
- **圓桌會議委員會雙語辯論**：升級 [src/round_table/engine.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/round_table/engine.py)，使辯論逐字稿 (`conversation_transcript`)、摘要 (`discussion_summary`)、共識觀點 (`consensus_view`) 與異議觀點 (`dissenting_opinions`) 全面包含英文與繁體中文對照。
- **情緒分析師雙語升級**：在 [src/agents/sentiment.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/agents/sentiment.py) 增加新聞情緒統計與內部人交易數據之繁體中文解讀。

---

## 🚀 [v2.0.1] - 2026-08-26

### 🛡️ 1. 修復技術指標 NaN 導致 Node.js JSON.parse 解析失敗問題 (RFC 8259 嚴格相容)
- **問題根因修復**：修復了當歷史價格區間較短（如預設 3 個月）時，6 個月動能指標 `momentum_6m` 與長週期波動率計算產出 Python `NaN`，在 JSON 序列化中輸出非標準 `NaN` 字符，導致 Node.js / 前端 Next.js (`route.ts`) 執行 `JSON.parse()` 時拋出 `SyntaxError: Unexpected token 'N', ... NaN is not valid JSON` 的嚴重問題。
- **技術指標滾動計算強化**：在 [src/agents/technicals.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/agents/technicals.py) 加入 `min_periods=1` 與 `safe_float` 容錯轉換，確保在任何歷史長度下皆能產出合法數值。
- **全局 JSON 淨化攔截**：在 [webui2.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/webui2.py) 實作 `sanitize_json_output` 遞迴過濾器，保證所有 API 回傳數據（`/api/analysis`、`/api/round_table`）中的 `NaN`、`Infinity` 與 `-Infinity` 一律安全轉換為標準 JSON `null` 或合法浮點數。
- **更新 API Skill 規範**：在 [skill.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/skill.md) 與 `static/skill.md` 清楚載明 RFC 8259 JSON 嚴格相容性保證與 Node.js / TypeScript 安全指南。

---

## 🚀 [v2.0.0] - 2026-08-26

### 🌐 1. 導入 2md 即時搜尋與社群風向抓取
- **多節點高可用**：整合 `https://2md.aiurl.tw/`（主要）、`https://2md.glsoft.ai/`（備用 1）、`https://create360.ai/`（備用 2），提供自動故障轉移。
- **即時新聞與情緒**：重構 [src/tools/api.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/tools/api.py) 的新聞抓取，加入金融情緒詞彙即時打分，解決過往 Yahoo 新聞預設全為 neutral 的問題。
- **WSB / Reddit 智能降級**：升級 [src/agents/wsb_agent.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/agents/wsb_agent.py)，在 Reddit PRAW 憑證失效時，自動透過 2md 搜尋 r/wallstreetbets 與社群討論，精準捕捉迷因熱度與散戶動能。
- **非美股支援強化**：台股（如 `2330.TW`）與港股在缺乏 SEC 內部人交易申報時，自動調整為 100% 新聞與社群情緒權重。

---

### 🏛️ 2. 全新多輪投資圓桌會議 (Multi-Round Round Table)
- **14 位傳奇投資分析師**：補齊巴菲特、蒙格、葛拉漢、伍德、艾克曼、裴洛西、麥可·貝瑞、彼得·林區、菲利普·費雪、WSB、技術分析師、基本面分析師、情緒分析師、估值分析師的 Persona 與辯論風格。
- **結構化多輪辯論引擎**：重構 [src/round_table/engine.py](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/src/round_table/engine.py)，支援可設定輪數（開場陳述 ➔ 交叉質疑與反駁 ➔ 委員會共識決策）。
- **API 與獨立端點**：
  - `/api/analysis` 支援 `"enableRoundTable": true, "roundTableRounds": 2` 參數。
  - 新增專用端點 `POST /api/round_table`，支援直接傳入各分析師訊號進行獨立辯論。
- **Discord 整合**：分析報告自動嵌入圓桌會議辯論摘要、主要共識與異議觀點。

---

### 🤖 3. 現代 LLM 模型與自訂端點擴充
- **支援現代模型**：
  - **Anthropic**: Claude 3.7 Sonnet, Claude 3.5 Sonnet, Claude 3.5 Haiku
  - **OpenAI**: GPT-4o, GPT-4o-mini, GPT-4.5 Preview, o1, o3-mini
  - **Google Gemini**: Gemini 2.0 Flash, Gemini 2.0 Pro, Gemini 1.5 Pro
  - **DeepSeek**: DeepSeek-V3 (`deepseek-chat`), DeepSeek-R1 (`deepseek-reasoner`)
  - **Groq**: LLaMA-3.3 70B, DeepSeek-R1 Distill 70B
- **自訂 Base URL 支援**：透過 `OPENAI_BASE_URL` 或 `CUSTOM_BASE_URL` 支援 OneAPI、NewAPI 或本地 Ollama 模型串接。

---

### 📑 4. 文檔與 Swagger UI 升級
- 新增 [AGENTS.md](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/AGENTS.md) 完整記載 14 位分析師模型與圓桌會議機制。
- 更新 [static/swagger.json](file:///Users/david/git/tbdavid2019/ai-hedge-fund-API/static/swagger.json) 與 Swagger UI（`/docs`、`/swagger`）至 OpenAPI 3.0.3 / v2.0.0 規範。

---

## 📦 [v1.2.0] - 2025-12-01
- 新增健康檢查端點 `/api/health` 與 Swagger UI 文檔頁面 `/docs`。
- 根據標的物數量動態計算投資上限比例（單一標的 100%、多標的平均分散）。
- 支援非美股代號自動轉換（如台股 `2330.TW`、港股 `0001.HK`、陸股 `600519.SS`）。

---

## 📦 [v1.1.0] - 2025-06-20
- 擴充 Michael Burry、Peter Lynch、Phil Fisher、Nancy Pelosi 等投資大師 Agent。
- 加入 Discord Webhook 通知功能。
- 支援以 Docker 映像檔進行容器化部署。

---

## 📦 [v1.0.0] - 2025-03-21
- 初始版本發布：基於 LangGraph 實現 AI 對沖基金分析架構。
- 內建 Flask API 服務與 WebSocket 即時日誌廣播。
