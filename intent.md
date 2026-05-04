# S/4HANA Cost Center Reader Agent

Simple AI agent that retrieves the top 5 cost centers from an SAP S/4HANA system.

## Business challenge

A user needs a simple agent that can query an SAP S/4HANA system and return the top 5 cost centers.

## Key Milestones

1. **Agent Invoked** – User sends a request to the agent asking for the top 5 cost centers.
2. **Cost Center Tool Called** – Agent invokes the Cost Center MCP tool against the S/4HANA system.
3. **Data Retrieved** – Agent receives the cost center list from S/4HANA.
4. **Top 5 Returned** – Agent presents the top 5 cost centers in a structured, readable response.

## Business Architecture (RBA)

### End-to-End Process

Finance (E2E-222)

### Process Hierarchy

```
Finance (E2E-222)
└── Plan to Optimize Financials (generic)
    └── Plan and analyze financials (generic)
        └── Perform management accounting (BA-2672)
└── Record to Report (generic)
    └── Perform accounting and financial close (generic)
        └── Perform financial reporting (BA-2680)
```

### Summary

Reading cost centers from S/4HANA maps to the Finance E2E, specifically the management accounting and financial reporting activities, which rely on cost center master data as a foundational financial structure element.

## Fit Gap Analysis

| Requirement (business) | Standard asset(s) found | API ORD ID | MCP Server ORD ID | Gap? | Notes / assumptions |
| ---------------------- | ----------------------- | ---------- | ----------------- | ---- | ------------------- |
| Read cost center master data from S/4HANA | SAP S/4HANA Cloud – Financial Master Data Management (Mandatory) | `sap.s4:apiResource:CE_COSTCENTER_0001:v1` | `sap.s4:apiResource:CE_COSTCENTER_0001_MCP:v2` ✓ | No | MCP server available; CE_COSTCENTER_0001 is the Cloud Public Edition API |
| Limit result to top 5 cost centers | — | — | — | No | Agent-side filtering via `$top=5` query parameter |

### Key findings

- The `CE_COSTCENTER_0001` OData API (Cost Center, S/4HANA Cloud Public Edition) is the primary data source and has a fully provisioned MCP server (`CE_COSTCENTER_0001_MCP:v2`).
- The MCP server enables the agent to call cost center read operations directly without custom HTTP integration.
- Limiting to top 5 is trivially handled by OData's `$top` parameter, no gap.
- SAP S/4HANA Cloud Public Edition covers Financial Master Data Management as a Mandatory capability, fully supporting this use case.
- No custom backend development is required; the entire solution is the AI agent consuming the existing MCP server.

## Recommendations

### Simple Cost Center Reader Agent

#### Executive Summary

Build a minimal Python AI agent (A2A protocol) that uses the `CE_COSTCENTER_0001_MCP:v2` MCP server to call the Cost Center read API on S/4HANA and return the top 5 cost centers to the user.

#### Recommended Solution

A pro-code Python AI agent deployed on SAP App Foundation runtime. The agent is configured with a single MCP server (`CE_COSTCENTER_0001_MCP:v2`) and exposes one capability: retrieve and present the top 5 cost centers from S/4HANA. The agent uses the MCP tool to query the OData API with `$top=5` and formats the result for the user.

#### Recommended solution category

AI Agent

#### Intent fit
95%
