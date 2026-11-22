Dear Editors,

We submit our manuscript, "AuthLineage: Fix-Anchored Detection of Authorization Regressions Across
Web-Application Releases via Semantic Route Equivalence and Policy-Evolution Triage," for consideration.

Broken access control remains a leading web-application weakness, and fixes for it can silently regress
as software evolves — especially when the protected operation reappears on a renamed, versioned,
duplicated or bulk route that lacks the restored check. We propose turning a disclosed fix into an
executable witness and re-checking it against later releases, using behavioural semantic route
equivalence to follow the operation and an interpretable triage to separate genuine regressions from
intended policy changes.

We are explicit about the current evidence: our confirmatory evaluation is on a controlled benchmark with
ground truth known by construction, which demonstrates that the method works as designed and that both
novel components are necessary (removing route equivalence halves recall; removing triage eliminates
precision on intended changes). We do not claim real-world accuracy; a natural, human-annotated,
multi-framework study is clearly scoped as future work. We believe the method and the controlled
demonstration are a suitable contribution for the New Ideas and Trends track, and we release all code,
the benchmark generator and the analysis scripts for full reproducibility.

The manuscript is original, is not under consideration elsewhere, and all authors approve the submission.
We declare no competing interests and no funding.

Sincerely,
Vishva G, Aboorvasri VV, Syam Rosario F A
Department of Artificial Intelligence and Data Science, KIT – Kalaignar Karunanidhi Institute of
Technology, Coimbatore, India
kit29.25bad183@gmail.com
