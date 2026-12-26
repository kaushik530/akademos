import { useMemo, useState, type ReactNode } from "react";
import type { LessonSection } from "../../types";
import "./ConceptVisualizer.css";

type VisualSection = Extract<LessonSection, { type: "visualization_brief" }>;

const GRAPH: Record<string, string[]> = { A: ["B", "C"], B: ["D", "E"], C: ["F"], D: [], E: ["F"], F: [] };
const WEIGHTED: Record<string, [string, number][]> = { A: [["B", 4], ["C", 2]], B: [["C", 1], ["D", 5]], C: [["B", 1], ["D", 8], ["E", 10]], D: [["E", 2]], E: [] };

function Frame({ title, instruction, children, footer }: { title: string; instruction: string; children: ReactNode; footer: string }) {
  return <div className="concept-visualizer"><div className="cv-heading"><div><span>INTERACTIVE MODEL</span><h3>{title}</h3><p>{instruction}</p></div><span className="cv-live">LOCAL SIMULATION</span></div>{children}<p className="cv-footer">{footer}</p></div>;
}

function StackQueue() {
  const [mode, setMode] = useState<"stack" | "queue">("stack");
  const [items, setItems] = useState(["A", "B", "C"]);
  const [next, setNext] = useState(1);
  const [last, setLast] = useState("Choose an operation to see what changes.");
  const add = () => { const value = `N${next}`; setNext(next + 1); setItems(mode === "stack" ? [...items, value] : [...items, value]); setLast(`${mode === "stack" ? "Push" : "Enqueue"} ${value}: added at the ${mode === "stack" ? "top" : "rear"}.`); };
  const remove = () => { if (!items.length) { setLast("The structure is empty; there is nothing to remove."); return; } const value = mode === "stack" ? items[items.length - 1] : items[0]; setItems(mode === "stack" ? items.slice(0, -1) : items.slice(1)); setLast(`${mode === "stack" ? "Pop" : "Dequeue"}: removed ${value} from the ${mode === "stack" ? "top" : "front"}.`); };
  return <Frame title="Stack versus queue" instruction="Switch the rule, then add or remove an item. Watch which item leaves first." footer="Stack: last in, first out (LIFO). Queue: first in, first out (FIFO). This simulation changes only local lesson state.">
    <div className="cv-toolbar"><div className="cv-switch"><button className={mode === "stack" ? "active" : ""} onClick={() => { setMode("stack"); setLast("Stack selected: the newest item leaves first."); }}>Stack · LIFO</button><button className={mode === "queue" ? "active" : ""} onClick={() => { setMode("queue"); setLast("Queue selected: the oldest item leaves first."); }}>Queue · FIFO</button></div><button onClick={() => { setItems(["A", "B", "C"]); setNext(1); setLast("Reset to A, B, C."); }}>Reset</button></div>
    <div className={`cv-items ${mode}`} aria-label={`${mode} contents`}>{items.length ? items.map((item, i) => <span key={`${item}-${i}`} className={(mode === "stack" ? i === items.length - 1 : i === 0) ? "cv-next" : ""}>{item}<small>{mode === "stack" ? (i === items.length - 1 ? "TOP" : "") : (i === 0 ? "FRONT" : i === items.length - 1 ? "REAR" : "")}</small></span>) : <em>Empty</em>}</div>
    <div className="cv-actions"><button onClick={add}> {mode === "stack" ? "Push" : "Enqueue"} item</button><button onClick={remove}>{mode === "stack" ? "Pop" : "Dequeue"} item</button></div><p className="cv-status" role="status">{last}</p>
  </Frame>;
}

function Recursion({ memoized = false }: { memoized?: boolean }) {
  const [step, setStep] = useState(0);
  const calls = memoized ? ["fib(5)", "fib(4)", "fib(3)", "fib(2)", "fib(1) → 1", "fib(0) → 0", "fib(2) cache hit", "fib(3) cache hit", "fib(5) → 5"] : ["factorial(4)", "factorial(3)", "factorial(2)", "factorial(1) → base case", "return 1", "return 2", "return 6", "return 24"];
  const visible = calls.slice(0, step + 1);
  return <Frame title={memoized ? "Memoization removes repeated work" : "Call stack: descend and return"} instruction={memoized ? "Step through Fibonacci calls. Cached values prevent the same subproblem from being solved twice." : "Step through factorial(4). Calls descend until the base case, then return in reverse order."} footer={memoized ? "Memoization stores results by state (here, n). A cache hit reuses a result instead of expanding another call tree." : "Every recursive path needs a base case. The call stack grows on descent and unwinds as each call returns."}>
    <div className="cv-stack-trace">{visible.map((call, i) => <div key={`${call}-${i}`} className={i === visible.length - 1 ? "current" : ""}><b>{String(i + 1).padStart(2, "0")}</b><span>{call}</span>{memoized && call.includes("cache") && <em>CACHE HIT</em>}</div>)}</div>
    <div className="cv-actions"><button onClick={() => setStep(Math.max(0, step - 1))} disabled={step === 0}>Previous step</button><button onClick={() => setStep(Math.min(calls.length - 1, step + 1))} disabled={step === calls.length - 1}>Next step</button><button onClick={() => setStep(0)}>Restart</button></div><p className="cv-status" role="status">Step {step + 1} of {calls.length}</p>
  </Frame>;
}

function TreeTraversal() {
  const orders = { Inorder: ["D", "B", "E", "A", "F", "C", "G"], Preorder: ["A", "B", "D", "E", "C", "F", "G"], Postorder: ["D", "E", "B", "F", "G", "C", "A"] } as const;
  const [kind, setKind] = useState<keyof typeof orders>("Inorder"); const [step, setStep] = useState(0); const order = orders[kind];
  return <Frame title="Binary-tree traversal" instruction="Choose a traversal order and reveal one visited node at a time." footer="Inorder visits left, node, right. Preorder visits node, left, right. Postorder visits left, right, node. The sample tree is fixed for this walkthrough.">
    <div className="cv-toolbar"><select value={kind} onChange={e => { setKind(e.target.value as keyof typeof orders); setStep(0); }}>{Object.keys(orders).map(x => <option key={x}>{x}</option>)}</select><span>Visit sequence</span></div>
    <div className="cv-tree"><div className={`node n-a ${order.slice(0, step + 1).includes("A") ? "visited" : ""}`}>A</div><div className="branch-row"><div className={`node ${order.slice(0, step + 1).includes("B") ? "visited" : ""}`}>B</div><div className={`node ${order.slice(0, step + 1).includes("C") ? "visited" : ""}`}>C</div></div><div className="branch-row"><div className="node-pair"><div className={`node ${order.slice(0, step + 1).includes("D") ? "visited" : ""}`}>D</div><div className={`node ${order.slice(0, step + 1).includes("E") ? "visited" : ""}`}>E</div></div><div className="node-pair"><div className={`node ${order.slice(0, step + 1).includes("F") ? "visited" : ""}`}>F</div><div className={`node ${order.slice(0, step + 1).includes("G") ? "visited" : ""}`}>G</div></div></div></div>
    <div className="cv-sequence">{order.map((n, i) => <span key={n} className={i <= step ? "done" : ""}>{n}</span>)}</div><div className="cv-actions"><button onClick={() => setStep(Math.max(-1, step - 1))} disabled={step < 0}>Previous</button><button onClick={() => setStep(Math.min(6, step + 1))} disabled={step >= 6}>Visit next node</button><button onClick={() => setStep(-1)}>Reset</button></div><p className="cv-status" role="status">{step < 0 ? "Ready to start" : `Visited ${step + 1} of 7 nodes`}</p>
  </Frame>;
}

function Heap() {
  const [values, setValues] = useState([3, 7, 8, 12, 10]); const [message, setMessage] = useState("Min-heap: every parent is less than or equal to its children.");
  const insert = () => { const next = [...values, Math.max(...values, 0) + 2]; let i = next.length - 1; while (i > 0) { const p = Math.floor((i - 1) / 2); if (next[p] <= next[i]) break; [next[p], next[i]] = [next[i], next[p]]; i = p; } setValues(next); setMessage("Inserted a new value and sifted it upward until heap order was restored."); };
  const extract = () => { if (!values.length) return; const next = [...values]; const min = next[0]; const tail = next.pop()!; if (next.length) { next[0] = tail; let i = 0; while (true) { let smallest = i; const l = 2 * i + 1, r = l + 1; if (l < next.length && next[l] < next[smallest]) smallest = l; if (r < next.length && next[r] < next[smallest]) smallest = r; if (smallest === i) break; [next[i], next[smallest]] = [next[smallest], next[i]]; i = smallest; } } setValues(next); setMessage(`Extracted minimum ${min}; moved the last value to the root and sifted down.`); };
  return <Frame title="Min-heap operations" instruction="Insert a value or extract the minimum. The array representation maintains the heap-order invariant." footer="For index i: parent = floor((i−1)/2), left child = 2i+1, right child = 2i+2. Push and extract-min take O(log n) time.">
    <div className="cv-heap-tree">{values.map((v, i) => <span key={`${i}-${v}`} style={{ marginLeft: i === 0 ? "0" : "0" }} className={i === 0 ? "root" : ""}>{v}</span>)}</div><div className="cv-heap-array">{values.map((v, i) => <span key={`${i}-${v}`}><small>{i}</small>{v}</span>)}</div><div className="cv-actions"><button onClick={insert}>Insert value</button><button onClick={extract} disabled={!values.length}>Extract minimum</button><button onClick={() => { setValues([3, 7, 8, 12, 10]); setMessage("Reset to the original min-heap."); }}>Reset</button></div><p className="cv-status" role="status">{message}</p>
  </Frame>;
}

function GraphWalk({ dijkstra = false }: { dijkstra?: boolean }) {
  const [step, setStep] = useState(0);
  const [dist, setDist] = useState<Record<string, number>>({ A: 0, B: Infinity, C: Infinity, D: Infinity, E: Infinity });
  const [visited, setVisited] = useState<string[]>([]);
  const [queue, setQueue] = useState<string[]>(["A"]);
  const dijkstraSteps = ["A", "C", "B", "D", "E"];
  const advance = () => {
    if (!dijkstra) {
      const [node, ...remaining] = queue;
      if (!node) return;
      const discovered = new Set([...visited, node, ...remaining]);
      const additions = GRAPH[node].filter((neighbor) => !discovered.has(neighbor));
      setVisited([...visited, node]);
      setQueue([...remaining, ...additions]);
      setStep(step + 1);
      return;
    }
    const node = dijkstraSteps[step]; if (!node) return; const next = { ...dist }; const seen = [...visited, node];
    WEIGHTED[node]?.forEach(([to, weight]) => { next[to] = Math.min(next[to], next[node] + weight); }); setDist(next); setVisited(seen); setStep(step + 1);
  };
  const reset = () => { setStep(0); setDist({ A: 0, B: Infinity, C: Infinity, D: Infinity, E: Infinity }); setVisited([]); setQueue(["A"]); };
  const order = dijkstra ? dijkstraSteps : Object.keys(GRAPH);
  const priorityQueue = Object.keys(dist).filter((node) => !visited.includes(node) && Number.isFinite(dist[node])).sort((a, b) => dist[a] - dist[b]);
  return <Frame title={dijkstra ? "Dijkstra: relax weighted edges" : "Breadth-first search frontier"} instruction={dijkstra ? "Advance the algorithm. Each step settles the nearest unvisited node and relaxes its outgoing edges." : "Visit the graph level by level. The FIFO queue holds discovered nodes waiting to be explored."} footer={dijkstra ? "Dijkstra requires non-negative edge weights. Relaxation updates a neighbor only when a shorter route is found." : "BFS uses a FIFO queue and visits nodes in increasing number of edges from the start. Visited tracking prevents cycles."}>
    <div className="cv-graph-nodes">{order.map((node) => <div key={node} className={visited.includes(node) ? "visited" : queue.includes(node) || priorityQueue.includes(node) ? "current" : ""}><b>{node}</b>{dijkstra && <small>{Number.isFinite(dist[node]) ? `dist ${dist[node]}` : "∞"}</small>}</div>)}</div>
    <div className="cv-frontier"><strong>{dijkstra ? "Priority queue (lowest distance first)" : "FIFO queue (next node at left)"}</strong><div>{(dijkstra ? priorityQueue : queue).length ? (dijkstra ? priorityQueue : queue).map((node) => <span key={node}>{dijkstra ? `${node} · ${dist[node]}` : node}</span>) : <em>Empty</em>}</div></div>
    <div className="cv-sequence">{visited.map((n, i) => <span className="done" key={`${n}-${i}`}>{n}</span>)}<small>{dijkstra ? "Settled order" : "Visited order"}</small></div><div className="cv-actions"><button onClick={advance} disabled={dijkstra ? step >= order.length : queue.length === 0}>{dijkstra ? "Settle next node" : "Visit next node"}</button><button onClick={reset}>Restart</button></div><p className="cv-status" role="status">{dijkstra ? `Settled: ${visited.join(" → ") || "none"}` : `Queue: ${queue.join(" → ") || "empty"} · ${visited.length} of 6 nodes visited`}</p>
  </Frame>;
}

function DynamicProgramming() {
  const coins = [1, 3, 4], target = 6; const [amount, setAmount] = useState(0);
  const table = useMemo(() => { const dp = Array(target + 1).fill(Infinity); dp[0] = 0; for (let a = 1; a <= amount; a++) for (const coin of coins) if (coin <= a) dp[a] = Math.min(dp[a], dp[a - coin] + 1); return dp; }, [amount]);
  return <Frame title="Coin change: build the DP table" instruction="Reveal one amount at a time. Each state reuses the best answers for smaller amounts." footer="State: dp[a] = minimum coins needed for amount a. Base case dp[0] = 0. Transition: min(dp[a−coin] + 1) over usable coins.">
    <div className="cv-toolbar"><span>Coins: 1, 3, 4 · Target: {target}</span><span>Filled: {amount}/{target}</span></div><div className="cv-dp-table">{table.map((v, i) => <div key={i} className={i === amount && amount > 0 ? "current" : i <= amount ? "filled" : ""}><small>{i}</small><b>{Number.isFinite(v) ? v : "∞"}</b></div>)}</div><div className="cv-actions"><button onClick={() => setAmount(Math.max(0, amount - 1))} disabled={amount === 0}>Previous amount</button><button onClick={() => setAmount(Math.min(target, amount + 1))} disabled={amount === target}>Fill next amount</button><button onClick={() => setAmount(0)}>Restart</button></div><p className="cv-status" role="status">{amount === 0 ? "Base case: zero coins make amount zero." : `dp[${amount}] = ${Number.isFinite(table[amount]) ? table[amount] : "unreachable"} minimum coin(s).`}</p>
  </Frame>;
}

function Complexity() {
  const [n, setN] = useState(8); const rows = [{ name: "O(1)", value: 1 }, { name: "O(log n)", value: Math.ceil(Math.log2(n)) }, { name: "O(n)", value: n }, { name: "O(n log n)", value: Math.ceil(n * Math.log2(n)) }, { name: "O(n²)", value: n * n }]; const max = n * n;
  return <Frame title="Compare growth rates" instruction="Change input size n. Compare the relative number of operations for common complexity classes." footer="These are illustrative operation counts, not exact runtime predictions. Big-O describes asymptotic growth while ignoring constants and lower-order terms.">
    <div className="cv-toolbar"><label>Input size n <input type="range" min="2" max="20" value={n} onChange={e => setN(Number(e.target.value))} /></label><b>{n}</b></div><div className="cv-bars">{rows.map(row => <div key={row.name}><strong>{row.name}</strong><span><i style={{ width: `${Math.max(2, row.value / max * 100)}%` }} /></span><b>{row.value.toLocaleString()} ops</b></div>)}</div><p className="cv-status" role="status">At n = {n}, quadratic work is {n * n} operations in this simplified model, compared with {n} for linear work.</p>
  </Frame>;
}

export default function ConceptVisualizer({ kcId, section }: { kcId: string; section: VisualSection }) {
  if (kcId === "STKQ") return <StackQueue />;
  if (kcId === "REC") return <Recursion />;
  if (kcId === "MEMO") return <Recursion memoized />;
  if (kcId === "TREE") return <TreeTraversal />;
  if (kcId === "HEAP") return <Heap />;
  if (kcId === "GRAPH") return <GraphWalk />;
  if (kcId === "DIJK") return <GraphWalk dijkstra />;
  if (kcId === "DP") return <DynamicProgramming />;
  if (kcId === "BIGO") return <Complexity />;
  return <div className="concept-visualizer-fallback"><strong>{section.heading}</strong><p>{section.purpose}</p><ol>{section.steps.map((step, i) => <li key={i}>{step.title}: {step.explanation}</li>)}</ol></div>;
}
