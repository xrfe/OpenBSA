# Third-party notices

## K-Dense PyBaMM scientific skill

The scientific workflow guidance in `modules/ai_chat/skills.py` and the Markdown
workflows in `modules/ai_chat/workflows/` and their importable copies in
`examples/ai_skills/` adapt methods from:
https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/pybamm

Reviewed skill version: 1.1 (upstream last-reviewed date 2026-10-01).
No upstream simulation helper, installer or dependency environment is bundled.
OpenBSA-specific tools, units, model restrictions and workflow limits are added
by OpenBSA. The original licence follows.

MIT License

Copyright (c) 2025 K-Dense Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.


## PyBaMM parameter sets

OpenBSA uses the installed [PyBaMM](https://github.com/pybamm-team/PyBaMM)
parameter registry at runtime. The cell and spinel components use the
Marquis2019, Prada2013, NCA_Kim2011, Chen2020 and OKane2022 sets.
PyBaMM is distributed under the [BSD 3-Clause license](https://github.com/pybamm-team/PyBaMM/blob/main/LICENSE.txt).
The parameter README documents the additional OpenBSA research assumptions.

## Spinel electrode potentials

OpenBSA independently evaluates the mathematical relation in A. Fors and
S. Nilsson, [Advanced Physico-Chemical Modeling of Lithium Plating in
Lithium-Ion Batteries](https://publications.lib.chalmers.se/records/fulltext/255596/255596.pdf#page=43)
(Chalmers, 2018), equation 5.2, printed page 29. The authors used
positive stoichiometries 0.175–0.95. Outside this interval treat results
as exploratory. OpenBSA extends the inverse-power term by its tangent
above 0.995 to keep numerical endpoint probes finite. The publication's
text, figures, data tables and software are not bundled.

The original LMO and LNMO sample tables, their fitted coefficients and
the exploratory fitting script are excluded because redistribution
permission could not be established. Earlier Graphite/LMO results may
differ even with the same recipe ID. Record the source revision alongside
the settings for reproducibility. Standalone LNMO needs a caller-supplied
OCP function. Neither spinel model is experimentally qualified here.
