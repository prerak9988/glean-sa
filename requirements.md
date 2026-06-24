# Enterprise ChatBot

## Goal-
- to build a simple enterprise chatbot using Glean APIs and MCP. The solution should ingest documents with the Indexing API, verify them with the Search
API, and use the Chat API to return grounded answers with sources, all exposed through a local
MCP server with Search and Chat tools.

## Goal 2- 
The goal is to evaluate whether you can:
● Build something real with APIs + MCP,
● Explain your technical choices clearly.

## Task - 
The required task is to build a small enterprise chatbot using Glean APIs, in python

## Scenario
You should assume you are working with a company that wants to launch an internal chatbot for employees. The company has a small set of internal documents that are not yet available in Glean and wants those documents indexed so employees can discover and use them through chat.

## Additional Key Details for Infrastructure & management
● The solution must run in a secure cloud environment GCP
● It must handle enterprise-scale document ingestion (tens of thousands of documents,
refreshed daily).
● It must comply with SOC 2 and the customer's internal security and audit policies. 
● Cost - must be optimized for sustained usage, not just a one-time demo.
● The deployment must be observable — the customer needs to know when things break and why.
● Multiple teams with different permission levels will use the chatbot. Not everyone should see every document.

## Build a prototype that uses the following:
● Indexing API to ingest a constrained set of documents into a sandbox
datasource,
● Search API to check the searchability of the documents.
● Chat API to generate a grounded answer using the indexed documents.

## Required workflow
The solution should:
● Index a provided or candidate-selected document set into Glean,
● Confirm that the indexed documents are searchable.
● Accept a natural-language user question.
● Generate a grounded answer using the Glean Chat API,
● Return the answer with clear source references.

## MCP tool requirement
In addition to the above, you must expose your chatbot as a single MCP Server that can be invoked locally from an MCP-compatible client (for example Github copilot ). The server should have
two tools:
1. Search
a. Accepts a search query from the user.
b. Searches the Glean index for the top N results.
c. Returns back the documents along with some metadata.
2. Chat
a. Accept a natural-language question (required) and any optional parameters that
you deem useful.
b. Invoke Chat API with relevant parameters.
c. Return the final grounded answer and sources.

## Testing / UAT practices
I want to see whether you can:
● Understand how content is indexed into Glean.
● Make documents discoverable through search and chat.
● Orchestrate a simple end-to-end chatbot workflow across Indexing and Chat APIs.
● Explain tradeoffs, assumptions, and failure modes clearly.

## The credentials for the coding exercise are as follows - 
Datasource - interviewds
Indexing API token - 8KnBo8yrZFpfz2U8oiEiHWNzh+yjqiGA5+T+r2RQjOc=
app.glean.com - interviewee@sasandbox.com
Password - GleanOn123!
Client API Token - 8cJktq9cqT2UFcY2y31UzKz4OHqse+FQclebnU6zKoE=
Chat and Search API are enabled on this client api token. 


