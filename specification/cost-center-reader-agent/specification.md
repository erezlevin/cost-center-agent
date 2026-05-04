# Specification: cost-center-reader-agent

> **Guidelines**: Read [guidelines.md](../guidelines.md) and [guidelines-agent.md](../guidelines-agent.md) before executing ANY tasks below. Follow all constraints described there throughout execution.

## Basic Setup

- [ ] Read the project input (`product-requirements-document.md`, `intent.md`)
- [ ] Bootstrap agent code in `assets/cost-center-reader-agent/` using skill `sap-agent-bootstrap` (invoke from inside `assets/cost-center-reader-agent/`, use copy commands — do NOT create files manually)
- [ ] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`

## Cost Center Retrieval Tool

- [ ] Create `assets/cost-center-reader-agent/app/tools/cost_center_tool.py` with a single async tool function `get_top_cost_centers`:
  - Tool docstring must explain it retrieves the top 5 cost centers from S/4HANA via MCP
  - The tool calls the `list_a_costcenter` MCP tool with `top=5` and `select="ControllingArea,CostCenter,CostCenterName,CostCenterDescription,CompanyCode,CostCenterCurrency"`
  - The tool formats and returns a list of cost center dicts with the selected fields
  - MCP tool schema reference: `specification/cost-center-reader-agent/api-specs/mcp-spec-ce-costcenter-list_a_costcenter.json`
  - MCP server ORD ID: `sap.s4:apiResource:CE_COSTCENTER_0001_MCP:v2`

## Agent Configuration

- [ ] In `assets/cost-center-reader-agent/app/agent.py`:
  - Set the `@prompt_section` system prompt to instruct the agent to:
    - Answer requests for cost center data using the `get_top_cost_centers` tool
    - Present results in a clearly formatted list showing: Cost Center ID, Name, Description, Controlling Area, Company Code, Currency
    - Never hallucinate cost center data; always use the MCP tool
    - If the tool fails or returns no results, inform the user clearly
  - Wire `get_top_cost_centers` from `tools/cost_center_tool.py` into the agent's tool list via `mcp_tools.py`

## Business Step Instrumentation

- [ ] Implement business step instrumentation for each milestone from the PRD: structured logging with pattern `[MILESTONE_ID].[achieved|missed]: [description]` and OpenTelemetry custom spans (`@tracer.start_as_current_span`) wrapping each business step:
  - **M1** (Agent Invoked): log `M1.achieved: agent invoked for cost center retrieval` when the agent receives a cost center query; `M1.missed: agent did not receive a valid cost center request` otherwise
  - **M2** (Cost Center Tool Called): log `M2.achieved: cost center MCP tool called successfully` before dispatching the tool call; `M2.missed: cost center MCP tool call was not dispatched` on failure
  - **M3** (Data Retrieved): log `M3.achieved: cost center data retrieved from S/4HANA` when MCP returns non-empty results; `M3.missed: no cost center data returned from S/4HANA` on empty/error
  - **M4** (Top 5 Returned): log `M4.achieved: top 5 cost centers returned to user` after formatting; `M4.missed: agent failed to return formatted cost center results` on error
- [ ] Verify `auto_instrument()` is called at top of `main.py` before any AI framework imports

## MCP Wiring

- [ ] Wire MCP tool loading in `agent.py` using `get_mcp_tools()` from `mcp_tools` module — see guidelines for canonical pattern. NEVER create direct HTTP clients (`requests`, `httpx`, OData client) for SAP APIs.
- [ ] Add the MCP server dependency to `assets/cost-center-reader-agent/asset.yaml` under `requires`:
  ```yaml
  requires:
    - name: ce-costcenter-mcp-server
      kind: mcp-server
      ordId: sap.s4:apiResource:CE_COSTCENTER_0001_MCP:v2
  ```
- [ ] Generate `mcp-mock.json` using the `mcp-mock-config` skill (required before tests can run); mock data must include 5 representative cost center entries with fields: `ControllingArea`, `CostCenter`, `CostCenterName`, `CostCenterDescription`, `CompanyCode`, `CostCenterCurrency`

## Testing

- [ ] `conftest.py` only sets `IBD_TESTING=true` — this causes the agent to run with mock MCP tool results during tests
- [ ] Write unit test `tests/test_cost_center_tool.py` — tests the `get_top_cost_centers` tool with mocked MCP results:
  - Test that `top=5` is passed to the MCP tool
  - Test that the correct fields are returned in the response
  - Test error handling when MCP returns empty or fails
  - Run immediately after writing
- [ ] Write one integration test `tests/test_integration.py` executing end-to-end agent flow with real LLM:
  - Ask the agent: "Show me the top 5 cost centers"
  - Assert the response contains cost center data (IDs and names)
  - Mock external MCP calls (use `IBD_TESTING=true` fixture)
- [ ] Run `pytest` from `assets/cost-center-reader-agent/` (no args, no extra flags — `pytest.ini` configures everything)
- [ ] If coverage < 70%, add targeted tests until threshold met
- [ ] Verify `assets/cost-center-reader-agent/app/agent.py` has exactly 3 decorated functions (`@agent_model`, `@agent_config`, `@prompt_section`) — run `grep -c "^@agent_model\|^@agent_config\|^@prompt_section" assets/cost-center-reader-agent/app/agent.py` and confirm it returns 3
- [ ] Run `pytest` again from `assets/cost-center-reader-agent/` (no args) to generate final `test_report.json`
- [ ] Verify `test_report.json` exists in `assets/cost-center-reader-agent/`
