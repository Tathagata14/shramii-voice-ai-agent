# LangGraph Workflow Architecture

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	calling_agent(calling_agent)
	detail_agent(detail_agent)
	rag_agent(rag_agent)
	decision_agent(decision_agent)
	human_handoff(human_handoff)
	final_response(final_response)
	__end__([<p>__end__</p>]):::last
	__start__ --> calling_agent;
	calling_agent -.-> decision_agent;
	calling_agent -.-> detail_agent;
	decision_agent -.-> final_response;
	decision_agent -.-> human_handoff;
	detail_agent -.-> decision_agent;
	detail_agent -.-> rag_agent;
	human_handoff --> final_response;
	rag_agent --> decision_agent;
	final_response --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```
