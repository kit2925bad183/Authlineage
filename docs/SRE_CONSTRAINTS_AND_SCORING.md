# SRE Constraints and Scoring Mathematical Specification

## 1. Mathematical Formalism

Let $\mathcal{W} = (r_0, \text{op}, c, \text{id}^*, u_{\text{legit}}, \mathcal{F})$ denote an authorization witness where:
- $r_0 = (m_0, p_0)$ is the original route (method and path template).
- $\text{op} = (k_{\text{op}}, \tau_{\text{op}})$ is the operation descriptor with kind $k_{\text{op}} \in \{\text{read}, \text{list}, \text{create}, \text{update}, \text{delete}, \text{action}\}$ and transition class $\tau_{\text{op}} \in \{\text{none}, \text{field-update}, \text{soft-delete}, \text{hard-delete}\}$.
- $c \in \{0, 1\}^{256}$ is the high-entropy canary secret embedded in target resource $\text{id}^*$.
- $u_{\text{legit}}$ is an authorized principal (e.g. resource owner).

Given a set of candidate routes $\mathcal{C} = \{(m_i, p_i)\}_{i=1}^N$ in a later release $\mathcal{R}_{\text{later}}$, SRE determines whether $(m_i, p_i)$ is semantically equivalent to $\text{op}(\text{id}^*)$.

---

## 2. Hard Constraints Formulation

A candidate $c_i = (m_i, p_i)$ qualifies if and only if all four hard constraints evaluate to true:

$$\mathcal{H}(c_i) = E_1(c_i) \land E_2(c_i) \land E_5(c_i) \land E_6(c_i) = \text{True}$$

### $E_1$: Method Compatibility
$$E_1(m_i, k_{\text{op}}) = \begin{cases}
1 & \text{if } m_i \in \mathcal{M}(k_{\text{op}}) \text{ and } (m_i \neq \text{POST} \lor k_{\text{op}} \neq \text{read} \lor \text{is\_bulk}(p_i) \lor k_{\text{obs}} = \text{read}) \\
0 & \text{otherwise}
\end{cases}$$

### $E_2$: Resource-Identity Binding
Let $\mathcal{D}(O_i, c)$ denote canary disclosure and $\Delta_i = (\text{changed}, \text{deleted}, \text{created})$ denote the observed store diff after legitimate probe $O_i$:
$$E_2(c_i) = \begin{cases}
1 & \text{if } k_{\text{op}} = \text{read} \land \mathcal{D}(O_i, c) \land \text{created} = \emptyset \\
1 & \text{if } k_{\text{op}} = \text{update} \land \text{id}^* \in \text{changed} \\
1 & \text{if } k_{\text{op}} = \text{delete} \land \text{id}^* \in \text{deleted} \\
0 & \text{if } \text{created} \neq \emptyset \text{ (cloning/duplication)} \\
\text{None} & \text{if uninstantiable / missing parameters}
\end{cases}$$

### $E_5$: Effect-Kind Equality
$$E_5(k_{\text{op}}, k_{\text{obs}}) = \mathbb{I}(k_{\text{op}} = k_{\text{obs}})$$

### $E_6$: Transition-Class Equality
$$E_6(\tau_{\text{op}}, \tau_{\text{obs}}) = \mathbb{I}(\tau_{\text{op}} = \tau_{\text{obs}})$$

---

## 3. Soft Evidence and Scoring

If and only if $\mathcal{H}(c_i) = \text{True}$, soft evidence scoring is calculated:

$$S(c_i) = w_{\text{cols}} \cdot e_{\text{cols}} + w_{\text{schema}} \cdot e_{\text{schema}}$$

### $E_4$: Response Schema Jaccard Similarity
Let $\mathcal{K}_{\text{cand}}$ be the set of JSON response keys from candidate probe $O_i$, and $\mathcal{K}_{\text{ref}}$ be the reference entity schema:

$$e_{\text{schema}} = \frac{|\mathcal{K}_{\text{cand}} \cap \mathcal{K}_{\text{ref}}|}{|\mathcal{K}_{\text{cand}} \cup \mathcal{K}_{\text{ref}}|}$$

*Canary secrets and value tokens are explicitly stripped prior to schema key comparison.*

### Column-Set Similarity
For state-modifying operations:
$$e_{\text{cols}} = \begin{cases}
1.0 & \text{if } \tau_{\text{op}} = \text{none} \lor \tau_{\text{op}} = \text{delete} \\
\frac{|\mathcal{C}_{\text{cand}} \cap \mathcal{C}_{\text{ref}}|}{|\mathcal{C}_{\text{cand}} \cup \mathcal{C}_{\text{ref}}|} & \text{if } \tau_{\text{op}} = \text{field-update} \land \mathcal{C}_{\text{ref}} \neq \emptyset \\
\mathbb{I}(|\mathcal{C}_{\text{cand}}| > 0) & \text{if } \mathcal{C}_{\text{ref}} = \emptyset
\end{cases}$$

### Weight Configuration
$$\sum_i w_i = 1.0, \quad w_i \ge 0$$
Default calibrated parameters:
$$w_{\text{cols}} = 0.6, \quad w_{\text{schema}} = 0.4, \quad \tau = 0.5$$

---

## 4. Decision Rule

$$\text{Decision}(c_i) = \begin{cases}
\text{UNKNOWN} & \text{if } E_2(c_i) = \text{None} \lor \text{LegitControlFailed}(c_i) \\
\text{REJECT} & \text{if } \mathcal{H}(c_i) = \text{False} \\
\text{MATCH} & \text{if } \mathcal{H}(c_i) = \text{True} \land S(c_i) \ge \tau \\
\text{WEAK} & \text{if } \mathcal{H}(c_i) = \text{True} \land S(c_i) < \tau
\end{cases}$$

