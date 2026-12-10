async function api(path, body, token) { const r = await fetch('/api/' + path, body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json', ...(token ? { 'X-ADIL-Review-Token': token } : {}) }, body: JSON.stringify(body) }); const data = await r.json(); if (!r.ok)
    throw Error(data.error || 'Request failed'); return data; }
class Canvas extends React.Component {
    constructor(p) { super(p); this.state = { graph: null, catalog: [], selected: null, source: null, error: '', run: null, busy: false, add: 'refresh', notice: '' }; this.drag = null; this.move = e => this.dragMove(e); this.stop = () => { this.drag = null; window.removeEventListener('mousemove', this.move); window.removeEventListener('mouseup', this.stop); }; }
    componentWillUnmount() { this.stop(); }
    componentDidMount() { this.load(); }
    async load() { try {
        const [g, c] = await Promise.all([api('workflows/load', { domain: this.props.domain }), api('workflows/catalog')]);
        this.setState({ graph: g, catalog: c.nodes, selected: null, source: null, run: null, error: '' });
    }
    catch (e) {
        this.setState({ error: e.message });
    } }
    update(fn) { this.setState(s => ({ graph: fn(s.graph), run: null, notice: '' })); }
    add() { const { add, catalog } = this.state; const kind = catalog.find(c => c.type === add); const id = 'n' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6); this.update(g => ({ ...g, nodes: [...g.nodes, { id, type: add, label: kind.label, x: 50, y: 470 }] })); this.setState({ selected: id }); }
    connect(id, port = 'in') { const { source, graph, catalog } = this.state; if (!source)
        return; const a = graph.nodes.find(n => n.id === source.id), b = graph.nodes.find(n => n.id === id); const out = catalog.find(c => c.type === a.type).output, input = catalog.find(c => c.type === b.type).inputs[port]; if (!input || input !== out || source.id === id) {
        this.setState({ error: `Incompatible ports: ${out} → ${input}` });
        return;
    } this.update(g => ({ ...g, edges: [...g.edges.filter(e => e.to !== id || (e.target_port || 'in') !== port), { from: source.id, to: id, ...(source.port !== 'out' ? { source_port: source.port } : {}), ...(port !== 'in' ? { target_port: port } : {}) }] })); this.setState({ source: null, error: '' }); }
    remove() { const id = this.state.selected; this.update(g => ({ ...g, nodes: g.nodes.filter(n => n.id !== id), edges: g.edges.filter(e => e.from !== id && e.to !== id) })); this.setState({ selected: null, source: null }); }
    async act(kind) { this.setState({ busy: true, error: '', notice: '' }); try {
        const r = await api('workflows/' + kind, this.state.graph);
        if (kind === 'run')
            this.setState({ run: r });
        else
            this.setState({ notice: 'Workflow saved on server.' });
    }
    catch (e) {
        this.setState({ error: e.message });
    }
    finally {
        this.setState({ busy: false });
    } }
    dragStart(e, n) { if (e.button !== 0 || this.state.busy)
        return; this.drag = { id: n.id, x: e.clientX, y: e.clientY, nx: n.x, ny: n.y }; window.addEventListener('mousemove', this.move); window.addEventListener('mouseup', this.stop); this.setState({ selected: n.id }); }
    dragMove(e) { if (!this.drag)
        return; const d = this.drag; this.update(g => ({ ...g, nodes: g.nodes.map(n => n.id === d.id ? { ...n, x: Math.max(0, Math.round(d.nx + e.clientX - d.x)), y: Math.max(0, Math.round(d.ny + e.clientY - d.y)) } : n) })); }
    render() { const { graph: g, catalog, selected, source, error, run, busy, add, notice } = this.state; if (!g)
        return React.createElement("section", null, error || 'Loading workflow...'); const node = g.nodes.find(n => n.id === selected); const trace = run && run.nodes.find(n => n.id === selected); const width = Math.max(1480, ...g.nodes.map(n => n.x + 200)), height = Math.max(580, ...g.nodes.map(n => n.y + 125)); return React.createElement("section", { className: "workflow" },
        React.createElement("div", { className: "canvasTop" },
            React.createElement("div", null,
                React.createElement("div", { className: "eyebrow" },
                    "WORKFLOW STUDIO / ",
                    g.domain.toUpperCase()),
                React.createElement("h2", null, "Build your domain expert"),
                React.createElement("p", null, "Drag nodes. Click an output port, then a compatible input. Save or execute the graph.")),
            React.createElement("div", { className: "actions" },
                React.createElement("button", { disabled: busy, onClick: () => this.act('save') }, "Save workflow"),
                React.createElement("button", { disabled: busy, onClick: () => this.act('run') }, "Run workflow"),
                React.createElement("button", { disabled: busy, onClick: () => this.load() }, "Reload"))),
        error && React.createElement("div", { role: "alert", className: "error" }, error),
        notice && React.createElement("p", null, notice),
        React.createElement("div", { className: "canvasBar" },
            React.createElement("label", null,
                "Workflow name ",
                React.createElement("input", { disabled: busy, value: g.name, onChange: e => this.update(g => ({ ...g, name: e.target.value })) })),
            React.createElement("select", { "aria-label": "Node type", value: add, disabled: busy, onChange: e => this.setState({ add: e.target.value }) }, catalog.filter(c => c.type !== 'trigger').map(c => React.createElement("option", { key: c.type, value: c.type }, c.label))),
            React.createElement("button", { disabled: busy, onClick: () => this.add() }, "Add node"),
            React.createElement("button", { disabled: busy || !selected || node.type === 'trigger', onClick: () => this.remove() }, "Delete node"),
            React.createElement("span", null, source ? 'Choose an input port' : 'Select a node to inspect'),
            run && React.createElement("strong", { "data-testid": "workflow-status" },
                run.status,
                " \u00B7 ",
                run.nodes.length,
                " nodes")),
        React.createElement("div", { className: "canvasScroll" },
            React.createElement("div", { className: "graph", style: { width, height } },
                React.createElement("svg", { className: "links", width: width, height: height }, g.edges.map((e, i) => { const a = g.nodes.find(n => n.id === e.from), b = g.nodes.find(n => n.id === e.to); if (!a || !b)
                    return null; const x = a.x + 174, y = a.y + 55 + ((e.source_port === 'false') ? 20 : 0), xx = b.x, yy = b.y + 55 + ((e.target_port === 'right') ? 20 : 0); return React.createElement("g", { key: i },
                    React.createElement("path", { d: `M${x} ${y} C${x + 45} ${y} ${xx - 45} ${yy} ${xx} ${yy}`, stroke: "#76a49c", strokeWidth: "3", fill: "none" }),
                    React.createElement("path", { d: `M${x} ${y} C${x + 45} ${y} ${xx - 45} ${yy} ${xx} ${yy}`, stroke: "transparent", strokeWidth: "14", fill: "none", style: { pointerEvents: 'stroke', cursor: 'pointer' }, onClick: () => !busy && this.update(g => ({ ...g, edges: g.edges.filter((_, j) => j !== i) })) },
                        React.createElement("title", null, "Click to remove link"))); })),
                g.nodes.map(n => { const c = catalog.find(c => c.type === n.type); const r = run && run.nodes.find(r => r.id === n.id); return React.createElement("div", { key: n.id, "data-testid": 'node-' + n.id, className: 'graphNode ' + (selected === n.id ? 'selected ' : '') + (r ? r.status : ''), style: { left: n.x, top: n.y }, onClick: () => this.setState({ selected: n.id }) },
                    React.createElement("div", { className: "nodeTitle", onMouseDown: e => this.dragStart(e, n) }, n.label),
                    React.createElement("div", { className: "nodeMeta" }, c.tool ? 'MCP · ' + c.tool : 'LOCAL TRIGGER'),
                    React.createElement("div", { className: "nodeState" },
                        r ? r.status : 'ready',
                        " ",
                        r && `${r.elapsed_ms} ms`),
                    Object.entries(c.inputs || {}).map(([port, typ], i) => React.createElement("button", { key: port, className: "port in", style: { top: 48 + i * 20 }, disabled: busy, "aria-label": 'Input ' + n.id + (port === 'in' ? '' : ' ' + port), title: port + ': ' + typ, onClick: e => { e.stopPropagation(); this.connect(n.id, port); } })),
                    (c.outputs || ['out']).map((port, i) => React.createElement("button", { key: port, className: 'port out ' + (source && source.id === n.id && source.port === port ? 'lit' : ''), style: { top: 48 + i * 20 }, disabled: busy, "aria-label": 'Output ' + n.id + (port === 'out' ? '' : ' ' + port), title: port + ': ' + c.output, onClick: e => { e.stopPropagation(); this.setState({ source: { id: n.id, port } }); } }))); }))),
        React.createElement("div", { className: "inspector" },
            React.createElement("div", null,
                React.createElement("h3", null, "Node inspector"),
                node ? React.createElement("div", null,
                    React.createElement("label", null,
                        "Label ",
                        React.createElement("input", { disabled: busy, value: node.label, onChange: e => this.update(g => ({ ...g, nodes: g.nodes.map(n => n.id === selected ? { ...n, label: e.target.value } : n) })) })),
                    React.createElement("p", null,
                        "Type: ",
                        node.type,
                        " \u00B7 Inputs: ",
                        JSON.stringify(catalog.find(c => c.type === node.type).inputs),
                        " \u00B7 Output: ",
                        catalog.find(c => c.type === node.type).output),
                    node.type === 'reflect' && React.createElement("label", null,
                        "Reflection limit ",
                        React.createElement("select", { value: (node.config || {}).max_iterations || 2, onChange: e => this.update(g => ({ ...g, nodes: g.nodes.map(n => n.id === selected ? { ...n, config: { max_iterations: Number(e.target.value) } } : n) })) }, [1, 2, 3].map(v => React.createElement("option", { key: v }, v)))),
                    React.createElement("button", { disabled: busy || !g.edges.some(e => e.to === selected), onClick: () => this.update(g => ({ ...g, edges: g.edges.filter(e => e.to !== selected) })) }, "Disconnect input")) : React.createElement("p", null, "Choose any node.")),
            React.createElement("div", null,
                React.createElement("h3", null, "Execution trace"),
                trace ? React.createElement("pre", null, JSON.stringify(trace, null, 2)) : React.createElement("p", null, "Run the workflow and select a node to inspect its actual response.")))); }
}
class DomainStudio extends React.Component {
    constructor(p) { super(p); this.state = { sources: null, candidates: [], releases: null, preview: null, candidate: '', reviewer: '', note: '', token: '', error: '', busy: false, notice: '' }; }
    componentDidMount() { this.load(); }
    async load() { try {
        const d = this.props.domain;
        const [sources, candidates, releases, preview] = await Promise.all([api('sources/' + d), api('candidates/' + d), api('releases/' + d), api('releases/' + d + '/preview').catch(e => ({ error: e.message }))]);
        this.setState({ sources, candidates, releases, preview, candidate: candidates.some(c => c.candidate_id === this.state.candidate) ? this.state.candidate : (candidates.find(c => c.status === 'candidate_ready_for_human_review') || {}).candidate_id || '' });
    }
    catch (e) {
        this.setState({ error: e.message });
    } }
    async action(kind) { this.setState({ busy: true, error: '', notice: '' }); try {
        const d = this.props.domain, { candidate, reviewer, note, token, releases } = this.state;
        const b = { reviewer, note, expected_current: releases.current };
        if (kind === 'publish')
            await api('releases/' + d + '/publish', { ...b, candidate_id: candidate }, token);
        else if (kind === 'rollback')
            await api('releases/' + d + '/rollback', { ...b, target: null }, token);
        else
            await api('workflows/run', await api('workflows/load', { domain: d }));
        await this.load();
        this.setState({ notice: kind === 'publish' ? 'Synthetic preview released.' : kind === 'rollback' ? 'Preview rolled back to baseline.' : 'Workflow completed; inspect candidates.' });
    }
    catch (e) {
        this.setState({ error: e.message });
    }
    finally {
        this.setState({ busy: false, token: '' });
    } }
    render() { const { sources, candidates, releases, preview, candidate, reviewer, note, token, error, busy, notice } = this.state; const ready = candidates.filter(c => c.status === 'candidate_ready_for_human_review'); return React.createElement("section", { className: "kernelStudio" },
        React.createElement("header", null,
            React.createElement("div", null,
                React.createElement("div", { className: "eyebrow" },
                    "DOMAIN STUDIO / ",
                    this.props.domain.toUpperCase()),
                React.createElement("h1", null, "Knowledge lifecycle"),
                React.createElement("p", null, "Inspect source contracts, compare candidate evidence, and explicitly release a synthetic preview.")),
            React.createElement("button", { disabled: busy, onClick: () => this.action('run') }, "Run domain factory")),
        error && React.createElement("div", { role: "alert", className: "error" }, error),
        notice && React.createElement("p", { role: "status" }, notice),
        React.createElement("h2", null, "1 \u00B7 Source inventory"),
        sources && React.createElement("div", null,
            React.createElement("p", null,
                sources.scheduler,
                " \u00B7 budget ",
                sources.budget.max_documents,
                " files / ",
                sources.budget.max_bytes,
                " bytes per run"),
            React.createElement("div", { className: "sourceGrid" }, sources.sources.map(s => React.createElement("article", { key: s.id },
                React.createElement("div", { className: "eyebrow" },
                    s.what,
                    " \u00B7 ",
                    s.status),
                React.createElement("h3", null, s.id),
                React.createElement("p", null,
                    "Where: ",
                    s.where),
                React.createElement("p", null,
                    "When: every ",
                    s.when_seconds / 3600,
                    "h \u00B7 How: ",
                    s.how),
                React.createElement("p", null,
                    "Who: ",
                    s.who),
                React.createElement("p", null,
                    "Authority: ",
                    s.authority,
                    " \u00B7 Last checked: ",
                    s.last_checked || 'Not yet'))))),
        React.createElement("h2", null, "2 \u00B7 Candidate and reviewer"),
        React.createElement("div", { className: "sourceGrid" },
            React.createElement("article", null,
                React.createElement("label", null,
                    "Candidate",
                    React.createElement("select", { "aria-label": "Candidate release", value: candidate, onChange: e => this.setState({ candidate: e.target.value }) },
                        React.createElement("option", { value: "" }, "Select candidate"),
                        ready.map(c => React.createElement("option", { key: c.candidate_id, value: c.candidate_id },
                            c.candidate_id.slice(0, 8),
                            " \u00B7 ",
                            c.regression.correct,
                            "/",
                            c.regression.total,
                            " regression")))),
                ready.find(c => c.candidate_id === candidate) && React.createElement("pre", null, JSON.stringify(ready.find(c => c.candidate_id === candidate).mapping, null, 2)),
                React.createElement("p", null, "Only recorded candidates are eligible. Current sources are re-evaluated at release time.")),
            React.createElement("article", null,
                React.createElement("label", null,
                    "Reviewer",
                    React.createElement("input", { "aria-label": "Reviewer", value: reviewer, onChange: e => this.setState({ reviewer: e.target.value }) })),
                React.createElement("label", null,
                    "Review reason",
                    React.createElement("input", { "aria-label": "Review reason", value: note, onChange: e => this.setState({ note: e.target.value }) })),
                React.createElement("label", null,
                    "Local reviewer token",
                    React.createElement("input", { "aria-label": "Reviewer token", type: "password", value: token, onChange: e => this.setState({ token: e.target.value }) })),
                React.createElement("p", null, "Set ADIL_REVIEW_TOKEN on the local server; the token is not saved in browser storage."),
                React.createElement("button", { disabled: busy || !candidate || !reviewer || !note || !token || !releases, onClick: () => this.action('publish') }, "Publish synthetic preview"),
                " ",
                React.createElement("button", { disabled: busy || !releases || !releases.current || !reviewer || !note || !token, onClick: () => this.action('rollback') }, "Rollback to baseline"))),
        React.createElement("h2", null, "3 \u00B7 Release and shadow preview"),
        releases && React.createElement("div", { className: "sourceGrid" },
            React.createElement("article", null,
                React.createElement("div", { className: "eyebrow" }, "ACTIVE PREVIEW"),
                React.createElement("h3", { "data-testid": "release-head" }, releases.current || 'Baseline'),
                React.createElement("p", null,
                    releases.releases.length,
                    " immutable release records \u00B7 ",
                    releases.events.length,
                    " pointer events"),
                React.createElement("pre", null, JSON.stringify(releases.events, null, 2))),
            React.createElement("article", null,
                React.createElement("div", { className: "eyebrow" }, "SHADOW CASE / NOT OPERATIONAL"),
                preview && preview.case ? React.createElement("div", null,
                    React.createElement("h3", { "data-testid": "preview-matches" },
                        preview.case.findings[0].evidence_ids.length,
                        " matching evidence records"),
                    React.createElement("p", null, preview.case.findings[0].status),
                    React.createElement("pre", null, JSON.stringify(preview.case.findings, null, 2))) : React.createElement("p", null, preview && preview.error || 'Loading')))); }
}
class JournalStudio extends React.Component {
    constructor(p) { super(p); this.state = { runs: [], selected: '', journal: null, error: '', artifact: null }; }
    componentDidMount() { api('journals').then(r => this.setState({ runs: r })).catch(e => this.setState({ error: e.message })); }
    async select(id) { this.setState({ selected: id, journal: null, artifact: null, error: '' }); if (id)
        try {
            this.setState({ journal: await api('journal/' + id) });
        }
        catch (e) {
            this.setState({ error: e.message });
        } }
    async inspect(digest) { try {
        this.setState({ artifact: await api('artifacts/' + digest) });
    }
    catch (e) {
        this.setState({ error: e.message });
    } }
    render() { const { runs, selected, journal, error, artifact } = this.state; return React.createElement("section", { className: "kernelStudio" },
        React.createElement("div", { className: "eyebrow" }, "EXECUTION STUDIO"),
        React.createElement("h1", null, "Run journal"),
        React.createElement("p", null, "Persisted checkpoints and content-addressed artifacts; interrupted runs remain inspectable, not automatically replayed."),
        error && React.createElement("div", { role: "alert", className: "error" }, error),
        React.createElement("select", { "aria-label": "Journal run", value: selected, onChange: e => this.select(e.target.value) },
            React.createElement("option", { value: "" }, "Choose run"),
            runs.map(r => React.createElement("option", { key: r.run_id, value: r.run_id },
                r.run_id.slice(0, 8),
                " \u00B7 ",
                r.status))),
        journal && React.createElement("div", { className: "sourceGrid" },
            React.createElement("article", null,
                React.createElement("h3", null,
                    journal.status,
                    " \u00B7 ",
                    journal.events.length,
                    " events"),
                journal.events.map(e => React.createElement("div", { className: "journalRow", key: e.seq },
                    React.createElement("b", null,
                        e.seq,
                        " \u00B7 ",
                        e.event),
                    React.createElement("small", null,
                        e.node_id || '',
                        " ",
                        e.status || ''),
                    (e.trace_artifact || e.result_artifact || e.graph_artifact) && React.createElement("button", { onClick: () => this.inspect(e.trace_artifact || e.result_artifact || e.graph_artifact) }, "Inspect artifact")))),
            React.createElement("article", null,
                React.createElement("h3", null, "Verified artifact"),
                artifact ? React.createElement("pre", { "data-testid": "journal-artifact" }, JSON.stringify(artifact, null, 2)) : React.createElement("p", null, "Select an artifact.")))); }
}
class App extends React.Component {
    constructor(props) { super(props); this.state = { domains: [], cases: [], selected: null, active: 'aml', note: '', error: '', busy: false, sandbox: null, view: 'canvas' }; }
    componentDidMount() { this.refresh().catch(e => this.setState({ error: e.message })); }
    async refresh() { const [domains, cases] = await Promise.all([api('domains'), api('cases')]); this.setState({ domains, cases }); }
    async action(fn) { this.setState({ busy: true, error: '' }); try {
        await fn();
        await this.refresh();
    }
    catch (e) {
        this.setState({ error: e.message });
    }
    finally {
        this.setState({ busy: false });
    } }
    render() {
        const { domains, cases, selected, active, note, error, busy, sandbox, view } = this.state;
        const domain = domains.find(d => d.id === active), item = cases.find(c => c.id === selected);
        const list = cases.filter(c => c.domain === active);
        const readable = s => s.replaceAll('_', ' ');
        return React.createElement("div", { className: "shell" },
            React.createElement("aside", null,
                React.createElement("div", { className: "brand" },
                    "ADIL",
                    React.createElement("span", null, " / INTELLIGENCE")),
                React.createElement("p", { className: "sub" }, "DOMAIN WORKSPACE / V0.6"),
                domains.map((d, i) => React.createElement("button", { className: active === d.id ? 'nav active' : 'nav', key: d.id, disabled: busy, onClick: () => this.setState({ active: d.id, selected: null, note: '', sandbox: null }) },
                    React.createElement("span", null,
                        "0",
                        i + 1),
                    d.name)),
                React.createElement("button", { className: "nav", onClick: () => this.setState({ view: view === 'canvas' ? 'cases' : 'canvas' }) }, view === 'canvas' ? 'Investigation workspace' : 'Workflow studio'),
                React.createElement("button", { className: "nav", onClick: () => this.setState({ view: 'domain' }) }, "Domain studio"),
                React.createElement("button", { className: "nav", onClick: () => this.setState({ view: 'journal' }) }, "Execution journal"),
                React.createElement("div", { className: "foot" },
                    "Python \u00B7 FastAPI \u00B7 Local only",
                    React.createElement("br", null),
                    "No regulated decisions")),
            React.createElement("main", null, view === 'canvas' ? React.createElement(Canvas, { key: active, domain: active }) : view === 'domain' ? React.createElement(DomainStudio, { key: active, domain: active }) : view === 'journal' ? React.createElement(JournalStudio, null) : React.createElement("div", null,
                React.createElement("header", null,
                    React.createElement("div", null,
                        React.createElement("div", { className: "eyebrow" }, "PLATFORM / DOMAIN EXPERT"),
                        React.createElement("h1", null, domain ? domain.name : 'Loading domain'),
                        React.createElement("p", null, domain && domain.workflow)),
                    React.createElement("button", { disabled: busy || !domain, onClick: () => this.action(async () => { const c = await api('cases', { domain: active }); this.setState({ selected: c.id, note: '' }); }) }, "Run demo investigation")),
                error && React.createElement("div", { role: "alert", className: "error" }, error),
                React.createElement("div", { className: "metrics" },
                    React.createElement("article", null,
                        React.createElement("small", null, "DOMAIN VERSION"),
                        React.createElement("strong", null, domain ? domain.version : '—')),
                    React.createElement("article", null,
                        React.createElement("small", null, "CASES"),
                        React.createElement("strong", null, list.length)),
                    React.createElement("article", null,
                        React.createElement("small", null, "AWAITING REVIEW"),
                        React.createElement("strong", null, list.filter(c => c.status === 'awaiting_review').length))),
                React.createElement("section", { className: "detail" },
                    React.createElement("h2", null, "Pre-data ingestion sandbox"),
                    React.createElement("p", null, "Plan, ingest, reason, validate and refine a candidate without publishing."),
                    React.createElement("button", { disabled: busy || !domain, onClick: () => this.action(async () => this.setState({ sandbox: await api('sandbox', { domain: active }) })) }, "Run validation loop"),
                    sandbox && React.createElement("div", null,
                        React.createElement("h3", { "data-testid": "sandbox-status" }, readable(sandbox.status)),
                        React.createElement("p", null,
                            sandbox.plan.selected.length,
                            " documents \u00B7 ",
                            sandbox.plan.planned_bytes,
                            " bytes \u00B7 ",
                            readable(sandbox.release)),
                        React.createElement("p", null,
                            "Development: ",
                            sandbox.iterations.map(i => `${i.development.correct}/${i.development.total}`).join(' → '),
                            " \u00B7 Held-out: ",
                            sandbox.heldout_before.correct,
                            "/",
                            sandbox.heldout_before.total,
                            " \u2192 ",
                            sandbox.heldout_after.correct,
                            "/",
                            sandbox.heldout_after.total),
                        React.createElement("h3", null, "Source contracts"),
                        sandbox.plan.selected.map(s => React.createElement("p", { key: s.id },
                            s.kind,
                            " \u00B7 ",
                            s.path,
                            " \u00B7 every ",
                            s.cadence_seconds / 86400,
                            " day(s) \u00B7 ",
                            s.bytes,
                            " bytes \u00B7 authority ",
                            s.authority)),
                        React.createElement("h3", null, "Document reasoning"),
                        sandbox.claims.map((c, i) => React.createElement("article", { className: "finding", key: i },
                            React.createElement("b", null,
                                c.subject,
                                ": ",
                                c.value || c.status),
                            React.createElement("p", null, c.rationale),
                            c.evidence.map((e, j) => React.createElement("p", { key: j },
                                e.source_id,
                                ":",
                                e.line,
                                " \u00B7 ",
                                e.quote)))),
                        React.createElement("h3", null, "Candidate workflow preview"),
                        sandbox.case_preview.map((p, i) => React.createElement("p", { key: i },
                            p.input_type,
                            " \u2192 ",
                            p.after || 'unmapped',
                            " \u00B7 ",
                            readable(p.decision))),
                        React.createElement("p", null,
                            "Active package unchanged: ",
                            String(sandbox.active_pack_unchanged)))),
                React.createElement("div", { className: "cols" },
                    React.createElement("section", null,
                        React.createElement("h2", null, "Case queue"),
                        list.map(c => React.createElement("button", { className: 'case ' + (selected === c.id ? 'chosen' : ''), key: c.id, onClick: () => this.setState({ selected: c.id, note: '' }) },
                            React.createElement("b", null, c.title),
                            React.createElement("small", null,
                                readable(c.status),
                                " \u00B7 ",
                                c.id.slice(0, 8)))),
                        !list.length && React.createElement("p", null, "No cases yet. Run a demo investigation."),
                        React.createElement("h2", null, "Domain pack"),
                        React.createElement("p", null, domain && domain.policy.description),
                        React.createElement("div", { className: "tags" }, domain && domain.ontology.map(x => React.createElement("span", { key: x }, x)))),
                    React.createElement("section", { className: "detail" },
                        React.createElement("h2", null, item ? item.title : 'Investigation details'),
                        item ? React.createElement("div", null,
                            React.createElement("div", { className: "status", "data-testid": "case-status" }, readable(item.status)),
                            item.findings.map((f, i) => React.createElement("article", { className: "finding", key: i },
                                React.createElement("small", null,
                                    "FINDING / ",
                                    f.status),
                                React.createElement("h3", null, f.statement),
                                React.createElement("p", null, f.action),
                                React.createElement("small", null,
                                    f.policy_id,
                                    " \u00B7 ",
                                    f.evidence_ids.join(', ') || 'No matching evidence'))),
                            React.createElement("h3", null, "Evidence registry"),
                            item.evidence.map(e => React.createElement("div", { className: "evidence", key: e.id },
                                React.createElement("b", null,
                                    e.id,
                                    " \u00B7 ",
                                    e.type),
                                React.createElement("p", null, e.text),
                                React.createElement("small", null,
                                    "SHA-256 ",
                                    e.sha256.slice(0, 16),
                                    "\u2026"))),
                            React.createElement("h3", null, "Review"),
                            item.status === 'awaiting_review' && React.createElement("div", null,
                                React.createElement("textarea", { "aria-label": "Reviewer note", placeholder: "Required reviewer note", value: note, onChange: e => this.setState({ note: e.target.value }) }),
                                React.createElement("div", { className: "actions" }, ['approved', 'escalated', 'further_evidence'].map(decision => React.createElement("button", { key: decision, disabled: busy || !note.trim() || (decision === 'approved' && item.findings.some(f => f.status !== 'verified_input')), onClick: () => this.action(() => api(`cases/${item.id}/review`, { decision, note })) }, readable(decision))))),
                            React.createElement("h3", null, "Audit timeline"),
                            item.audit.map((a, i) => React.createElement("p", { className: "audit", key: i },
                                a.action,
                                " \u00B7 ",
                                a.at,
                                " ",
                                a.note || ''))) : React.createElement("p", null, "Select a case to inspect findings and source evidence."))))));
    }
}

ReactDOM.render(React.createElement(App),document.getElementById("root"));
