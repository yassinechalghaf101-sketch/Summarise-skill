(function () {
'use strict';

/* ---------------- DATA ---------------- */

const LEVELS = [
{
  id: 'l1', num: '01', kicker: 'Chapter 2 · Trees', title: 'Trees & Spanning Trees',
  stake: 'A tree is the cheapest way to connect everything: no loops, no detours, exactly n − 1 edges. Every later algorithm — MST, Dijkstra, even the Floyd–Warshall backtrack — rides on this one fact.',
  concepts: [
    {
      tag: 'TREE · 01', h: 'Acyclic, tree, forest — and n − 1',
      eli5: 'A tree is a network with no loops. A forest is several trees that never touch.',
      analogy: 'A family tree that never marries back into itself: every person is reachable, and there is exactly one route to each.',
      hood: '<b>Acyclic</b> = no cycles. <b>Tree</b> = connected + acyclic. <b>Forest</b> = acyclic, so its components are trees. The fundamental theorem: T is a tree ⇔ it has no cycles and n − 1 edges ⇔ it is connected and has n − 1 edges ⇔ it is connected and every edge is a bridge ⇔ any two vertices are joined by exactly one path ⇔ it has no cycles, but adding any edge creates exactly one cycle. <b>Corollary:</b> a forest with n vertices and k components has n − k edges.',
      breaks: '“n − 1 edges” alone is not a tree: take a triangle plus an isolated vertex — 4 vertices, 3 edges, still cyclic. You must also have connected, or acyclic.',
      teach: 'A forest has 10 vertices and 3 components. How many edges, and why?'
    },
    {
      tag: 'TREE · 02', h: 'Spanning trees, branches and chords',
      eli5: 'A spanning tree keeps every vertex but throws away edges until nothing is wasted.',
      analogy: 'Clearing just enough sidewalks that every campus building is reachable — no circular paths, no paving you do not need.',
      hood: 'A <b>spanning tree</b> is a spanning subgraph that is a tree. An edge of T is a <b>branch</b>; an edge of G not in T is a <b>chord</b>. Every connected graph has a spanning tree, and it has exactly n − 1 edges. Labelled trees on n vertices number n^(n−2) (Cayley); <b>Prüfer sequences</b> of length n − 2 give a bijection, which is how you count them.',
      breaks: 'Adding a chord to a spanning tree creates exactly one cycle — that is the cycle space, not a mistake. A disconnected graph has a spanning forest, never a spanning tree.',
      teach: 'A connected graph has 7 vertices and 11 edges. How many branches and how many chords does a spanning tree have?'
    },
    {
      tag: 'TREE · 03', h: 'Minimum spanning trees: Kruskal and Prim',
      eli5: 'Kruskal keeps taking the cheapest edge that does not close a loop. Prim grows one blob outward from a starting vertex.',
      analogy: 'After the hurricane you only need enough repaired roads to reach every city — at the lowest total repair cost.',
      hood: 'Both are <b>greedy</b>. <b>Kruskal:</b> sort edges by weight, add the smallest that creates no circuit (union–find), stop at n − 1 edges. <b>Prim:</b> pick any start, repeatedly add the cheapest edge leaving the current tree. Both yield an MST; ties may give different, equal-weight trees. Kruskal costs O(E log E) for the sort.',
      breaks: 'Greedy works only with the no-cycle guard: “cheapest edge overall” alone builds a cycle. And an MST minimises total weight — it is not the shortest path between two vertices.',
      teach: 'Why does Kruskal reject an edge, and how do you know when to stop?'
    },
    {
      tag: 'TREE · 04', h: 'Roots, binary trees, traversals',
      eli5: 'Root a tree at one vertex and it becomes a hierarchy. Traversals are fixed orders for walking it.',
      analogy: 'A company org chart: one boss at the top, at most two reports each, read top-down, left-right, or bottom-up.',
      hood: 'A <b>rooted tree</b> picks a root; <b>depth</b> = branches from root to vertex, root depth 0. A <b>binary tree</b> gives each vertex at most two subtrees, designated left and right. A <b>complete</b> binary tree is full except possibly the bottom level, filled left to right. Traversals: <b>preorder</b> (root, left, right), <b>inorder</b> (left, root, right), <b>postorder</b> (left, right, root), <b>level order</b> (breadth-first). Inorder on a BST prints keys sorted; the BST invariant is L &lt; P &lt; R with no duplicates.',
      breaks: '“Binary” means at most two children, not exactly two — the notes’ “two children or no children” is a full tree. Inorder only sorts if the BST invariant actually holds.',
      teach: 'Which traversal of a BST returns sorted order, and what invariant makes that true?'
    }
  ],
  widget: 'kruskal',
  wTitle: 'Kruskal bench', wDesc: 'Step the sorted edge list. Each edge is accepted unless it closes a cycle. Stop when n − 1 edges are in.',
  trap: '<b>Exam reflex.</b> An MST answer needs three things: the accepted edge list, the rejected edges with the cycle that blocked them, and the total weight. A picture alone earns part marks.'
},
{
  id: 'l2', num: '02', kicker: 'Chapter 3 · Planarity', title: 'Planarity',
  stake: 'Planar means drawable on flat paper with no crossings — which is what makes single-layer chips, subway maps and the Four Colour Theorem possible. Two forbidden shapes decide every case.',
  concepts: [
    {
      tag: 'PLANE · 01', h: 'Planar graphs and plane drawings',
      eli5: 'A graph is planar if you can redraw it on flat paper so no edges cross.',
      analogy: 'Laying a circuit on one layer of a chip: no wire may cross another, or you need a second layer and pay more.',
      hood: 'A <b>planar graph</b> admits a drawing in the plane where edges meet only at shared vertices; that drawing is a <b>plane drawing</b> (plane graph). K₄ is planar. K₅ and K₃,₃ are not. The four-station subway puzzle works; the five-station one is K₅ and fails. The three-utilities puzzle is K₃,₃ and fails.',
      breaks: 'The drawing is not the graph. K₄ drawn with crossed diagonals is still planar — redraw it as a triangle with a centre vertex. A graph can be planar and badly drawn; planarity is a property of the abstract graph.',
      teach: 'K₄ is drawn with both diagonals crossing. Is it planar, and what does that tell you about drawings?'
    },
    {
      tag: 'PLANE · 02', h: 'Kuratowski and Wagner certificates',
      eli5: 'K₅ and K₃,₃ are the two forbidden skeletons. If your graph hides one inside, it is not planar.',
      analogy: 'A smuggled skeleton: subdivide or contract edges until the forbidden shape appears in plain sight.',
      hood: '<b>Kuratowski (1930):</b> G is planar ⇔ it contains no subgraph homeomorphic to K₅ or K₃,₃. <b>Homeomorphic</b> = both come from the same graph by inserting degree-2 vertices into edges. <b>Wagner:</b> G is planar ⇔ no subgraph contractible to K₅ or K₃,₃ (contract edges instead). The <b>Petersen graph</b> contracts to K₅, so it is non-planar.',
      breaks: 'These are existence theorems, not fast tests — checking by hand explodes combinatorially. Hopcroft–Tarjan give linear-time planarity testing in software, but you will not run it on paper.',
      teach: 'What is the difference between homeomorphic (subdivision) and contractible, and which theorem uses each?'
    },
    {
      tag: 'PLANE · 03', h: 'Euler’s formula and the face count',
      eli5: 'For any connected plane drawing: vertices − edges + faces = 2.',
      analogy: 'A flat map of countries: count corners, borders and regions — including the outside — and the numbers always balance to 2.',
      hood: '<b>Faces</b> are the regions a plane drawing cuts the plane into; the unbounded one is the <b>infinite face</b>. <b>Euler:</b> n − m + f = 2 for connected plane graphs. With k components: n − m + f = k + 1. Proof by induction: base m = 0 gives n = 1, f = 1; a tree has m = n − 1, f = 1; otherwise delete a cycle edge, so m and f each drop by one.',
      breaks: 'Euler’s formula assumes an actual plane drawing. Crossing edges create fake faces and the count fails — use it to prove bounds, not to test planarity.',
      teach: 'A connected plane graph has 10 vertices, all of degree 3. How many faces? (Start with the handshake lemma.)'
    },
    {
      tag: 'PLANE · 04', h: 'Maximal planar graphs and m ≤ 3n − 6',
      eli5: 'Push edges in until every face is a triangle; then the edge count tops out at 3n − 6.',
      analogy: 'A triangulated map: every region is a triangle, so you cannot add another border without a crossing.',
      hood: '<b>Maximal planar</b> = no edge can be added without losing planarity; every face is a triangle (triangulated). For maximal planar n ≥ 3, <b>m = 3n − 6</b>: every face has 3 boundary edges so 3f = 2m, and Euler gives n − m + 2m/3 = 2. <b>Corollary:</b> any simple planar graph with n ≥ 3 has m ≤ 3n − 6. If G has no triangles, m ≤ 2n − 4.',
      breaks: 'm ≤ 3n − 6 is necessary, not sufficient: some non-planar graphs satisfy it. And the bound is meaningless for n &lt; 3.',
      teach: 'Why is m = 3n − 6 only a necessary condition, and what stronger bound applies when there are no triangles?'
    }
  ],
  widget: 'euler',
  wTitle: 'Euler & planarity bound', wDesc: 'Set vertices and edges for a connected plane graph. The face count and the 3n − 6 ceiling update live.',
  trap: '<b>Trap that costs marks.</b> “m ≤ 3n − 6, so it is planar” is backwards logic. The bound can only rule a graph OUT. To prove planar you must draw it or contract to neither K₅ nor K₃,₃.'
},
{
  id: 'l3', num: '03', kicker: 'Chapter 4 · Colouring Graphs', title: 'Colouring Graphs',
  stake: 'Every “these two cannot share a resource” problem is a colouring problem: exams and days, stations and frequencies, variables and registers. The chromatic number is the fewest resources, and it is often small.',
  concepts: [
    {
      tag: 'χ · 01', h: 'Map colouring and the chromatic number',
      eli5: 'Colour vertices so joined vertices differ. χ is the fewest colours that works.',
      analogy: 'Colouring a map so neighbouring countries differ — four colours are always enough.',
      hood: 'A map becomes its <b>dual graph</b>: countries are vertices, shared borders are edges. A <b>k-colouring</b> uses k colours properly; G is <b>k-colourable</b>; <b>χ(G)</b> is the smallest such k, and G is <b>k-chromatic</b> if χ = k. Facts: χ ≤ n; χ = 1 ⇔ null graph; χ(Pₙ) = 2 for n &gt; 1; χ(Cₙ) = 2 for even n, 3 for odd n &gt; 2; χ(Kₙ) = n; bipartite ⇒ 2; every tree with ≥ 2 vertices ⇒ 2. <b>Appel–Haken (1976):</b> every map — hence every planar graph — is 4-colourable. South America needs exactly 4 because Brazil, Bolivia, Paraguay and Argentina mutually border: a K₄.',
      breaks: 'Four is a worst case, not a target. Most planar graphs need fewer, and deciding 3-colourability of planar graphs is NP-complete even though 4 always suffices.',
      teach: 'Why does the South America map need exactly four colours, and which four countries force it?'
    },
    {
      tag: 'χ · 02', h: 'The Δ + 1 bound and greedy colouring',
      eli5: 'If the busiest vertex has Δ neighbours, Δ + 1 colours always suffice.',
      analogy: 'At a party each guest knows at most Δ people, so Δ + 1 name-tag colours guarantee no two friends match.',
      hood: 'If Δ is the maximum degree then G is (Δ + 1)-colourable, so <b>χ(G) ≤ Δ(G) + 1</b>. Induction: remove v, colour G − v with at most Δ(G − v) + 1 colours. If Δ(G) = Δ(G − v), one of the Δ + 1 colours is unused by v’s ≤ Δ neighbours. If Δ(G − v) &lt; Δ(G), give v a fresh colour; Δ(G − v) + 2 ≤ Δ(G) + 1. <b>Brooks</b> tightens this to χ ≤ Δ unless G is Kₙ or an odd cycle. <b>Welsh–Powell:</b> sort vertices by descending degree, then greedily assign the lowest colour unused by coloured neighbours — always valid, not always optimal.',
      breaks: 'The bound is loose: bipartite graphs have χ = 2 for any Δ. Greedy order changes the result, and no backtracking means you can spend Δ + 1 colours on a 3-chromatic graph.',
      teach: 'Where exactly in the induction proof does the degree bound guarantee a free colour for v?'
    },
    {
      tag: 'χ · 03', h: 'Applications: exams, frequencies, registers',
      eli5: 'Any “these two cannot happen together” system is a graph; χ is the fewest slots it needs.',
      analogy: 'An exam timetable: courses are vertices, shared students are edges, colours are days.',
      hood: '<b>Exam scheduling:</b> vertices = courses, edge when a student takes both; χ = minimum days, and equal-colour exams share a day. <b>Frequency assignment:</b> vertices = stations, edge when too close to reuse a frequency; χ = minimum frequencies. Also aircraft scheduling, register allocation, and Sudoku (cell = vertex, edge if same row, column or block; χ = 9).',
      breaks: 'Real timetables add room capacity, time windows and fairness the graph does not encode. χ is a lower bound on resources, not a finished schedule.',
      teach: 'Courses A, B, C: one student takes A+B, another takes B+C. Draw the conflict graph and give χ.'
    },
    {
      tag: 'χ · 04', h: 'Edge colouring and Vizing’s theorem',
      eli5: 'Colour edges so edges meeting at a vertex differ. The chromatic index χ′ is the fewest colours.',
      analogy: 'Train tracks at a platform: tracks that meet cannot carry the same colour.',
      hood: '<b>k-edge-colourable</b> means edges coloured with k colours, adjacent edges different; <b>χ′(G)</b> is the minimum. <b>Vizing (1964):</b> Δ ≤ χ′ ≤ Δ + 1 for simple graphs. Cycles: χ′ = 2 (even), 3 (odd). Complete: χ′(Kₙ) = n for odd n, n − 1 for even n. <b>König (1916):</b> bipartite ⇒ χ′ = Δ. Class 1 means χ′ = Δ, class 2 means χ′ = Δ + 1; deciding the class is NP-hard.',
      breaks: 'The notes print “χ′(K₅) = 3” beside “χ′(K₅) = 5”. K₅ is odd, so χ′ = 5 — trust the rule, not the typo. And Vizing bounds χ′ without handing you the colouring efficiently.',
      teach: 'What are the only two possible values of χ′ for a simple graph, and which graphs hit the lower one exactly?'
    }
  ],
  widget: 'colour',
  wTitle: 'Colouring playground', wDesc: 'Click a vertex to cycle its colour. Conflicts flash coral. Find the fewest colours that leave no conflict.',
  trap: '<b>Exam reflex.</b> Write the conflict graph before you colour anything. χ answers “how many resources”, P_G(k) answers “how many assignments” — never swap them.'
},
{
  id: 'l4', num: '04', kicker: 'Chromatic Polynomials · slides + problem set', title: 'Chromatic Polynomials',
  stake: 'χ tells you whether k colours are enough. P_G(k) tells you how many ways. That extra information is what exam questions on deletion–contraction and coefficient-reading are really testing.',
  concepts: [
    {
      tag: 'P · 01', h: 'Counting colourings: P_G(k)',
      eli5: 'P_G(k) counts how many proper colourings exist when you have k named colours.',
      analogy: 'χ asks “can I colour it?”; P_G(k) asks “in how many different ways?” for every k.',
      hood: 'P_G(k) is the number of proper vertex colourings with k labelled colours; it is a <b>polynomial in k of degree n</b>. Properties: leading coefficient 1; coefficient of k^(n−1) is −|E|; P_G(k) = 0 for integer k &lt; χ(G); P_G(k) &gt; 0 for k ≥ χ(G); and <b>χ(G) = min{k ∈ ℕ : P_G(k) &gt; 0}</b>. Formulas: null graph kⁿ; Kₙ = k(k−1)…(k−n+1); path or tree = k(k−1)^(n−1); cycle Cₙ = (k−1)ⁿ + (−1)ⁿ(k−1); disconnected = product over components.',
      breaks: 'Colours are labelled: swapping two colours is a different colouring, so the count is large. And a graph with a loop has P_G(k) = 0 for every k, which the simple-graph formulas hide.',
      teach: 'How do you read χ(G) off P_G(k), and what does the coefficient of k^(n−1) tell you?'
    },
    {
      tag: 'P · 02', h: 'Deletion–contraction',
      eli5: 'Pick an edge: count colourings without it, then subtract the ones where its endpoints match.',
      analogy: 'Count every seating, then remove the arrangements where the two rivals sit together.',
      hood: 'For edge e = uv: <b>P_G(k) = P_{G−e}(k) − P_{G/e}(k)</b>. G − e allows u and v to match; G/e contracts them, forcing a match; the matching colourings of G − e are exactly the colourings of G/e. Recurse to base cases. <b>K₃</b> = P₃ − K₂ = k(k−1)² − k(k−1) = k(k−1)(k−2). <b>C₄</b> = P₄ − K₃ = k(k−1)³ − k(k−1)(k−2) = (k−1)⁴ + (k−1).',
      breaks: 'The recursion branches exponentially; the edge you pick changes the work, not the answer. It is a proof and counting tool, not a fast algorithm (#P-hard in general).',
      teach: 'Why subtract P_{G/e}, and exactly which colourings does that remove?'
    },
    {
      tag: 'P · 03', h: 'Evaluating and applying the polynomial',
      eli5: 'Plug in a number of colours and the polynomial gives the exact number of valid colourings.',
      analogy: 'A recipe scaled to k servings — the same formula holds for every k.',
      hood: 'C₄ with 3 colours: P(3) = 2⁴ + 2 = <b>18</b>. K₆ with 7 colours: 7·6·5·4·3·2 = <b>5040</b>. K_{1,5} with 7: 7·6⁵ = <b>54,432</b>. Wheel Wₙ (hub plus Cₙ₋₁): P_{Wₙ}(k) = k·P_{Cₙ₋₁}(k−1). Two graphs joined at one cut vertex v: P_G(k) = P_{G₁}(k)·P_{G₂}(k)/k. Adding an edge can only reduce the count.',
      breaks: 'P(χ) is positive but tiny, and the counts grow fast — evaluate carefully (and note P(k) grows like kⁿ). The polynomial also does not tell you which colouring to use.',
      teach: 'Why must P_G(k) = 0 for every k below χ(G), while P_G(χ(G)) &gt; 0?'
    },
    {
      tag: 'P · 04', h: 'Reading structure back out',
      eli5: 'Degree, coefficients and roots give back the vertex count, edge count and chromatic number.',
      analogy: 'A fingerprint: the shape of the polynomial identifies the graph’s basic facts.',
      hood: 'For P_G(k) = k⁵ − 6k⁴ + 13k³ − 12k² + 4k: degree 5 ⇒ <b>n = 5</b>; coefficient of k⁴ = −6 ⇒ <b>m = 6</b>; evaluate P(1), P(2), … to find the first positive value, which is <b>χ</b>. Integer roots are colour counts at which no proper colouring exists.',
      breaks: 'Two non-isomorphic graphs can share a chromatic polynomial, so it does not identify the graph. Use it for counts and χ, never for reconstruction.',
      teach: 'Given P_G(k) = k⁴ − 4k³ + 5k² − 2k, state n, m and χ. Which coefficient gives which?'
    }
  ],
  widget: 'poly',
  wTitle: 'Chromatic polynomial evaluator', wDesc: 'Choose a graph family, n and k. The formula, the count and χ update together — including the zero cases below χ.',
  trap: '<b>Trap that costs marks.</b> P_G(k) counts labelled colourings. “How many colourings up to renaming colours” is P_G(k)/k! only in special cases — do not divide unless the question says so.'
},
{
  id: 'l5', num: '05', kicker: 'Chapter 5 · Shortest Path Algorithms', title: 'Dijkstra & Bellman–Ford',
  stake: 'One source, many destinations. The sign of the weights decides the algorithm: non-negative buys Dijkstra’s speed; negative forces Bellman–Ford’s patience and its negative-cycle detector.',
  concepts: [
    {
      tag: 'PATH · 01', h: 'Weighted digraphs and the problem',
      eli5: 'Give every road a cost and find the cheapest route from a source to every other point.',
      analogy: 'Google Maps: the weight can be minutes or tolls, not just metres.',
      hood: 'An <b>edge-weighted digraph</b> puts a weight on each directed edge; a <b>shortest path</b> from s to t is a directed path of minimum total weight. Paths respect direction; weights can be time or cost; if t is unreachable, no shortest path exists. Three families: <b>Bellman–Ford</b> (single source, negative weights allowed), <b>Dijkstra</b> (single source, no negative edges, faster), <b>Floyd–Warshall</b> (all pairs, negative weights allowed without negative cycles).',
      breaks: 'A negative cycle makes “shortest” undefined: loop forever and the total keeps falling. Reachability is a precondition, not a detail.',
      teach: 'Which algorithm allows negative weights for one source, and which one cannot?'
    },
    {
      tag: 'PATH · 02', h: 'Dijkstra: settle the closest, then relax',
      eli5: 'Always settle the closest unsettled vertex next, then relax the edges leaving it.',
      analogy: 'Ripples from the source: the nearest shore is reached first, and you never revisit a shore already reached.',
      hood: 'Keep <b>dist[]</b> (0 at source, ∞ elsewhere), <b>P[]</b> predecessors (null initially), a queue Q and settled set S. Repeat: pop v with smallest dist not in S; add to S; for each edge v→u, if dist(v) + w(v,u) &lt; dist(u), update dist(u) and P(u) = v. In the notes’ worked graph (source 1): final distances 1→2 = 12 (1→5→4→2), 1→3 = 11 (1→5→3), 1→4 = 9 (1→5→4), 1→5 = 4.',
      breaks: 'One negative edge breaks “settled means final”: a later path can undercut a settled vertex. Ties in dist need a deterministic rule or the trace varies.',
      teach: 'In the worked example, why is 1→2 equal to 12 and not the direct edge of weight 15?'
    },
    {
      tag: 'PATH · 03', h: 'Bellman–Ford: relax everything, V − 1 times',
      eli5: 'Repeat “can I get there cheaper through this edge?” for every edge, V − 1 times; one more pass detects a negative cycle.',
      analogy: 'A rumour spreading: each round every edge passes on the best fare it currently knows.',
      hood: 'Keep dist[] and a predecessor map; relax all edges V − 1 times. A further pass that still improves something proves a negative cycle. Complexity O(VE). In the notes’ 6-vertex graph with negative edges, the result converges to dist S = 0, A = 5, B = 5, C = 7, D = 9, E = 8.',
      breaks: 'V − 1 rounds are the worst case; the example converges earlier, so stopping early is an optimisation, not the rule. With a negative cycle the distances are undefined, not merely wrong.',
      teach: 'Why V − 1 passes, and what does one extra improving pass prove?'
    }
  ],
  widget: 'dijkstra',
  wTitle: 'Dijkstra stepper', wDesc: 'The notes’ 5-vertex digraph. Each step settles one vertex and relaxes its outgoing edges — watch dist and P change.',
  trap: '<b>Exam reflex.</b> Every shortest-path answer needs the Dist vector, the P vector, and the final path written out. A bare number loses the method marks.'
},
{
  id: 'l6', num: '06', kicker: 'Floyd–Warshall · all-pairs slides', title: 'Floyd–Warshall: All Pairs',
  stake: 'When you need every pair, one source at a time is wasteful. Floyd–Warshall lets each vertex take a turn as the only allowed intermediate stop — a dynamic program with three nested loops.',
  concepts: [
    {
      tag: 'FW · 01', h: 'The pivot recurrence',
      eli5: 'Take turns allowing one more vertex to be an intermediate stop on every route.',
      analogy: 'Flight hubs: first only hub A may connect flights, then A and B, then A, B and C.',
      hood: '<b>D^(k)[i][j] = min(D^(k−1)[i][j], D^(k−1)[i][k] + D^(k−1)[k][j])</b>. When routing through k strictly improves, set <b>Π^(k)[i][j] = Π^(k−1)[k][j]</b>. Time O(|V|³), space O(|V|²); negative weights allowed only with no negative cycle. Row k and column k never change, and diagonal entries stay 0.',
      breaks: 'A negative cycle makes some distances −∞ and the matrix meaningless. And the recurrence allows ONE pivot per round — using the updated row within the same round is a different (wrong) algorithm.',
      teach: 'Why can allowing one more pivot k never increase any distance?'
    },
    {
      tag: 'FW · 02', h: 'Init, sweep, backtrack',
      eli5: 'Fill the matrix, sweep every pivot, then follow the predecessor matrix backwards to rebuild a route.',
      analogy: 'A relay baton passed back from the destination until it reaches the source.',
      hood: 'Init: D[i][i] = 0; D[i][j] = the minimum weight among parallel edges, ∞ if no edge; Π[i][j] = i if edge (i,j) exists, else none. For each pivot k, relax all pairs (i,j). Worked example: final D[A][D] = 6 with path A→B→C→D (3+2+1); D[B][A] = 7 with path B→C→D→A (2+1+4); D[C][A] = 5 via D.',
      breaks: 'D gives cost, Π gives route — you need both. An unchanged D cell does not guarantee an unchanged Π cell, and you must read Π backwards from the destination.',
      teach: 'Using the final Π matrix, rebuild A→D one step at a time from the destination.'
    },
    {
      tag: 'FW · 03', h: 'Which algorithm when',
      eli5: 'One source: Dijkstra or Bellman–Ford. Every pair: Floyd–Warshall.',
      analogy: 'A single delivery route versus a full fare table between all cities.',
      hood: 'Dijkstra O(E log V) with a heap and no negative weights; Bellman–Ford O(VE) with negative weights and negative-cycle detection; Floyd–Warshall O(V³) for all pairs with negative weights allowed (no negative cycles). Choose by source count, sign of weights and density.',
      breaks: 'Running Dijkstra V times costs O(VE log V), which beats Floyd–Warshall on sparse graphs — “all pairs” does not automatically mean Floyd–Warshall.',
      teach: 'A sparse graph, all pairs, no negative weights: which is faster in practice, and why?'
    }
  ],
  widget: 'floyd',
  wTitle: 'Floyd–Warshall matrix stepper', wDesc: 'The 4-vertex example from the slides. Each pivot updates D and Π; changed cells are outlined.',
  trap: '<b>Trap that costs marks.</b> Row k and column k must stay unchanged during pivot k. If your trace edits them, you have mixed the old and new matrices.'
},
{
  id: 'l7', num: '07', kicker: 'Practice exam · Fall 2026 synthesis', title: 'Practice Exam & Synthesis',
  stake: 'The paper does not ask for definitions; it asks you to classify a problem, pick the theorem, and show the working. Most lost marks come from answering the wrong quantity.',
  concepts: [
    {
      tag: 'EXAM · 01', h: 'Read the question before you compute',
      eli5: 'Name the object, name the quantity asked, then pick the theorem that produces that quantity.',
      analogy: 'A triage nurse: classify before treating.',
      hood: 'Planarity → Kuratowski/Wagner or Euler bounds. Colouring → χ formulas and Δ + 1. Polynomials → deletion–contraction or a known family formula. Shortest paths → Dijkstra, Bellman–Ford or Floyd–Warshall, with Dist and P shown at every iteration.',
      breaks: 'Answering χ′ when χ was asked, MST cost when a path was asked, or P(k) when χ was asked are the three classic misreads. Underline the noun in the question.',
      teach: '“Find the chromatic polynomial and the chromatic number.” Which do you compute first, and why?'
    },
    {
      tag: 'EXAM · 02', h: 'The practice-paper patterns',
      eli5: 'The paper repeats: schedule with colours, compute χ′, evaluate polynomials, verify Euler, run an all-pairs algorithm.',
      analogy: 'A cover band: the songs are known, only the key changes.',
      hood: '<b>Exercise 1</b> camera scheduling = conflict graph + χ. <b>Exercise 2</b> chromatic index and polynomials, then 7-colour counts. <b>Exercise 3</b> χ of given graphs. <b>Exercise 4</b> draw a plane graph, label regions, verify V − E + R = 2, show Petersen is non-planar. <b>Exercise 5</b> Floyd–Warshall all pairs. <b>Exercise 6</b> Dijkstra and Bellman–Ford from v₁ to v₆ with Dist and P per iteration.',
      breaks: 'The exam graphs are images in the source PDFs. Reproduce the method on the worked examples rather than guessing a missing figure — and say which quantities you are tracking.',
      teach: 'Which four artefacts must every shortest-path answer show?'
    },
    {
      tag: 'EXAM · 03', h: 'The 60-second synthesis',
      eli5: 'Connect, triangulate, colour, count, route — five moves cover the course.',
      analogy: 'A toolkit where each tool has one job and one failure mode.',
      hood: 'Trees give the cheapest connection with n − 1 edges. Planarity bounds m and enables 4-colouring. χ gives the minimum resources, P_G(k) counts them. Dijkstra, Bellman–Ford and Floyd–Warshall give cheapest routes under different weight rules.',
      breaks: 'The tools are not interchangeable: a planarity bound on a non-planar graph, or Dijkstra on negative weights, gives confident nonsense.',
      teach: 'Say the five moves, and one failure mode for each, out loud in 60 seconds.'
    }
  ],
  widget: 'reorder',
  wTitle: 'Algorithm-order sandbox', wDesc: 'Put the Dijkstra pipeline back in order. Wrong order is rejected — order changes the result.',
  trap: '<b>Exam reflex.</b> If the question says “for each iteration, give Dist and P”, write both vectors every row. A single final answer is an incomplete answer.'
}
];

const QUIZ = [
  { q: 'A tree on n vertices has how many edges?', a: ['n', 'n − 1', 'n + 1', '2n − 2'], c: 1, lv: 1, why: 'Connected + acyclic forces exactly n − 1 edges.' },
  { q: 'A forest with n vertices and k components has how many edges?', a: ['n − k', 'n − 1', 'k − 1', 'n + k'], c: 0, lv: 1, why: 'Each tree component contributes (size − 1); summing gives n − k.' },
  { q: 'An edge of G that is not in a given spanning tree T is called a…', a: ['branch', 'chord', 'bridge', 'loop'], c: 1, lv: 1, why: 'Edges of T are branches; the rest are chords.' },
  { q: 'Kruskal accepts the next-smallest edge unless it…', a: ['is a bridge', 'creates a cycle', 'has maximum weight', 'touches the root'], c: 1, lv: 1, why: 'The no-circuit guard is what makes the greedy choice safe.' },
  { q: 'Prim’s algorithm grows the tree from…', a: ['the highest-degree vertex', 'one arbitrary start vertex', 'the lightest edge', 'the root of a BST'], c: 1, lv: 1, why: 'Prim adds the cheapest edge leaving the current tree, starting anywhere.' },
  { q: 'An inorder traversal of a binary search tree returns…', a: ['the root first', 'keys in sorted order', 'leaves first', 'a random order'], c: 1, lv: 1, why: 'Left < parent < right, so inorder is ascending.' },

  { q: 'Which pair of graphs is non-planar?', a: ['K₃ and K₄', 'K₅ and K₃,₃', 'C₄ and P₄', 'K₂,₂ and K₃'], c: 1, lv: 2, why: 'Kuratowski’s two forbidden graphs are K₅ and K₃,₃.' },
  { q: 'Euler’s formula for a connected plane graph is…', a: ['n − m + f = 1', 'n − m + f = 2', 'n + m − f = 2', 'n − m − f = 2'], c: 1, lv: 2, why: 'Vertices − edges + faces = 2.' },
  { q: 'A maximal planar graph with n ≥ 3 vertices has m = …', a: ['2n − 4', '3n − 6', 'n − 1', '3n − 3'], c: 1, lv: 2, why: 'Every face is a triangle, so 3f = 2m and Euler gives m = 3n − 6.' },
  { q: 'If a planar graph has no triangles, then m ≤ …', a: ['2n − 4', '3n − 6', 'n − 1', '4n − 8'], c: 0, lv: 2, why: 'Every face has at least 4 edges, giving the stronger bound 2n − 4.' },
  { q: 'A connected plane graph has 10 vertices all of degree 3. How many faces?', a: ['5', '6', '7', '8'], c: 2, lv: 2, why: 'Handshake: 2m = 30 ⇒ m = 15; f = 2 − n + m = 7.' },

  { q: 'χ(K₆) = ?', a: ['3', '5', '6', '7'], c: 2, lv: 3, why: 'Every pair is adjacent, so all n colours are needed.' },
  { q: 'χ(C₅) = ?', a: ['2', '3', '4', '5'], c: 1, lv: 3, why: 'Odd cycles need 3; even cycles need 2.' },
  { q: 'Every tree with at least 2 vertices is…', a: ['1-chromatic', '2-chromatic', '3-chromatic', 'Δ-chromatic'], c: 1, lv: 3, why: 'Trees are bipartite, so two colours alternate by level.' },
  { q: 'The Δ + 1 theorem guarantees…', a: ['χ = Δ + 1', 'χ ≤ Δ + 1', 'χ ≥ Δ + 1', 'χ′ = Δ + 1'], c: 1, lv: 3, why: 'A bound, not an equality: χ can be much smaller.' },
  { q: 'Welsh–Powell first sorts vertices by…', a: ['ascending degree', 'descending degree', 'label', 'edge weight'], c: 1, lv: 3, why: 'Highest-degree vertices are coloured first.' },
  { q: 'Vizing’s theorem says Δ ≤ χ′ ≤ …', a: ['Δ + 1', 'Δ + 2', '2Δ', 'n'], c: 0, lv: 3, why: 'For simple graphs, χ′ is either Δ or Δ + 1.' },
  { q: 'König’s theorem: for a bipartite graph, χ′ = ?', a: ['Δ', 'Δ + 1', 'n', 'χ'], c: 0, lv: 3, why: 'Bipartite graphs are class 1: χ′ equals the maximum degree.' },

  { q: 'For a tree on n vertices, P_T(k) = ?', a: ['kⁿ', 'k(k−1)ⁿ⁻¹', 'k(k−1)ⁿ', '(k−1)ⁿ'], c: 1, lv: 4, why: 'Root has k choices; every other vertex differs from its parent.' },
  { q: 'P_{C₄}(k) = ?', a: ['k(k−1)³', '(k−1)⁴ + (k−1)', 'k(k−1)(k−2)', 'k⁴'], c: 1, lv: 4, why: 'The cycle formula gives (k−1)⁴ + (−1)⁴(k−1).' },
  { q: 'Deletion–contraction says P_G(k) = ?', a: ['P_{G−e} + P_{G/e}', 'P_{G−e} − P_{G/e}', 'P_{G/e} − P_{G−e}', 'P_{G−e} · P_{G/e}'], c: 1, lv: 4, why: 'Subtract the colourings where the endpoints match.' },
  { q: 'deg P_G(k) equals…', a: ['|E|', 'n', 'χ(G)', 'Δ'], c: 1, lv: 4, why: 'The polynomial has degree equal to the number of vertices.' },
  { q: 'The coefficient of k^(n−1) in P_G(k) is…', a: ['−|E|', '|E|', '−n', '1'], c: 0, lv: 4, why: 'That coefficient is minus the number of edges.' },
  { q: 'P_{C₄}(3) = ?', a: ['12', '18', '24', '36'], c: 1, lv: 4, why: '2⁴ + 2 = 18 proper colourings with 3 labelled colours.' },

  { q: 'Dijkstra’s algorithm requires…', a: ['negative weights', 'non-negative weights', 'a bipartite graph', 'a tree'], c: 1, lv: 5, why: 'A negative edge breaks the “settled is final” guarantee.' },
  { q: 'Bellman–Ford runs in…', a: ['O(V)', 'O(E)', 'O(VE)', 'O(V³)'], c: 2, lv: 5, why: 'V − 1 rounds, each relaxing every edge.' },
  { q: 'Floyd–Warshall runs in…', a: ['O(V²)', 'O(V³)', 'O(VE)', 'O(E log V)'], c: 1, lv: 6, why: 'Three nested loops over vertices.' },
  { q: 'In Floyd–Warshall, a path is rebuilt from…', a: ['the distance matrix alone', 'the predecessor matrix Π', 'the edge list', 'the diagonal'], c: 1, lv: 6, why: 'D gives cost; Π gives the route, read backwards.' },
  { q: 'During pivot k, which entries stay unchanged?', a: ['row k and column k', 'row i and column j', 'only the diagonal', 'every entry'], c: 0, lv: 6, why: 'Pivot k uses itself, so its row and column cannot improve.' }
];

/* ---------------- HELPERS ---------------- */

const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function field(label, color, body, cls) {
  return `<div class="f ${cls || ''}"><div class="f-label"><i style="--c:var(--${color})"></i>${label}</div><div class="f-body">${body}</div></div>`;
}

function concept(c) {
  return `<article class="concept">
    <div class="c-head"><span class="c-tag">${c.tag}</span><h3>${c.h}</h3></div>
    <div class="fields">
      ${field('ELI5', 'lime', `<p>${c.eli5}</p>`, 'eli')}
      ${field('Analogy', 'violet', `<p>${c.analogy}</p>`)}
      ${field('Under the hood', 'sky', `<p>${c.hood}</p>`)}
      ${field('Where it breaks', 'coral', `<p>${c.breaks}</p>`, 'break')}
      ${field('Teach back', 'lime', `<p>${c.teach}</p>`, 'tb')}
    </div>
  </article>`;
}

function widgetShell(n, L) {
  const id = 'w' + n;
  let inner = '';
  switch (L.widget) {
    case 'kruskal':
      inner = `<div class="toolbar">
          <button class="btn sm lime" id="kNext">next edge →</button>
          <button class="btn sm" id="kRun">run all</button>
          <button class="btn sm" id="kReset">reset</button>
          <span class="mini" id="kCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Graph · accepted edges</h4><div id="kSvg"></div></div>
          <div class="panel"><h4>Sorted edges</h4><div id="kList" class="out"></div><div class="note good" id="kSum" style="margin-bottom:0"></div></div>
        </div>
        <div class="log" id="kLog" aria-live="polite"></div>`;
      break;
    case 'euler':
      inner = `<div class="toolbar">
          <label class="mini">vertices V <input type="range" id="eV" min="3" max="20" value="6" style="width:120px"></label>
          <label class="mini">edges E <input type="range" id="eE" min="2" max="60" value="11" style="width:120px"></label>
          <span class="mini" id="eCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Counts</h4><div class="stack3">
            <div class="big" id="eVout">6<small>VERTICES</small></div>
            <div class="big" id="eEout">11<small>EDGES</small></div>
            <div class="big" id="eFout">7<small>FACES</small></div>
          </div><div class="out" id="eNote" style="margin-top:.8rem"></div></div>
          <div class="panel"><h4>Verdict</h4><div class="out" id="eVerdict"></div><div class="note" id="eHint" style="margin-bottom:0"></div></div>
        </div>
        <div class="log" id="eLog" aria-live="polite"></div>`;
      break;
    case 'colour':
      inner = `<div class="toolbar">
          <span class="lbl">CLICK A VERTEX TO RECOLOUR</span>
          <button class="btn sm" id="cReset">reset colours</button>
          <span class="mini" id="cCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>C₅ + chord 0–2</h4><div id="cSvg"></div></div>
          <div class="panel"><h4>Verdict</h4><div class="out" id="cOut"></div><div class="note" id="cHint" style="margin-bottom:0"></div></div>
        </div>
        <div class="log" id="cLog" aria-live="polite"></div>`;
      break;
    case 'poly':
      inner = `<div class="toolbar">
          <div class="seg" id="pFam" role="group" aria-label="Graph family">
            <button data-v="P" class="on">Pₙ</button><button data-v="T">Tree</button><button data-v="C">Cₙ</button><button data-v="K">Kₙ</button>
          </div>
          <label class="mini">n <input type="range" id="pN" min="2" max="8" value="4" style="width:110px"></label>
          <label class="mini">k <input type="range" id="pK" min="1" max="8" value="3" style="width:110px"></label>
          <span class="mini" id="pCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Formula</h4><div class="big" id="pFormula" style="font-size:1.1rem"></div><div class="out" id="pWork" style="margin-top:.7rem"></div></div>
          <div class="panel"><h4>Value</h4><div class="big" id="pValue"></div><div class="note" id="pVerdict" style="margin-bottom:0"></div></div>
        </div>
        <div class="log" id="pLog" aria-live="polite"></div>`;
      break;
    case 'dijkstra':
      inner = `<div class="toolbar">
          <button class="btn sm lime" id="dNext">next step →</button>
          <button class="btn sm" id="dRun">run all</button>
          <button class="btn sm" id="dReset">reset</button>
          <span class="mini" id="dCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Distances / predecessors</h4><div class="scroll" id="dTable"></div></div>
          <div class="panel"><h4>Graph</h4><div id="dSvg"></div></div>
        </div>
        <div class="log" id="dLog" aria-live="polite"></div>`;
      break;
    case 'floyd':
      inner = `<div class="toolbar">
          <button class="btn sm lime" id="fNext">next pivot →</button>
          <button class="btn sm" id="fRun">run all</button>
          <button class="btn sm" id="fReset">reset</button>
          <span class="mini" id="fCount"></span>
        </div>
        <div class="wgrid">
          <div class="panel"><h4>Distance D</h4><div class="scroll" id="fD"></div></div>
          <div class="panel"><h4>Predecessor Π</h4><div class="scroll" id="fP"></div></div>
        </div>
        <div class="out" id="fPath" style="margin-top:.6rem"></div>
        <div class="log" id="fLog" aria-live="polite"></div>`;
      break;
    case 'reorder':
      inner = `<div class="toolbar"><span class="lbl">DIJKSTRA PIPELINE</span><button class="btn sm" id="rReset">reset</button></div>
        <div class="reorder" id="rList"></div>
        <div class="note" id="rFeedback" style="margin-bottom:0"></div>`;
      break;
  }
  return `<section class="widget" aria-labelledby="${id}t">
    <div class="w-head"><span class="w-tag">LIVE LAB · ${String(n).padStart(2, '0')}</span><h3 id="${id}t">${L.wTitle}</h3><p>${L.wDesc}</p></div>
    <div class="w-body">${inner}</div>
  </section>`;
}

/* ---------------- BUILD ---------------- */

function buildLevels() {
  const host = $('#levels');
  LEVELS.forEach((L, i) => {
    const n = i + 1;
    const sec = document.createElement('section');
    sec.className = 'level';
    sec.id = L.id;
    sec.setAttribute('aria-labelledby', L.id + 't');
    sec.innerHTML = `<div class="wrap">
      <div class="level-head">
        <div class="lnum">${L.num}</div>
        <div><div class="kicker">${L.kicker}</div><h2 id="${L.id}t">${L.title}</h2></div>
      </div>
      <p class="stake"><b>STAKE</b><span>${L.stake}</span></p>
      ${L.concepts.map(concept).join('')}
      ${widgetShell(n, L)}
      <div class="note warn">${L.trap}</div>
      <div style="display:flex;justify-content:flex-end"><button class="btn sm donebtn" data-done="${L.id}">Mark level ${L.num} done</button></div>
    </div>`;
    host.appendChild(sec);
  });
}

/* ---------------- KRUSKAL ---------------- */

const K_EDGES = [
  ['A', 'B', 1], ['C', 'D', 1], ['B', 'C', 2], ['D', 'E', 2],
  ['A', 'C', 3], ['E', 'F', 3], ['C', 'F', 4], ['B', 'E', 5], ['A', 'F', 6]
];
const K_POS = { A: [60, 60], B: [180, 60], C: [180, 170], D: [320, 170], E: [420, 60], F: [470, 140] };
let kState = null;

function kInit() {
  kState = { i: 0, parent: { A: 'A', B: 'B', C: 'C', D: 'D', E: 'E', F: 'F' }, accepted: [], total: 0, log: [] };
  kRender();
}

function kFind(x) { while (kState.parent[x] !== x) { kState.parent[x] = kState.parent[kState.parent[x]]; x = kState.parent[x]; } return x; }

function kStep() {
  if (!kState || kState.i >= K_EDGES.length || kState.accepted.length >= 5) return false;
  const [u, v, w] = K_EDGES[kState.i++];
  const ru = kFind(u), rv = kFind(v);
  const ok = ru !== rv;
  if (ok) { kState.parent[ru] = rv; kState.accepted.push([u, v, w]); kState.total += w; }
  kState.log.push(`(${u}–${v}, ${w}) ${ok ? '<span class="ok">accepted</span>' : '<span class="bad">rejected · would close a cycle</span>'}`);
  return true;
}

function kRender() {
  const svg = $('#kSvg'); if (!svg) return;
  const accepted = kState ? kState.accepted.map(e => e[0] + e[1]) : [];
  const tried = kState ? K_EDGES.slice(0, kState.i) : [];
  const rejected = kState ? tried.filter(e => !accepted.includes(e[0] + e[1])).map(e => e[0] + e[1]) : [];
  const lines = K_EDGES.map(([u, v, w]) => {
    const k = u + v;
    const col = accepted.includes(k) ? 'var(--lime)' : rejected.includes(k) ? 'var(--coral)' : '#CFC7B7';
    const dash = rejected.includes(k) ? ' stroke-dasharray="6 5"' : '';
    const [x1, y1] = K_POS[u], [x2, y2] = K_POS[v];
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="3"${dash}/><text x="${(x1 + x2) / 2}" y="${(y1 + y2) / 2 - 5}" font-family="ui-monospace,monospace" font-size="11" fill="#6B6357" text-anchor="middle">${w}</text>`;
  }).join('');
  const nodes = Object.entries(K_POS).map(([v, [x, y]]) =>
    `<circle cx="${x}" cy="${y}" r="16" fill="var(--card)" stroke="var(--ink)" stroke-width="2"/><text x="${x}" y="${y + 5}" text-anchor="middle" font-family="ui-monospace,monospace" font-size="13" font-weight="700" fill="#1A1713">${v}</text>`).join('');
  svg.innerHTML = `<svg viewBox="0 0 540 230" class="diagram" role="img" aria-label="Weighted graph">${lines}${nodes}</svg>`;

  const list = $('#kList');
  list.innerHTML = K_EDGES.map(([u, v, w], i) => {
    const st = i < kState.i ? (accepted.includes(u + v) ? '<b style="background:var(--lime)">✓</b>' : '<b style="background:var(--coral)">✕</b>') : '·';
    return `<div style="font-family:var(--mono);font-size:12.5px;padding:.12rem 0">${st} ${u}–${v} <span class="muted">w=${w}</span></div>`;
  }).join('');
  const cnt = $('#kCount');
  if (cnt) cnt.textContent = `${kState.accepted.length} / 5 edges · total ${kState.total}`;
  const sum = $('#kSum');
  if (sum) sum.innerHTML = kState.accepted.length >= 5 ? `<b>MST complete.</b> Total weight ${kState.total}.` : `Accepted so far: <b>${kState.total}</b>`;
  const log = $('#kLog');
  if (log) {
    log.style.display = kState.log.length ? 'block' : 'none';
    log.innerHTML = kState.log.map(l => `<div>${l}</div>`).join('');
  }
}

function kBind() {
  $('#kNext')?.addEventListener('click', () => { kStep(); kRender(); });
  $('#kRun')?.addEventListener('click', () => { while (kStep()) { } kRender(); });
  $('#kReset')?.addEventListener('click', kInit);
}

/* ---------------- EULER ---------------- */

function eRender() {
  const V = +$('#eV').value, E = +$('#eE').value;
  const F = E - V + 2;
  const bound = 3 * V - 6;
  $('#eVout').innerHTML = V + '<small>VERTICES</small>';
  $('#eEout').innerHTML = E + '<small>EDGES</small>';
  $('#eFout').innerHTML = (F > 0 ? F : '—') + '<small>FACES</small>';
  $('#eCount').textContent = `V=${V} · E=${E} · 3V−6=${bound}`;
  $('#eNote').innerHTML = `Euler: f = E − V + 2 = <b>${E - V + 2}</b>${F <= 0 ? ' (not a valid connected drawing: need E ≥ V − 1)' : ''}.`;
  $('#eVerdict').innerHTML = E <= bound
    ? `<b style="background:var(--lime)">E ≤ 3V − 6</b> — planarity is still possible.`
    : `<b style="background:var(--coral)">E &gt; 3V − 6</b> — cannot be planar.`;
  $('#eHint').innerHTML = `A maximal planar graph would have exactly <b>${bound}</b> edges and <b>${2 * V - 4}</b> triangular faces.`;
  const log = $('#eLog');
  if (log) log.innerHTML = `<div>V=${V}, E=${E} → f=${F}, bound=${bound} → ${E <= bound ? '<span class="ok">passes necessary test</span>' : '<span class="bad">violates necessary bound</span>'}</div>`;
}

function eBind() {
  $('#eV')?.addEventListener('input', eRender);
  $('#eE')?.addEventListener('input', eRender);
}

/* ---------------- COLOURING ---------------- */

const C_EDGES = [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0], [0, 2]];
const C_FILL = ['#FFFDF7', '#D9FF5B', '#BEE7FF', '#FF6B4A', '#B79CFF'];
const C_NAME = ['—', 'lime', 'sky', 'coral', 'violet'];
let cCols = [0, 0, 0, 0, 0];

function cRender() {
  const box = $('#cSvg'); if (!box) return;
  const cx = 170, cy = 145, r = 100;
  const pts = [0, 1, 2, 3, 4].map(i => [cx + r * Math.cos(-Math.PI / 2 + i * 2 * Math.PI / 5), cy + r * Math.sin(-Math.PI / 2 + i * 2 * Math.PI / 5)]);
  const conflicted = new Set();
  C_EDGES.forEach(([a, b]) => { if (cCols[a] && cCols[a] === cCols[b]) { conflicted.add(a); conflicted.add(b); } });
  const lines = C_EDGES.map(([a, b]) => {
    const bad = cCols[a] && cCols[a] === cCols[b];
    return `<line x1="${pts[a][0]}" y1="${pts[a][1]}" x2="${pts[b][0]}" y2="${pts[b][1]}" stroke="${bad ? 'var(--coral)' : 'var(--ink)'}" stroke-width="${bad ? 4 : 2}"/>`;
  }).join('');
  const nodes = pts.map(([x, y], i) => {
    const fill = cCols[i] ? C_FILL[cCols[i]] : '#FFFDF7';
    return `<circle class="cv" data-v="${i}" tabindex="0" role="button" aria-label="Vertex ${i}, click to recolour" cx="${x}" cy="${y}" r="20" fill="${fill}" stroke="${conflicted.has(i) ? 'var(--coral)' : 'var(--ink)'}" stroke-width="${conflicted.has(i) ? 4 : 2}" style="cursor:pointer"/>` + `<text x="${x}" y="${y + 5}" text-anchor="middle" font-family="ui-monospace,monospace" font-size="13" font-weight="700" style="pointer-events:none" fill="#1A1713">${i}</text>`;
  }).join('');
  box.innerHTML = `<svg viewBox="0 0 340 300" class="diagram" role="img" aria-label="Colourable graph">${lines}${nodes}</svg>`;
  box.querySelectorAll('.cv').forEach(c => {
    const i = +c.dataset.v;
    const set = () => {
      cCols[i] = (cCols[i] + 1) % 5;
      cRender();
      document.querySelector(`#cSvg .cv[data-v="${i}"]`)?.focus();
    };
    c.addEventListener('click', set);
    c.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); set(); } });
  });
  const used = new Set(cCols.filter(x => x > 0));
  const uncoloured = cCols.filter(x => x === 0).length;
  $('#cCount').textContent = `${used.size} colours used · ${uncoloured} uncoloured`;
  const v = $('#cOut');
  if (conflicted.size) {
    v.innerHTML = `<b style="background:var(--coral)">${conflicted.size} vertices in conflict.</b> Adjacent vertices share a colour. Recolour one of each pair.`;
  } else if (uncoloured) {
    v.innerHTML = `No conflict so far. <b>${used.size}</b> colour${used.size === 1 ? '' : 's'} in use — finish colouring.`;
  } else {
    v.innerHTML = `<b style="background:var(--lime)">Proper colouring with ${used.size} colour${used.size === 1 ? '' : 's'}.</b> χ of this graph is 3, so 2 colours can never work.`;
  }
  $('#cHint').innerHTML = 'This graph is C₅ plus the chord 0–2, which contains a triangle. χ = 3.';
  const log = $('#cLog');
  if (log) log.innerHTML = `<div>colours: ${cCols.map((x, i) => `${i}=${C_NAME[x]}`).join(' · ')}</div><div>${conflicted.size ? '<span class="bad">conflict edges present</span>' : '<span class="ok">no adjacent pair shares a colour</span>'}</div>`;
}

/* ---------------- POLYNOMIAL ---------------- */

let pFam = 'P';

function pRender() {
  const n = +$('#pN').value, k = +$('#pK').value;
  let formula = '', work = '', value = 0, chi = '';
  const prod = (m) => { let v = 1; for (let i = 0; i < m; i++) v *= (k - i); return v; };
  if (pFam === 'P') { value = k * Math.pow(k - 1, n - 1); formula = 'k(k−1)ⁿ⁻¹'; chi = '2'; work = `${k} · ${k - 1}^${n - 1} = ${value}`; }
  if (pFam === 'T') { value = k * Math.pow(k - 1, n - 1); formula = 'k(k−1)ⁿ⁻¹'; chi = '2'; work = `tree: ${k} · ${k - 1}^${n - 1} = ${value}`; }
  if (pFam === 'C') { value = Math.pow(k - 1, n) + (n % 2 ? -1 : 1) * (k - 1); formula = '(k−1)ⁿ + (−1)ⁿ(k−1)'; chi = n % 2 ? '3' : '2'; work = `${k - 1}^${n} ${n % 2 ? '−' : '+'} ${k - 1} = ${value}`; }
  if (pFam === 'K') { value = k < n ? 0 : prod(n); formula = 'k(k−1)…(k−n+1)'; chi = String(n); work = k < n ? `k < n, so no proper colouring: 0` : `${Array.from({ length: n }, (_, i) => k - i).join(' · ')} = ${value}`; }
  $('#pFormula').textContent = formula;
  $('#pWork').innerHTML = `P(${k}) with n = ${n}: <b>${work}</b>`;
  $('#pValue').innerHTML = `${value}<small>P(${k})</small>`;
  $('#pCount').textContent = `${pFam === 'P' ? 'path' : pFam === 'T' ? 'tree' : pFam === 'C' ? 'cycle' : 'complete'} · n=${n} · k=${k}`;
  $('#pVerdict').innerHTML = value === 0
    ? `<b style="background:var(--coral)">Zero.</b> k = ${k} is below χ = ${chi}, so no proper colouring exists.`
    : `<b style="background:var(--lime)">${value} colourings.</b> χ = ${chi} ≤ k = ${k}, so colourings exist.`;
  const log = $('#pLog');
  if (log) log.innerHTML = `<div>${formula} with n=${n}, k=${k} → <span class="${value ? 'ok' : 'bad'}">${value}</span></div><div>χ = ${chi}; P(k) ${value ? '&gt; 0' : '= 0'} at k=${k}</div>`;
}

function pBind() {
  $('#pFam')?.addEventListener('click', e => {
    const b = e.target.closest('button[data-v]'); if (!b) return;
    pFam = b.dataset.v;
    $('#pFam').querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
    pRender();
  });
  $('#pN')?.addEventListener('input', pRender);
  $('#pK')?.addEventListener('input', pRender);
}

/* ---------------- DIJKSTRA ---------------- */

const D_V = ['1', '2', '3', '4', '5'];
const D_E = [['1', '2', 15], ['1', '5', 4], ['2', '3', 3], ['2', '4', 3], ['3', '4', 2], ['4', '2', 3], ['5', '3', 7], ['5', '4', 5]];
const D_POS = { '1': [40, 130], '2': [190, 60], '3': [360, 110], '4': [280, 210], '5': [150, 200] };
let dSteps = [], dAt = 0;

function dBuild() {
  const dist = { '1': 0, '2': Infinity, '3': Infinity, '4': Infinity, '5': Infinity };
  const P = { '1': null, '2': null, '3': null, '4': null, '5': null };
  const S = new Set();
  const steps = [];
  for (let r = 0; r < 5; r++) {
    let v = null;
    D_V.forEach(x => { if (!S.has(x) && (v === null || dist[x] < dist[v])) v = x; });
    if (v === null) break;
    S.add(v);
    const log = [`settle <b>${v}</b> (dist ${dist[v]})`];
    D_E.filter(e => e[0] === v).forEach(([a, b, w]) => {
      const cand = dist[a] + w;
      if (cand < dist[b]) { dist[b] = cand; P[b] = a; log.push(`relax ${a}→${b}: ${cand - w}+${w}=<span class="ok">${cand}</span>`); }
      else log.push(`keep ${b} = ${dist[b] === Infinity ? '∞' : dist[b]} (via ${a} would be ${cand})`);
    });
    steps.push({ v, dist: { ...dist }, P: { ...P }, S: [...S], log });
  }
  dSteps = steps; dAt = 0;
}

function dRender() {
  const t = $('#dTable'); if (!t) return;
  if (!dSteps.length) dBuild();
  const s = dSteps[Math.max(0, dAt - 1)];
  const dist = s ? s.dist : { '1': 0, '2': Infinity, '3': Infinity, '4': Infinity, '5': Infinity };
  const P = s ? s.P : { '1': null, '2': null, '3': null, '4': null, '5': null };
  t.innerHTML = `<table class="tbl"><thead><tr><th>step</th>${D_V.map(v => `<th>${v}</th>`).join('')}</tr></thead><tbody>
    <tr><td>dist</td>${D_V.map(v => `<td>${dist[v] === Infinity ? '∞' : dist[v]}</td>`).join('')}</tr>
    <tr><td>P</td>${D_V.map(v => `<td>${P[v] || '–'}</td>`).join('')}</tr>
  </tbody></table>`;
  const svg = $('#dSvg');
  if (svg) {
    const lines = D_E.map(([a, b, w]) => {
      const [x1, y1] = D_POS[a], [x2, y2] = D_POS[b];
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#9C9484" stroke-width="1.6" marker-end="url(#ar)"/><text x="${mx}" y="${my - 4}" font-family="ui-monospace,monospace" font-size="11" fill="#6B6357" text-anchor="middle">${w}</text>`;
    }).join('');
    const nodes = D_V.map(v => {
      const settled = s && s.S.includes(v);
      const [x, y] = D_POS[v];
      return `<circle cx="${x}" cy="${y}" r="18" fill="${settled ? 'var(--lime)' : 'var(--card)'}" stroke="var(--ink)" stroke-width="2"/><text x="${x}" y="${y + 5}" text-anchor="middle" font-family="ui-monospace,monospace" font-size="13" font-weight="700" fill="#1A1713">${v}</text>`;
    }).join('');
    svg.innerHTML = `<svg viewBox="0 0 420 270" class="diagram"><defs><marker id="ar" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 z" fill="#9C9484"/></marker></defs>${lines}${nodes}</svg>`;
  }
  $('#dCount').textContent = s ? `settled ${s.S.length} / 5 · last ${s.v}` : 'not started';
  const log = $('#dLog');
  if (log) {
    log.style.display = dAt ? 'block' : 'none';
    log.innerHTML = dSteps.slice(0, dAt).map((st, i) => `<div><span class="note" style="border:0;padding:0;background:none;color:var(--blue)">Step ${i + 1}</span> ${st.log.join(' · ')}</div>`).join('');
  }
}

function dBind() {
  $('#dNext')?.addEventListener('click', () => { if (dAt < dSteps.length) { dAt++; dRender(); } });
  $('#dRun')?.addEventListener('click', () => { dAt = dSteps.length; dRender(); });
  $('#dReset')?.addEventListener('click', () => { dAt = 0; dRender(); });
}

/* ---------------- FLOYD ---------------- */

const F_V = ['A', 'B', 'C', 'D'];
const F_D0 = [[0, 3, 10, Infinity], [Infinity, 0, 2, Infinity], [Infinity, Infinity, 0, 1], [4, 6, Infinity, 0]];
const F_P0 = [['–', 'A', 'A', '–'], ['–', '–', 'B', '–'], ['–', '–', '–', 'C'], ['D', 'D', '–', '–']];
let fSteps = [], fAt = 0;

function fBuild() {
  let D = F_D0.map(r => r.slice()), P = F_P0.map(r => r.slice());
  const steps = [{ k: 'init', D: D.map(r => r.slice()), P: P.map(r => r.slice()), changed: [] }];
  for (let k = 0; k < 4; k++) {
    const changed = [];
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
      if (i === k || j === k) continue;
      const alt = D[i][k] + D[k][j];
      if (alt < D[i][j]) { D[i][j] = alt; P[i][j] = P[k][j]; changed.push([i, j]); }
    }
    steps.push({ k: F_V[k], D: D.map(r => r.slice()), P: P.map(r => r.slice()), changed });
  }
  fSteps = steps; fAt = 0;
}

function fRender() {
  if (!fSteps.length) fBuild();
  const s = fSteps[fAt];
  const ch = new Set(s.changed.map(([i, j]) => i + ':' + j));
  const dt = m => `<table class="tbl"><thead><tr><th></th>${F_V.map(v => `<th>${v}</th>`).join('')}</tr></thead><tbody>${m.map((row, i) => `<tr><td><b>${F_V[i]}</b></td>${row.map((x, j) => `<td style="${ch.has(i + ':' + j) ? 'background:var(--lime)' : ''}">${x === Infinity ? '∞' : x}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  $('#fD').innerHTML = dt(s.D);
  $('#fP').innerHTML = dt(s.P);
  $('#fCount').textContent = `pivot ${s.k}`;
  const path = s.k === 'D'
    ? `Final check: <b>A→D</b> = ${s.D[0][3]} via ${F_V[s.P[0][3] === '–' ? 0 : F_V.indexOf(s.P[0][3])]} · <b>B→A</b> = ${s.D[1][0]} · <b>C→A</b> = ${s.D[2][0]}`
    : `Reading D alone gives cost; read Π backwards from the destination for the route.`;
  $('#fPath').innerHTML = path;
  $('#fLog').innerHTML = `<div><span style="color:var(--blue)">Pivot ${s.k}</span> ${s.changed.length ? s.changed.map(([i, j]) => `${F_V[i]}→${F_V[j]}`).join(', ') + ' updated' : 'no updates'}</div>`;
}

function fBind() {
  $('#fNext')?.addEventListener('click', () => { if (fAt < fSteps.length - 1) { fAt++; fRender(); } });
  $('#fRun')?.addEventListener('click', () => { fAt = fSteps.length - 1; fRender(); });
  $('#fReset')?.addEventListener('click', () => { fAt = 0; fRender(); });
}

/* ---------------- REORDER ---------------- */

const R_ITEMS = ['Initialise dist[] and P[]', 'Settle the closest unsettled vertex', 'Relax its outgoing edges', 'Backtrack P to rebuild a path'];
let rOrder = [1, 2, 3, 0];

function rRender() {
  const box = $('#rList'); if (!box) return;
  box.innerHTML = rOrder.map((idx, pos) =>
    `<div class="reorder-item" data-idx="${idx}"><span class="mini">≡</span><span>${R_ITEMS[idx]}</span>
      <span class="mv-wrap"><button class="btn sm mv" data-dir="-1" aria-label="Move up">↑</button><button class="btn sm mv" data-dir="1" aria-label="Move down">↓</button></span></div>`).join('');
  box.querySelectorAll('.mv').forEach(b => b.addEventListener('click', () => {
    const pos = [...box.children].indexOf(b.closest('.reorder-item'));
    const dir = +b.dataset.dir;
    const tgt = pos + dir;
    if (tgt < 0 || tgt >= rOrder.length) return;
    [rOrder[pos], rOrder[tgt]] = [rOrder[tgt], rOrder[pos]];
    rRender();
  }));
  const ok = rOrder.every((v, i) => v === i);
  const fb = $('#rFeedback');
  if (fb) {
    fb.className = 'note ' + (ok ? 'good' : 'warn');
    fb.innerHTML = ok ? '<b>Correct.</b> Initialise → settle → relax → backtrack. Order matters.' : '<b>Not yet.</b> You cannot settle before initialising, and you cannot backtrack before relaxing.';
  }
}

function rBind() {
  $('#rReset')?.addEventListener('click', () => { rOrder = [1, 2, 3, 0]; rRender(); });
}

/* ---------------- QUIZ ---------------- */

const QS_KEY = 'gt_quiz_v2';
let quizState = {};

function buildQuiz() {
  const list = $('#quizList');
  list.innerHTML = QUIZ.map((q, i) => `<div class="q" data-q="${i}">
    <div class="q-head"><span class="q-n">${String(i + 1).padStart(2, '0')}</span><h3>${q.q}</h3><span class="lv">Level ${String(q.lv).padStart(2, '0')}</span></div>
    <div class="opts">${q.a.map((o, oi) => `<button class="opt" data-o="${oi}"><b>${'ABCD'[oi]}</b> <span>${o}</span></button>`).join('')}</div>
    <div class="why"><b>Why</b> ${q.why} <a href="#l${q.lv}">revisit level ${String(q.lv).padStart(2, '0')} →</a></div>
  </div>`).join('');
  list.addEventListener('click', e => {
    const b = e.target.closest('.opt'); if (!b) return;
    const box = b.closest('.q'); const qi = +box.dataset.q;
    if (box.dataset.answered) return;
    const oi = +b.dataset.o;
    box.dataset.answered = '1';
    box.querySelectorAll('.opt').forEach(x => { x.disabled = true; });
    const correct = oi === QUIZ[qi].c;
    b.classList.add(correct ? 'correct' : 'wrong');
    if (!correct) box.querySelector(`.opt[data-o="${QUIZ[qi].c}"]`).classList.add('correct');
    box.querySelector('.why').classList.add('show');
    quizState[qi] = oi;
    saveQuiz(); updateQuiz();
  });
  restoreQuiz();
  updateQuiz();
}

function restoreQuiz() {
  try { quizState = JSON.parse(localStorage.getItem(QS_KEY) || '{}'); } catch (e) { quizState = {}; }
  Object.entries(quizState).forEach(([qi, oi]) => {
    const box = document.querySelector(`.q[data-q="${qi}"]`); if (!box) return;
    box.dataset.answered = '1';
    box.querySelectorAll('.opt').forEach(x => { x.disabled = true; });
    const b = box.querySelector(`.opt[data-o="${oi}"]`);
    if (b) b.classList.add(oi === QUIZ[qi].c ? 'correct' : 'wrong');
    if (oi !== QUIZ[qi].c) box.querySelector(`.opt[data-o="${QUIZ[qi].c}"]`).classList.add('correct');
    box.querySelector('.why').classList.add('show');
  });
}

function saveQuiz() { try { localStorage.setItem(QS_KEY, JSON.stringify(quizState)); } catch (e) { } }

function updateQuiz() {
  const answered = Object.keys(quizState).length;
  const score = Object.entries(quizState).filter(([qi, oi]) => oi === QUIZ[qi].c).length;
  $('#quizScore').textContent = `${score} / ${QUIZ.length}`;
  $('#quizAnswered').textContent = `${answered} answered`;
  $('#quizBar').style.width = Math.round((answered / QUIZ.length) * 100) + '%';
  const sum = $('#quizSummary');
  if (answered === QUIZ.length) {
    sum.hidden = false;
    sum.innerHTML = `<b>${score} / ${QUIZ.length}.</b> ` + (score === QUIZ.length ? 'Perfect. Do the lab checklist, then teach it back.' : score >= QUIZ.length * 0.75 ? 'Solid. Re-read the ones you missed, then start the lab.' : 'Review the levels marked “revisit”, then retry.');
  } else { sum.hidden = true; }
}

function bindQuiz() {
  $('#quizReset')?.addEventListener('click', () => {
    quizState = {}; saveQuiz();
    document.querySelectorAll('.q').forEach(box => {
      delete box.dataset.answered;
      box.querySelectorAll('.opt').forEach(x => { x.disabled = false; x.classList.remove('correct', 'wrong'); });
      box.querySelector('.why').classList.remove('show');
    });
    updateQuiz();
  });
}

/* ---------------- PROGRESS ---------------- */

const DONE_KEY = 'gt_done_v2';
const LAB_KEY = 'gt_lab_v2';
let doneState = {}, labState = {};

function loadMeta() {
  try { doneState = JSON.parse(localStorage.getItem(DONE_KEY) || '{}'); } catch (e) { doneState = {}; }
  try { labState = JSON.parse(localStorage.getItem(LAB_KEY) || '{}'); } catch (e) { labState = {}; }
  document.querySelectorAll('.checklist input, .tasks input').forEach(cb => {
    if (labState[cb.id]) cb.checked = true;
    cb.addEventListener('change', () => {
      labState[cb.id] = cb.checked;
      try { localStorage.setItem(LAB_KEY, JSON.stringify(labState)); } catch (e) { }
      updateProgress();
    });
  });
  document.querySelectorAll('.donebtn').forEach(btn => {
    const k = btn.dataset.done;
    if (doneState[k]) { btn.classList.add('lime'); btn.textContent = 'Done ✓'; }
    btn.addEventListener('click', () => {
      doneState[k] = !doneState[k];
      btn.classList.toggle('lime', !!doneState[k]);
      btn.textContent = doneState[k] ? 'Done ✓' : btn.dataset.done === 'quiz' ? 'Mark quiz done' : 'Mark level ' + btn.closest('.level').querySelector('.lnum').textContent + ' done';
      try { localStorage.setItem(DONE_KEY, JSON.stringify(doneState)); } catch (e) { }
      updateProgress();
    });
  });
}

function updateProgress() {
  const total = LEVELS.length + 1;
  const done = LEVELS.filter(l => doneState[l.id]).length + (doneState.quiz ? 1 : 0);
  $('#doneBadge').textContent = `${done} / ${total} DONE`;
}

/* ---------------- CHROME ---------------- */

function initChrome() {
  const bar = $('#readbar');
  const onScroll = () => {
    const h = document.documentElement;
    const pct = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight);
    if (bar) bar.style.width = (pct * 100) + '%';
    let cur = '';
    document.querySelectorAll('section[id]').forEach(s => { if (s.getBoundingClientRect().top <= 90) cur = s.id; });
    document.querySelectorAll('.navpills .pill').forEach(a => a.classList.toggle('on', a.getAttribute('href') === '#' + cur));
  };
  document.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
}

/* ---------------- INIT ---------------- */

document.addEventListener('DOMContentLoaded', () => {
  buildLevels();
  kInit(); kBind();
  eRender(); eBind();
  cRender();
  pRender(); pBind();
  dBuild(); dRender(); dBind();
  fBuild(); fRender(); fBind();
  rRender(); rBind();
  buildQuiz(); bindQuiz();
  loadMeta();
  updateProgress();
  initChrome();
});
})();
