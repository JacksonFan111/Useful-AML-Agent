# Useful Agent: a good assistant, not a complicated machine

**Six questions about building AI that actually helps.** · 11 December 2026

Imagine you are going to the supermarket. You need milk, bread and two apples. You have $16. You would like to shop at the little market near home, but only if it costs no more than $2 extra.

A useful assistant does not need ten agents discussing this. It needs the list, reliable prices, a calculator, a way to remember your preference and a rule that it cannot spend your money without permission. That is ADIL, or Useful Agent, in its simplest form.

## 1. What does the architecture look like?

Think of an assistant with a notebook, a calculator and access to a filing cabinet. The AI understands what you want. The filing cabinet supplies the facts. The calculator does the arithmetic. A final check catches mistakes. The notebook records what you explicitly want remembered.

In our software, these are a user interface, an optional language model, a source reader, a small runtime of permitted tools, a checker and a local memory database. If a calculation already has a reliable formula, ordinary code does it. The model is useful when the instructions are ambiguous or the information is difficult to read. We do not need a separate AI for every box.

## 2. How does the agent remember?

Think of a supermarket cashier who remembers that you prefer a paper receipt. The cashier should remember the preference, not assume that every customer wants paper.

Our example starts with fictional prices. The cheapest shopping list is $11.50. You tell the assistant you prefer Corner Market, with a maximum $2 premium, and explicitly save it. The next run selects that shop for $13.00. The $1.50 extra is acceptable. If your budget drops to $12, the cheaper plan wins. Withdraw the preference and the original $11.50 plan returns.

We keep the earlier experience separate from the active preference. A new instruction wins over an old preference. Financial reporting knowledge is stored separately from shopping preferences. This is remembering, not retraining the model's brain. Withdrawal stops future use; it does not erase local history.

## 3. Where do the facts come from?

The way a good assistant obtains facts is surprisingly ordinary: read the receipt, check the shop's price list, ask the person who knows. At work, read an approved procedure, a database extract, a report, or the regulator's official guidance. Use authorised access, note when the information was obtained, and preserve its source.

The shopping demo accepts your own CSV price list. The reporting workspace reads PDF and Excel files. We record the source and location of each result. Prices in the demo are fictional, and imported prices are not live-verified. Websites, live databases and regulator feeds are possible future connections, not automatically connected sources. No source is trustworthy simply because an AI found it.

## 4. Can it really become a domain expert?

Think of a new employee at a small supermarket. They read the instructions, watch a shift, try a job, make a mistake, learn why it happened, and do better next time. A good manager tests them on a different situation, not the same example they memorised.

The AI equivalent is: read relevant material, try a real task, compare with a trusted answer, save the corrected lesson after review, and test it on a new task. Keep old lessons separate from current rules. If the manager changes a policy, check its authority and effective date rather than trusting memory blindly.

There are two different meanings of training. Model training changes the model's weights. Application learning gives an existing model better context, tools, examples and reviewed memories. ADIL implements the second, in a limited way. Its shopping preferences change later behaviour, and its reporting workspace can retain reviewed notes. Neither proves that the system can autonomously learn any profession. Independent expert-labelled tasks, fresh model calls, and tests on unseen cases would be required to demonstrate that.

## 5. What does Claude's engineering research actually tell us?

Anthropic's [Building effective agents](https://www.anthropic.com/research/building-effective-agents) (19 December 2024) recommends starting with simple solutions. A fixed workflow is often enough when a task is well defined. Use flexible model-driven agents when the problem demands them.

[The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory) (6 November 2026) shows how agents can retain notes and consolidate experience between sessions. In one CL-Bench database task, Opus 5.5's mean reward rose from 0.655 without memory to 0.838 with memory. That is a specific experiment, not a general guarantee of expertise.

[Migrating our Messages API to Rust](https://www.anthropic.com/research/migrating-api-to-rust) (25 November 2026) describes how verifying a live service became harder than generating the replacement code. The company reports about 70% lower CPU use per request after its migration. The relevant lesson for us is to check actual behaviour, not to rewrite everything in Rust.

[Redesigning source control at Anthropic](https://www.anthropic.com/research/redesigning-source-control) (13 October 2026) describes its response to more than 30,000 merged changes a day in September, up from around 2,500 in May. When agents create work faster, coordinating changes matters. We keep Git, but use versioned memory and prevent stale updates from silently overwriting newer ones.

All four are Anthropic's own reports. Their results are not ADIL's performance. They suggest a practical rule: as AI generation improves, make the checking, remembering and coordination reliable. Add complexity only when it helps.

## 6. What is an actually effective agent?

The answer is a task completed correctly enough to be useful. In our supermarket example, the system can calculate a list, cite the supplied prices, respect the stated budget when a feasible plan exists, and identify missing prices rather than invent them. It never makes a purchase. The optional Claude integration drafts a task from plain language; you review it before running. The bundled workflow runs without an API key. No live model comparison was performed.

We also reran the historical financial reporting example: an 18-page PDF and a 19-sheet workbook, 10 previously proposed knowledge items, 18 matching source references and six native calculation outputs checked against manual arithmetic. Six review issues remained. No private notes were published and no original file was changed. The experiment uses previously proposed knowledge, not fresh model reasoning. It is evidence for bounded software behaviour, not regulatory sign-off or autonomous expertise.

In v2.3, 145 software tests passed in the new and adjacent suites; the browser workflow also passed using a bridge to real API responses. These are software checks, not an AI accuracy score.

**The point:** do not build a machine that looks intelligent. Build a small assistant that saves someone time, knows what it knows, asks for help when needed, and gets better at the next task. Then prove it with real users and new examples.
