# Research methods reference

General research-methodology notes distilled from the *Data Ethics and Research
Methods* module material — institution- and assessment-specific administrative
details have been removed. It covers searching and managing the literature, the
multi-round keyword loop, reading and extracting from articles, types of
research, topics and research questions, the research process and design,
literature reviews and matrices, research-proposal structure, and academic
writing and referencing.

Ethics, governance and regulation material is out of scope.

---

## 1. Searching the literature

### 1.1 Idea/topic vs archival knowledge

An idea becomes a **topic** through its description; humankind's knowledge
becomes the **archival record** (articles, papers, reports, textbooks,
monographs). Libraries hold those records.

Searching is a "conversation with humankind" via **keyword-to-keyword
search**: both sides go to keywords. The topic side derives keywords that
characterise the idea; the knowledge side indexes records by keywords. It is
mostly a syntactic word match — very mechanical, and therefore only as good as
the keywords supplied to it.

### 1.2 Keyword formulation

Convert the topic into **concepts**, then into **alternative terms**:

- core concept terms, synonyms, broader/narrower terms, British/US spellings,
  known jargon variants, abbreviations.
- popular terms often differ from the literature's terms: "fracking" → *hydraulic
  fracturing*; "viral marketing" → *electronic word of mouth (eWOM)*; "heart
  attack" → *myocardial infarction*; "ChatGPT" → *generative AI / GenAI / LLMs /
  transformer-based models*.
- check standard vs technical vocabulary; the same thing may be recorded under
  different terminology across disciplines and regions.

Combine synonyms with **OR** inside one concept and concepts with **AND**:

```
("agentic artificial intelligence" OR "agentic AI" OR "autonomous agents" OR "AI agents")
AND
(security OR vulnerab* OR threats OR "adversarial attacks" OR "data poisoning" OR "reward hacking")
```

Two failure modes to watch:

1. **Do the keywords accurately characterise your idea/topic?** Especially when
   the idea is still immature and you are a non-expert.
2. **Are these the keywords the research community actually uses**, or only
   your own words? Terminology and ontology vary widely.

Two keywords can meaningfully characterise a topic: one for the **problem's
issue** and one for the **technology**.

### 1.3 Search mechanics and match control

Search terms are combined in **AND**; the **match control** determines *where*
each term must appear. Common field distinctions:

- **Document/title field** — the title of the article itself.
- **Publication/container title** — the journal, proceedings or book name.
- **All metadata** — title, abstract and index terms (keywords originally
  supplied by the authors).

Databases use different vocabulary for the same distinction; read the
interface and its Help guide in context.

**Title-match vs relaxed search:**

| Search | Pro | Con |
| ------ | --- | --- |
| Title-match | tightly controlled; more exact match to what you want, provided the keywords represent it | may be too restricted and miss potentially useful items |
| Relaxed | more hits; benefit of the doubt; wider set of potentially relevant items | higher load of manual checking; if too relaxed, unmanageable volume |

Relaxing a keyword or widening the match control multiplies the result set
(for example, one worked example moved from 47 to 1,942 hits). Whether that is
good depends on how much manual triage you can afford. Databases only perform
word matching — meaningful keywords come from developing your understanding of
the topic.

### 1.4 Databases, tools and getting the full text

- **Subject-specific databases** (e.g. IEEE Xplore, ACM Digital Library,
  ProQuest, ScienceDirect, SpringerLink, Web of Science, Scopus) allow
  advanced/structured searching, saved search strategies and alerts. Each
  database indexes a different selection and works differently — use its Help
  guide and Advanced Search.
- **Indexing/abstracting databases** (e.g. Web of Science, Scopus) help
  identify journals and key authors.
- **Library discovery search** is good for books, e-books and quick article
  searching, but is **not designed for advanced or structured searching**.
- **Google Scholar** is also not designed for structured searching, but is
  useful for scoping. Its features include:
  - a date-range filter (prefer recent literature where a more recent
    equivalent exists);
  - direct PDF links when available, otherwise publisher pages;
  - **Cite** — preformatted references in several styles, reference-manager
    export and **BibTeX** for LaTeX `.bib` files;
  - **Cited by** — later works citing a paper, a strong expansion route for a
    literature review. **Caution:** citation counts are age-dependent; recent
    high-quality work has not had time to accumulate citations;
  - author profiles (works sortable by citations, co-authors) and **Follow**
    alerts for new work, new citations or related work; saved results with tags.

Getting the full text: start with the database's own full-text links; when a
record has no full text, follow its link-resolver route or search the library's
discovery service by journal name/volume/issue. At a publisher site while off
campus, choose the **institutional / Shibboleth** sign-in. If the library still
does not hold the item, use an interlibrary/resource-request route rather than
substituting a weaker source.

Practical search-engine habits: use source-type filters (e.g. *Scholarly
Journals*); read the abstract/details before downloading; mark useful results
for export to a reference manager; browse a database's A–Z listing to see what
is available.

### 1.5 Evaluating each source

Before using a source, decide two things:

- **Is it credible — do you believe it?**
- **Is it suitable — is it something your field expects you to use?**

Source-type tracking also matters: learned/refereed journals,
international/refereed conferences, books, trade papers/magazines, technical
forums/blogs/documentation, other. Keep a running count of the bibliography's
composition.

### 1.6 Managing references

- Use a **reference manager** (e.g. RefWorks, Zotero, EndNote) to save
  references as you search and format the reference list and in-text citations.
  Work on references as you go, not at the deadline.
- **Cite Them Right** gives Harvard and IEEE examples; **Harvard** is the
  style used in the source notes. Google Scholar's Cite/BibTeX links and
  database exports feed the reference manager.
- Referencing shows the breadth of your research and acknowledges sources; it
  is how you avoid plagiarism.
- Cite references specifically amidst the discussion to support arguments;
  paraphrase rather than copy.

### 1.7 Practical checklist

- Start from a subject guide / subject-specific database rather than a general
  web search.
- Convert the topic into concepts, then alternative terms; synonyms OR,
  concepts AND.
- Record search strings and hit counts (for a systematic-style search log).
- Evaluate each hit for credibility and suitability.
- Save references to the reference manager immediately.
- If a key item is unavailable, request it through the library rather than
  substituting a weaker source.

---

## 2. The multi-round keyword loop (Research = Re-Search)

Understanding is built over multiple rounds, not in one pass:

```
Round One:  Idea/Topic ──Derive──> Keywords ──> { Search → Download → Read → Write }
                                                         │
                                                   Update understanding
                                                         │
                                                  New Round: Updated Knowledge ──Refine──> Refined Keywords
                                                         │
                                                         └──> { Search → Download → Read → Write } → …
```

A round's value is as much in the **refined keywords mined from reading** as in
the hits it returns. Stop when a round stops surfacing materially new sources,
terms or understanding (**saturation**).

**Why not an essay service or an AI chatbot?** The deck addresses shortcuts
directly: neither an essay service nor an AI chatbot can guarantee that it
accurately understands the idea/topic and accesses or utilises the right,
relevant, unbiased sources. There is no guarantee of comprehension or of
source integrity and unbiasedness. The reliable route is to use your own hands
and brain: get your own keywords, do the Search–Download–Read–Write loop, and
build your own understanding.

### 2.1 The nine-step "Read + Write + Refine" loop

1. Formulate / refine your topic.
2. Derive the keywords of your topic.
3. Search the databases (e.g. IEEE Xplore, ACM DL, ScienceDirect, ProQuest).
4. Manually scan the search hits and download the articles you think are
   relevant.
5. Skim-read your downloaded articles and divide them into three sets:
   **core**, **general**, **not very relevant**.
6. For the **core** set, do a further reading — close reading / scrutiny.
7. For each core article, take notes and complete the **Literature Matrix**.
8. Once the core set is read, collate the notes and complete the **Synthesis
   Matrix**.
9. Refine the keywords of your topic and repeat steps 3–8, i.e. multiple
   rounds of "Search–Download–Read–Write".

### 2.2 The two matrices

A **Literature Matrix** (literature review matrix) is an organised table with
one row per source and columns for attributes of interest — bibliographic
details (author, year, title), research focus/questions/aims/hypotheses,
methodology (design, sample, data collection), results/conclusions, and
personal notes on relevance. Purpose: compare and contrast sources; identify
gaps; move from summary to synthesis by grouping themes into a cohesive
narrative.

A **Synthesis Matrix** organises sources **by theme**: rows are concepts,
themes or research questions; columns are individual sources; cells hold brief
notes, paraphrased points, quotes or page numbers for what a source says about
that theme (empty cells are fine). Purpose: spot connections (agreement,
contradiction, development), identify gaps/missing perspectives, and improve
writing by grouping research by core ideas rather than producing a "parade of
authors".

---

## 3. Extracting information from a research article

Use this template to extract important, correct and relevant information from
an article — both to help form a research topic and to ensure every claim in
your writing is backed by evidence. The same process applies when reviewing
literature.

**A. Research Question**

1. Clearly state the topic:
   - (1.a) What is the topic of the article?
   - (1.b) What is the motivation behind it — why did they conduct the
     research?
   - (1.c) Why is this topic important for the thematic area — what will it
     provide, what problem does it solve, what advancement does it allow?
2. Briefly introduce the background:
   - (2.a) What are the main issues in current technologies (as framed by the
     article)?
   - (2.b) What are the current trends?
   - (2.c) What developments in technologies, processes and practices are
     relevant to the topic?
3. Specify the research question:
   - (3.a) What is the research question of the article? (It may have to be
     inferred if not directly stated.)

**B. Answering the Research Question**

- (a) What is likely to be created in a project based on this work, and what
  professional, social or ethical issues may arise?
- (b) What professional responsibilities are related to the project? Discuss
  briefly.

**C. Methodology**

- (a) What resources are needed to create and evaluate the project?
- (b) What new skills need to be learned?
- (c) What validation data needs to be collected?

Mark the article's sections against these questions; the answers become the
raw material for notes and literature matrices.

---

## 4. What is research

### 4.1 Definition and nature

**Research** is a systematic inquiry carried out to discover something new; it
involves thorough collection and study of data and information, then
interpretation of the findings. Its nature covers discovery of new knowledge
and the understanding, re-evaluation and rationalisation of existing
knowledge — three "scholarships":

| Scholarship | What it does |
| ----------- | ------------ |
| **Discovery** | explore an under-researched area; develop/test a new methodology or technology; extend a previous study |
| **Summary** | review existing knowledge in a field; connect disciplines |
| **Application** | replicate an existing study/approach in a different setting; apply theory to a real-world problem |

The word "type" is often better read as **style or feature** of research.

### 4.2 Types of research

**By general type:**

- **Exploratory** — uncharted territory, new questions, no conclusive answers
  aimed at.
- **Descriptive** — collect and analyse data to describe the behaviour of a
  sample/population.
- **Explanatory (causal)** — understand the impact of specific changes in
  existing procedures.
- **Correlational** — examine connections between two sets of data to uncover
  relationships.

**By purpose:** *basic* (gain knowledge, no immediate real-world use),
*applied* (use existing knowledge to solve specific real-world problems),
*experimental* (scientific method: observe → formulate a testable hypothesis →
experiment → adapt; typically a controllable variable and a comparison
variable, often in a controlled environment; can be time- and
equipment-intensive).

**By method:** quantitative, qualitative, deductive, inductive.

| Feature | Qualitative | Quantitative |
| ------- | ----------- | ------------ |
| Data type | text, images, audio, video | numbers, statistics |
| Research question | how, why, what | what, how much, how often |
| Sample size | small, purposive | large, representative |
| Data collection | interviews, observations, focus groups | surveys, experiments, questionnaires |
| Data analysis | thematic / content analysis | statistical analysis |
| Goal | in-depth understanding | generalisability, prediction |

With LLMs the boundary between qualitative and quantitative methods is much
blurred.

**Common instrument trade-offs:**

| Method | Advantages | Disadvantages |
| ------ | ---------- | ------------- |
| Surveys | easy to set up and share; reach large numbers | self-selecting participants; responses may lack depth |
| Focus groups | range of opinions | participants may not share honest opinions; difficult to recruit |
| Interviews | explore a question in greater depth | honest-opinion and recruitment difficulties |
| Observation | does not rely on individual testimony | difficult to ensure consistent measurement |

**When to use which:** quantitative when measuring variables (tests
hypotheses, generalises to a population); qualitative when exploring complex
phenomena (understands experiences, generates new theories). **Mixed methods**
combine both within one study when you need both data types or want to combine
strengths/mitigate limitations; challenges are needing skills in both, extra
time to collect/analyse two data types, and deciding how to integrate the
analyses (Creswell & Plano Clark 2011).

**Deductive vs inductive:**

| | Deductive | Inductive |
| --- | --------- | --------- |
| Direction | general → specific | specific → general |
| Starting point | theory or hypothesis | observations or data |
| Goal | test or confirm theory | develop new theory |
| Structure | structured, focused | exploratory, open-ended |
| Common use | quantitative | qualitative |

**Primary vs secondary data:** primary is collected directly (surveys,
interviews, observations, lab/simulation, software prototyping) — costly and
time-consuming but most exact and current; secondary uses information others
produced (books, articles, open-source datasets; statistical analysis,
literature reviews, case studies, content analysis) — quicker and cheaper.
**By instrument:** lab work, simulation, software development, questionnaires.

### 4.3 The object system — why computing needs artefacts

Data collection and analysis are core to every methodology, so *what is the
object system the data comes from?* Physics → the physical object; astronomy →
the universe; biology → the living being; social science → society.

**Computing/AI has nothing given:** you must first build a **prototype
system**, then experiment on it to produce data. Prototyping is the first work
prerequisite for research. More generally these are **artefacts**:
computer-enabled systems usable by people to solve real-world problems —
software platforms/frameworks, mobile/web apps, computer systems and networks,
IoT systems, AI and robotic systems, computational models, simulation
platforms, simulated systems, cybersecurity systems, ML models, visualisation
dashboards, data-engineering platforms, information systems, decision-support
systems. Design, implement, then evaluate.

---

## 5. Defining a topic and research questions

### 5.1 Defining a topic — the verb+ing schema

Join a **real-world problem** to **specialised knowledge / technologies** with
a verb+ing. For computing/AI:

> **Solving** a *real-world problem* with **Artificial Intelligence**.

Worked examples (all instantiations of "autonomous agent"):

- **Topic 1:** use NLP and document management to automatically process and
  assess universal-credit applications.
- **Topic 2:** use NLP and ML/DL to automatically detect tax fraud.
- **Topic 3:** use NLP, chatbot, ASR and DL to automatically assess or
  diagnose mental health.

A **topic is neither the technology nor the real-world problem alone** — it is
*using* the technology to *solve* the problem. Prerequisites: understand the
real-world problem (what are its issues?) and understand the technologies
(what specialist knowledge do we have?). **Keywords:** two keywords that
meaningfully characterise the topic — a word/phrase for the problem's issue
**and** a word/phrase for the technology.

### 5.2 Research questions

A research question pinpoints exactly what you want to find out; it anchors
the whole project. A strong RQ should be:

- focused on a single problem or issue;
- researchable using primary and/or secondary sources;
- feasible within the timeframe and practical constraints;
- specific enough to answer thoroughly;
- complex enough to sustain a paper/thesis;
- relevant to the field and/or society.

A single question usually guides a paper or essay (its answer becomes the
thesis statement); a thesis/dissertation may need several, all connected
around a central research problem.

**How to write one:** (1) choose the topic; (2) do preliminary reading on the
current state of the field; (3) narrow to a specific niche; (4) identify the
research problem. Granularity narrows **topic → niche → research problem**.

**Framing by objective:**

| Research objective | Question formulations |
| ------------------ | --------------------- |
| Describing and exploring | What are the characteristics of X? How has X changed over time? What are the causes of X? How has X dealt with Y? |
| Explaining and testing | What is the relationship between X and Y? What is the role of X in Y? What is the impact of X on Y? How does X influence Y? |
| Evaluating and acting | What are the advantages and disadvantages of X? How effective is X? How can X be improved? |

Worked problem → question pairs:

- *Teachers lack the skills to recognise/guide gifted children* → "What
  practical techniques can teachers use to better identify and guide gifted
  children?"
- *Young people increasingly engage in the gig economy, but the reasons are
  unclear* → "What are the main factors influencing young people's decisions
  to engage in the gig economy?"

**Four criteria for a strong question:**

1. **Focused and researchable** — single topic tied to the central aim;
   answerable with credible quantitative/qualitative data or scholarly
   sources; not based on value judgements ("good/bad/better").
2. **Feasible and specific** — answerable within practical time/resource
   constraints; specific, well-defined concepts (avoid vague terms); does not
   demand a conclusive solution, policy or course of action. Research informs
   rather than instructs.
3. **Complex and arguable** — cannot be answered yes/no (avoid closed-ended
   questions); cannot be answered by a single Google search, book or article;
   requires original data, synthesis of multiple sources, or original
   interpretation.
4. **Relevant and original** — addresses a real problem or gap in existing
   knowledge; contributes to a timely academic or social debate; has not
   already been fully answered (a new location or angle suffices).

Examples showing the difference: "Is X or Y a better policy?" → "How effective
are X and Y policies at reducing rates of Z?"; "Has homelessness increased in
the US in the past ten years?" → "How have economic and political factors
affected patterns of experiencing homelessness in the US over the past ten
years?"; "What effect does social media have on people's minds?" → "What effect
does daily use of Twitter have on the attention span of 16-year-olds at your
local high school?"; "What should the government do about low voter turnout?"
→ "What are the most effective communication strategies for increasing voter
turnout among those aged 18–30?"

The **clear, concise and open-ended** test (SJSU Writing Center): e.g. "How
is glacial melting impacting Emperor Penguin populations?" not the leading
"How is social media leading to an increase in anxiety/depression in young
people?", which already assumes the answer and biases the search. Common
faults: unclear (too-broad terms), wordy (multiple sub-questions), binary
yes/no framing. Prefer "how" or "why" questions.

### 5.3 FINERMAPS

Ratan, Anand & Ratan (*Formulation of Research Question — Stepwise Approach*)
express the characteristics of a good RQ as **FINERMAPS**: **F**easible,
**I**nteresting, **N**ovel, **E**thical, **R**elevant, **M**anageable,
**A**ppropriate, **P**otential value and publishability, **S**ystematic.

- *Feasible* — within the investigator's ability: adequate subjects,
  methodology, time and funds; access to people, documents and data; honest
  reflection and a contingency plan if fieldwork proves otherwise.
- *Interesting* — grounded interest, backed by academic/intellectual debate.
- *Novel* — not a copy of others' questions; may confirm/refute established
  findings, establish new facts, or find new aspects; simple and clear rather
  than elaborate.
- *Ethical* — minimises risk of harm, protects privacy and confidentiality,
  right to withdraw, avoids deception, clears appropriate authorities.
- *Relevant* — of academic/intellectual interest; arises from current
  literature, practice or situation; fills a gap, analyses assumptions,
  compares approaches or tests theories.
- *Manageable* — similar to feasibility: the researcher can actually manage
  the project.
- *Appropriate* — logically and scientifically appropriate for the community
  and institution.
- *Potential value/publishability* — meaningful clinical, community or policy
  impact, with evidence-based change in view.
- *Systematic* — specified steps in a defined sequence and rule set, while
  allowing creative thinking.

Common problems and fixes: too broad → specify fewer variables, narrow the
question; not enough subjects → expand inclusion criteria, modify exclusions,
add sources, lengthen study time; methods beyond skill → collaborate or learn
skills; too expensive → fewer subjects/measurements, cheaper measurements,
fewer follow-ups; not interesting/relevant → consult mentor/peers and modify
the question.

**Types of research question:** existence (does a phenomenon exist / rule out
rivals), description and classification, composition (break a whole into
components), relationship (association between variables), descriptive-
comparative (are groups the same except for the issue), causality (does X
cause Y), causality-comparative (does one treatment improve outcomes over
another), and causality-comparative interactions (does X cause more change in
Y than Z under some conditions).

**Stepwise process:** identify a broader subject of interest → do preliminary
research on what is already known → define what still needs to be known →
assess implied questions → narrow focus and scope → frame the RQ → evaluate it.

### 5.4 Research issues

A **research issue** is a specific aspect of the research problem:

> **Research Problem = a collection of research issues.**

At fine granularity the problem statement becomes a focused research problem —
a research issue — which is why "research problem" and "research issues" are
often used interchangeably. Once the research problem is clearly defined, the
relevant research issues become clear. Write down descriptions of the research
questions and research issues relating to your problem before starting the
literature loop.

---

## 6. The research process and design

Conducting research is difficult and lengthy; a structured process makes it
plannable and repeatable. Each step builds on the previous, and the process
very seldom completes linearly in one go — if a later step requires change, go
back and redo the early steps. **Re-iteration is inevitable in practice.**

### 6.1 The nine-step process

| Step | What it covers |
| ---- | -------------- |
| 0. Find idea(s) | from supervisors, personal interest, or business; a supervisor or sponsor may specify the general scope |
| 1. Define the topic | the most crucial step — interesting *and* contributing meaningfully to the field |
| 2. Conduct the literature review | a preliminary search gauges how much literature exists; a detailed review finds gaps, trends and findings that shape the research |
| 3. Research questions & hypotheses | frame specific, testable statements from gaps/inconsistencies in existing research |
| 4. Research design | a framework of methods aligned with the objectives |
| 5.1 Create artefacts | computing-specific: software, hardware, systems, models, algorithms, procedures, specifications, protocols, mechanisms, services, products |
| 5.2 Collect data | primary (interviews, surveys, tests, experiments) or secondary (published studies/reports), done carefully to avoid bias and errors |
| 6. Analyse data / present results | categorise, visualise and model to surface patterns and findings; interpret outputs from artefact design/implementation and/or user evaluation |
| 7. Discussion & conclusions | interpret findings against theory and practice; answer the research questions; state limitations and future work |
| 8. Write the report | communicate the research process and outcomes coherently |

A **research hypothesis** transforms a broad research question into a clear,
testable prediction. It matters because it:

- gives direction and focus, preventing aimless data collection;
- links theory to empirical testing;
- identifies the independent variable (what you change/manipulate) and the
  dependent variable (what you measure);
- enables falsifiability and statistical testing;
- prevents waste and bias during analysis.

**Research design** can be qualitative, quantitative or mixed methods;
deductive or inductive; software-prototypical or experimental; data-science or
systems-building/testing. It must align with the research objectives, and
drawing it up refines the research goal, gap and issues, research questions
and hypotheses, problem formulation, and research objectives.

**Artefacts and data:** Step 5.1 is particularly specific to computing/AI;
creating an appropriate artefact is a prerequisite to operationalising data
collection. Its lifecycle is generally design and implementation;
software/systems artefacts may subdivide into development/prototyping,
deployment and testing. Data in Steps 5.1–5.2 comes from the artefact/model
and any quantitative or qualitative evidence or outcomes produced from it — it
is primary data because the researcher designs, implements, deploys and tests
the artefact.

**Analysing data:** start by organising data into relevant categories; use
effective visualisation and modelling appropriate to quantitative or
qualitative data; methods depend on data type. The analysis checks whether
data supports or contradicts the hypothesis.

**Discussion:** answer the research questions directly; consider implications
for existing theories, practical applications and future research directions;
acknowledge limitations and propose further investigation.

### 6.2 The classic eleven-step formulation

The classic formulation notes that the steps overlap continuously rather than
following a strictly prescribed sequence:

1. Formulating the research problem
2. Extensive literature survey
3. Developing the hypothesis
4. Preparing the research design
5. Determining sample design
6. Collecting the data
7. Execution of the project
8. Analysis of data
9. Hypothesis testing
10. Generalisations and interpretation
11. Preparation of the report

The computing adaptation adds artefact creation to operationalise data
collection, with a lifecycle spanning design, implementation, deployment and
testing. Drew's *The Research Process* covers the same ground at book length:
finding a topic to investigate (discovering an idea, reading published
articles and literature reviews, replicating previous studies), the steps of
the scientific method, distilling the idea or problem, hypotheses, designing
and implementing the study plan, reliability of data, data collection, data
analysis, and interpretation of results.

### 6.3 Design science research methodology (Peffers et al. 2007)

For the artefact-building strand of a computing project, the **design science
research methodology (DSRM)** has six steps:

1. Problem identification and motivation
2. Definition of the objectives for a solution
3. Design and development
4. Demonstration
5. Evaluation
6. Communication

It is offered as a *nominal* process — a road map and mental model for
structuring and presenting design-science outputs, not the only legitimate
sequence. For a project that builds an artefact (model, system, algorithm,
prototype), it is the citable methodology that justifies artefact creation
(Step 5.1 of the research process).

---

## 7. Literature review and matrices

### 7.1 What a literature review is

- **Literature** — the documentation/archival record of knowledge in published
  forms: articles, papers, reports, textbooks, monographs.
- **Review** — study, assessment or discussion.
- **Literature review** — the study/assessment/discussion of published works
  around a topic, *on the prerequisite that relevant published works have been
  searched for and obtained*.

It is an account of current thinking in an area; it introduces what has gone
before and provides a foundation for your own work. It can be a section or
chapter of a larger work or a standalone piece.

**Purposes:**

- introduce the reader to a specific area of interest;
- organise relevant sources thematically, from general/broad themes narrowing
  towards the most specific;
- introduce key theories relevant to the area;
- define your understanding of important terms or language;
- identify gaps or limitations in existing research.

Considering a body of scholarship as a whole (or per theme) lets you
**synthesise** multiple sources into an overall summary; including a unique
combination of sources lets you formulate an informed, original perspective.
Writing the review also builds your expertise in the area and can drive your
ongoing research.

**Quality, not quantity:** include only the most relevant, important or
influential sources, carefully selected. Reading everything in a field is
impossible.

### 7.2 Reading methods — the two matrices

**Literature Matrix.** A spreadsheet of reading notes taken source by source;
you choose the columns to suit the review's aims (e.g. Source ID, Author(s),
Title, Publication Type, Date, Theme/Section, Main topic, Aims, Methods,
Scale/scope, Main conclusions, Limitations, Links to other sources). It makes
you identify the key things to take from each source (methodology? scale?
conclusions? something else?) and helps key themes emerge for planning the
review.

**Synthesis Matrix.** A second spreadsheet organising sources **by theme**:
themes down the side, sources across the top, with a **synthesis column**. Use
it to:

- identify a thematic structure for the review;
- understand how sources relate — do they build on/develop one another
  (possibly chronologically), challenge or contradict one another (a debate),
  identify an area of interest or gap, or help fill in the bigger picture?

The synthesis column is where your **critical voice** goes: comment on
multiple sources considered as a whole. That interpretation is a key part of a
successful literature review. Writing the review is "adding flesh to the
bones" of the matrices: a narrative account framed by the matrix structure.

### 7.3 What the review must answer

- What is the wider project topic context?
- Why is that topic worth investigating, and why is it important?
- Are there any key problems in this project topic area?
- What different solution approaches/technologies have been proposed?
- Which particular aspect are you going to investigate, how does it relate to
  the context, and why is your project useful?

Track the bibliography's composition by source type
(learned/refereed journals, international/refereed conferences, books, trade
papers/magazines, technical forums/blogs/documentation, other) and use a
reference manager to organise references.

### 7.4 Structure of a literature review

1. **Introduction** — background; motivation (significance of the problem);
   scope.
2. **Taxonomy** — classification of research issues and of methods
   (techniques/models/algorithms) in existing research, visualised as a
   tree-like structure.
3. **States of the arts** — theories and methods, chronological perspectives,
   and topic/thematic perspectives. Theme 1 is the broadest, most top-level
   area (possibly background theory); later themes get progressively more
   specific and closer to your research focus. Each section or paragraph
   describes that theme and ends by summarising your overview of the theme
   (the synthesis part, including critical analysis).
4. **Critical discussion** — critical analysis of strengths and limitations
   of existing research; the gap of knowledge and open issues.
5. **Conclusion** — new findings on existing research; likely breakthroughs on
   open problems and potential challenges; outlook for your own project (how
   the review informed your aims and objectives).

A standalone literature-review report template follows the same shape:
**1 Introduction** (background, research questions, research hypothesis);
**2 Definition of the research problem** (statement of the problem; research
issues — the unresolved issues in the area; aim and interlinked objectives);
**3 States of the arts** (3.1 taxonomy of research issues and methods; 3.2
overview of the state of the art organised as a tree of themes/sub-themes;
3.3 critical discussion; specific citations amidst the discussion);
**4 Conclusion** (established theories/methods, strengths/limitations, open
issues/challenges, significance and future research). When folded into a
research proposal, the standalone report's Sections 1 and 2 map onto the
proposal's Sections 1 and 2, and Sections 3 and 4 onto the proposal's
literature review section.

### 7.5 Good vs not a literature review

**Good:** *systematic/comprehensive* (e.g. a clear taxonomy of research issues
and methods), *thorough* (well-elaborated, in-depth study of the state of the
art), *critical* (evidence-based appraisal of pros/cons and
strengths/limitations, insightful identification of the knowledge gap and open
issues/challenges).

**Not a literature review:** a single piece of prior work (no overview of
plural works); a simple listing (bullet/numbered points); bibliographic
statistics (pointless analytics); a random stack of materials with no
meaningful debate, viewpoints or cohesion.

### 7.6 Summary vs synthesis; narrative vs systematic

- **Summary** recaps each paper; **synthesis** weaves papers into a new
  argument — "only when you take those threads and weave them together and
  then present me with a new piece of cloth, will that be a literature review".
- A **narrative review** uses judgement-based selection of the most relevant
  sources — what most dissertations, papers and proposals use.
- A **systematic review** uses a pre-planned, mechanical search and
  quality-assessment strategy, typically with a written methodology and, for
  quantitative work, meta-analysis. The term is often used loosely — confirm
  what is actually asked for.
- A practical study guide walks through beginning (reading and searching),
  writing, and referencing.

---

## 8. Research proposal structure

A research proposal sets out a defensible plan for a research project. It
typically has the following components:

1. **Introduction** — project background; project motivation; research
   hypotheses and research questions, with relevant references cited
   specifically amidst the discussion.
2. **Description of the project** — description/statement of the project's
   problem; project goal/aim and project objectives (split into
   **secondary-data based** and **primary-data based** — whether objectives
   mainly rely on secondary or primary data, not importance); project
   deliverables and milestones; a visualised project roadmap.
3. **Literature review** — identify the taxonomy, key concepts and theories of
   existing research; conduct a critical review of relevant academic and
   professional literature; highlight research gaps and explain how the
   proposed project addresses them.
4. **Project methods** — project type; research methodology for the proposed
   project; artefact creation methods enabling operationalisation of data
   collection; evaluation methods including data collection and analysis.
   Artefact processes by project type:
   - *software/systems projects:* (1) design (including analysis), (2)
     development (prototyping and testing for software/apps, or configuration
     and experiments for systems/platforms), (3) deployment;
   - *data science projects:* (1) data pre-processing and exploratory data
     analysis, (2) model design, (3) model training and validation, (4)
     deployment;
   - *hybrid projects:* combine the corresponding methods under a unified
     framework.

   This section is not another literature review — it discusses the methods
   you envision for executing the project.
5. **Project scheduling** — project activities and expected outcomes at each
   stage; resources (software, datasets, etc.) required at each stage;
   potential constraints or dependencies between stages; a clearly illustrated
   **Gantt chart**.
6. **Project risk management** — identify potential project risks; assess
   likelihood and impact of each; propose mitigation and contingency measures;
   include a **risk register and risk matrix**.
7. **References** — references cited in the text.

### 8.1 Topic formulation from two keywords

A useful way to formulate a topic is from two keywords: one representing an
**AI technology** and one representing a **domain problem**. Illustrative
pairs:

| AI technology | Domain problem |
| ------------- | -------------- |
| Agentic AI, AI agents | Autonomous cyber defence |
| LLMs (large language models) | Health AI, chronic disease, mental health |
| RAG (retrieval-augmented generation) | Urban AI, smart cities, urban computing |
| Knowledge graph | Regulatory compliance; ESG assessment/greenwashing detection; fraud detection; decision support |

The topic-analysis flow: study the AI technique and the domain problem
separately (papers, books) → select the AI technology and the issues of the
domain problem from AI perspectives → solve the problem's issues using the AI
technology → **project topic** → focused study → states of the art → critical
analysis → research issues / research gap of knowledge → motivation →
research problem definition.

---

## 9. Academic writing, referencing and integrity

### 9.1 General writing rules

- The work must be your own and reflect your own understanding.
- Do not copy-paste text, diagrams, graphics, tables, code or other content
  from sources (or GenAI output) into a report.
- Avoid point-style formatting (bullets or numbered lists) and incomplete
  sentences in formal academic prose — they are treated as poor academic
  writing.
- Cite references specifically in the required style (Harvard, Cite Them
  Right, in the source notes) to support discussions and arguments.
- When writing from sources, **paraphrase** text and adapt diagrams based on
  your own understanding.
- Embedded graphics must be high resolution; blurry copies from sources are
  unacceptable.
- Layout: single line spacing, one column throughout, 10–12 pt body font.
- Word count normally applies to the main body only, excluding cover page,
  abstract, table of contents, reference list/bibliography, appendices,
  figures and captions, tables and table titles.

### 9.2 Academic integrity and GenAI

- Keep a declaration of originality where required.
- GenAI may be used to support learning and understanding of concepts and
  methodologies (explaining terminology, summarising principles/frameworks,
  exploring technologies and issues, assisting with literature searches) only
  within the permitted category; it must **not** generate, draft, rewrite,
  paraphrase or otherwise produce any part of a submitted report.
- Any sources located with GenAI assistance must be independently verified and
  appropriately referenced; responsibility for accuracy, originality and
  integrity remains with the author.

---

## 10. Worked example: a multi-round literature-search log

A complete search log applying the loop end to end (method lessons only):

- **Round 1 — reconnaissance.** Keywords guessed from the topic list; relaxed
  searches returned locally on-topic but irrelevant items and a tail of
  low-standing venues. Lessons: the relaxed search is the wrong default for a
  framework-level argument where title-scoped search returns canonical works;
  mechanical keyword triage mis-classifies records (topical relevance ≠
  fitness for purpose); citation edges can be spurious; rate-limited sources
  fail per-source while others continue.
- **Round 2 — mine the vocabulary.** Keywords were mined from the reference
  lists and citation neighbourhoods of the strongest round-1 sources — the
  titles of what a field cites are the field's own vocabulary. Title-scoped
  searches returned the canonical literature. Screening judged venue standing
  from **citations adjusted for age** (e.g. `citations / age^0.9`) plus a
  separate topic gate. Validation: some core papers were known reading items
  found independently.
- **Round 3 — seed from the reading, change the source.** Started by reading
  the core pack to mine vocabulary, then ran searches in waves: generic
  vocabulary (title-scoped), mechanism terms (any field), venue-scoped
  title-scoped searches, and citation expansion. Headline finding: it was an
  **index gap, not a keyword gap** — generic terms returned other disciplines'
  literature, while a discipline-scoped venue namespace returned the right
  literature. Triage used domain gate, topic scope gate and a hand pass
  against the section plan. Query-path bugs were found and fixed (filter shape;
  silently dropped field scoping) and a DOI normalisation lesson recorded.
- **Round 4 — seeded from the reading, not a guess.** Searches on one new seam
  gave a low yield concentrated in a single seam. Saturation was declared: a
  maturing round surfaces one new seam plus corroborations; further progress
  needs non-indexed sources, not another keyword sweep.
- **Artefacts and limitations.** Save screened result sets, core sets,
  literature matrices, synthesis matrices, reference lists, per-search
  provenance logs and reading notes. Record limitations honestly: rate-limited
  sources bias the mix; some records have no DOI; citation counts drift and
  are taken at retrieval time; strand assignment is a triage heuristic;
  preprint and peer-reviewed versions can both appear (different DOIs).

---

## 11. Mapping to researcher-python

This package implements the methodology as tooling.

| Research concept | In researcher-python |
| ---------------- | -------------------- |
| Boolean / field-scoped search; title-match vs relaxed trade-off | `search --field title\|any`; `SearchFilters` (`year_from`/`year_to`/`field`/`venue`/`author`) pushed down where possible; `--from`/`--to`; concept-group `--concept "a\|b"` / `--query-file` (`QueryPlan`, `boolean_query`); README "Relevance scoring" |
| Alternative terms, synonym coverage, vocabulary mined from reading | `researcher_python/relevance.py` lexical scoring + `top_ratio`/`min_score`; `vocabulary` / `mine_vocabulary` (optionally walking `--references`); PDF quote extraction; `research-rounds` skill |
| Multiple databases; each searches a different selection | `sources` and `sources/` adapters: `openalex`, `semantic_scholar`, `arxiv`, `crossref`, `pubmed`, opt-in `acm` (Crossref `10.1145` view) and `openaire` (grey literature/theses); `pipeline.py` merge + dedupe |
| Search–Download–Read–Write loop; record which combination produced what | `workspace` (results, append-only search log with all params + `by_source` + `errors`, rounds, status); `search --workspace DIR`; `workspace round`; `workspace saturation` (`saturation.py` round deltas, new terms and a heuristic signal); `research-rounds` skill |
| Skim-read and split into core / general / not relevant | `Paper.label` / `exclusion_reason` / `notes`; `screen` (batch `updates`), `label` alias; `summary`; screening state persists in JSON |
| Pre-screen obvious exclusions by rule, human judges the middle | `prescreen` (no-title, no-abstract, work type, outside-year rules; report by default, `--apply` writes `pre-screen:` exclusions) |
| Expand literature via the citation graph ("Cited by", cited references) | `references`, `citations` (`citation.py`); `snowball` walks references/citations from the `core` set, ranks by link count; `enrich.py` fills missing metadata |
| Citation count as signal, adjusted for age | matrix columns `citations` and `citations_per_year` (`matrix.py`); `search --sort age-adjusted`, `--min-citations-per-year`, `--as-of`; `relevance.py` and `recall.py` benchmark floors |
| Literature Matrix | `matrix` (CSV/Markdown, `--columns`, `--require-screening`); `matrix.py` named column extractors |
| Synthesis Matrix | `synthesis --dimension ...` (cross-tab dimension × screening) or `--style themes` (theme × included source + synthesis column, explicit or derived themes; `matrix.py` / `themes.py`) |
| Extracting information from a research article | `extract` (PDF text and `--quotes --terms ...` page-anchored quotes, `extract.py`); `extract --template` §3 note scaffold (`notes.py`); `paper-analysis` skill |
| Harvard (Cite Them Right) referencing; reference list as you go | `bibliography` defaults to Harvard (`format.py` `render_harvard`, `harvard_entry`, `harvard_citation_map`); also BibTeX/RIS/CSL-JSON; `bibliography --from-file` for reproducibility; `cite` for in-text citations keyed by id/cite key (`harvard_citation_entries`) |
| Source-type / venue standing; composition and grey literature | work-type vocabulary (`work_types.py`) and default exclusion of grants/standards; `openaire`; matrix `type` and venue columns; `summary --by category,type,venue,year,access,label` composition report (`composition_report`) |
| Reference verification (sources located with GenAI assistance) | `verify` (`verify.py`: resolves ids or `--from-file` `.bib`/`.ris`/`.json`/`.jsonl` including CSL-JSON exports, reports verified / metadata-mismatch / not-found / unverifiable / source-error; `--fail-on`) |
| PRISMA-style flow for a systematic-style appendix | `prisma` (identified → deduped → screened → included from workspace log + labels, Markdown/JSON) |
| Handoff to the write-up (included records, citations, matrix, PRISMA) | `handoff` (`handoff.py`: `handoff.json`, `papers.json`, `references.bib`, `citation-map.json`, `matrix.md`, `synthesis.md`, `prisma.md`) plus optional `--outline literature-review\|proposal\|both` (`outline.py` heading/table skeleton) |
| Topic, research questions and synthesis judgement | human-owned: the tooling supports the search/evidence side; see `research-rounds` skill (`.opencode/skills/`) |

CLI surface used by the mapping: `sources`, `info`, `search`, `get`,
`download`, `references`, `citations`, `bibliography`, `cite`, `matrix`,
`synthesis`, `summary`, `vocabulary`, `verify`, `screen`, `label`, `prescreen`,
`snowball`, `prisma`, `handoff`, `workspace`, `web-search`, `extract`. Skills:
`.opencode/skills/research-rounds` (the loop and tooling discipline) and
`.opencode/skills/paper-analysis` (the article-extraction template,
corroboration via the citation graph).
