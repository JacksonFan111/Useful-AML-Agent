# ADIL | YC founder memo

**One line:** AI investigators that learn a regulated institution's data and policies, then turn fragmented evidence into auditable cases.

**Problem:** Financial institutions repeatedly reconstruct institutional context across legacy data, documents and policies. Monitoring and alert systems alone do not remove investigative work.

**Solution:** ADIL separates a domain expert factory (classify, map, validate, release) from a case runtime (retrieve, check, present, review). AML is the first product; Tax/FIF, investment operations, insurance, regulatory reporting and risk share the core kernel. Domain-specific rules remain separately governed.

**Why now:** Language models, structured outputs and standard tool protocols enable richer source interpretation. The innovation hypothesis is controlled institutional knowledge compilation, not the underlying model.

**Customer:** Initially NZ/Australian mid-sized wealth managers and investment platforms, then fintechs. Validate through interviews with AML analysts, compliance leaders and technology owners. Ask for existing workflow time, source systems, alert mix, error costs, procurement constraints and sandbox access. No customer commitments have been established.

**Business model:** Paid design-partner pilot followed by annual SaaS subscription; US$60k ACV is an illustrative hypothesis, not established pricing. 20 such customers imply US$1.2m ARR, excluding services. Validate implementation cost and customer capacity gains before quoting ROI.

**Competition:** Existing monitoring, investigation and decision intelligence platforms. Test whether ADIL reduces integration time and review time while maintaining evidence quality; do not claim novelty or competitive superiority without comparative results.

**Founder fit:** Financial-services data and BI experience is relevant to source fragmentation and semantic mappings. Direct AML expertise, cofounder details and customer access must be confirmed by the founder. Do not invent them.

**Progress:** Ruby/React reference code, six synthetic domain packs, local MCP client/server, draft taxonomy factory, evidence checks and review gate. Seven offline tests / 36 assertions passed; HTTP and MCP smoke passed. React build blocked by DNS; model adapter untested live. No production deployment, pilots, revenue or validated regulatory compliance.

**90-second demo:** 0–15s show six domains; 15–35s run AML synthetic case; 35–55s inspect evidence and blocked approval; 55–70s escalate with note; 70–90s submit a new source type to the draft taxonomy endpoint and show that the approved pack stays unchanged. Demo requires locally installed frontend dependencies.

**Next milestones:** Three AML practitioners for discovery; one authorized design partner; shadow-mode benchmark against existing analyst workflow; independent security and compliance review; paid pilot. Expand only after measured repeatability.

**Ask:** YC support, design partners and qualified AML expertise. Funding amount and ownership details intentionally unspecified.


## Updated v0.3 demonstration

Run `ruby backend/server.rb`; open localhost:4567. Select AML, run validation loop, inspect source contracts, cited document reasoning and shadow-case matching. Run an ordinary investigation and escalate it. Repeat across six domains. No live model, customer data or automated release. 11 Ruby tests / 97 assertions, static HTTP assets and six-domain API and in-memory React integration passed; modern dependency install and direct browser navigation were blocked. The ingestion layer is the core product hypothesis, not a generic chatbot.
