# Interpretation, Reuse, and Curation Limits {#sec:discussion}

## Reasoning with a lexical graph

Reading the note alongside its edges helps explain the mixing matrix. The Core record `Accuracy` says “Accuracy is the inverse of Uncertainty” in [@fig:reading-guide]. The extractor produces a Core-to-Core edge to `Uncertainty` and a Core-to-Entailed edge to `inverse`. Both edges document a string match. A curated inverse relation would require a separate interpretation of how the terms are used. The scientific literature helps a reviewer make this distinction when the same words name different objectives, as in variational and expected free energy [@dacosta2020; @parr2022].

The sensitivity analysis makes the matching decision explicit. Keeping nested labels preserves every independently reproducible text hit and can yield separate entries for a longer phrase and its constituent words. Keeping only maximal spans prioritizes the most specific observed expression but can drop a potentially useful shorter term. The retained-edge counts measure sensitivity to the lexical rule. Estimating precision or recall would require independent judgments about intended terms and a protocol for resolving disagreements.

The Core target concentration exceeds the allocation expected from list size and observed source activity under the uniform reference. That gap prioritizes inspection of Core label usage in the recorded notes. The reference gives equally available status to every eligible target, while actual labels differ in length, overlap, and how often authors use them. Documentation is also uneven across lists. It gives Entailed terms the possibility of being targets without supplying evidence for outgoing edges. The matrix therefore characterizes directional lexical exposure in the released artifact. Claims about semantic centrality or assortative preference would require a study with independently defined relations, comparable documentation opportunities, and an appropriate statistical model [@newman2003].

## What a model annotation must specify

Consider a finite state-space model. At the observed time write $p(s,o)$ for joint mass at the measured outcome $o$ and $q$ for the trial state law. Fix the previous state law $h$ for a one-step forecast under policy $\pi$. The transition $B_\pi(s' \mid s)$ gives $r_\pi(s')=\sum_s h(s)B_\pi(s' \mid s)$. For the future sensor $A_s$, let $m_b=\sum_s b(s) A_s$ be the outcome law under a candidate state law $b$. Let $c$ be normalized outcome preferences. We use positive forecast and preference masses, $q$ supported on the observed joint slice, natural logarithms and zero contributions for zero weights.

For a fixed policy, suppress $\pi$ on $r$. Following the finite risk and ambiguity decomposition in [@parr2019, equations 19–20], define the observed, predictive and candidate-dependent quantities in [@eq:three-objectives].

$$
\begin{aligned}
F(q;o)&=\sum_s q(s)\log \frac{q(s)}{p(s,o)},\\
G(r)&=D_{\mathrm{KL}}(m_r\Vert c)+\sum_s r(s)H(A_s),\\
J(b)&=D_{\mathrm{KL}}(b\Vert r)+G(b),\\
\mathcal F(q,b)&=F(q;o)+J(b).
\end{aligned}
$$ {#eq:three-objectives}

Here $H$ denotes entropy. In $G(b)$ we evaluate the same risk and ambiguity expression under $b$, recomputing the outcome marginal. The policy's predictive expected free energy remains $G(r)$. Variational free energy $F$ retains the evidence factor in the joint mass. For a single policy, generalized free energy $\mathcal F$ includes the observation and the future contribution $J$. With multiple policies, average the conditional objectives under policy weights and add the KL divergence of those weights from the policy prior.

::: {.proposition #prop:energy-gap title="A change of candidate can raise or lower the future cost"}
In [@eq:three-objectives], $J(r)=G(r)$. If the sensor rows coincide, then $J(b)-G(r)=D_{\mathrm{KL}}(b\Vert r)$, since both the induced outcome law and conditional entropy stay fixed. For an identity sensor, $J(b)=D_{\mathrm{KL}}(b\Vert r)+D_{\mathrm{KL}}(b\Vert c)$. Set $Z=\sum_s \sqrt{r(s)c(s)}$ and $b^*(s)=\sqrt{r(s)c(s)}/Z$. Expanding both log ratios gives $J(b)=2D_{\mathrm{KL}}(b\Vert b^*)-2\log Z$. Thus $J(b^*)<J(r)$ whenever $r$ and $c$ differ.
:::

For the example in [@fig:reading-guide], use joint masses $(1/4,1/4)$ and a uniform recognition law. A reset transition makes $r$ uniform. The future sensor reveals the state and $b=c=(3/4,1/4)$. The observed cost is {{VFE_NATS}} nats and the forecast cost is {{EFE_NATS}} nats. At this candidate the full generalized cost is {{GFE_NATS}} nats, below the sum of the first two scores. The displayed candidate illustrates the sign in [@prop:energy-gap] and need not minimize the objective.

The three records have distinct identifiers. The reviewed GNN declarations bind the variational and expected labels. They lack a declaration for generalized free energy. A consumer can carry that identifier separately with the equation and conditioning information. Generalized coordinates describe a state representation and alone imply no choice of objective.

## Which quantities survive a change of latent representation?

The agreement in [@eq:trace-test] extends to controllers that sample actions from the same law given the public history. For each sequence, multiply the two equal probabilities by the same product of action probabilities. A controller with private access to the hidden bit need not satisfy this premise.

Return to the two equivalent models. A single zero has probability $1/2$ in both, so exact-posterior $F$ in [@eq:three-objectives] is $\log 2$ nats. Uniform preferences make the outcome risk zero in both. Given the next hidden state, the coin still carries $\log 2$ nats of ambiguity while the fresh bit determines the reading. The two $G$ values are therefore $\log 2$ and zero. An implementation may preserve every observable prediction and change what counts as information about a latent variable. Transferring a policy score requires checking that variable, the objective and its conditioning law.

## Reuse, provenance, and quality

Consumer software can pin a release and join records on the identifiers in [@def:term-identity]. The normalization comparison shows a gain in candidate joins when spaces and punctuation are ignored. The same relaxation can produce collisions or conceal distinctions in another vocabulary, especially across scripts. A bridge user can inspect the recorded labels and aliases before deciding which equivalence, broader, narrower, or relatedness claim is appropriate. A reviewable mapping can record its asserted predicate, the justification, and both source releases [@matentzoglu2022].

The checks in [@prop:release-integrity] tie the structured release to its source and recorded bytes. An internally consistent set of hashes establishes integrity relative to a reference. For reproducibility, cite a reviewable repository revision or archive reference that identifies the inputs independently of the downloaded copy [@nasem2019].

## Scope of the snapshot and future curation

The release describes the May 2023 content snapshot. Earlier files remain archive evidence, and their absence of a v2 validation result is recorded explicitly. [@tbl:coverage-by-list] quantifies field presence. A definition's presence says that text was recorded. Assessment of correctness, adequate explanation, and coverage of current scientific usage requires expert review against a defined scope.

The source contract can carry curated relation types such as `broader`, `narrower`, `part_of`, and `causes`. A follow-up curation study could stratify reviewed source notes by list, annotate intended targets and relation types independently, then adjudicate disagreements. This would separate the problem of recognizing a mention from deciding a semantic relation. A SKOS or OWL projection could use reviewed edges and an explicit mapping policy, with validation scoped to the chosen representation [@skos2009; @owl2semantics2012; @shacl2017].
